"""Maintain per-locale translation memory after a reviewed write."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from scripts.docs.translation_pipeline.extract import ROOT


def digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def sync(root: Path, locale: str, result: dict, source_branch: str) -> dict:
    path = root / "i18n" / "translation-manifests" / f"{locale}.json"
    existing = (
        json.loads(path.read_text(encoding="utf-8"))
        if path.exists()
        else {"schema_version": 1, "locale": locale, "units": {}}
    )
    for source, translation in zip(
        result.get("units", []), result.get("translations", []), strict=True
    ):
        existing["units"][source["id"]] = {
            "source_path": source["source_path"],
            "source_sha256": source["source_sha256"],
            "target_sha256": digest(translation["target"]),
            "reviewed": False,
        }
    existing["source_branch"] = source_branch
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(existing, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return {
        "path": path.relative_to(root).as_posix(),
        "units": len(existing["units"]),
        "reviewed": sum(
            item.get("reviewed", False) for item in existing["units"].values()
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result", type=Path, nargs="?")
    parser.add_argument("--locale", required=True)
    parser.add_argument("--source-branch", default="")
    parser.add_argument(
        "--accept",
        action="store_true",
        help="Mark all manifest units as reviewed after human review",
    )
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    if args.accept:
        path = args.root / "i18n" / "translation-manifests" / f"{args.locale}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        for item in data.get("units", {}).values():
            item["reviewed"] = True
        path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(
            json.dumps(
                {
                    "path": path.relative_to(args.root).as_posix(),
                    "reviewed": len(data.get("units", {})),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        if not args.result or not args.source_branch:
            parser.error("sync requires a result file and --source-branch")
        print(
            json.dumps(
                sync(
                    args.root,
                    args.locale,
                    json.loads(args.result.read_text(encoding="utf-8")),
                    args.source_branch,
                ),
                ensure_ascii=False,
                indent=2,
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
