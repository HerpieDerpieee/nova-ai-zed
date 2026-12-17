#!/usr/bin/env python3
"""Discover Nova AI models and merge them into Zed settings."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

try:
    from nova_zed import (
        ENV_KEY,
        NovaAPIError,
        filter_enabled_models,
        load_json,
        merge_nova_settings,
        nova_request,
        write_json,
    )
except ModuleNotFoundError:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from nova_zed import (  # type: ignore
        ENV_KEY,
        NovaAPIError,
        filter_enabled_models,
        load_json,
        merge_nova_settings,
        nova_request,
        write_json,
    )


def default_settings_path() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "zed" / "settings.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Configure Zed to use Nova AI")
    parser.add_argument("--api-key", help="one-shot Nova API key; prefer NOVA_AI_API_KEY or Zed keychain")
    parser.add_argument("--settings", type=Path, default=default_settings_path(), help="Zed settings JSON to update")
    parser.add_argument("--base-url", default="https://api.nova.datalabrotterdam.nl/v1")
    parser.add_argument("--print-only", action="store_true", help="print merged settings without writing")
    parser.add_argument("--timeout", type=float, default=30.0)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    api_key = args.api_key or os.environ.get(ENV_KEY)
    if not api_key:
        print(f"Missing API key. Set {ENV_KEY} or pass --api-key for this one-shot setup.", file=sys.stderr)
        return 2

    try:
        payload = nova_request(api_key.strip(), "models", args.base_url, args.timeout)
        models = filter_enabled_models(payload)
        existing = {} if args.print_only and args.settings == default_settings_path() else load_json(args.settings)
        merged = merge_nova_settings(existing, models)
    except NovaAPIError as error:
        print(f"Nova setup failed: {error}", file=sys.stderr)
        return 1

    if args.print_only:
        print(json.dumps(merged, indent=2, ensure_ascii=False))
    else:
        write_json(args.settings, merged)
        print(f"Updated {args.settings} with {len(models)} enabled Nova model(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
