"""Write translated Markdown/MDX units into the existing Docusaurus locale.

This writer is intentionally conservative: it only writes documentation and
blog files, never integration/Weblate files or website source components.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from scripts.docs.translation_pipeline.extract import ROOT


MARKER = re.compile(r"⟦P(\d+)⟧")


def restore(value: str, protected: list[str]) -> str:
    def replace(match: re.Match[str]) -> str:
        index = int(match.group(1))
        if index >= len(protected):
            raise ValueError("translation contains an unknown protected token")
        return protected[index]

    return MARKER.sub(replace, value)


def target_path(root: Path, source_path: str, locale: str) -> Path:
    path = Path(source_path)
    if path.parts[0] == "docs":
        base = root / "i18n" / locale / "docusaurus-plugin-content-docs" / "current"
        return base.joinpath(*path.parts[1:])
    if path.parts[0] == "blog":
        base = root / "i18n" / locale / "docusaurus-plugin-content-blog"
        return base.joinpath(*path.parts[1:])
    raise ValueError(f"unsupported target source: {source_path}")


def _replacement_span(text: str, start: int, source: str) -> tuple[int, int] | None:
    exact = text.find(source, start)
    if exact >= 0:
        return exact, exact + len(source)
    # Paragraphs are normalized by the extractor, so allow original line
    # wrapping to differ while still anchoring the search after the unit line.
    words = [part for part in re.split(r"\s+", source.strip()) if part]
    if len(words) < 2:
        return None
    pattern = r"\s+".join(re.escape(word) for word in words)
    match = re.search(pattern, text[start:], flags=re.DOTALL)
    if not match:
        return None
    return start + match.start(), start + match.end()


def write_file(root: Path, locale: str, source_path: str, units: list[dict]) -> dict:
    if not (source_path.startswith("docs/") or source_path.startswith("blog/")):
        return {"source": source_path, "status": "skipped", "reason": "not a Markdown/MDX target"}
    source_file = root / source_path
    text = source_file.read_text(encoding="utf-8")
    replacements: list[tuple[int, int, str]] = []
    cursor = 0
    for item in sorted(units, key=lambda unit: unit["line"]):
        source = restore(item["source"], item.get("protected", []))
        target = restore(item["target"], item.get("protected", []))
        span = _replacement_span(text, cursor, source)
        if span is None:
            raise ValueError(f"could not locate unit {item['id']} in {source_path}")
        replacements.append((span[0], span[1], target))
        cursor = span[1]
    rendered = text
    for start, end, target in reversed(replacements):
        rendered = rendered[:start] + target + rendered[end:]
    output = target_path(root, source_path, locale)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(rendered, encoding="utf-8")
    return {"source": source_path, "target": output.relative_to(root).as_posix(), "status": "written", "units": len(units)}


def write_result(root: Path, locale: str, result: dict, allow_unsupported: bool = False) -> dict:
    groups: dict[str, list[dict]] = {}
    for item, translation in zip(result.get("units", []), result.get("translations", []), strict=True):
        merged = dict(item)
        merged["target"] = translation["target"]
        groups.setdefault(item["source_path"], []).append(merged)
    outputs = []
    for source_path, units in sorted(groups.items()):
        if not (source_path.startswith("docs/") or source_path.startswith("blog/")) and not allow_unsupported:
            raise ValueError(f"result contains unsupported non-document units: {source_path}")
        outputs.append(write_file(root, locale, source_path, units))
    return {"locale": locale, "files": outputs, "written": sum(item["status"] == "written" for item in outputs)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result", type=Path)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--locale", default="sv")
    parser.add_argument("--allow-unsupported", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    result = json.loads(args.result.read_text(encoding="utf-8"))
    report = write_result(args.root, args.locale, result, args.allow_unsupported)
    encoded = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.report:
        args.report.write_text(encoded, encoding="utf-8")
    print(encoded, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
