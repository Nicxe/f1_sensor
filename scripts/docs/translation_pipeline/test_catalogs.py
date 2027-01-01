"""Offline regression tests for Docusaurus discovery, translation and registration."""

from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.docs import translations
from scripts.docs.translation_pipeline import catalogs, manifest, translate
from scripts.docs.translation_pipeline.engine import write_json
from scripts.docs.translation_pipeline.provider import invalid_target, review_reason
from scripts.docs.translation_pipeline.write import write_result


class CatalogTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for name in catalogs.CONFIG:
            (self.root / name).write_text("fixture")
        (self.root / "src/theme").mkdir(parents=True)
        (self.root / "src/theme/search.js").write_text(
            "translate({id:'search', message:'Search'});\n" * 2
        )
        (self.root / "docs").mkdir()
        (self.root / "docs/a.md").write_text("Use `sensor.f1` here.")
        self.english = {
            path: {"label": {"message": "Open"}} for path in catalogs.REQUIRED
        }
        self.english["code.json"] = {
            "search": {"message": "Search"},
            "results": {"message": "One result|{count} results"},
            "standard": {"message": "Default"},
        }
        self.defaults = deepcopy(self.english)
        self.defaults["code.json"]["standard"]["message"] = "Voreinstellung"
        self.plan = translate.prepare(self.root, "de")

    def prepare(self):
        with patch.object(
            catalogs,
            "discover",
            return_value=(self.english, self.defaults, ["one", "few", "other"]),
        ):
            catalogs.prepare(self.root, self.plan)
        self.plan["translations"] = [
            {"id": u["id"], "target": "Neu " + u["source"]} for u in self.plan["units"]
        ]

    def test_complete_site_with_deduplication_plural_forms_and_defaults(self):
        self.prepare()
        ids = [u.get("message_id") for u in self.plan["units"]]
        self.assertEqual(ids.count("search"), 1)
        self.assertEqual(ids.count("results"), 3)
        self.assertNotIn("standard", ids)
        write_result(self.root, "de", catalogs.documents(self.plan), machine_check=True)
        catalogs.write(self.root, self.plan)
        self.assertEqual(
            self.defaults["code.json"]["results"]["message"].count("{count}"), 3
        )
        self.assertEqual(
            self.defaults["code.json"]["standard"]["message"], "Voreinstellung"
        )
        records = manifest.load(self.root, "de")
        self.assertEqual(len(records), 6)
        self.assertTrue(
            all(v["machine_checked"] and not v["reviewed"] for v in records.values())
        )
        self.assertFalse(translations.pending(self.root, "de", False))
        self.assertFalse(translate.prepare(self.root, "de")["units"])
        (self.root / "docs/a.md").write_text("A new English sentence.")
        self.assertEqual(translate.prepare(self.root, "de")["files"], ["docs/a.md"])
        write_json(self.root / "i18n/de/code.json", {})
        self.assertEqual(len(translations.pending(self.root, "de", False)), 2)
        navbar = "i18n/de/docusaurus-theme-classic/navbar.json"
        records.pop(navbar)
        manifest.save(self.root, "de", records)
        (self.root / navbar).unlink()
        pending = translations.pending(self.root, "de", False)
        self.assertIn(navbar, {item["target"] for item in pending})

    def test_missing_keys_and_unsupported_placeholders_fail_closed(self):
        self.defaults["code.json"].pop("search")
        with self.assertRaisesRegex(ValueError, "keys"):
            self.prepare()
        for bad in ["{unexpected}", "A|B", "<b>Text</b>"]:
            self.assertTrue(invalid_target({"catalog": True, "source": "Go"}, bad))

    def test_untranslated_links_and_risky_claims_trigger_review(self):
        row = {"source": "See ⟦P0⟧collect logs⟦P1⟧.", "protected": ["[", "](/help)"]}
        self.assertTrue(review_reason(row, "Zie ⟦P0⟧collect logs⟦P1⟧."))
        self.assertFalse(review_reason(row, "Zie ⟦P0⟧logboeken verzamelen⟦P1⟧."))
        self.assertTrue(
            review_reason({"source": "Does not need 3 laps."}, "Geen 3 ronden nodig.")
        )
        self.assertTrue(
            review_reason({"source": "Wait 30 seconds."}, "Wacht 3 seconden.")
        )
        text = "Wait until you see the new data on your dashboard."
        self.assertTrue(invalid_target({"source": text}, text))

    def test_changed_numbers_block_even_a_second_pass(self):
        item = {"source": "Wait 30 seconds or 1.5 minutes."}
        self.assertIsNone(invalid_target(item, "Wacht 30 seconden of 1,5 minuten."))
        self.assertIsNone(invalid_target(item, "٣٠ / ١٫٥"))
        self.assertTrue(invalid_target(item, "Wacht 3 seconden of 1,5 minuten."))
        self.assertTrue(invalid_target(item, "Wacht 30 seconden."))

    def test_machine_check_rejects_bad_artifact(self):
        self.prepare()
        docs = catalogs.documents(self.plan)
        docs["translations"][0]["target"] = "No marker"
        with self.assertRaisesRegex(ValueError, "Invalid document"):
            write_result(self.root, "de", docs, machine_check=True)
        self.assertFalse(manifest.load(self.root, "de"))
