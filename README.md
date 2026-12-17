# Nova AI for Zed
Use Nova AI models in Zed's Agent Panel through Zed's native OpenAI-compatible provider support.

Nova AI exposes an OpenAI-compatible `/v1` API at:

```text
https://api.nova.datalabrotterdam.nl/v1
```

**NOTE:** that this is a COMPLETELY VIBE-CODED project. (made with Nova AI, ironically) and a copy of [nova-ai-vscode](https://github.com/Datalab-Rotterdam/nova-ai-vscode.git) on github. I just wanted it to work with zed too, but couldnt be bothered to write all this myself.

## Important: Zed extension scope

Zed's extension system currently supports languages, themes, debuggers, icon themes, snippets, MCP servers, and other editor features. At present, third-party extensions cannot register custom language-model providers.

This project therefore provides:

- Zed-native OpenAI-compatible provider configuration
- Nova model discovery
- Safe settings merging
- API connectivity and streaming validation
- Installation and setup documentation

It does not and cannot add a proprietary Zed provider implementation until Zed exposes that extension API.

## Requirements

- Zed with LLM Provider support
- A Nova AI API key
- Python 3 for model discovery scripts

## Quick setup

### 1. Install as a dev extension

In Zed:

1. Open the command palette.
2. Run **zed: install dev extension**.
3. Select this `nova-ai-zed-main` directory.

### 2. Configure the provider

Open Zed's settings or AI settings and run:

```text
agent: open settings
```

Choose **LLM Providers → Add Provider → OpenAI-compatible**, or add the provider manually:

```json
{
  "language_models": {
    "openai_compatible": {
      "nova-ai": {
        "api_url": "https://api.nova.datalabrotterdam.nl/v1",
        "available_models": []
      }
    }
  }
}
```

In Zed's provider UI, enter the Nova API key. Zed stores provider keys in the system keychain.

### 3. Discover models

Set the key in the current shell if you do not want to use Zed's keychain UI:

```bash
export NOVA_AI_API_KEY='replace-me'
python3 scripts/validate_nova.py
python3 scripts/setup_nova.py
```

The setup script merges Nova models into `~/.config/zed/settings.json` by default. On macOS, Zed may use `~/Library/Application Support/Zed/settings.json`; pass `--settings` explicitly if needed.

To preview changes without modifying Zed settings:

```bash
python3 scripts/setup_nova.py --print-only
```

To validate streamed chat:

```bash
python3 scripts/validate_nova.py --chat-model 'your-model-id'
```

## Security

- Never add `NOVA_AI_API_KEY` to `settings.json`.
- Never commit API keys or shell histories containing keys.
- Prefer Zed's keychain UI.
- For environment setup, use `NOVA_AI_API_KEY`.
- The scripts send the key only through the `Authorization: Bearer` header.
- `--api-key` is intended only for one-shot automation and may remain in shell history.

## Model capabilities

Nova model capability strings are mapped to Zed where recognizable:

- Tool calling: `tool`, `tools`, `tool-calling`, `function-calling`, `functions`
- Images: `image`, `images`, `image-input`, `vision`, `multimodal`

Unknown capabilities default to no tool or image support. Nova's discovered `max_tokens` and `max_output_tokens` values are also carried into Zed when available.

## Development

```bash
python3 -m unittest discover -s tests -v
```

Optional live validation:

```bash
export NOVA_AI_API_KEY='replace-me'
python3 scripts/validate_nova.py
```

See [docs/setup.md](docs/setup.md) for detailed setup and troubleshooting.
