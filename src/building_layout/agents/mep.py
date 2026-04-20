from __future__ import annotations

from building_layout.schemas import DesignState, MepElement, MepPlan


def _center(room) -> tuple[float, float]:
    return (room.x + room.width / 2.0, room.y + room.depth / 2.0)


def run(state: DesignState) -> DesignState:
    assert state.layout is not None
    rooms = state.layout.rooms
    elements: list[MepElement] = []

    for room in rooms:
        cx, cy = _center(room)
        if room.kind in {"kitchen", "bathroom", "utility"}:
            elements.append(
                MepElement(
                    id=f"{room.id}-plumbing",
                    level=room.level,
                    system="plumbing",
                    target_room_id=room.id,
                    x=cx,
                    y=cy,
                )
            )
        if room.kind in {"entry", "hall"}:
            elements.append(
                MepElement(
                    id=f"{room.id}-electrical",
                    level=room.level,
                    system="electrical",
                    target_room_id=room.id,
                    x=cx,
                    y=cy,
                )
            )
        if room.kind in {"hall", "utility", "stairs"}:
            elements.append(
                MepElement(
                    id=f"{room.id}-hvac",
                    level=room.level,
                    system="hvac",
                    target_room_id=room.id,
                    x=cx,
                    y=cy,
                )
            )

    state.mep = MepPlan(elements=elements)
    return state

