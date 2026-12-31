"""Track reviewed documentation translations; export changed sources for an AI editor."""

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "i18n/translation-manifest.json"


def digest(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def discover_sources():
    """Require a Swedish counterpart for every published English document/post."""
    targets = {}
    for directory, destination in [
        ("docs", "i18n/sv/docusaurus-plugin-content-docs/current"),
        ("blog", "i18n/sv/docusaurus-plugin-content-blog"),
    ]:
        for source in sorted((ROOT / directory).rglob("*")):
            if source.suffix.lower() not in {".md", ".mdx"}:
                continue
            target = str(Path(destination) / source.relative_to(ROOT / directory))
            targets[target] = str(source.relative_to(ROOT))
    return targets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["check", "pending", "accept"])
    parser.add_argument("--target", help="Reviewed target path; required for accept")
    args = parser.parse_args()
    entries = json.loads(MANIFEST.read_text())
    for entry in entries:
        if entry["target"] == "i18n/sv/code.json":
            for directory in ["src/components", "src/data", "src/theme"]:
                for source in sorted((ROOT / directory).rglob("*")):
                    if source.suffix in {".js", ".jsx", ".ts", ".tsx"}:
                        entry["sources"].setdefault(str(source.relative_to(ROOT)), None)
    registered = {entry["target"] for entry in entries}
    for target, source in discover_sources().items():
        if target not in registered:
            entries.append(
                {"target": target, "sources": {source: None}, "translation": None}
            )
    if args.command == "accept":
        matches = [e for e in entries if e["target"] == args.target]
        if len(matches) != 1:
            parser.error("accept requires an exact registered --target")
        entry = matches[0]
        if not (ROOT / entry["target"]).is_file():
            parser.error(
                "The translated target must exist before review can be accepted"
            )
        entry["sources"] = {p: digest(p) for p in entry["sources"]}
        entry["translation"] = digest(entry["target"])
        MANIFEST.write_text(
            json.dumps(
                [e for e in entries if e["translation"] is not None],
                indent=2,
                ensure_ascii=False,
            )
            + "\n"
        )
        return 0
    pending = []
    for entry in entries:
        changed = [
            p
            for p, sha in entry["sources"].items()
            if not (ROOT / p).exists() or digest(p) != sha
        ]
        if (
            not (ROOT / entry["target"]).exists()
            or digest(entry["target"]) != entry["translation"]
        ):
            changed.append(entry["target"])
        if changed:
            item = {"target": entry["target"], "changed": changed}
            if args.command == "pending":
                item["instructions"] = (ROOT / "i18n/TRANSLATING.md").read_text()
                item["sources"] = {
                    p: (ROOT / p).read_text() if (ROOT / p).exists() else None
                    for p in entry["sources"]
                }
                item["previous_translation"] = (
                    (ROOT / entry["target"]).read_text()
                    if (ROOT / entry["target"]).exists()
                    else None
                )
            pending.append(item)
    print(json.dumps(pending, ensure_ascii=False, indent=2))
    return int(bool(pending)) if args.command == "check" else 0


if __name__ == "__main__":
    raise SystemExit(main())
