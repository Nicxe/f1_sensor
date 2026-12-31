"""Plan or execute structured website translation batches."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from scripts.docs.translation_pipeline.extract import (
    ROOT,
    extract,
    report,
    source_paths,
)
from scripts.docs.translation_pipeline.provider import (
    DEFAULT_MODEL,
    OpenAIProvider,
    ProviderError,
    estimate_cost,
)


def load_glossary(root: Path, locale: str) -> dict:
    path = root / "i18n" / "glossary" / f"{locale}.json"
    if not path.is_file():
        raise FileNotFoundError(f"Glossary not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def changed_units(root: Path, locale: str, units: list[dict]) -> list[dict]:
    manifest_path = root / "i18n" / "translation-manifests" / f"{locale}.json"
    if not manifest_path.exists():
        return units
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    known = manifest.get("units", {})
    return [
        item
        for item in units
        if known.get(item["id"], {}).get("source_sha256") != item["source_sha256"]
        or not known.get(item["id"], {}).get("reviewed")
    ]


def plan(
    units: list[dict], files: list[Path], root: Path, locale: str, model: str
) -> dict:
    extraction = report(units, files, root, locale)
    input_tokens = extraction["summary"]["estimated_input_tokens"]
    output_tokens = extraction["summary"]["estimated_output_tokens"]
    extraction["provider"] = {"name": "openai", "model": model}
    extraction["cost"] = {
        "estimated_input_tokens": input_tokens,
        "estimated_output_tokens": output_tokens,
        "estimated_usd": round(estimate_cost(input_tokens, output_tokens), 6),
        "hard_limit": None,
        "note": "Estimate only; the run is not stopped by this value.",
    }
    return extraction


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--locale", default="sv")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--files", nargs="*")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument(
        "--language", default=None, help="Human-readable target language name"
    )
    parser.add_argument("--batch-size", type=int, default=40)
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--plan", action="store_true", help="Print a cost plan without network access"
    )
    parser.add_argument(
        "--allow-network",
        action="store_true",
        help="Required before sending units to OpenAI",
    )
    parser.add_argument(
        "--changed-only",
        action="store_true",
        help="Reuse reviewed units from the locale manifest",
    )
    parser.add_argument(
        "--content-only",
        action="store_true",
        help="Translate docs and blog content, excluding component source messages",
    )
    args = parser.parse_args()
    files = source_paths(args.root, args.files)
    units = extract(args.root, args.files)
    if args.content_only:
        files = [
            path
            for path in files
            if path.relative_to(args.root).as_posix().startswith(("docs/", "blog/"))
        ]
        units = [
            item for item in units if item["source_path"].startswith(("docs/", "blog/"))
        ]
    if args.changed_only:
        units = changed_units(args.root, args.locale, units)
    result = plan(units, files, args.root, args.locale, args.model)
    if args.plan or not args.allow_network:
        print(
            json.dumps(
                {
                    "mode": "plan",
                    "network_calls": 0,
                    "cost": result["cost"],
                    "summary": result["summary"],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    glossary = load_glossary(args.root, args.locale)
    provider = OpenAIProvider(model=args.model)
    translated: list[dict] = []
    usage = {"input_tokens": 0, "output_tokens": 0, "estimated_usd": 0.0, "batches": 0}
    try:
        for start in range(0, len(units), args.batch_size):
            batch = units[start : start + args.batch_size]
            response = provider.translate_batch(
                batch, args.locale, glossary, args.language
            )
            translated.extend(response.translations)
            usage["input_tokens"] += response.input_tokens
            usage["output_tokens"] += response.output_tokens
            usage["estimated_usd"] += response.estimated_cost_usd
            usage["batches"] += 1
    except ProviderError as error:
        parser.error(str(error))
    result["network_calls"] = usage["batches"]
    result["usage"] = usage
    result["translations"] = translated
    encoded = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(encoded, encoding="utf-8")
    print(
        json.dumps(
            {"mode": "translated", "network_calls": usage["batches"], "usage": usage},
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
