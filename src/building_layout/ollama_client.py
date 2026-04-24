from __future__ import annotations

import json
import os
from typing import Any
from urllib import error, request


class OllamaClientError(Exception):
    """Base error for local Ollama calls."""


class OllamaConnectionError(OllamaClientError):
    """Raised when the local Ollama server cannot be reached."""


class OllamaResponseError(OllamaClientError):
    """Raised when Ollama returns an unexpected response."""


class OllamaJSONError(OllamaClientError):
    """Raised when the model does not return valid JSON."""


def ollama_enabled(use_llm: bool | None, env_var: str | None = None) -> bool:
    if use_llm is not None:
        return use_llm
    if env_var:
        value = os.getenv(env_var, "")
        if value:
            return value.lower() in {"1", "true", "yes", "on"}
    return os.getenv("BUILDING_LAYOUT_USE_OLLAMA", "").lower() in {"1", "true", "yes", "on"}


def ollama_model() -> str:
    return os.getenv("OLLAMA_MODEL", "llama3.1")


def ollama_base_url() -> str:
    return os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")


def generate_json(
    prompt: str,
    expected_schema: dict[str, Any],
    *,
    model: str | None = None,
    base_url: str | None = None,
    timeout: float = 30.0,
) -> dict[str, Any]:
    model = model or ollama_model()
    base_url = base_url or ollama_base_url()
    payload = json.dumps(
        {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "format": expected_schema,
        }
    ).encode("utf-8")
    api_request = request.Request(
        url=f"{base_url.rstrip('/')}/api/generate",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with request.urlopen(api_request, timeout=timeout) as response:
            raw_body = response.read().decode("utf-8")
    except error.URLError as exc:
        raise OllamaConnectionError(f"Could not reach Ollama at {base_url}.") from exc

    try:
        response_payload = json.loads(raw_body)
    except json.JSONDecodeError as exc:
        raise OllamaResponseError("Ollama returned a non-JSON HTTP response.") from exc

    if "error" in response_payload:
        raise OllamaResponseError(f"Ollama error: {response_payload['error']}")

    raw_model_output = response_payload.get("response")
    if not isinstance(raw_model_output, str) or not raw_model_output.strip():
        raise OllamaResponseError("Ollama returned an empty or missing response field.")

    try:
        parsed_output = json.loads(raw_model_output)
    except json.JSONDecodeError as exc:
        raise OllamaJSONError("Ollama returned invalid JSON for the requested schema.") from exc

    if not isinstance(parsed_output, dict):
        raise OllamaJSONError("Ollama returned JSON, but it was not a JSON object.")

    return parsed_output
