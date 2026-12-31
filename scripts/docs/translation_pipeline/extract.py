"""Extract protected translation units without calling an external model.

This is the Phase 2 dry-run. It intentionally has no provider or network code.
The output is a reviewable JSON report used to design the later translator.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[3]
TEXT_EXTENSIONS = {".md", ".mdx"}
CODE_EXTENSIONS = {".js", ".jsx", ".ts", ".tsx"}
WEBSITE_SOURCE_DIRS = ("src/components", "src/data", "src/theme")
PROSE_FIELDS = {"title", "description", "sidebar_label", "label"}

_PLACEHOLDER = re.compile(r"\{[a-zA-Z_][a-zA-Z0-9_.-]*\}")
_INLINE_CODE = re.compile(r"`([^`]+)`")
_LINK_DESTINATION = re.compile(r"(\]\()([^)]*)(\))")
_HTML_ID = re.compile(r"\{\/\*\s*#([A-Za-z0-9_-]+)\s*\*\/\}")
_HTML_TAG = re.compile(r"</?[A-Za-z][^>]*>")
_ENTITY_ID = re.compile(
    r"\b(?:binary_sensor|button|calendar|image|number|select|sensor|switch)\.[a-z0-9_]+\b"
)
_MESSAGE = re.compile(r"\bmessage\s*:\s*(['\"])((?:\\.|(?!\1).)*)\1")
_ID_BEFORE_MESSAGE = re.compile(r"\bid\s*:\s*(['\"])(.*?)\1", re.DOTALL)


def sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def mask_protected(value: str) -> tuple[str, list[str]]:
    """Replace protected spans with stable placeholders for a future provider."""

    protected: list[str] = []

    def replace(match: re.Match[str] | str) -> str:
        value = match.group(0) if hasattr(match, "group") else match
        protected.append(value)
        return f"⟦P{len(protected) - 1}⟧"

    value = _HTML_ID.sub(replace, value)
    value = _HTML_TAG.sub(replace, value)
    value = _INLINE_CODE.sub(replace, value)
    value = _LINK_DESTINATION.sub(
        lambda match: f"{match.group(1)}{replace(match.group(2))}{match.group(3)}",
        value,
    )
    value = _ENTITY_ID.sub(replace, value)
    value = _PLACEHOLDER.sub(replace, value)
    return value, protected


def unit(
    *,
    source_path: str,
    line: int,
    kind: str,
    source: str,
    context: str,
) -> dict:
    masked, protected = mask_protected(source)
    return {
        "id": f"{source_path}:{kind}:{line}:{sha256(source)[:12]}",
        "source_path": source_path,
        "line": line,
        "kind": kind,
        "source": masked,
        "context": context,
        "placeholders": [item for item in protected if item.startswith("{")],
        "protected": protected,
        "source_sha256": sha256(source),
    }


def has_letters(value: str) -> bool:
    return bool(re.search(r"[A-Za-zÀ-ÖØ-öø-ÿ]", value))


def extract_markdown(path: Path, relative: str) -> list[dict]:
    lines = path.read_text(encoding="utf-8").splitlines()
    result: list[dict] = []
    in_frontmatter = False
    in_fence = False
    paragraph: list[tuple[int, str]] = []

    def flush() -> None:
        if not paragraph:
            return
        first_line = paragraph[0][0]
        value = " ".join(text.strip() for _, text in paragraph).strip()
        if has_letters(value):
            result.append(
                unit(
                    source_path=relative,
                    line=first_line,
                    kind="paragraph",
                    source=value,
                    context=relative,
                )
            )
        paragraph.clear()

    for number, raw in enumerate(lines, start=1):
        stripped = raw.strip()
        if number == 1 and stripped == "---":
            flush()
            in_frontmatter = True
            continue
        if in_frontmatter:
            if stripped == "---":
                in_frontmatter = False
                continue
            match = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):\s*(.+?)\s*$", raw)
            if match and match.group(1) in PROSE_FIELDS:
                result.append(
                    unit(
                        source_path=relative,
                        line=number,
                        kind=f"frontmatter.{match.group(1)}",
                        source=match.group(2).strip("\"'"),
                        context=f"{relative} frontmatter",
                    )
                )
            continue
        if stripped.startswith("```") or stripped.startswith("~~~"):
            flush()
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if not stripped:
            flush()
            continue
        if stripped.startswith(("import ", "export ", "<!--", "{/*", "</", "<span")):
            flush()
            continue
        heading = re.match(r"^(#{1,6})\s+(.+?)\s*$", stripped)
        if heading:
            flush()
            anchor_match = _HTML_ID.search(heading.group(2))
            heading_text = _HTML_ID.sub("", heading.group(2)).strip()
            if has_letters(heading_text):
                heading_unit = unit(
                    source_path=relative,
                    line=number,
                    kind=f"heading.{len(heading.group(1))}",
                    source=heading_text,
                    context=f"{relative} heading",
                )
                if anchor_match:
                    heading_unit["heading_anchor"] = anchor_match.group(1)
                    heading_unit["protected"].append(f"#{anchor_match.group(1)}")
                result.append(heading_unit)
            continue
        if stripped.startswith(":::"):
            flush()
            admonition = re.match(r"^:::[^[]*\[([^]]+)\]", stripped)
            if admonition:
                result.append(
                    unit(
                        source_path=relative,
                        line=number,
                        kind="admonition",
                        source=admonition.group(1),
                        context=f"{relative} admonition",
                    )
                )
            continue
        if stripped.startswith(("![", "<details", "</details")):
            flush()
            if stripped.startswith("!["):
                alt = re.match(r"!\[([^]]+)\]", stripped)
                if alt and has_letters(alt.group(1)):
                    result.append(
                        unit(
                            source_path=relative,
                            line=number,
                            kind="image_alt",
                            source=alt.group(1),
                            context=f"{relative} image alternative text",
                        )
                    )
            continue
        if stripped.startswith("<Link "):
            flush()
            visible = re.search(r">([^<]+)</Link>\s*$", stripped)
            if visible and has_letters(visible.group(1)):
                result.append(
                    unit(
                        source_path=relative,
                        line=number,
                        kind="link_label",
                        source=visible.group(1).strip(),
                        context=f"{relative} link label",
                    )
                )
            continue
        if re.match(r"^<[A-Z][A-Za-z0-9]*(?:\s|/|>)", stripped):
            flush()
            continue
        # Lists and table rows are kept as individual units so their structure can
        # be reconstructed without asking the model to reproduce Markdown.
        if stripped.startswith(("- ", "* ", "+ ", "|")):
            flush()
            if has_letters(stripped):
                result.append(
                    unit(
                        source_path=relative,
                        line=number,
                        kind="table_or_list",
                        source=stripped,
                        context=f"{relative} table or list",
                    )
                )
            continue
        paragraph.append((number, raw))
    flush()
    return result


def _literal_string(value: str, quote: str) -> str:
    try:
        return ast.literal_eval(quote + value + quote)
    except (SyntaxError, ValueError):
        return value.replace('\\"', '"').replace("\\'", "'")


def extract_code(path: Path, relative: str) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    result: list[dict] = []
    for match in _MESSAGE.finditer(text):
        before = text[max(0, match.start() - 500) : match.start()]
        marker = before.rfind("translate({")
        if marker < 0 or "});" in before[marker:]:
            continue
        source = _literal_string(match.group(2), match.group(1))
        if not has_letters(source):
            continue
        line = text.count("\n", 0, match.start()) + 1
        id_matches = list(_ID_BEFORE_MESSAGE.finditer(before))
        message_id = id_matches[-1].group(2) if id_matches else "unknown"
        item = unit(
            source_path=relative,
            line=line,
            kind="ui_message",
            source=source,
            context=f"{relative} translate message {message_id}",
        )
        item["message_id"] = message_id
        result.append(item)
    return result


def source_paths(root: Path, requested: list[str] | None) -> list[Path]:
    if requested:
        return [root / item for item in requested]
    paths = [
        path
        for directory in (root / "docs", root / "blog")
        for path in directory.rglob("*")
        if path.suffix.lower() in TEXT_EXTENSIONS
    ]
    paths.extend(
        path
        for directory in WEBSITE_SOURCE_DIRS
        for path in (root / directory).rglob("*")
        if path.suffix.lower() in CODE_EXTENSIONS
    )
    return sorted(paths)


def extract(root: Path, requested: list[str] | None = None) -> list[dict]:
    result: list[dict] = []
    for path in source_paths(root, requested):
        if not path.is_file():
            raise FileNotFoundError(path)
        relative = path.relative_to(root).as_posix()
        if path.suffix.lower() in TEXT_EXTENSIONS:
            result.extend(extract_markdown(path, relative))
        else:
            result.extend(extract_code(path, relative))
    return result


def report(units: list[dict], files: list[Path], root: Path, locale: str) -> dict:
    source_chars = sum(len(item["source"]) for item in units)
    protected_chars = sum(
        sum(len(value) for value in item["protected"]) for item in units
    )
    translatable_chars = max(0, source_chars - protected_chars)
    by_kind: dict[str, int] = {}
    for item in units:
        by_kind[item["kind"]] = by_kind.get(item["kind"], 0) + 1
    return {
        "schema_version": 1,
        "locale": locale,
        "network_calls": 0,
        "source_root": str(root),
        "files": [path.relative_to(root).as_posix() for path in files],
        "summary": {
            "files": len(files),
            "units": len(units),
            "source_characters": source_chars,
            "protected_characters": protected_chars,
            "translatable_characters": translatable_chars,
            "estimated_input_tokens": math.ceil(source_chars / 4),
            "estimated_output_tokens": math.ceil(translatable_chars * 1.1 / 4),
            "units_by_kind": by_kind,
        },
        "units": units,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--locale", default="sv")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--files", nargs="*", help="Relative source files to inspect")
    args = parser.parse_args()
    files = source_paths(args.root, args.files)
    result = report(extract(args.root, args.files), files, args.root, args.locale)
    encoded = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(encoded, encoding="utf-8")
    print(
        json.dumps(
            {"network_calls": 0, **result["summary"]}, ensure_ascii=False, indent=2
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
