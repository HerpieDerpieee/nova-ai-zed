# Nova AI setup for Zed

## 1. Create an API key

Obtain a Nova AI API key from the Nova AI service. Do not copy it into any JSON settings file.

## 2. Store the key

Recommended: open Zed's **Agent Settings → LLM Providers**, add an OpenAI-compatible provider named `Nova AI`, and enter the key in Zed's provider UI.

Environment fallback:

```bash
export NOVA_AI_API_KEY='your-key'
```

Zed does not read `NOVA_AI_API_KEY` if the shell process does not inherit it. Restart Zed after changing the environment on desktop Linux or macOS.

Zed also generates provider environment names from provider IDs. For provider ID `nova-ai`, the equivalent generated environment variable is `NOVA_AI_API_KEY`.

## 3. Install the package

Run **zed: install dev extension** from Zed's command palette and select this repository directory.

This package is a Zed configuration/discovery repository, not a compiled WASM provider. Zed's built-in OpenAI-compatible implementation performs model requests.

## 4. Add provider configuration

Zed settings:

```json
{
  "language_models": {
    "openai_compatible": {
      "nova-ai": {
        "api_url": "https://api.nova.datalabrotterdam.nl/v1",
        "available_models": [
          {
            "name": "your-model-id",
            "display_name": "Your Nova Model",
            "max_tokens": 128000,
            "max_output_tokens": 16384,
            "capabilities": {
              "tools": true,
              "images": false,
              "parallel_tool_calls": false,
              "prompt_cache_key": false,
              "chat_completions": true,
              "interleaved_reasoning": false,
              "max_tokens_parameter": false
            }
          }
        ]
      }
    }
  }
}
```

Zed model names must match Nova model IDs exactly.

## 5. Discover models safely

Preview the generated settings:

```bash
python3 scripts/setup_nova.py --print-only
```

Write to Zed settings:

```bash
python3 scripts/setup_nova.py --settings ~/.config/zed/settings.json
```

The script preserves unrelated Zed settings and replaces only `language_models.openai_compatible.nova-ai.available_models`.

To test a non-default settings file:

```bash
python3 scripts/setup_nova.py --settings /tmp/zed-settings.json --print-only
```

## 6. Select the model

Open Zed's Agent Panel and choose a Nova model from the model selector. Optionally set a default:

```json
{
  "agent": {
    "default_model": {
      "provider": "nova-ai",
      "model": "your-model-id"
    }
  }
}
```

In Zed, custom OpenAI-compatible provider IDs are used as provider names.

## Validation

```bash
python3 scripts/validate_nova.py
python3 scripts/validate_nova.py --chat-model 'your-model-id'
python3 -m unittest discover -s tests -v
```

## Troubleshooting

### No models appear

- Confirm `NOVA_AI_API_KEY` or Zed keychain configuration.
- Run the validation script.
- Confirm the API URL ends in `/v1`.
- Re-run setup after Nova model availability changes.

### Authentication fails

- Remove accidental whitespace from the key.
- Do not include `Bearer ` in the key itself.
- Check Nova account access and provider/model scope.

### Tool calls are rejected

- Set `capabilities.tools` to `false` for models that do not support function tools.
- Zed tool support is model-specific; Nova capabilities may differ between providers behind Nova.

### Settings were not changed

Zed location may differ by platform or environment. Pass `--settings` explicitly. Back up settings before merging.

## Future Zed provider API

If Zed later permits extension-native language-model providers, this repository should gain a Rust/WASM implementation using `zed_extension_api`, register `nova-ai`, and securely bridge Zed credentials to Nova. Until then, this configuration package is the supported integration path.
