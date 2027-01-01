"""Offline checks for the same selection used by the CLI and the build."""

import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.docs import translations
from scripts.docs.translation_pipeline import manifest, translate
from scripts.docs.translation_pipeline.extract import ROOT
from scripts.docs.translation_pipeline.write import write_result


class ManifestTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def put(self, name, value):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")
        return path

    def baseline(self, name="docs/test.md", locale="sv"):
        if not (self.root / name).exists():
            self.put(name, "# Title\n\nOriginal text.\n")
        target = manifest.target_for(name, locale)
        self.put(target, "Reviewed " + locale)
        manifest.accept(self.root, locale, target)
        return target

    def run_update(self, locale="sv"):
        output = self.root / "result.json"
        args = [
            "translate",
            "--root",
            str(self.root),
            "--locale",
            locale,
            "--changed-only",
            "--allow-network",
            "--output",
            str(output),
        ]
        with patch("sys.argv", args), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(translate.main(), 0)
        return json.loads(output.read_text())

    def test_swedish_baseline_never_constructs_provider(self):
        self.baseline()
        path = manifest.manifest_path(self.root, "sv")
        original = path.read_bytes()
        with patch.object(translate, "OpenAIProvider", side_effect=AssertionError):
            result = self.run_update()
        self.assertEqual(result["network_calls"], 0)
        self.assertEqual(result["files"], [])
        self.assertEqual(result["cost"]["estimated_usd"], 0)
        self.assertEqual(write_result(self.root, "sv", result)["written"], 0)
        self.assertEqual(path.read_bytes(), original)

    def test_reviewed_site_has_no_unexpected_selection(self):
        tracked = manifest.load(ROOT, "sv")
        self.assertTrue(tracked)
        if not translations.pending(ROOT, "sv", False):
            with patch.object(translate, "extract", side_effect=AssertionError):
                self.assertEqual(translate.prepare(ROOT, "sv")["units"], [])

    def test_one_file_per_locale_with_independent_review(self):
        for locale in ("sv", "nl"):
            self.baseline(locale=locale)
            self.baseline("blog/news.mdx", locale)
        self.put("docs/test.md", "# Title\n\nChanged text.\n")
        for locale in ("sv", "nl"):
            result = translate.prepare(self.root, locale)
            self.assertEqual(result["files"], ["docs/test.md"])
            self.assertEqual(len(result["units"]), 2)
        result["translations"] = [
            {"id": u["id"], "target": "Nieuwe " + u["source"]} for u in result["units"]
        ]
        write_result(self.root, "nl", result, source_branch="content")
        draft = translate.prepare(self.root, "nl")
        self.assertEqual(draft["files"], [])
        self.assertEqual(
            draft["review_required"], [manifest.target_for("docs/test.md", "nl")]
        )
        self.assertEqual(len(translations.pending(self.root, "nl", False)), 1)
        self.assertEqual(manifest.accept(self.root, "nl", None), 1)
        self.assertEqual(translations.pending(self.root, "nl", False), [])
        self.assertEqual(translate.prepare(self.root, "sv")["files"], ["docs/test.md"])

    def test_deletion_and_protected_only_change_are_detected(self):
        self.baseline()
        for text in ("# Title\n", "# Title\n\nOriginal text.\n\n~~~\ncode\n~~~\n"):
            self.put("docs/test.md", text)
            self.assertEqual(
                translate.prepare(self.root, "sv")["files"], ["docs/test.md"]
            )
        (self.root / "docs/test.md").unlink()
        plan = translate.prepare(self.root, "sv")
        self.assertEqual(plan["files"], [])
        self.assertTrue(plan["review_required"])
        self.assertTrue(translations.pending(self.root, "sv", False))

    def test_manual_edit_is_never_overwritten(self):
        target = self.baseline()
        self.put("docs/test.md", "Updated.")
        result = translate.prepare(self.root, "sv")
        result["translations"] = [{"id": result["units"][0]["id"], "target": "Nytt."}]
        self.put(target, "Human edit.")
        with self.assertRaisesRegex(ValueError, "Review local"):
            write_result(self.root, "sv", result)
        with self.assertRaisesRegex(ValueError, "Review local"):
            translate.prepare(self.root, "sv")
        self.assertEqual((self.root / target).read_text(), "Human edit.")

    def test_reviewer_can_accept_an_existing_translation_before_write(self):
        target = self.baseline()
        self.put("docs/test.md", "Revised English.")
        result = translate.prepare(self.root, "sv")
        result["translations"] = [
            {"id": result["units"][0]["id"], "target": "Replacement"}
        ]
        manifest.accept(self.root, "sv", target)
        with self.assertRaisesRegex(ValueError, "changed since planning"):
            write_result(self.root, "sv", result)
        self.assertEqual((self.root / target).read_text(), "Reviewed sv")

    def test_code_only_document_is_marked_for_manual_review(self):
        target = self.baseline()
        self.put("docs/test.md", "~~~\ncode\n~~~\n")
        result = translate.prepare(self.root, "sv")
        self.assertEqual(result["units"], [])
        self.assertEqual(result["review_required"], [target])

    def test_catalog_cannot_claim_untranslated_sources(self):
        for name in ("a", "b"):
            self.put(
                f"src/components/{name}.js",
                "translate({id: '" + name + "', message: 'Hello'});",
            )
        with self.assertRaisesRegex(ValueError, "shared catalog"):
            translate.prepare(self.root, "nl", ["src/components/a.js"])
        result = translate.prepare(self.root, "nl")
        self.assertEqual(len(result["units"]), 2)
        result["translations"] = [
            {"id": item["id"], "target": "Hallo"} for item in result["units"]
        ]
        write_result(self.root, "nl", result)
        self.assertEqual(manifest.accept(self.root, "nl", None), 1)
        self.assertEqual(translate.prepare(self.root, "nl")["files"], [])

    def test_empty_scope_never_means_everything(self):
        self.baseline()
        self.put("docs/new.md", "New")
        with self.assertRaisesRegex(ValueError, "empty"):
            translate.prepare(self.root, "sv", [])

    def test_dropped_document_cannot_advance_review(self):
        self.put("docs/first.md", "One")
        self.put("docs/second.md", "Two")
        result = translate.prepare(self.root, "nl")
        result["units"].pop()
        result["translations"] = [{"id": result["units"][0]["id"], "target": "Een"}]
        with self.assertRaisesRegex(ValueError, "changed since planning"):
            write_result(self.root, "nl", result)
        self.assertFalse(manifest.manifest_path(self.root, "nl").exists())

    def test_new_document_missing_target_and_explicit_scope(self):
        target = self.baseline()
        self.put("blog/new.md", "New post.")
        self.assertEqual(translate.prepare(self.root, "sv")["files"], ["blog/new.md"])
        (self.root / target).unlink()
        self.assertEqual(
            translate.prepare(self.root, "sv")["files"], ["blog/new.md", "docs/test.md"]
        )
        self.assertEqual(
            translate.prepare(self.root, "sv", ["docs/test.md"])["files"],
            ["docs/test.md"],
        )
        with self.assertRaisesRegex(ValueError, "No file manifest"):
            translate.prepare(self.root, "nl", require_manifest=True)

    def test_draft_drift_cannot_be_approved_in_bulk(self):
        self.put("docs/new.md", "Hello")
        result = translate.prepare(self.root, "nl")
        result["translations"] = [{"id": result["units"][0]["id"], "target": "Welkom"}]
        write_result(self.root, "nl", result)
        self.put("docs/new.md", "Changed")
        with self.assertRaisesRegex(ValueError, "individually"):
            manifest.accept(self.root, "nl", None)
        self.assertFalse(
            next(iter(manifest.load(self.root, "nl").values()))["reviewed"]
        )


if __name__ == "__main__":
    unittest.main()
