#!/usr/bin/env python3
"""Validate Nova AI connectivity and optional chat streaming."""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

try:
    from nova_zed import ENV_KEY, NovaAPIError, filter_enabled_models, nova_request
except ModuleNotFoundError:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from nova_zed import ENV_KEY, NovaAPIError, filter_enabled_models, nova_request  # type: ignore


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate Nova AI for Zed")
    parser.add_argument("--api-key", help="one-shot Nova API key; prefer NOVA_AI_API_KEY")
    parser.add_argument("--base-url", default="https://api.nova.datalabrotterdam.nl/v1")
    parser.add_argument("--chat-model", help="send a 1-token streaming chat validation request")
    parser.add_argument("--timeout", type=float, default=30.0)
    return parser.parse_args()


def validate_chat(api_key: str, base_url: str, model: str, timeout: float) -> str:
    url = base_url.rstrip("/") + "/chat/completions"
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": "Reply with ok."}],
        "max_tokens": 1,
        "stream": True,
    }).encode("utf-8")
    request = urllib.request.Request(url, data=body, method="POST", headers={
        "Authorization": "Bearer " + api_key,
        "Accept": "text/event-stream",
        "Content-Type": "application/json",
        "User-Agent": "nova-ai-zed/1.0",
    })
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            for raw_line in response:
                line = raw_line.decode("utf-8", errors="replace").strip()
                if line == "data: [DONE]":
                    break
                if line.startswith("data:"):
                    payload = json.loads(line[5:].strip())
                    choices = payload.get("choices", [])
                    if choices:
                        content = choices[0].get("delta", {}).get("content")
                        if isinstance(content, str) and content:
                            return content
        return "stream opened successfully"
    except urllib.error.HTTPError as error:
        raise NovaAPIError(f"Nova chat request failed with HTTP {error.code}") from error
    except urllib.error.URLError as error:
        raise NovaAPIError(f"Could not reach Nova AI chat endpoint: {error.reason}") from error
    except json.JSONDecodeError:
        raise NovaAPIError("Nova chat stream returned invalid JSON.")


def main() -> int:
    args = parse_args()
    api_key = args.api_key or os.environ.get(ENV_KEY)
    if not api_key:
        print(f"Missing API key. Set {ENV_KEY} or pass --api-key.", file=sys.stderr)
        return 2

    try:
        payload = nova_request(api_key.strip(), "models", args.base_url, args.timeout)
        raw_data = payload.get("data") if isinstance(payload.get("data"), list) else []
        enabled = filter_enabled_models(payload)
        print("Nova AI connection: OK")
        print(f"Nova model catalog: {len(raw_data)} total, {len(enabled)} enabled")
        for model in enabled[:10]:
            print(f"- {model['name']} ({model['display_name']})")
        if args.chat_model:
            sample = validate_chat(api_key.strip(), args.base_url, args.chat_model, args.timeout)
            print(f"Streaming chat: OK ({sample.strip()})")
    except NovaAPIError as error:
        print(f"Nova validation failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
