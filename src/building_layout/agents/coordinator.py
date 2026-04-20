from __future__ import annotations

import json
import re
from pathlib import Path

from building_layout.schemas import BuildingRequest, ComponentLibrary, DesignState


def _parse_prompt(prompt: str) -> BuildingRequest:
    normalized = prompt.lower().strip()
    bedrooms_match = re.search(r"(\d+)\s*[- ]?\s*bed", normalized)
    floors_match = re.search(r"(\d+)\s*floor", normalized)

    bedrooms = int(bedrooms_match.group(1)) if bedrooms_match else 2
    floors = int(floors_match.group(1)) if floors_match else 1
    building_type = "townhouse" if "townhouse" in normalized else "apartment"

    return BuildingRequest(
        prompt=prompt,
        building_type=building_type,
        bedrooms=bedrooms,
        floors=floors,
    )


def _load_library() -> ComponentLibrary:
    root = Path(__file__).resolve().parents[3]
    payload = json.loads((root / "data" / "component_library.json").read_text())
    return ComponentLibrary.model_validate(payload)


def run(prompt: str) -> DesignState:
    return DesignState(request=_parse_prompt(prompt), library=_load_library())

