"""Validate complete document translations and write Docusaurus locale files."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

from scripts.docs.translation_pipeline.extract import ROOT, markdown_files
from scripts.docs.translation_pipeline.manifest import (
    manifest_path,
    record_drafts,
    target_path,
)
from scripts.docs.translation_pipeline.provider import invalid_target
from scripts.docs.translation_pipeline.translate import prepare

MARKER = re.compile(r"⟦P(\d+)⟧")


def restore(value: str, protected: list[str]) -> str:
    def replace(match: re.Match[str]) -> str:
        index = int(match.group(1))
        if index >= len(protected):
            raise ValueError("translation contains an unknown protected token")
        return protected[index]

    return MARKER.sub(replace, value)


def write_code_catalog(root: Path, locale: str, units: list[dict]) -> dict:
    output = root / "i18n" / locale / "code.json"
    catalog = json.loads(output.read_text(encoding="utf-8")) if output.exists() else {}
    for item in units:
        message_id = item.get("message_id")
        if not message_id or message_id == "unknown":
            raise ValueError(f"ui message {item['id']} has no stable message id")
        catalog.setdefault(message_id, {})["message"] = restore(
            item["target"], item.get("protected", [])
        )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return {
        "source": "website UI messages",
        "target": output.relative_to(root).as_posix(),
        "status": "written",
        "units": len(units),
    }


def _write_document(
    root: Path, locale: str, source_path: str, rendered: str, count: int
) -> dict:
    output = target_path(root, source_path, locale)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(rendered.encode("utf-8"))
    return {
        "source": source_path,
        "target": output.relative_to(root).as_posix(),
        "status": "written",
        "units": count,
    }


def write_file(root: Path, locale: str, source_path: str, units: list[dict]) -> dict:
    rendered = markdown_files({source_path: root / source_path}, {source_path: units})
    return _write_document(root, locale, source_path, rendered[source_path], len(units))


def write_result(
    root: Path,
    locale: str,
    result: dict,
    allow_unsupported: bool = False,
    *,
    source_branch: str = "local",
    machine_check: bool = False,
) -> dict:
    manifest_path(root, locale)
    groups: dict[str, list[dict]] = {}
    if result.get("locale", locale) != locale:
        raise ValueError("Translation locale mismatch")
    for item, translation in zip(
        result.get("units", []), result.get("translations", []), strict=True
    ):
        if item["id"] != translation["id"]:
            raise ValueError("Translation ID mismatch")
        if machine_check and (
            not item["source_path"].startswith(("docs/", "blog/"))
            or invalid_target(item, translation["target"])
        ):
            raise ValueError(f"Invalid document translation for {item['id']}")
        merged = dict(item, target=translation["target"])
        groups.setdefault(item["source_path"], []).append(merged)
    if "inputs" in result and (groups or result["files"]):
        # Recheck file pairs, unit coverage and review state when reusing an artifact.
        current = prepare(root, locale, result["files"])
        if any(result[key] != current[key] for key in ("files", "inputs", "units")):
            raise ValueError(
                "Source, translation or review status changed since planning"
            )
    if machine_check and (
        set(groups) != set(result["files"]) or (groups and not result.get("inputs"))
    ):
        raise ValueError("Automatic checks require exact document coverage")
    documents = {}
    for source in groups:
        if source.startswith(("docs/", "blog/")):
            if ".." in Path(source).parts or Path(source).suffix not in {".md", ".mdx"}:
                raise ValueError(f"Invalid document path: {source}")
            documents[source] = root / source
    rendered = markdown_files(documents, groups)
    outputs = []
    for source_path, units in sorted(groups.items()):
        if source_path in rendered:
            outputs.append(
                _write_document(
                    root, locale, source_path, rendered[source_path], len(units)
                )
            )
        elif all(item["kind"] == "ui_message" for item in units):
            outputs.append(write_code_catalog(root, locale, units))
        elif not allow_unsupported:
            raise ValueError(
                f"result contains unsupported non-document units: {source_path}"
            )
    if "inputs" in result and outputs:
        record_drafts(root, locale, result, source_branch, machine_check=machine_check)
    return {
        "locale": locale,
        "files": outputs,
        "written": sum(item["status"] == "written" for item in outputs),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result", type=Path)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--locale", default="sv")
    parser.add_argument("--source-branch", default="local")
    parser.add_argument("--machine-check", action="store_true")
    parser.add_argument("--allow-unsupported", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    result = json.loads(args.result.read_text(encoding="utf-8"))
    if "inputs" not in result:
        parser.error(
            "Expected a file-based translation result. Older artifacts cannot be applied."
        )
    report = write_result(
        args.root,
        args.locale,
        result,
        args.allow_unsupported,
        source_branch=args.source_branch,
        machine_check=args.machine_check,
    )
    encoded = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.report:
        args.report.write_text(encoded, encoding="utf-8")
    print(encoded, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
