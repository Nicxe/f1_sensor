"""Plan or execute structured website translation batches."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sqlite3

from scripts.docs.translation_pipeline.checkpoint import checkpoint, keys_for, preview
from scripts.docs.translation_pipeline.engine import (
    execute,
    structural_errors,
    write_json,
)
from scripts.docs.translation_pipeline.extract import (
    ROOT,
    extract,
    report,
)
from scripts.docs.translation_pipeline.manifest import select, target_for
from scripts.docs.translation_pipeline.provider import (
    DEFAULT_MODEL,
    OpenAIProvider,
    ProviderError,
    build_request,
    estimate_cost,
)


def load_glossary(root: Path, locale: str) -> dict:
    path = root / "i18n" / "glossary" / f"{locale}.json"
    if not path.is_file():
        raise FileNotFoundError(f"Glossary not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def prepare(
    root: Path,
    locale: str,
    requested: list[str] | None = None,
    *,
    content_only: bool = False,
    require_manifest: bool = False,
    model: str = DEFAULT_MODEL,
) -> dict:
    paths, inputs, review = select(
        root,
        locale,
        requested,
        content_only=content_only,
        require_manifest=require_manifest,
    )
    # An empty file list means "extract everything" to the low-level extractor.
    units = extract(root, paths) if paths else []
    result = plan(units, [root / path for path in paths], root, locale, model)
    result["inputs"] = inputs
    extracted = {item["source_path"] for item in units}
    # A page may now contain only code. A human must reconcile the previous translation.
    empty = {target_for(path, locale) for path in paths if path not in extracted}
    represented = {target_for(path, locale) for path in extracted}
    result["review_required"] = sorted(set(review) | (empty - represented))
    return result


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
        "estimated_usd": estimate_cost(input_tokens, output_tokens, model=model),
        "hard_limit": None,
        "note": "Estimate only; the run is not stopped by this value.",
    }
    return extraction


def update_estimate(result, targets, glossary, language, batch_size):
    """Approximate request and response sizes with IDs and per-batch overhead."""
    model = result["provider"]["model"]
    pending = [unit for unit in result["units"] if unit["id"] not in targets]
    inputs = outputs = 0
    for start in range(0, len(pending), batch_size):
        batch = pending[start : start + batch_size]
        request = build_request(batch, result["locale"], glossary, model, language)
        example = [{"id": u["id"], "target": u["source"]} for u in batch]
        inputs += math.ceil(len(json.dumps(request, ensure_ascii=False)) / 4)
        outputs += math.ceil(len(json.dumps(example, ensure_ascii=False)) * 1.1 / 4)
    result["cost"].update(
        estimated_input_tokens=inputs,
        estimated_output_tokens=outputs,
        estimated_usd=estimate_cost(inputs, outputs, model=model),
    )
    result["summary"].update(
        reused_units=len(targets),
        remaining_units=len(pending),
        estimated_input_tokens=inputs,
        estimated_output_tokens=outputs,
    )


def run(args, result):
    units = result["units"]
    planning = args.plan or not args.allow_network
    glossary = {}
    if units and (
        not planning or (args.root / "i18n/glossary" / f"{args.locale}.json").exists()
    ):
        glossary = load_glossary(args.root, args.locale)
    language = glossary.get("language") or args.language or args.locale
    keys = keys_for(units, args.locale, glossary, args.model, language)
    if len(keys) != len(units):
        raise ValueError("Duplicate translation unit IDs")
    path = args.root / ".translation-cache" / f"{args.locale}.sqlite3"
    if (
        not planning
        and args.output
        and args.output.resolve().parent == path.parent.resolve()
    ):
        raise ValueError(
            "Choose an output path outside the private checkpoint directory"
        )
    if planning:
        targets = preview(path, units, keys) if units else {}
        if targets:
            for key in structural_errors(args.root, units, targets):
                del targets[key]
        update_estimate(result, targets, glossary, language, args.batch_size)
    elif units:
        with checkpoint(path, units, keys) as cache:
            # A crash can leave all segments saved but document validation unfinished.
            if cache.targets:
                broken = structural_errors(args.root, units, cache.targets)
                if broken:
                    cache.invalidate(broken)
                    cache.reused = len(cache.targets)
            update_estimate(result, cache.targets, glossary, language, args.batch_size)
            provider = (
                OpenAIProvider(model=args.model)
                if len(cache.targets) < len(units)
                else None
            )
            execute(
                args.root, result, cache, provider, glossary, language, args.batch_size
            )
    else:
        update_estimate(result, {}, glossary, language, args.batch_size)
        result.update(
            translations=[],
            reused=0,
            usage={
                "input_tokens": 0,
                "output_tokens": 0,
                "cached_input_tokens": 0,
                "unknown_usage": 0,
                "known_usd": 0.0,
                "estimated_usd": 0.0,
                "batches": 0,
            },
        )
        result["cumulative_usage"] = result["usage"]
    if not planning and args.output:
        write_json(args.output, result)
    summary = {
        k: result[k]
        for k in (
            "network_calls",
            "cost",
            "summary",
            "files",
            "review_required",
            "usage",
            "cumulative_usage",
        )
        if k in result
    }
    print(
        json.dumps(
            {"mode": "plan" if planning else "translated", **summary},
            ensure_ascii=False,
            indent=2,
        )
    )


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
        help="Require an existing file manifest for this update",
    )
    parser.add_argument(
        "--content-only",
        action="store_true",
        help="Translate docs and blog content, excluding component source messages",
    )
    args = parser.parse_args()
    if args.batch_size < 1:
        parser.error("Batch size must be positive")
    try:
        result = prepare(
            args.root,
            args.locale,
            args.files,
            content_only=args.content_only,
            require_manifest=args.changed_only,
            model=args.model,
        )
        run(args, result)
    except (ValueError, ProviderError, sqlite3.Error, OSError) as error:
        parser.error(str(error))
    except KeyboardInterrupt:
        parser.exit(130, "Translation interrupted. Repeat the command to resume.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
