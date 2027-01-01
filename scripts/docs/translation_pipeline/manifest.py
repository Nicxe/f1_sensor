"""File-based review state shared by Docusaurus checks and translation jobs."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re

from .extract import ROOT, source_paths

CONTENT = ("docs/", "blog/")
PLUGIN_SOURCES = {
    "docusaurus-theme-classic/navbar.json": "docusaurus.config.js",
    "docusaurus-theme-classic/footer.json": "docusaurus.config.js",
    "docusaurus-plugin-content-blog/options.json": "docusaurus.config.js",
    "docusaurus-plugin-content-docs/current.json": "sidebars.js",
}


def manifest_path(root: Path, locale: str) -> Path:
    if locale == "en" or not re.fullmatch(r"[a-zA-Z0-9]+(?:-[a-zA-Z0-9]+)*", locale):
        raise ValueError(f"Invalid translation locale: {locale}")
    return root / "i18n" / "translation-manifests" / f"{locale}.json"


def target_path(root: Path, source_path: str, locale: str) -> Path:
    path = Path(source_path)
    if ".." in path.parts or not source_path.startswith(CONTENT):
        raise ValueError(f"Invalid document path: {source_path}")
    folder = (
        "docusaurus-plugin-content-docs/current"
        if path.parts[0] == "docs"
        else "docusaurus-plugin-content-blog"
    )
    return root.joinpath("i18n", locale, folder, *path.parts[1:])


def target_for(source: str, locale: str) -> str:
    if source.startswith(CONTENT):
        return target_path(Path(), source, locale).as_posix()
    return f"i18n/{locale}/code.json"


def digest(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def load(root: Path, locale: str) -> dict:
    path = manifest_path(root, locale)
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError(
            f"Expected a file manifest for {locale}. Review before migrating."
        )
    entries = {}
    for entry in data:
        target = entry["target"]
        if (
            target in entries
            or not target.startswith(f"i18n/{locale}/")
            or not entry["sources"]
            or not isinstance(entry["reviewed"], bool)
        ):
            raise ValueError(f"Invalid or duplicate manifest entry: {target}")
        for name in [target, *entry["sources"]]:
            if Path(name).is_absolute() or ".." in Path(name).parts:
                raise ValueError(f"Invalid manifest path: {name}")
        entries[target] = entry
    return entries


def save(root: Path, locale: str, entries: dict) -> None:
    path = manifest_path(root, locale)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(list(entries.values()), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def inventory(root: Path, locale: str, entries: dict) -> dict[str, list[str]]:
    """Include new files and retain deleted sources for explicit reconciliation."""
    targets = {target: list(entry["sources"]) for target, entry in entries.items()}
    for path in source_paths(root, None):
        source = path.relative_to(root).as_posix()
        target = target_for(source, locale)
        sources = targets.setdefault(target, [])
        if source not in sources:
            sources.append(source)
    # Check installed sites even if a catalog and its manifest entry both disappear.
    if (root / "i18n" / locale).is_dir() and (root / "docusaurus.config.js").is_file():
        for catalog, source in PLUGIN_SOURCES.items():
            targets.setdefault(f"i18n/{locale}/{catalog}", [source])
    code = target_for("src/", locale)
    if (
        code in targets
        and (root / "package-lock.json").is_file()
        and "package-lock.json" not in targets[code]
    ):
        targets[code].append("package-lock.json")
    return targets


def snapshot(root: Path, target: str, sources: list[str]) -> dict:
    return {
        "target": target,
        "sources": {name: digest(root / name) for name in sources},
        "translation": digest(root / target),
    }


def differences(current: dict, previous: dict) -> list[str]:
    changed = [
        name
        for name, value in current["sources"].items()
        if value is None or value != previous.get("sources", {}).get(name)
    ]
    if current["translation"] is None or current["translation"] != previous.get(
        "translation"
    ):
        changed.append(current["target"])
    return changed


def checked(entry: dict) -> bool:
    """Machine validation is distinct from human approval. Both bind to exact file hashes."""
    return entry.get("reviewed") is True or entry.get("machine_checked") is True


def select(
    root: Path,
    locale: str,
    requested: list[str] | None = None,
    *,
    content_only: bool = False,
    require_manifest: bool = False,
) -> tuple[list[str], dict, list[str]]:
    """Decide before extraction. An unchanged draft needs review, never a second paid run."""
    entries = load(root, locale)
    if require_manifest and not entries:
        raise ValueError(
            f"No file manifest for {locale}. Import or initialize it before updates."
        )
    available = {path.relative_to(root).as_posix() for path in source_paths(root, None)}
    if requested == []:
        raise ValueError("An explicit file list cannot be empty")
    wanted = set(requested) if requested is not None else available
    if invalid := wanted - available:
        raise ValueError(f"Unknown website sources: {sorted(invalid)}")
    if content_only:
        wanted = {name for name in wanted if name.startswith(CONTENT)}
    selected = []
    inputs = {}
    review = []
    for target, sources in inventory(root, locale, entries).items():
        previous = entries.get(target, {})
        current = snapshot(root, target, sources)
        changed = differences(current, previous)
        if not changed:
            if not checked(previous):
                review.append(target)
            continue
        if not wanted.intersection(sources):
            if not requested:
                review.append(target)
            continue
        if current["translation"] is not None and target in changed:
            raise ValueError(
                f"Review local translation changes before overwriting {target}"
            )
        if previous and not checked(previous):
            raise ValueError(f"Review the pending translation before updating {target}")
        if None in current["sources"].values():
            raise ValueError(f"Reconcile removed sources for {target}")
        # A UI catalog can have several inputs. Only process changed source
        # files. Configuration and dependency changes require manual review.
        needed = {s for s in sources if s in changed or current["translation"] is None}
        chosen = sorted(needed & wanted)
        if chosen and (needed & available) - wanted:
            raise ValueError(
                f"Select all changed sources for the shared catalog {target}"
            )
        if (needed - wanted) and previous:
            review.append(target)
        if chosen:
            selected.extend(chosen)
            inputs[target] = current
    return sorted(selected), inputs, review


def record_drafts(
    root: Path,
    locale: str,
    result: dict,
    source_branch: str,
    *,
    machine_check: bool = False,
) -> None:
    """Record the exact written files as drafts, leaving all other records intact."""
    entries = load(root, locale)
    sources = set(result["files"])
    targets = {target_for(item["source_path"], locale) for item in result["units"]}
    for target in sorted(targets):
        before = result["inputs"][target]
        current = snapshot(root, target, list(before["sources"]))
        if current["sources"] != before["sources"] or current["translation"] is None:
            raise ValueError(f"Stale source or missing translation for {target}")
        previous = entries.get(target, {})
        # Never acknowledge unrelated UI inputs just because code.json was written.
        for name in list(current["sources"]):
            if name not in sources and previous:
                current["sources"][name] = previous["sources"].get(name)
        entries[target] = dict(current, reviewed=False, source_branch=source_branch)
        if machine_check:
            entries[target]["machine_checked"] = True
    if targets:
        save(root, locale, entries)


def accept(root: Path, locale: str, target: str | None) -> int:
    entries = load(root, locale)
    targets = inventory(root, locale, entries)
    if target is not None and target not in targets:
        raise ValueError("Specify an exact registered or discovered translation target")
    count = 0
    for name, sources in targets.items():
        previous = entries.get(name, {})
        if target is None:
            if not previous or checked(previous):
                continue
        elif name != target:
            continue
        current = snapshot(root, name, sources)
        if not current["translation"] or None in current["sources"].values():
            raise ValueError(f"Missing translation or source for {name}")
        if target is None and differences(current, previous):
            raise ValueError(
                f"Files changed since generation. Review {name} individually."
            )
        entries[name] = dict(previous, **current, reviewed=True)
        count += 1
    if count:
        save(root, locale, entries)
    return count


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--locale", required=True)
    parser.add_argument(
        "--accept",
        action="store_true",
        required=True,
        help="Accept unchanged drafts after human review",
    )
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    try:
        count = accept(args.root, args.locale, None)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps({"reviewed": count}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
