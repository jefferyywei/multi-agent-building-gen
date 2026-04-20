from __future__ import annotations

from building_layout.schemas import DesignState, ValidationResult


def _overlap(a, b) -> bool:
    return not (
        a.x + a.width <= b.x
        or b.x + b.width <= a.x
        or a.y + a.depth <= b.y
        or b.y + b.depth <= a.y
    )


def run(state: DesignState) -> DesignState:
    assert state.layout is not None
    layout = state.layout
    issues: list[str] = []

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
    if state.request.floors > 1 and len(stairs) < state.request.floors - 1:
        issues.append("Multi-floor layouts must include stairs.")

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

    state.validation = ValidationResult(valid=not issues, issues=issues)
    return state

