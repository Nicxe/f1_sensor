"""Generate site catalogs in isolation, using plugin defaults before translating."""

from collections import Counter
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from . import manifest
from .engine import write_json
from .extract import unit
from .provider import invalid_target
from .write import restore

REQUIRED = {"code.json", *manifest.PLUGIN_SOURCES}
CONFIG = ("docusaurus.config.js", "sidebars.js", "package-lock.json")
PLACEHOLDER = re.compile(r"\{[\w.-]+\}")


def discover(root, code):
    """Use clean folders so a previous locale cannot silently supply fallback text."""
    env = {
        key: os.environ[key]
        for key in ("PATH", "HOME", "TMPDIR", "LANG")
        if key in os.environ
    }
    env.update(F1_DOCS_CHANNEL="preview", DOCUSAURUS_NO_TELEMETRY="1")
    with tempfile.TemporaryDirectory() as folder:
        site = Path(folder)
        for name in (*CONFIG, "package.json", "scripts/docs/github-stars.cjs"):
            (site / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / name, site / name)
        for name in ("src", "docs", "blog"):
            shutil.copytree(root / name, site / name)
        for name in ("node_modules", "static"):
            (site / name).symlink_to((root / name).resolve())
        write_json(site / "i18n/locales.json", {"en": {}, code: {}})

        def generate(locale):
            command = site / "node_modules/.bin/docusaurus"
            completed = subprocess.run(
                [str(command), "write-translations", "--locale", locale],
                cwd=site,
                env=env,
                capture_output=True,
                text=True,
            )
            if completed.returncode:
                raise ValueError(f"Docusaurus ({locale}): {completed.stderr[-1200:]}")
            base = site / "i18n" / locale
            files = {
                f.relative_to(base).as_posix(): json.loads(
                    f.read_text(encoding="utf-8")
                )
                for f in sorted(base.rglob("*.json"))
            }
            if not REQUIRED <= files.keys() or not all(files.values()):
                raise ValueError(f"Ofullständiga språkkataloger för {locale}")
            return files

        english, defaults = generate("en"), generate(code)
        categories = subprocess.check_output(
            [
                "node",
                "-p",
                "JSON.stringify(new Intl.PluralRules(process.argv[1]).resolvedOptions().pluralCategories)",
                code,
            ],
            text=True,
            env=env,
        )
        forms = [
            f
            for f in ("zero", "one", "two", "few", "many", "other")
            if f in json.loads(categories)
        ]
        return english, defaults, forms


def prepare(root, plan):
    code = plan["locale"]
    plan["config"] = {name: manifest.digest(root / name) for name in CONFIG}
    english, defaults, forms = discover(root, code)
    if english.keys() != defaults.keys():
        raise ValueError("Docusaurus catalog paths differ")
    # Docusaurus resolves each message ID once, even if several components use it.
    messages = {u["message_id"] for u in plan["units"] if u["kind"] == "ui_message"}
    if missing := messages - english["code.json"].keys():
        raise ValueError(f"Missing Docusaurus messages: {sorted(missing)}")
    plan["units"] = [u for u in plan["units"] if u["kind"] != "ui_message"]
    plan["catalogs"] = defaults
    for path, catalog in english.items():
        local = defaults[path]
        if catalog.keys() != local.keys():
            raise ValueError(f"Missing or unexpected keys in {path}")
        for key, entry in sorted(catalog.items()):
            source = entry["message"]
            value = local[key]["message"]
            plural = "|" in source
            if (
                value.strip()
                and source != value
                and Counter(PLACEHOLDER.findall(source))
                == Counter(PLACEHOLDER.findall(value))
                and not plural
            ):
                continue
            if source in {"F1 Sensor", "GitHub"}:
                local[key]["message"] = source
                continue
            # One request unit per plural form. Languages can have one to six.
            for index, form in enumerate(forms if plural else [""]):
                text = source
                if plural:
                    # In some locales 21 also uses "one". Never hardcode 1.
                    text = source.split("|")[-1]
                item = unit(
                    source_path=path,
                    line=index + 1,
                    kind="ui_message",
                    source=text,
                    context=f"{path} / {key} {entry.get('description', '')}"
                    + (
                        f" CLDR plural category: {form}. Use this category's grammar with the masked number."
                        if form
                        else ""
                    ),
                )
                item.update(id=f"{path}:{key}:{index}", message_id=key, catalog=True)
                plan["units"].append(item)


def documents(plan):
    """Hand the existing writer only the original document inputs for revalidation."""
    main = dict(plan)
    main["files"] = [p for p in plan["files"] if p.startswith(manifest.CONTENT)]
    main["inputs"] = {
        k: v for k, v in plan["inputs"].items() if not k.endswith(".json")
    }
    main["units"] = [u for u in plan["units"] if not u.get("catalog")]
    main["translations"] = [
        row
        for u, row in zip(plan["units"], plan["translations"], strict=True)
        if not u.get("catalog")
    ]
    return main


def write(stage, plan):
    code = plan["locale"]
    entries = manifest.load(stage, code)
    output = plan["catalogs"]
    parts = {}
    for item, row in zip(plan["units"], plan["translations"], strict=True):
        if not item.get("catalog"):
            continue
        if row["id"] != item["id"] or invalid_target(item, row["target"]):
            raise ValueError(f"Invalid translation for {item['id']}")
        value = restore(row["target"], item["protected"])
        parts.setdefault((item["source_path"], item["message_id"]), []).append(value)
    for (path, key), values in parts.items():
        output[path][key]["message"] = "|".join(values)
    for path, catalog in output.items():
        target = f"i18n/{code}/{path}"
        write_json(stage / target, catalog)
        if path == "code.json":
            sources = list(plan["inputs"][target]["sources"])
        else:
            sources = [manifest.PLUGIN_SOURCES.get(path, "docusaurus.config.js")]
        snap = manifest.snapshot(stage, target, sources)
        if not all(snap["sources"].values()):
            raise ValueError(f"Missing catalog source for {target}")
        entries[target] = dict(
            snap, reviewed=False, machine_checked=True, source_branch="local"
        )
    manifest.save(stage, code, entries)
