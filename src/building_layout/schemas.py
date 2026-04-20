from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


RoomKind = Literal[
    "entry",
    "living",
    "kitchen",
    "dining",
    "bathroom",
    "bedroom",
    "hall",
    "stairs",
    "utility",
]
WallRole = Literal["exterior", "partition"]
Orientation = Literal["horizontal", "vertical"]
SystemType = Literal["plumbing", "electrical", "hvac"]
BuildingType = Literal["apartment", "townhouse"]


class BuildingRequest(BaseModel):
    prompt: str
    building_type: BuildingType
    bedrooms: int = Field(ge=1, le=5)
    floors: int = Field(ge=1, le=3)


class Component(BaseModel):
    name: str
    category: str
    width: float
    depth: float


class ComponentLibrary(BaseModel):
    components: list[Component]


class Room(BaseModel):
    id: str
    kind: RoomKind
    level: int
    x: float
    y: float
    width: float
    depth: float


class LayoutPlan(BaseModel):
    footprint_width: float
    footprint_depth: float
    rooms: list[Room]


class WallSegment(BaseModel):
    id: str
    level: int
    role: WallRole
    orientation: Orientation
    x: float
    y: float
    length: float


class StructurePlan(BaseModel):
    walls: list[WallSegment]


class MepElement(BaseModel):
    id: str
    level: int
    system: SystemType
    target_room_id: str
    x: float
    y: float


class MepPlan(BaseModel):
    elements: list[MepElement]


class ValidationResult(BaseModel):
    valid: bool
    issues: list[str]


class PipelineResult(BaseModel):
    request: BuildingRequest
    layout: LayoutPlan
    structure: StructurePlan
    mep: MepPlan
    validation: ValidationResult


class DesignState(BaseModel):
    request: BuildingRequest
    library: ComponentLibrary
    layout: LayoutPlan | None = None
    structure: StructurePlan | None = None
    mep: MepPlan | None = None
    validation: ValidationResult | None = None

