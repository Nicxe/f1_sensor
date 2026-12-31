import json
from pathlib import Path
import tempfile
import unittest

from scripts.docs.translation_pipeline.locale import initialize


class LocaleTests(unittest.TestCase):
    def test_initialize_adds_locale_and_glossary(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "i18n/glossary").mkdir(parents=True)
            (root / "i18n/locales.json").write_text(
                '{"en":{"label":"EN"}}\n', encoding="utf-8"
            )
            (root / "i18n/glossary/template.json").write_text(
                '{"locale":"__LOCALE__","language":"__LANGUAGE__"}\n', encoding="utf-8"
            )
            (root / "docusaurus.config.js").write_text(
                "import path from 'path';\nconst __dirname = path.dirname(__filename);\n"
                "i18n: { defaultLocale: 'en', locales: ['en', 'sv'], localeConfigs: {en: {label: 'EN'}, sv: {label: 'SV'}} },\n"
                "language: ['en', 'sv'],\n",
                encoding="utf-8",
            )
            result = initialize(root, "nl", "NL", "Dutch")
            self.assertTrue(result["registered"])
            self.assertEqual(
                json.loads((root / "i18n/locales.json").read_text())["nl"]["label"],
                "NL",
            )
            self.assertEqual(
                json.loads((root / "i18n/glossary/nl.json").read_text())["language"],
                "Dutch",
            )
            config = (root / "docusaurus.config.js").read_text(encoding="utf-8")
            self.assertIn("const locales = Object.keys(localeConfigs);", config)
            self.assertIn(
                "i18n: { defaultLocale: 'en', locales, localeConfigs },", config
            )


if __name__ == "__main__":
    unittest.main()
