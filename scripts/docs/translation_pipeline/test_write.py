import json
from pathlib import Path
import tempfile
import unittest

from scripts.docs.translation_pipeline.extract import extract
from scripts.docs.translation_pipeline.write import target_path, write_result


class WriterTests(unittest.TestCase):
    def test_existing_swedish_docusaurus_mapping_is_used(self):
        root = Path("/repo")
        self.assertEqual(
            target_path(root, "docs/features/live-delay.md", "sv"),
            root
            / "i18n/sv/docusaurus-plugin-content-docs/current/features/live-delay.md",
        )
        self.assertEqual(
            target_path(root, "blog/hello.md", "sv"),
            root / "i18n/sv/docusaurus-plugin-content-blog/hello.md",
        )

    def test_writer_restores_protected_tokens_and_preserves_markdown(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "docs" / "page.md"
            source.parent.mkdir(parents=True)
            source.write_text(
                "# Live delay\n\nRead `sensor.f1_status` today.\n", encoding="utf-8"
            )
            units = extract(root)
            result = {
                "units": units,
                "translations": [
                    {"id": units[0]["id"], "target": "Livefördröjning"},
                    {"id": units[1]["id"], "target": "Läs ⟦P0⟧ idag."},
                ],
            }
            report = write_result(root, "sv", result)
            output = root / "i18n/sv/docusaurus-plugin-content-docs/current/page.md"
            self.assertEqual(report["written"], 1)
            self.assertEqual(
                output.read_text(encoding="utf-8"),
                "# Livefördröjning {/* #live-delay */}\n\nLäs `sensor.f1_status` idag.\n",
            )

    def test_writer_updates_existing_ui_catalog(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            result = {
                "units": [
                    {
                        "id": "ui",
                        "source_path": "src/components/Home.js",
                        "line": 1,
                        "kind": "ui_message",
                        "message_id": "website.test",
                        "source": "Hello",
                        "protected": [],
                    }
                ],
                "translations": [{"id": "ui", "target": "Hej"}],
            }
            write_result(root, "nl", result)
            output = root / "i18n/nl/code.json"
            self.assertEqual(
                json.loads(output.read_text(encoding="utf-8"))["website.test"][
                    "message"
                ],
                "Hej",
            )


if __name__ == "__main__":
    unittest.main()
