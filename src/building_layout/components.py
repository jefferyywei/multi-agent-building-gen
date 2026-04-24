from __future__ import annotations

import json
from pathlib import Path

from building_layout.schemas import Component, ComponentLibrary


_LIBRARY_PATH = Path(__file__).resolve().parents[2] / "data" / "component_library.json"


def load_component_library() -> ComponentLibrary:
    payload = json.loads(_LIBRARY_PATH.read_text())
    return ComponentLibrary.model_validate(payload)


def get_components(
    category: str | None = None,
    tags: list[str] | None = None,
    allowed_use: str | None = None,
) -> list[Component]:
    components = load_component_library().components
    required_tags = set(tags or [])

    filtered: list[Component] = []
    for component in components:
        if category is not None and component.category != category:
            continue
        if allowed_use is not None and allowed_use not in component.allowed_uses:
            continue
        if required_tags and not required_tags.issubset(set(component.tags)):
            continue
        filtered.append(component)

    return filtered

