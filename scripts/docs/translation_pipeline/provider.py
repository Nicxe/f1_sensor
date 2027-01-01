"""Provider adapter for structured website translation batches.

The adapter deliberately uses Python's standard library.  This keeps the
translation tooling usable in GitHub Actions without adding an SDK dependency
to the Docusaurus site.  No key is ever included in reports or error messages.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
import re
import time
from typing import Any
import urllib.error
import urllib.request

DEFAULT_MODEL = "gpt-5.4-mini"
DEFAULT_ENDPOINT = "https://api.openai.com/v1/responses"
INPUT_USD_PER_MILLION = 0.75
OUTPUT_USD_PER_MILLION = 4.50


class ProviderError(RuntimeError):
    """A safe, user-facing provider error without credentials."""


def resolve_api_key(environ: dict[str, str] | None = None) -> str | None:
    values = environ if environ is not None else os.environ
    return values.get("OPENAI_KEY") or values.get("OPENAI_API_KEY")


def estimate_cost(input_tokens: int, output_tokens: int) -> float:
    return (
        input_tokens * INPUT_USD_PER_MILLION + output_tokens * OUTPUT_USD_PER_MILLION
    ) / 1_000_000


@dataclass(frozen=True)
class ProviderResult:
    translations: list[dict[str, str]]
    model: str
    response_id: str | None
    input_tokens: int
    output_tokens: int

    @property
    def estimated_cost_usd(self) -> float:
        return estimate_cost(self.input_tokens, self.output_tokens)


def _schema() -> dict[str, Any]:
    return {
        "type": "object",
        "properties": {
            "translations": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "string"},
                        "target": {"type": "string"},
                    },
                    "required": ["id", "target"],
                    "additionalProperties": False,
                },
            }
        },
        "required": ["translations"],
        "additionalProperties": False,
    }


def build_request(
    units: list[dict[str, Any]],
    locale: str,
    glossary: dict[str, Any],
    model: str,
    language: str | None = None,
) -> dict[str, Any]:
    payload_units = [
        {
            "id": item["id"],
            "kind": item["kind"],
            "context": item["context"],
            "source": item["source"],
        }
        for item in units
    ]
    instructions = (
        "Translate the supplied website units from English to the requested locale. "
        "Return one result for every id, preserving ids exactly. Translate only visible prose. "
        "Copy every masked token such as ⟦P0⟧ byte-for-byte and in the same quantity. "
        "Do not add Markdown, explanations, or fields outside the requested JSON schema. "
        f"Locale: {locale} ({language or locale}). Glossary: {json.dumps(glossary, ensure_ascii=False)}"
    )
    return {
        "model": model,
        "input": [
            {
                "role": "system",
                "content": [{"type": "input_text", "text": instructions}],
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": json.dumps(payload_units, ensure_ascii=False),
                    }
                ],
            },
        ],
        "text": {
            "format": {
                "type": "json_schema",
                "name": "translation_batch",
                "strict": True,
                "schema": _schema(),
            }
        },
    }


def _output_text(response: dict[str, Any]) -> str:
    if isinstance(response.get("output_text"), str):
        return response["output_text"]
    for output in response.get("output", []):
        for content in output.get("content", []):
            if isinstance(content.get("text"), str):
                return content["text"]
    raise ProviderError("OpenAI returned no structured translation output")


def _validate(units: list[dict[str, Any]], translations: Any) -> list[dict[str, str]]:
    if not isinstance(translations, list):
        raise ProviderError("OpenAI returned an invalid translation list")
    expected = {item["id"]: item for item in units}
    received: dict[str, str] = {}
    for item in translations:
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("id"), str)
            or not isinstance(item.get("target"), str)
        ):
            raise ProviderError("OpenAI returned a malformed translation unit")
        if item["id"] not in expected or item["id"] in received:
            raise ProviderError("OpenAI returned an unexpected or duplicate unit id")
        token_pattern = re.compile(r"⟦P\d+⟧")
        source_tokens = token_pattern.findall(expected[item["id"]]["source"])
        target_tokens = token_pattern.findall(item["target"])
        if source_tokens != target_tokens:
            raise ProviderError(f"Protected tokens changed for unit {item['id']}")
        received[item["id"]] = item["target"]
    if set(received) != set(expected):
        raise ProviderError("OpenAI did not return every requested translation unit")
    return [{"id": item["id"], "target": received[item["id"]]} for item in units]


class OpenAIProvider:
    def __init__(
        self,
        *,
        model: str = DEFAULT_MODEL,
        endpoint: str = DEFAULT_ENDPOINT,
        timeout: int = 120,
        environ: dict[str, str] | None = None,
    ):
        self.model = model
        self.endpoint = endpoint
        self.timeout = timeout
        self.api_key = resolve_api_key(environ)

    def translate_batch(
        self,
        units: list[dict[str, Any]],
        locale: str,
        glossary: dict[str, Any],
        language: str | None = None,
    ) -> ProviderResult:
        if not self.api_key:
            raise ProviderError("No OpenAI key found; set OPENAI_KEY or OPENAI_API_KEY")
        body = json.dumps(
            build_request(units, locale, glossary, self.model, language),
            ensure_ascii=False,
        ).encode("utf-8")
        request = urllib.request.Request(
            self.endpoint,
            data=body,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        retryable_statuses = {429, 500, 502, 503, 504}
        for attempt in range(3):
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                break
            except urllib.error.HTTPError as error:
                if error.code in retryable_statuses and attempt < 2:
                    time.sleep(2**attempt)
                    continue
                raise ProviderError(
                    f"OpenAI request failed with HTTP {error.code}"
                ) from error
            except (urllib.error.URLError, TimeoutError) as error:
                if attempt < 2:
                    time.sleep(2**attempt)
                    continue
                raise ProviderError("OpenAI request could not be completed") from error
        try:
            data = json.loads(_output_text(payload))
        except (json.JSONDecodeError, TypeError) as error:
            raise ProviderError("OpenAI returned invalid structured JSON") from error
        usage = payload.get("usage", {})
        return ProviderResult(
            translations=_validate(units, data.get("translations")),
            model=payload.get("model", self.model),
            response_id=payload.get("id"),
            input_tokens=int(usage.get("input_tokens", 0)),
            output_tokens=int(usage.get("output_tokens", 0)),
        )
