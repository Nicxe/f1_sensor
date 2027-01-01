"""Check the same per-locale file manifests used by the translation jobs."""

import argparse
import json
from pathlib import Path

if __package__:
    from .translation_pipeline import manifest
else:
    from translation_pipeline import manifest


def pending(root: Path, locale: str, include_text: bool) -> list[dict]:
    entries = manifest.load(root, locale)
    items = []
    for target, sources in manifest.inventory(root, locale, entries).items():
        previous = entries.get(target, {})
        current = manifest.snapshot(root, target, sources)
        changed = manifest.differences(current, previous)
        if not changed and manifest.checked(previous):
            continue
        item = {
            "locale": locale,
            "target": target,
            "changed": changed,
            "review_required": not manifest.checked(previous),
        }
        if include_text:
            item["instructions"] = (root / "i18n/TRANSLATING.md").read_text(
                encoding="utf-8"
            )
            item["sources"] = {
                name: (root / name).read_text(encoding="utf-8") if sha else None
                for name, sha in current["sources"].items()
            }
            item["previous_translation"] = (
                (root / target).read_text(encoding="utf-8")
                if current["translation"]
                else None
            )
        items.append(item)
    return items


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["check", "pending", "accept"])
    parser.add_argument("--target", help="Reviewed target path")
    parser.add_argument("--root", type=Path, default=manifest.ROOT)
    parser.add_argument("--locale", help="Limit checks to a configured language")
    args = parser.parse_args()
    root = args.root
    locales = set(
        json.loads((root / "i18n/locales.json").read_text(encoding="utf-8"))
    ) - {"en"}
    if args.locale:
        if args.locale not in locales:
            parser.error("Select a configured translation locale")
        locales = {args.locale}
    try:
        if args.command == "accept":
            matches = [
                locale
                for locale in locales
                if (args.target or "").startswith(f"i18n/{locale}/")
            ]
            if len(matches) != 1:
                parser.error("accept requires an exact translation target")
            manifest.accept(root, matches[0], args.target)
            return 0
        items = [
            item
            for locale in sorted(locales)
            for item in pending(root, locale, args.command == "pending")
        ]
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(items, ensure_ascii=False, indent=2))
    return int(bool(items)) if args.command == "check" else 0


if __name__ == "__main__":
    raise SystemExit(main())
