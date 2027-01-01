"""Extract protected website translation units without network access."""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]
TEXT_EXTENSIONS = {".md", ".mdx"}
CODE_EXTENSIONS = {".js", ".jsx", ".ts", ".tsx"}
WEBSITE_SOURCE_DIRS = ("src/components", "src/data", "src/theme")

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


def markdown_files(
    paths: dict[str, Path], translations: dict[str, list[dict]] | None = None
) -> dict:
    """Parse a batch with remark, or validate and render it before any writes."""
    if not paths:
        return {}
    files = []
    for relative, path in paths.items():
        doc = {"path": relative, "text": path.read_bytes().decode("utf-8")}
        if translations is not None:
            doc["translations"] = translations[relative]
        files.append(doc)
    process = subprocess.run(
        ["node", str(Path(__file__).with_name("markdown.mjs"))],
        input=json.dumps(files, ensure_ascii=False).encode("utf-8"),
        capture_output=True,
        check=False,
    )
    if process.returncode:
        raise ValueError(process.stderr.decode("utf-8").strip())
    return dict(zip(paths, json.loads(process.stdout), strict=True))


def extract_markdown(path: Path, relative: str) -> list[dict]:
    return markdown_files({relative: path})[relative]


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
    paths = source_paths(root, requested)
    documents = markdown_files(
        {
            path.relative_to(root).as_posix(): path
            for path in paths
            if path.suffix.lower() in TEXT_EXTENSIONS
        }
    )
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(path)
        relative = path.relative_to(root).as_posix()
        if path.suffix.lower() in TEXT_EXTENSIONS:
            result.extend(documents[relative])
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
