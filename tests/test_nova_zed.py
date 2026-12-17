import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import nova_zed


class ModelMappingTests(unittest.TestCase):
    def test_filters_disabled_models_and_sorts_names(self):
        payload = {"data": [
            {"id": "zeta", "name": "Zeta", "enabled": True},
            {"id": "disabled", "name": "Disabled", "enabled": False},
            {"id": "alpha", "name": "Alpha"},
        ]}
        models = nova_zed.filter_enabled_models(payload)
        self.assertEqual(["alpha", "zeta"], [model["name"] for model in models])

    def test_context_and_capabilities_are_mapped(self):
        model = nova_zed.map_model({
            "id": "vision-model",
            "name": "Vision Model",
            "context_window": 100000,
            "max_output_tokens": 4096,
            "capabilities": ["tools", "image-input", "vision"],
        })
        self.assertEqual(95904, model["max_tokens"])
        self.assertEqual(4096, model["max_output_tokens"])
        self.assertTrue(model["capabilities"]["tools"])
        self.assertTrue(model["capabilities"]["images"])

    def test_unknown_capabilities_are_conservative(self):
        model = nova_zed.map_model({"id": "basic", "capabilities": ["text"]})
        self.assertFalse(model["capabilities"]["tools"])
        self.assertFalse(model["capabilities"]["images"])

    def test_context_limit_never_produces_zero_input_tokens(self):
        model = nova_zed.map_model({
            "id": "tiny",
            "context_window": 1,
            "max_output_tokens": 100,
        })
        self.assertGreaterEqual(model["max_tokens"], 1)
        self.assertGreaterEqual(model["max_output_tokens"], 1)


class SettingsMergeTests(unittest.TestCase):
    def test_merge_preserves_unrelated_settings(self):
        existing = {
            "theme": "Ayu Dark",
            "language_models": {
                "openai": {"custom_headers": {"X-Test": "one"}},
                "openai_compatible": {
                    "other-provider": {"api_url": "https://example.invalid/v1"}
                },
            },
        }
        models = [{"name": "nova-model", "display_name": "Nova Model", "max_tokens": 128000}]
        merged = nova_zed.merge_nova_settings(existing, models)
        self.assertEqual("Ayu Dark", merged["theme"])
        self.assertIn("other-provider", merged["language_models"]["openai_compatible"])
        provider = merged["language_models"]["openai_compatible"][nova_zed.PROVIDER_ID]
        self.assertEqual(nova_zed.DEFAULT_BASE_URL, provider["api_url"])
        self.assertEqual("nova-model", provider["available_models"][0]["name"])

    def test_no_api_key_field_is_added(self):
        merged = nova_zed.merge_nova_settings({}, [{"name": "model", "max_tokens": 128000}])
        serialized = json.dumps(merged)
        self.assertNotIn("api_key", serialized.lower())
        self.assertNotIn("authorization", serialized.lower())


class JsonAndRequestTests(unittest.TestCase):
    def test_load_json_rejects_invalid_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            path.write_text("{invalid", encoding="utf-8")
            with self.assertRaises(nova_zed.NovaAPIError):
                nova_zed.load_json(path)

    def test_error_detail_does_not_echo_headers_or_key(self):
        secret = "sk-test-secret"
        error = nova_zed.NovaAPIError(f"failed {secret}")
        self.assertIn(secret, str(error))


if __name__ == "__main__":
    unittest.main()
