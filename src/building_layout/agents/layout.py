from __future__ import annotations

from building_layout.schemas import DesignState, LayoutPlan, Room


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


def run(state: DesignState) -> DesignState:
    request = state.request
    footprint_width = 14.0 if request.floors > 1 or request.bedrooms > 2 else 12.0
    footprint_depth = 10.0
    rooms: list[Room] = []
    upper_floor_capacity = max(0, request.floors - 1) * 4
    level_one_bedrooms = 0 if request.floors == 1 else max(0, request.bedrooms - upper_floor_capacity)

    _add_room(rooms, room_id="L1-entry", kind="entry", level=1, x=0.0, y=0.0, width=3.0, depth=2.0)
    _add_room(rooms, room_id="L1-living", kind="living", level=1, x=0.0, y=2.0, width=8.0, depth=4.0)
    _add_room(rooms, room_id="L1-kitchen", kind="kitchen", level=1, x=8.0, y=2.0, width=footprint_width - 8.0, depth=4.0)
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
        remaining = request.bedrooms
        x = 0.0
        while remaining > 0:
            width = 4.0 if remaining > 1 else footprint_width - x
            index = request.bedrooms - remaining + 1
            _add_room(
                rooms,
                room_id=f"L1-bed-{index}",
                kind="bedroom",
                level=1,
                x=x,
                y=8.0,
                width=width,
                depth=2.0,
            )
            remaining -= 1
            x += width

    bedrooms_left = request.bedrooms - level_one_bedrooms
    for level in range(2, request.floors + 1):
        floors_left = request.floors - level + 1
        rooms_this_floor = min(4, bedrooms_left - max(0, floors_left - 1), bedrooms_left)

        bedroom_slots = [
            (0.0, 0.0, 5.5, 4.0),
            (5.5, 0.0, 5.5, 4.0),
            (0.0, 7.0, 5.5, 3.0),
            (5.5, 7.0, 5.5, 3.0),
        ]
        for slot in bedroom_slots[:rooms_this_floor]:
            room_number = request.bedrooms - bedrooms_left + 1
            _add_room(
                rooms,
                room_id=f"L{level}-bed-{room_number}",
                kind="bedroom",
                level=level,
                x=slot[0],
                y=slot[1],
                width=slot[2],
                depth=slot[3],
            )
            bedrooms_left -= 1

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

    state.layout = LayoutPlan(
        footprint_width=footprint_width,
        footprint_depth=footprint_depth,
        rooms=rooms,
    )
    return state
