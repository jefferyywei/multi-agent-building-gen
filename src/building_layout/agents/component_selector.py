from __future__ import annotations

from building_layout.components import get_components
from building_layout.ollama_client import OllamaClientError, generate_json, ollama_enabled
from building_layout.schemas import (
    Component,
    ComponentAssignment,
    ComponentSelectionPlan,
    DesignState,
    OpeningAssignment,
)

def _pick_component_id(
    *,
    target_type: str,
    target_id: str,
    preferred_label: str | None,
    allowed_use: str,
    category: str,
    tags: list[str],
    use_llm: bool | None,
) -> str | None:
    if not tags:
        return None
    candidates = get_components(category=category, tags=tags, allowed_use=allowed_use)
    if not candidates:
        return None
    candidates = _rank_candidates(candidates, preferred_label)
    if len(candidates) == 1:
        return candidates[0].id

    if not ollama_enabled(use_llm, env_var="BUILDING_LAYOUT_USE_OLLAMA_COMPONENTS"):
        return candidates[0].id

    try:
        return _pick_component_id_with_ollama(target_type, target_id, tags, candidates)
    except OllamaClientError:
        return candidates[0].id


def _rank_candidates(candidates: list[Component], preferred_label: str | None) -> list[Component]:
    label = (preferred_label or "").lower()

    def score(component: Component) -> tuple[int, int, str]:
        haystacks = f"{component.id} {component.name}".lower()
        label_match = 1 if label and label in haystacks else 0
        specificity = len(component.tags)
        return (-label_match, -specificity, component.id)

    return sorted(candidates, key=score)


def _pick_component_id_with_ollama(
    target_type: str,
    target_id: str,
    tags: list[str],
    candidates: list[Component],
) -> str:
    schema = {
        "type": "object",
        "properties": {
            "component_id": {
                "type": "string",
                "enum": [component.id for component in candidates],
            }
        },
        "required": ["component_id"],
        "additionalProperties": False,
    }
    prompt = (
        "Choose the best matching component_id from the candidate list.\n"
        "Return only the selected component_id.\n"
        f"Target type: {target_type}\n"
        f"Target id: {target_id}\n"
        f"Desired tags: {tags}\n"
        f"Candidates: {[component.model_dump() for component in candidates]}"
    )
    payload = generate_json(
        prompt,
        schema,
    )
    component_id = payload["component_id"]
    if component_id not in {component.id for component in candidates}:
        raise OllamaClientError("Ollama selected a component id outside the candidate set.")
    return component_id


def _assign_rooms(state: DesignState, use_llm: bool | None) -> list[ComponentAssignment]:
    assert state.layout is not None
    room_tags = {
        "entry": ["circulation", "arrival"],
        "living": ["day_use", "shared"],
        "kitchen": ["wet", "service"],
        "dining": ["day_use", "shared"],
        "bathroom": ["wet", "private"],
        "bedroom": ["private", "sleeping"],
        "hall": ["circulation"],
        "stairs": [],
        "utility": ["service", "mep"],
    }
    assignments: list[ComponentAssignment] = []
    for room in state.layout.rooms:
        component_id = _pick_component_id(
            target_type="room",
            target_id=room.id,
            preferred_label=room.kind,
            allowed_use=state.request.building_type,
            category="spaces",
            tags=room_tags.get(room.kind, []),
            use_llm=use_llm,
        )
        if component_id is not None:
            assignments.append(ComponentAssignment(target_id=room.id, component_id=component_id))
    return assignments


def _assign_walls(state: DesignState, use_llm: bool | None) -> list[ComponentAssignment]:
    assert state.structure is not None
    assignments: list[ComponentAssignment] = []
    for wall in state.structure.walls:
        tags = ["exterior"] if wall.role == "exterior" else ["partition"]
        component_id = _pick_component_id(
            target_type="wall",
            target_id=wall.id,
            preferred_label=wall.role,
            allowed_use=state.request.building_type,
            category="walls",
            tags=tags,
            use_llm=use_llm,
        )
        if component_id is not None:
            assignments.append(ComponentAssignment(target_id=wall.id, component_id=component_id))
    return assignments


def _assign_openings(state: DesignState, use_llm: bool | None) -> list[OpeningAssignment]:
    assert state.layout is not None
    assignments: list[OpeningAssignment] = []
    rooms_with_windows = {"living", "kitchen", "dining", "bedroom", "bathroom"}

    for room in state.layout.rooms:
        door_tags = ["entry", "exterior"] if room.kind == "entry" else ["interior"]
        door_component_id = _pick_component_id(
            target_type="opening",
            target_id=f"{room.id}-door",
            preferred_label="entry door" if room.kind == "entry" else "interior door",
            allowed_use=state.request.building_type,
            category="doors",
            tags=door_tags,
            use_llm=use_llm,
        )
        if door_component_id is not None:
            assignments.append(
                OpeningAssignment(
                    opening_id=f"{room.id}-door",
                    opening_type="door",
                    target_id=room.id,
                    component_id=door_component_id,
                )
            )

        if room.kind in rooms_with_windows:
            window_component_id = _pick_component_id(
                target_type="opening",
                target_id=f"{room.id}-window",
                preferred_label="window",
                allowed_use=state.request.building_type,
                category="windows",
                tags=["daylight"],
                use_llm=use_llm,
            )
            if window_component_id is not None:
                assignments.append(
                    OpeningAssignment(
                        opening_id=f"{room.id}-window",
                        opening_type="window",
                        target_id=room.id,
                        component_id=window_component_id,
                    )
                )
    return assignments


def _assign_mep(state: DesignState, use_llm: bool | None) -> list[ComponentAssignment]:
    assert state.mep is not None
    system_tags = {
        "plumbing": ["plumbing"],
        "electrical": ["electrical"],
        "hvac": ["hvac"],
    }
    assignments: list[ComponentAssignment] = []
    for element in state.mep.elements:
        component_id = _pick_component_id(
            target_type="mep",
            target_id=element.id,
            preferred_label=element.system,
            allowed_use=state.request.building_type,
            category="mep",
            tags=system_tags[element.system],
            use_llm=use_llm,
        )
        if component_id is not None:
            assignments.append(ComponentAssignment(target_id=element.id, component_id=component_id))
    return assignments


def run(state: DesignState, use_llm: bool | None = None) -> DesignState:
    plan = ComponentSelectionPlan(
        room_assignments=_assign_rooms(state, use_llm),
        wall_assignments=_assign_walls(state, use_llm),
        opening_assignments=_assign_openings(state, use_llm),
        mep_assignments=_assign_mep(state, use_llm),
    )
    valid_component_ids = {component.id for component in state.library.components}
    for assignment in plan.room_assignments + plan.wall_assignments + plan.mep_assignments:
        if assignment.component_id not in valid_component_ids:
            raise ValueError(f"Unknown component_id selected: {assignment.component_id}")
    for assignment in plan.opening_assignments:
        if assignment.component_id not in valid_component_ids:
            raise ValueError(f"Unknown component_id selected: {assignment.component_id}")

    state.component_selection = plan
    return state
