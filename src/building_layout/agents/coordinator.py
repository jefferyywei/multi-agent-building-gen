from __future__ import annotations

import re

from building_layout.components import load_component_library
from building_layout.ollama_client import OllamaClientError, generate_json, ollama_enabled
from building_layout.schemas import BuildingRequest, DesignState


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

def _parse_prompt_with_ollama(prompt: str) -> BuildingRequest:
    schema = {
        "type": "object",
        "properties": {
            "building_type": {"type": "string", "enum": ["apartment", "townhouse"]},
            "bedrooms": {"type": "integer", "minimum": 1, "maximum": 5},
            "floors": {"type": "integer", "minimum": 1, "maximum": 3},
        },
        "required": ["building_type", "bedrooms", "floors"],
        "additionalProperties": False,
    }
    llm_prompt = (
        "Convert the residential layout request into JSON.\n"
        "Return only structured values for building_type, bedrooms, and floors.\n"
        f"Request: {prompt}"
    )
    payload = generate_json(
        llm_prompt,
        schema,
    )
    payload["prompt"] = prompt
    return BuildingRequest.model_validate(payload)

def run(prompt: str, use_llm: bool | None = None) -> DesignState:
    request_model = _parse_prompt(prompt)
    if ollama_enabled(use_llm):
        try:
            request_model = _parse_prompt_with_ollama(prompt)
        except (OllamaClientError, ValueError):
            request_model = _parse_prompt(prompt)
    return DesignState(request=request_model, library=load_component_library())
