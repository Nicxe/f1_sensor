import json
import unittest
from unittest.mock import patch

from scripts.docs.translation_pipeline.provider import (
    OpenAIProvider,
    build_request,
    estimate_cost,
    resolve_api_key,
)


class ProviderTests(unittest.TestCase):
    def setUp(self):
        self.units = [
            {"id": "u1", "kind": "paragraph", "context": "test", "source": "Read ⟦P0⟧."}
        ]

    def test_secret_aliases_are_supported_without_logging_values(self):
        self.assertEqual(resolve_api_key({"OPENAI_KEY": "secret"}), "secret")
        self.assertEqual(resolve_api_key({"OPENAI_API_KEY": "canonical"}), "canonical")
        self.assertIsNone(resolve_api_key({}))

    def test_request_uses_structured_json_schema_and_masked_units(self):
        request = build_request(
            self.units, "sv", {"preferred": {"read": "läs"}}, "gpt-5.4-mini"
        )
        self.assertEqual(request["text"]["format"]["type"], "json_schema")
        self.assertIn("⟦P0⟧", json.dumps(request, ensure_ascii=False))
        self.assertEqual(request["model"], "gpt-5.4-mini")

    def test_cost_is_an_estimate(self):
        self.assertAlmostEqual(estimate_cost(1_000_000, 1_000_000), 5.25)

    def test_provider_does_not_require_a_key_for_plan_construction(self):
        provider = OpenAIProvider(environ={})
        self.assertIsNone(provider.api_key)

    def test_response_is_parsed_and_usage_is_recorded(self):
        response = {
            "id": "resp_test",
            "model": "gpt-5.4-mini",
            "usage": {"input_tokens": 10, "output_tokens": 8},
            "output_text": json.dumps(
                {"translations": [{"id": "u1", "target": "Läs ⟦P0⟧."}]}
            ),
        }

        class FakeResponse:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return json.dumps(response).encode("utf-8")

        with patch(
            "scripts.docs.translation_pipeline.provider.urllib.request.urlopen",
            return_value=FakeResponse(),
        ):
            result = OpenAIProvider(
                environ={"OPENAI_KEY": "not-printed"}
            ).translate_batch(self.units, "sv", {"version": 1})
        self.assertEqual(result.translations[0]["target"], "Läs ⟦P0⟧.")
        self.assertEqual((result.input_tokens, result.output_tokens), (10, 8))


if __name__ == "__main__":
    unittest.main()
