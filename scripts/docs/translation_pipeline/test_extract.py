from pathlib import Path
import tempfile
import unittest

from scripts.docs.translation_pipeline.extract import (
    extract_code,
    extract_markdown,
    mask_protected,
)


class ExtractorTests(unittest.TestCase):
    def test_mask_preserves_code_links_ids_and_placeholders(self):
        masked, protected = mask_protected(
            "Read `sensor.f1_status` and [the guide](/features/live-delay#delay) {count}."
        )
        self.assertEqual(
            masked,
            "Read ⟦P0⟧ and [the guide](⟦P1⟧) ⟦P2⟧.",
        )
        self.assertEqual(
            protected,
            ["`sensor.f1_status`", "/features/live-delay#delay", "{count}"],
        )

    def test_markdown_excludes_fenced_code_and_keeps_heading(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "page.md"
            path.write_text(
                "---\ntitle: Live delay\nid: live-delay\n---\n\n"
                "# Match your TV {/* #match-your-tv */}\n\n"
                "Use [Live Delay](/features/live-delay) today.\n\n"
                "```yaml\nmessage: never translate this\n```\n",
                encoding="utf-8",
            )
            units = extract_markdown(path, "docs/page.md")
        self.assertEqual(
            [item["kind"] for item in units],
            ["frontmatter.title", "heading.1", "paragraph"],
        )
        self.assertIn("⟦P0⟧", units[-1]["source"])
        self.assertNotIn("never translate", " ".join(item["source"] for item in units))
        self.assertEqual(units[1]["heading_anchor"], "match-your-tv")
        self.assertIn("#match-your-tv", units[1]["protected"])

    def test_code_extractor_reads_only_translate_messages(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "component.js"
            path.write_text(
                "const x = translate({id: 'website.test', message: 'Find the session'});\n"
                "const y = {message: 'not a website translation'};\n",
                encoding="utf-8",
            )
            units = extract_code(path, "src/components/component.js")
        self.assertEqual(len(units), 1)
        self.assertEqual(units[0]["message_id"], "website.test")
        self.assertEqual(units[0]["source"], "Find the session")

    def test_mdx_link_extracts_visible_label_without_url(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "page.mdx"
            path.write_text(
                '<Link href="/getting-started/installation">Install F1 Sensor</Link>\n',
                encoding="utf-8",
            )
            units = extract_markdown(path, "docs/page.mdx")
        self.assertEqual(len(units), 1)
        self.assertEqual(units[0]["kind"], "link_label")
        self.assertEqual(units[0]["source"], "Install F1 Sensor")
        self.assertNotIn("/getting-started/installation", units[0]["source"])

    def test_mdx_comments_and_component_lines_are_not_translation_units(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "page.mdx"
            path.write_text(
                '{/* truncate */}\n<Home />\n<EntityMeta id="x" />\n', encoding="utf-8"
            )
            units = extract_markdown(path, "docs/page.mdx")
        self.assertEqual(units, [])


if __name__ == "__main__":
    unittest.main()
