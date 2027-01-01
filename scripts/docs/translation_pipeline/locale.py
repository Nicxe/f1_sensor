"""Initialize and validate a Docusaurus website locale."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from scripts.docs.translation_pipeline.extract import ROOT


def locale_catalog(root: Path) -> Path:
    return root / "i18n" / "locales.json"


def new_glossary(root: Path, locale: str, language: str) -> dict:
    template = json.loads(
        (root / "i18n/glossary/template.json").read_text(encoding="utf-8")
    )
    return dict(template, locale=locale, language=language)


def initialize(root: Path, locale: str, label: str, language: str) -> dict:
    if locale in {"", "en"} or not locale.replace("-", "").isalnum():
        raise ValueError("locale must be a non-English alphanumeric locale code")
    catalog_path = locale_catalog(root)
    catalog = (
        json.loads(catalog_path.read_text(encoding="utf-8"))
        if catalog_path.exists()
        else {"en": {"label": "EN"}, "sv": {"label": "SV"}}
    )
    existing = locale in catalog
    catalog.setdefault(locale, {"label": label.upper()})
    catalog_path.write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    glossary_path = root / "i18n" / "glossary" / f"{locale}.json"
    if not glossary_path.exists():
        template = new_glossary(root, locale, language)
        glossary_path.write_text(
            json.dumps(template, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    config_path = root / "docusaurus.config.js"
    if config_path.exists():
        config = config_path.read_text(encoding="utf-8")
        if "const localeConfigs =" not in config:
            config = config.replace(
                "import path from 'path';",
                "import path from 'path';\nimport {readFileSync} from 'node:fs';",
            )
            config = config.replace(
                "const __dirname = path.dirname(__filename);",
                "const __dirname = path.dirname(__filename);\nconst localeConfigs = JSON.parse(readFileSync(path.join(__dirname, 'i18n/locales.json'), 'utf8'));\nconst locales = Object.keys(localeConfigs);",
            )
            config = config.replace(
                "i18n: { defaultLocale: 'en', locales: ['en', 'sv'], localeConfigs: {en: {label: 'EN'}, sv: {label: 'SV'}} },",
                "i18n: { defaultLocale: 'en', locales, localeConfigs },",
            )
            config = config.replace("language: ['en', 'sv'],", "language: locales,")
            config_path.write_text(config, encoding="utf-8")
    return {
        "locale": locale,
        "registered": not existing,
        "catalog": str(catalog_path),
        "glossary": str(glossary_path),
        "config": str(config_path),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--locale", required=True)
    parser.add_argument("--label", required=True)
    parser.add_argument("--language", required=True)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    print(
        json.dumps(
            initialize(args.root, args.locale, args.label, args.language),
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
