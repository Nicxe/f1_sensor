"""Resume website translations and publish a result only after complete validation."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
import json
from pathlib import Path
import sys
import tempfile
import time

from .checkpoint import Checkpoint
from .extract import markdown_files
from .provider import OpenAIProvider, ProviderError, RetryableError, review_reason

MAX_ATTEMPTS = 3


def write_json(path: Path, data: dict):
    """Replace the destination only after the new JSON is complete."""
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        dir=path.parent, delete=False, mode="w", encoding="utf-8"
    ) as file:
        temporary = Path(file.name)
        try:
            json.dump(data, file, ensure_ascii=False, indent=2)
            file.write("\n")
            file.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def structural_errors(root: Path, units, targets):
    """Use the writer's actual parser. Bisect only documents failing validation."""
    pages = defaultdict(list)
    for unit in units:
        if unit["source_path"].startswith(("docs/", "blog/")):
            pages[unit["source_path"]].append(unit)
    paths = {name: root / name for name in pages}

    def render(name, subset):
        return [
            dict(
                unit,
                target=targets[unit["id"]] if unit["id"] in subset else unit["source"],
            )
            for unit in pages[name]
        ]

    def isolate(name, ids):
        try:
            markdown_files({name: paths[name]}, {name: render(name, set(ids))})
            return []
        except ValueError:
            if len(ids) == 1:
                return ids
            mid = len(ids) // 2
            errors = isolate(name, ids[:mid]) + isolate(name, ids[mid:])
            if not errors:
                raise ProviderError(
                    f"Combined Markdown changes in {name} require manual review"
                ) from None
            return errors

    # When resuming, render missing units in English and validate the saved ones.
    saved = {
        name: [u["id"] for u in group if u["id"] in targets]
        for name, group in pages.items()
    }
    remaining = {name: paths[name] for name, ids in saved.items() if ids}
    broken = []
    while remaining:
        try:
            markdown_files(
                remaining, {name: render(name, targets) for name in remaining}
            )
            break
        except ValueError as exc:
            # Never pay for retrying stale input, unavailable tools or an invalid source.
            name = next(
                (name for name in remaining if str(exc).startswith(name + ": ")), None
            )
            if not name:
                raise
            markdown_files({name: paths[name]}, {name: render(name, set())})
            broken.extend(isolate(name, saved[name]))
            del remaining[name]
    return broken


def execute(
    root: Path,
    result: dict,
    cache: Checkpoint,
    provider: OpenAIProvider | None,
    glossary: dict,
    language: str,
    batch_size: int,
    *,
    on_progress: Callable[[dict], None] | None = None,
):
    units = result["units"]
    locale = result["locale"]
    attempts = defaultdict(int)
    rejected = {}
    progress_path = root / ".translation-cache" / f"{locale}.progress.json"

    def progress(status, **extra):
        usage = cache.usage()
        state = {
            "locale": locale,
            "plan": cache.plan,
            "status": status,
            "total": len(units),
            "saved": len(cache.targets),
            "reused": cache.reused,
            "remaining": len(units) - len(cache.targets),
            "usage": usage,
            "cumulative_usage": cache.usage(cumulative=True),
            "rejected": rejected,
            **extra,
        }
        write_json(progress_path, state)
        if on_progress is None:
            print(json.dumps(state, ensure_ascii=False), file=sys.stderr, flush=True)
        else:
            on_progress(state)
        return state

    reviews = []

    def send(batch):
        # A retry contains only units that have not yet passed validation.
        partial_success = False
        while batch:
            for unit in batch:
                attempts[unit["id"]] += 1
            attempt = cache.begin()
            try:
                reply = provider.translate_batch(batch, locale, glossary, language)
            except ProviderError as error:
                cache.failure(attempt, str(error))
                count = max(attempts[unit["id"]] for unit in batch)
                if isinstance(error, RetryableError) and count < MAX_ATTEMPTS:
                    progress("retrying", error=str(error))
                    time.sleep(2 ** (count - 1))
                    continue
                raise
            # Do not checkpoint a suspect first draft as finished. Only retry
            # those rows, with the original and draft side by side.
            units_by_id = {u["id"]: u for u in batch}
            checked = []
            invalid = set(reply.rejected)
            for row in reply.translations:
                item = units_by_id[row["id"]]
                reason = review_reason(item, row["target"])
                if reason and "draft" not in item:
                    reply.rejected[item["id"]] = reason
                    if attempts[item["id"]] < MAX_ATTEMPTS:
                        reviews.append(dict(item, draft=row["target"], check=reason))
                    else:
                        invalid.add(item["id"])
                else:
                    checked.append(row)
            reply.translations[:] = checked
            cache.save(attempt, reply)
            partial_success |= bool(reply.translations)
            for item in reply.translations:
                rejected.pop(item["id"], None)
            rejected.update(reply.rejected)
            progress("running")
            batch = [
                unit
                for unit in batch
                if unit["id"] in invalid and attempts[unit["id"]] < MAX_ATTEMPTS
            ]
            if (
                not batch
                and invalid
                and not reply.translations
                and (not partial_success or len(invalid) > 1)
            ):
                raise ProviderError(
                    "Repeated invalid batch. See the saved progress report."
                )

    def check_drafts(*, flush=False):
        # Keep review calls full without leaving more than one batch in memory.
        while reviews and (flush or len(reviews) >= batch_size):
            send(reviews[:batch_size])
            del reviews[:batch_size]

    try:
        pending = [unit for unit in units if unit["id"] not in cache.targets]
        if pending and (not provider or not provider.api_key):
            raise ProviderError(
                "No OpenAI key found. Set OPENAI_KEY or OPENAI_API_KEY."
            )
        for start in range(0, len(pending), batch_size):
            send(pending[start : start + batch_size])
            check_drafts()
        check_drafts(flush=True)
        # Fully cached plans have already been validated before estimating costs.
        while pending and not rejected:
            broken = structural_errors(root, units, cache.targets)
            if not broken:
                break
            cache.invalidate(broken)
            rejected.update(dict.fromkeys(broken, "invalid document structure"))
            if not provider or not provider.api_key:
                break
            for unit in units:
                if unit["id"] in broken and attempts[unit["id"]] < MAX_ATTEMPTS:
                    send([unit])
                    check_drafts()
            check_drafts(flush=True)
        if rejected or len(cache.targets) != len(units):
            raise ProviderError(
                f"{len(units) - len(cache.targets)} unresolved units. Resume with the same command."
            )
        result["translations"] = [
            {"id": u["id"], "target": cache.targets[u["id"]]} for u in units
        ]
        state = progress("complete")
        result.update(
            usage=state["usage"],
            cumulative_usage=state["cumulative_usage"],
            reused=cache.reused,
            network_calls=state["usage"]["batches"],
        )
    except (ProviderError, ValueError, OSError, KeyboardInterrupt):
        progress("interrupted")
        raise
