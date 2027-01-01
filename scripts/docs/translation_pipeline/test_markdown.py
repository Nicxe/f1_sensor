"""Offline contract checks against fixtures and every tracked English page."""

from pathlib import Path
import tempfile
import unittest

from scripts.docs.translation_pipeline.extract import ROOT, extract
from scripts.docs.translation_pipeline.manifest import accept
from scripts.docs.translation_pipeline.translate import prepare
from scripts.docs.translation_pipeline.write import target_path, write_result


def translated(units, transform):
    return {
        "units": units,
        "translations": [
            {"id": item["id"], "target": transform(item["source"])} for item in units
        ],
    }


class MarkdownTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.path = "docs/test.mdx"
        self.source = self.root / self.path
        self.source.parent.mkdir()
        self.output = target_path(self.root, self.path, "nl")

    def test_complete_site_identity_and_simulated_translation(self):
        originals = {
            path.relative_to(ROOT).as_posix(): path.read_bytes()
            for folder in ("docs", "blog")
            for path in (ROOT / folder).rglob("*")
            if path.suffix in {".md", ".mdx"}
        }
        self.assertTrue(originals)
        for relative, content in originals.items():
            dest = self.root / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(content)
        units = extract(self.root)
        self.assertEqual(len(units), len({u["id"] for u in units}))
        self.assertEqual(set(originals), {u["source_path"] for u in units})
        for prefix in ("", "Översatt 🏁 "):
            result = translated(units, lambda value, prefix=prefix: prefix + value)
            report = write_result(self.root, "nl", result)
            self.assertEqual(report["written"], len(originals))
            for path, original in originals.items():
                with self.subTest(path=path, prefix=prefix):
                    rendered = target_path(self.root, path, "nl").read_bytes()
                    if prefix:
                        self.assertIn(prefix.encode(), rendered)
                    else:
                        self.assertEqual(original, rendered)

    def test_only_visible_text_changes(self):
        source = """\ufeff---
id: Page
title: Page # Page
description: >-
  Page
  Page
---

import Page from './Page';

## Page {/* #fixed */}

:::tip[Page]

1. Page **Page** [Page](/Page(foo)#Page).
2. Page `Page` and {Page}.
   - [x] Page
   - Page

:::

| Page | Page |
| :--- | ---: |
| Page | Page |

> Page
> Page

<Page name="Page" data={{label: 'Page'}}>Page</Page>

Page <kbd>Page</kbd> and <code>Page</code>.

![Page `Page`](/img/Page.png)

~~~~yaml
title: Page
~~~~
""".replace("\n", "\r\n")
        self.source.write_bytes(source.encode())
        units = extract(self.root)
        result = translated(units, lambda s: s.replace("Page", "Sida"))
        write_result(self.root, "nl", result)
        expected = source.replace("title: Page #", 'title: "Sida" #')
        expected = expected.replace("  Page", "  Sida").replace("## Page", "## Sida")
        expected = expected.replace("tip[Page]", "tip[Sida]")
        expected = expected.replace(
            "1. Page **Page** [Page]", "1. Sida **Sida** [Sida]"
        )
        expected = expected.replace("2. Page", "2. Sida").replace(
            "- [x] Page", "- [x] Sida"
        )
        expected = expected.replace("- Page", "- Sida").replace("| Page", "| Sida")
        expected = expected.replace("> Page", "> Sida").replace(
            ">Page</Page>", ">Sida</Page>"
        )
        expected = expected.replace("Page <kbd>", "Sida <kbd>").replace(
            "![Page ", "![Sida "
        )
        self.assertEqual(self.output.read_bytes(), expected.encode())

    def test_implicit_ids_use_english_slug_and_duplicate_order(self):
        self.source.write_text(
            "## Read **this**\n\n## Read this\n\n[Next](#read-this-1)\n"
        )
        units = extract(self.root)
        write_result(
            self.root, "nl", translated(units, lambda s: s.replace("Read", "Lees"))
        )
        self.assertEqual(
            self.output.read_text(),
            "## Lees **this** {/* #read-this */}\n\n## Lees this {/* #read-this-1 */}\n\n[Next](#read-this-1)\n",
        )

    def test_invalid_and_partial_results_leave_existing_files_intact(self):
        self.source.write_text("Use `(n − 1) × p` and `p`.\n\nRead this.\n")
        self.output.parent.mkdir(parents=True)
        self.output.write_text("Befintlig text.")
        units = extract(self.root)
        self.assertEqual(units[0]["protected"], ["`(n − 1) × p`", "`p`"])
        for bad in ["missing", "⟦P1⟧ ⟦P0⟧", "⟦P0⟧ ⟦P1⟧ ⟦P1⟧", "⟦P0⟧\n⟦P1⟧"]:
            with (
                self.subTest(bad=bad),
                self.assertRaisesRegex(ValueError, "protected markers"),
            ):
                write_result(self.root, "nl", translated(units, lambda _, bad=bad: bad))
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            write_result(self.root, "nl", translated(units[:1], str.upper))
        with self.assertRaisesRegex(ValueError, "structure"):
            write_result(
                self.root,
                "nl",
                translated(units, lambda s: s.replace("Read", "## Read")),
            )
        self.source.write_text(self.source.read_text() + "\n`unchanged syntax only`\n")
        with self.assertRaisesRegex(ValueError, "stale"):
            write_result(self.root, "nl", translated(units, str.upper))
        self.assertEqual(self.output.read_text(), "Befintlig text.")

    def test_protected_identifiers_and_visible_urls(self):
        source = (
            "## Page { /* #anchor */ }\n\n"
            "Page [https://example.org/a\\_b](https://example.org/a_b) and custom:button-card.\n\n"
            "Page schedule_source and sensor.f1_status.\n\n"
            '<CodeBlock language="yaml">Page</CodeBlock>\n'
        )
        self.source.write_text(source)
        units = extract(self.root)
        write_result(self.root, "nl", translated(units, str.upper))
        self.assertEqual(
            self.output.read_text(),
            source.replace("Page ", "PAGE ").replace(" and ", " AND "),
        )
        for content in (
            "Use sensor.f1_status today.\n",
            "---\ntitle: Use sensor.f1_status today.\n---\n",
        ):
            self.source.write_text(content)
            units = extract(self.root)
            with (
                self.subTest(content=content),
                self.assertRaisesRegex(ValueError, "identifier"),
            ):
                write_result(
                    self.root, "nl", translated(units, lambda _: "Use ⟦P0⟧_changed.")
                )

    def test_change_selection_keeps_whole_documents(self):
        self.source.write_text("Same.\n\nBefore.\n")
        (self.root / "docs/control.md").write_text("Leave alone.\n")
        for name in (self.path, "docs/control.md"):
            path = target_path(self.root, name, "nl")
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_text("Dutch.")
            accept(self.root, "nl", path.relative_to(self.root).as_posix())
        self.assertEqual(prepare(self.root, "nl")["units"], [])
        self.source.write_text("Same.\n\nAfter.\n")
        units = prepare(self.root, "nl")["units"]
        self.assertEqual([u["source"] for u in units], ["Same.", "After."])
        write_result(self.root, "nl", translated(units, str.upper))
        self.assertEqual(self.output.read_text(), "SAME.\n\nAFTER.\n")

    def test_only_literal_figure_and_step_text_is_translated(self):
        self.source.write_text(
            """<Figure src="/img/original.png" width={720} alt="Visible" caption='Also visible' />

<FlowSteps label="Steps" steps={[
  {title: 'Start', description: 'Inspect', id: 'keep'},
  {title: dynamic(), description: data.label, other: 'keep'},
]} />

<Other label="Do not translate" />
"""
        )
        units = extract(self.root)
        self.assertEqual(
            [u["source"] for u in units],
            ["Visible", "Also visible", "Steps", "Start", "Inspect"],
        )
        value = """Kies "auto's" & <voorbeeld> {optie}"""
        write_result(self.root, "nl", translated(units, lambda _: value))
        result = self.output.read_text()
        self.assertIn('src="/img/original.png" width={720}', result)
        self.assertIn(
            "title: dynamic(), description: data.label, other: 'keep'", result
        )
        self.assertIn("id: 'keep'", result)
        self.assertIn('<Other label="Do not translate" />', result)
        self.source.write_text(result)
        restored = extract(self.root)
        self.assertEqual(len(restored), 5)
        for row in restored:
            self.assertIn("auto's", row["source"])
