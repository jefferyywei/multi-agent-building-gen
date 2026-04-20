from __future__ import annotations

from building_layout.schemas import DesignState, StructurePlan, WallSegment


def _perimeter(level: int, width: float, depth: float) -> list[WallSegment]:
    return [
        WallSegment(id=f"L{level}-ext-n", level=level, role="exterior", orientation="horizontal", x=0.0, y=0.0, length=width),
        WallSegment(id=f"L{level}-ext-s", level=level, role="exterior", orientation="horizontal", x=0.0, y=depth, length=width),
        WallSegment(id=f"L{level}-ext-w", level=level, role="exterior", orientation="vertical", x=0.0, y=0.0, length=depth),
        WallSegment(id=f"L{level}-ext-e", level=level, role="exterior", orientation="vertical", x=width, y=0.0, length=depth),
    ]


def run(state: DesignState) -> DesignState:
    assert state.layout is not None
    layout = state.layout
    walls: list[WallSegment] = []

    for level in range(1, state.request.floors + 1):
        walls.extend(_perimeter(level, layout.footprint_width, layout.footprint_depth))

    for room in layout.rooms:
        walls.append(
            WallSegment(
                id=f"{room.id}-south",
                level=room.level,
                role="partition",
                orientation="horizontal",
                x=room.x,
                y=room.y + room.depth,
                length=room.width,
            )
        )
        walls.append(
            WallSegment(
                id=f"{room.id}-east",
                level=room.level,
                role="partition",
                orientation="vertical",
                x=room.x + room.width,
                y=room.y,
                length=room.depth,
            )
        )

    state.structure = StructurePlan(walls=walls)
    return state

