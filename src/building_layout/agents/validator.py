from __future__ import annotations

from building_layout.schemas import Component, DesignState, ValidationResult


ROOM_REQUIRED_TAGS = {
    "entry": {"circulation"},
    "living": {"day_use"},
    "kitchen": {"service", "wet"},
    "dining": {"shared"},
    "bathroom": {"wet"},
    "bedroom": {"sleeping", "private"},
    "hall": {"circulation"},
    "utility": {"service"},
}


def _overlap(a, b) -> bool:
    return not (
        a.x + a.width <= b.x
        or b.x + b.width <= a.x
        or a.y + a.depth <= b.y
        or b.y + b.depth <= a.y
    )


def _component_lookup(state: DesignState) -> dict[str, Component]:
    return {component.id: component for component in state.library.components}


def _validate_layout_basics(state: DesignState, issues: list[str]) -> None:
    assert state.layout is not None
    layout = state.layout
    bedrooms = [room for room in layout.rooms if room.kind == "bedroom"]
    bathrooms = [room for room in layout.rooms if room.kind == "bathroom"]
    kitchens = [room for room in layout.rooms if room.kind == "kitchen"]
    stairs = [room for room in layout.rooms if room.kind == "stairs"]

    if len(bedrooms) != state.request.bedrooms:
        issues.append("Bedroom count does not match request.")
    if not bathrooms:
        issues.append("Layout must include at least one bathroom.")
    if not kitchens:
        issues.append("Layout must include a kitchen.")
    if state.request.floors > 1 and not stairs:
        issues.append("Multi-floor layouts must include stairs.")
    if state.request.floors == 1 and stairs:
        issues.append("Single-floor layouts must not include stairs.")

    for room in layout.rooms:
        if room.width <= 0 or room.depth <= 0:
            issues.append(f"{room.id} has non-positive dimensions.")
        if room.x < 0 or room.y < 0:
            issues.append(f"{room.id} has a negative coordinate.")
        if room.x + room.width > layout.footprint_width or room.y + room.depth > layout.footprint_depth:
            issues.append(f"{room.id} extends outside the footprint.")

    by_level: dict[int, list] = {}
    for room in layout.rooms:
        by_level.setdefault(room.level, []).append(room)

    for level_rooms in by_level.values():
        for index, room in enumerate(level_rooms):
            for other in level_rooms[index + 1 :]:
                if _overlap(room, other):
                    issues.append(f"{room.id} overlaps {other.id}.")


def _validate_bedroom_sizes(state: DesignState, components: dict[str, Component], issues: list[str]) -> None:
    assert state.layout is not None
    bedroom_component = components.get("space_bedroom_standard")
    min_area = 10.0
    if bedroom_component and bedroom_component.dimensions:
        min_area = float(bedroom_component.dimensions.get("min_area_sqm", min_area))

    for room in state.layout.rooms:
        if room.kind != "bedroom":
            continue
        if room.width * room.depth < min_area:
            issues.append(f"{room.id} is below the minimum bedroom area of {min_area} sqm.")


def _validate_component_ids(state: DesignState, components: dict[str, Component], issues: list[str]) -> None:
    assert state.component_selection is not None
    assignments = (
        state.component_selection.room_assignments
        + state.component_selection.wall_assignments
        + state.component_selection.mep_assignments
    )

    for assignment in assignments:
        if assignment.component_id not in components:
            issues.append(f"{assignment.target_id} references unknown component_id {assignment.component_id}.")

    for assignment in state.component_selection.opening_assignments:
        if assignment.component_id not in components:
            issues.append(f"{assignment.opening_id} references unknown component_id {assignment.component_id}.")


def _validate_room_components(state: DesignState, components: dict[str, Component], issues: list[str]) -> None:
    assert state.layout is not None
    assert state.component_selection is not None
    rooms_by_id = {room.id: room for room in state.layout.rooms}

    for assignment in state.component_selection.room_assignments:
        component = components.get(assignment.component_id)
        room = rooms_by_id.get(assignment.target_id)
        if component is None or room is None:
            continue
        if room.kind == "stairs":
            if component.category != "stairs":
                issues.append(f"{room.id} must use a stairs component, not {component.category}.")
            continue
        if component.category != "spaces":
            issues.append(f"{room.id} must use a spaces component, not {component.category}.")
            continue

        required_tags = ROOM_REQUIRED_TAGS.get(room.kind, set())
        if required_tags and not required_tags.intersection(component.tags):
            issues.append(f"{room.id} uses component {component.id} with tags that do not match {room.kind}.")


def _validate_wall_components(state: DesignState, components: dict[str, Component], issues: list[str]) -> None:
    assert state.structure is not None
    assert state.component_selection is not None
    walls_by_id = {wall.id: wall for wall in state.structure.walls}

    for assignment in state.component_selection.wall_assignments:
        component = components.get(assignment.component_id)
        wall = walls_by_id.get(assignment.target_id)
        if component is None or wall is None:
            continue
        if component.category != "walls":
            issues.append(f"{wall.id} must use a wall component, not {component.category}.")
            continue
        required_tag = "exterior" if wall.role == "exterior" else "partition"
        if required_tag not in component.tags:
            issues.append(f"{wall.id} uses wall component {component.id} without required tag {required_tag}.")


def _validate_opening_components(state: DesignState, components: dict[str, Component], issues: list[str]) -> None:
    assert state.component_selection is not None
    for assignment in state.component_selection.opening_assignments:
        component = components.get(assignment.component_id)
        if component is None:
            continue
        expected_category = "doors" if assignment.opening_type == "door" else "windows"
        if component.category != expected_category:
            issues.append(
                f"{assignment.opening_id} must use a {expected_category[:-1]} component, not {component.category}."
            )


def _validate_mep_components(state: DesignState, components: dict[str, Component], issues: list[str]) -> None:
    assert state.mep is not None
    assert state.component_selection is not None
    mep_by_id = {element.id: element for element in state.mep.elements}

    for assignment in state.component_selection.mep_assignments:
        component = components.get(assignment.component_id)
        element = mep_by_id.get(assignment.target_id)
        if component is None or element is None:
            continue
        if component.category != "mep":
            issues.append(f"{element.id} must use an mep component, not {component.category}.")
            continue
        if element.system not in component.tags:
            issues.append(f"{element.id} uses MEP component {component.id} without tag {element.system}.")


def run(state: DesignState) -> DesignState:
    assert state.layout is not None
    assert state.component_selection is not None

    issues: list[str] = []
    components = _component_lookup(state)

    _validate_layout_basics(state, issues)
    _validate_bedroom_sizes(state, components, issues)
    _validate_component_ids(state, components, issues)
    _validate_room_components(state, components, issues)
    _validate_wall_components(state, components, issues)
    _validate_opening_components(state, components, issues)
    _validate_mep_components(state, components, issues)

    state.validation = ValidationResult(valid=not issues, issues=issues)
    return state
