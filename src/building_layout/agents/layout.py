from __future__ import annotations

from collections import Counter

from pydantic import BaseModel, Field

from building_layout.ollama_client import OllamaClientError, generate_json, ollama_enabled
from building_layout.schemas import DesignState, LayoutPlan, Room, RoomKind


class LayoutLevelPlan(BaseModel):
    level: int
    rooms: list[RoomKind] = Field(default_factory=list)


class LayoutProgram(BaseModel):
    floors: list[LayoutLevelPlan]
    adjacencies: list[list[RoomKind]] = Field(default_factory=list)


def _add_room(
    rooms: list[Room],
    *,
    room_id: str,
    kind: str,
    level: int,
    x: float,
    y: float,
    width: float,
    depth: float,
) -> None:
    rooms.append(
        Room(
            id=room_id,
            kind=kind,
            level=level,
            x=x,
            y=y,
            width=width,
            depth=depth,
        )
    )

def _default_program(state: DesignState) -> LayoutProgram:
    request = state.request
    upper_floor_capacity = max(0, request.floors - 1) * 4
    level_one_bedrooms = 0 if request.floors == 1 else max(0, request.bedrooms - upper_floor_capacity)
    floors: list[LayoutLevelPlan] = []

    level_one_rooms: list[RoomKind] = ["entry", "living", "kitchen", "dining", "bathroom"]
    if request.floors > 1:
        level_one_rooms.append("stairs")
        if level_one_bedrooms == 0:
            level_one_rooms.append("utility")
        else:
            level_one_rooms.extend(["bedroom"] * level_one_bedrooms)
    else:
        level_one_rooms.extend(["bedroom"] * request.bedrooms)
    floors.append(LayoutLevelPlan(level=1, rooms=level_one_rooms))

    bedrooms_left = request.bedrooms - level_one_bedrooms
    for level in range(2, request.floors + 1):
        floors_left = request.floors - level + 1
        rooms_this_floor = min(4, bedrooms_left - max(0, floors_left - 1), bedrooms_left)
        rooms = (["bedroom"] * rooms_this_floor) + ["hall", "bathroom", "stairs"]
        floors.append(LayoutLevelPlan(level=level, rooms=rooms))
        bedrooms_left -= rooms_this_floor

    return LayoutProgram(
        floors=floors,
        adjacencies=[
            ["entry", "living"],
            ["living", "kitchen"],
            ["living", "dining"],
            ["bathroom", "stairs"] if request.floors > 1 else ["living", "bathroom"],
        ],
    )


def _layout_program_schema() -> dict:
    room_values = ["entry", "living", "kitchen", "dining", "bathroom", "bedroom", "hall", "stairs", "utility"]
    return {
        "type": "object",
        "properties": {
            "floors": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "level": {"type": "integer", "minimum": 1, "maximum": 3},
                        "rooms": {
                            "type": "array",
                            "items": {"type": "string", "enum": room_values},
                        },
                    },
                    "required": ["level", "rooms"],
                    "additionalProperties": False,
                },
            },
            "adjacencies": {
                "type": "array",
                "items": {
                    "type": "array",
                    "items": {"type": "string", "enum": room_values},
                    "minItems": 2,
                    "maxItems": 2,
                },
            },
        },
        "required": ["floors", "adjacencies"],
        "additionalProperties": False,
    }


def _plan_program_with_ollama(state: DesignState) -> LayoutProgram:
    request = state.request
    space_components = [
        component.model_dump()
        for component in state.library.components
        if component.category == "spaces" and request.building_type in component.allowed_uses
    ]
    prompt = (
        "Create a simple residential room program and adjacency plan.\n"
        "Decide only which room kinds appear on each floor and which room kinds should be adjacent.\n"
        "Do not include coordinates or geometry.\n"
        f"Building brief: {request.model_dump_json(indent=2)}\n"
        f"Relevant space components: {space_components}\n"
    )
    payload = generate_json(
        prompt,
        _layout_program_schema(),
    )
    return LayoutProgram.model_validate(payload)


def _program_is_compatible(program: LayoutProgram, state: DesignState) -> bool:
    request = state.request
    floors_by_level = {floor.level: floor for floor in program.floors}
    if sorted(floors_by_level) != list(range(1, request.floors + 1)):
        return False

    bedroom_count = sum(room == "bedroom" for floor in program.floors for room in floor.rooms)
    if bedroom_count != request.bedrooms:
        return False

    level_one_rooms = Counter(floors_by_level[1].rooms)
    if level_one_rooms["entry"] != 1 or level_one_rooms["living"] != 1 or level_one_rooms["kitchen"] != 1:
        return False
    if level_one_rooms["bathroom"] < 1:
        return False

    for level in range(2, request.floors + 1):
        counts = Counter(floors_by_level[level].rooms)
        if counts["hall"] < 1 or counts["bathroom"] < 1 or counts["stairs"] < 1:
            return False

    if request.floors > 1 and level_one_rooms["stairs"] < 1:
        return False

    return True


def _program_from_llm_or_default(state: DesignState, use_llm: bool | None) -> LayoutProgram:
    default_program = _default_program(state)
    if not ollama_enabled(use_llm, env_var="BUILDING_LAYOUT_USE_OLLAMA_LAYOUT"):
        return default_program

    try:
        program = _plan_program_with_ollama(state)
    except (OllamaClientError, ValueError):
        return default_program

    if not _program_is_compatible(program, state):
        return default_program
    return program


def _build_layout_from_program(state: DesignState, program: LayoutProgram) -> LayoutPlan:
    request = state.request
    footprint_width = 14.0 if request.floors > 1 or request.bedrooms > 2 else 12.0
    footprint_depth = 10.0
    rooms: list[Room] = []
    floors_by_level = {floor.level: floor for floor in program.floors}

    level_one = Counter(floors_by_level[1].rooms)
    _add_room(rooms, room_id="L1-entry", kind="entry", level=1, x=0.0, y=0.0, width=3.0, depth=2.0)
    _add_room(rooms, room_id="L1-living", kind="living", level=1, x=0.0, y=2.0, width=8.0, depth=4.0)
    _add_room(rooms, room_id="L1-kitchen", kind="kitchen", level=1, x=8.0, y=2.0, width=footprint_width - 8.0, depth=4.0)
    if level_one["dining"]:
        _add_room(rooms, room_id="L1-dining", kind="dining", level=1, x=0.0, y=6.0, width=8.0, depth=2.0)
    _add_room(rooms, room_id="L1-bath", kind="bathroom", level=1, x=8.0, y=6.0, width=3.0, depth=2.0)

    if request.floors > 1:
        _add_room(
            rooms,
            room_id="L1-stairs",
            kind="stairs",
            level=1,
            x=11.0,
            y=6.0,
            width=footprint_width - 11.0,
            depth=4.0,
        )
        level_one_bedrooms = level_one["bedroom"]
        if level_one_bedrooms == 0:
            _add_room(
                rooms,
                room_id="L1-utility",
                kind="utility",
                level=1,
                x=0.0,
                y=8.0,
                width=11.0,
                depth=2.0,
            )
        else:
            x = 0.0
            for index in range(level_one_bedrooms):
                width = 5.5 if index == 0 and level_one_bedrooms > 1 else 11.0 - x
                _add_room(
                    rooms,
                    room_id=f"L1-bed-{index + 1}",
                    kind="bedroom",
                    level=1,
                    x=x,
                    y=8.0,
                    width=width,
                    depth=2.0,
                )
                x += width
    else:
        for index in range(level_one["bedroom"]):
            x = 4.0 * index
            width = 4.0 if index < level_one["bedroom"] - 1 else footprint_width - x
            _add_room(
                rooms,
                room_id=f"L1-bed-{index + 1}",
                kind="bedroom",
                level=1,
                x=x,
                y=8.0,
                width=width,
                depth=2.0,
            )

    bedroom_number = level_one["bedroom"] + 1
    for level in range(2, request.floors + 1):
        counts = Counter(floors_by_level[level].rooms)
        bedroom_slots = [
            (0.0, 0.0, 5.5, 4.0),
            (5.5, 0.0, 5.5, 4.0),
            (0.0, 7.0, 5.5, 3.0),
            (5.5, 7.0, 5.5, 3.0),
        ]
        for slot in bedroom_slots[: counts["bedroom"]]:
            _add_room(
                rooms,
                room_id=f"L{level}-bed-{bedroom_number}",
                kind="bedroom",
                level=level,
                x=slot[0],
                y=slot[1],
                width=slot[2],
                depth=slot[3],
            )
            bedroom_number += 1

        _add_room(rooms, room_id=f"L{level}-hall", kind="hall", level=level, x=0.0, y=4.0, width=8.0, depth=3.0)
        _add_room(
            rooms,
            room_id=f"L{level}-bath",
            kind="bathroom",
            level=level,
            x=8.0,
            y=4.0,
            width=3.0,
            depth=3.0,
        )
        _add_room(
            rooms,
            room_id=f"L{level}-stairs",
            kind="stairs",
            level=level,
            x=11.0,
            y=4.0,
            width=footprint_width - 11.0,
            depth=6.0,
        )

    return LayoutPlan(footprint_width=footprint_width, footprint_depth=footprint_depth, rooms=rooms)


def run(state: DesignState, use_llm: bool | None = None) -> DesignState:
    program = _program_from_llm_or_default(state, use_llm)
    state.layout = _build_layout_from_program(state, program)
    return state
