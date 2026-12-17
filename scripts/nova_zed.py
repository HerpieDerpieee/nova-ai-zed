#!/usr/bin/env python3
"""Nova AI discovery and Zed settings helpers."""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from pathlib import PurePosixPath
from typing import Any, Iterable, Mapping, Sequence

DEFAULT_BASE_URL = "https://api.nova.datalabrotterdam.nl/v1"
PROVIDER_ID = "nova-ai"
ENV_KEY = "NOVA_AI_API_KEY"
DEFAULT_MAX_INPUT_TOKENS = 128_000
DEFAULT_MAX_OUTPUT_TOKENS = 16_384


class NovaAPIError(RuntimeError):
    pass


def first_number(model: Mapping[str, Any], keys: Sequence[str]) -> int | None:
    containers: Iterable[Mapping[str, Any] | None] = (
        model,
        model.get("metadata") if isinstance(model.get("metadata"), dict) else None,
        model.get("capabilities") if isinstance(model.get("capabilities"), dict) else None,
        model.get("limits") if isinstance(model.get("limits"), dict) else None,
    )
    for container in containers:
        if container is None:
            continue
        for key in keys:
            value = container.get(key)
            if isinstance(value, bool):
                continue
            if isinstance(value, (int, float)):
                parsed = int(value)
                if parsed > 0:
                    return parsed
            elif isinstance(value, str) and value.strip():
                try:
                    parsed = int(float(value))
                    if parsed > 0:
                        return parsed
                except ValueError:
                    pass
    return None


def first_string(model: Mapping[str, Any], keys: Sequence[str]) -> str | None:
    for key in keys:
        value = model.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def normalize_capabilities(model: Mapping[str, Any]) -> set[str]:
    values = model.get("capabilities")
    if not isinstance(values, list):
        return set()
    normalized: set[str] = set()
    for value in values:
        if isinstance(value, str):
            normalized.add(value.strip().lower().replace("_", "-").replace(" ", "-"))
    return normalized


def map_model(model: Mapping[str, Any]) -> dict[str, Any] | None:
    model_id = first_string(model, ("id", "name"))
    if not model_id:
        return None
    if model.get("enabled") is False:
        return None

    context_window = first_number(model, (
        "context_window", "max_model_len", "contextWindow", "maxModelLen",
        "context_length", "contextLength",
    ))
    explicit_output = first_number(model, (
        "max_output_tokens", "maxOutputTokens", "max_completion_tokens",
        "maxCompletionTokens", "output_token_limit", "outputTokenLimit",
    ))
    output_tokens = explicit_output or (
        min(DEFAULT_MAX_OUTPUT_TOKENS, max(1, context_window // 2))
        if context_window else DEFAULT_MAX_OUTPUT_TOKENS
    )
    if context_window:
        output_tokens = min(output_tokens, max(1, context_window - 1))

    explicit_input = first_number(model, (
        "max_input_tokens", "maxInputTokens", "input_token_limit", "inputTokenLimit",
    ))
    input_tokens = explicit_input or (
        max(1, context_window - output_tokens) if context_window else DEFAULT_MAX_INPUT_TOKENS
    )

    display_name = first_string(model, ("display_name", "name")) or model_id
    capabilities = normalize_capabilities(model)
    tool_capabilities = {"tool", "tools", "tool-calling", "tool_calling", "function-calling", "function_calling", "functions"}
    image_capabilities = {"image", "images", "image-input", "image_input", "vision", "multimodal"}

    zed: dict[str, Any] = {
        "name": model_id,
        "display_name": display_name,
        "max_tokens": input_tokens,
        "max_output_tokens": output_tokens,
        "capabilities": {
            "tools": bool(capabilities & tool_capabilities),
            "images": bool(capabilities & image_capabilities),
            "parallel_tool_calls": False,
            "prompt_cache_key": False,
            "chat_completions": True,
            "interleaved_reasoning": False,
            "max_tokens_parameter": False,
        },
    }

    tags = model.get("tags")
    if isinstance(tags, list):
        zed_tags = sorted({str(tag).strip() for tag in tags if str(tag).strip()})
        if zed_tags:
            zed["nova_tags"] = zed_tags
    return zed


def filter_enabled_models(payload: Mapping[str, Any]) -> list[dict[str, Any]]:
    data = payload.get("data")
    if not isinstance(data, list):
        raise NovaAPIError("Nova returned a models response without a 'data' list.")

    mapped: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in data:
        if not isinstance(item, dict):
            continue
        model = map_model(item)
        if model is None:
            continue
        name = model["name"]
        if name not in seen:
            seen.add(name)
            mapped.append(model)
    return sorted(mapped, key=lambda model: model["display_name"].lower())


def nova_request(api_key: str, path: str, base_url: str = DEFAULT_BASE_URL, timeout: float = 30.0) -> dict[str, Any]:
    url = base_url.rstrip("/") + "/" + path.lstrip("/")
    request = urllib.request.Request(url, headers={
        "Authorization": "Bearer " + api_key,
        "Accept": "application/json",
        "User-Agent": "nova-ai-zed/1.0",
    })
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read()
            if not body:
                raise NovaAPIError("Nova returned an empty response.")
            return json.loads(body.decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = _error_detail(error)
        raise NovaAPIError(f"Nova request failed with HTTP {error.code}: {detail}") from error
    except urllib.error.URLError as error:
        raise NovaAPIError(f"Could not reach Nova AI: {error.reason}") from error
    except json.JSONDecodeError as error:
        raise NovaAPIError("Nova returned invalid JSON.") from error


def _error_detail(error: urllib.error.HTTPError) -> str:
    try:
        payload = json.loads(error.read().decode("utf-8"))
        if isinstance(payload, dict):
            nested = payload.get("error")
            if isinstance(nested, dict) and isinstance(nested.get("message"), str):
                return nested["message"]
            if isinstance(payload.get("message"), str):
                return payload["message"]
    except Exception:
        pass
    return "Check your API key and Nova account access."


def merge_nova_settings(existing: Mapping[str, Any], models: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    result = json.loads(json.dumps(existing))
    language_models = result.setdefault("language_models", {})
    if not isinstance(language_models, dict):
        language_models = {}
        result["language_models"] = language_models
    openai_compatible = language_models.setdefault("openai_compatible", {})
    if not isinstance(openai_compatible, dict):
        openai_compatible = {}
        language_models["openai_compatible"] = openai_compatible

    provider = openai_compatible.setdefault(PROVIDER_ID, {})
    if not isinstance(provider, dict):
        provider = {}
        openai_compatible[PROVIDER_ID] = provider

    provider["api_url"] = DEFAULT_BASE_URL
    provider["available_models"] = [dict(model) for model in models]
    return result


def load_json(path: PurePosixPath | str) -> dict[str, Any]:
    import pathlib
    target = pathlib.Path(path)
    if not target.exists():
        return {}
    try:
        value = json.loads(target.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise NovaAPIError(f"Settings JSON is invalid: {target}: {error}") from error
    if not isinstance(value, dict):
        raise NovaAPIError(f"Zed settings must be a JSON object: {target}")
    return value


def write_json(path: PurePosixPath | str, settings: Mapping[str, Any]) -> None:
    import pathlib
    target = pathlib.Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(settings, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
