"""Exercise the CLI against recorded request shapes, without a network or real API key."""

from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from scripts.docs.translation_pipeline import translate
from scripts.docs.translation_pipeline.checkpoint import checkpoint
from scripts.docs.translation_pipeline.provider import parse_response


class ResumeTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.glossary = self.root / "i18n/glossary/nl.json"
        self.glossary.parent.mkdir(parents=True)
        self.glossary.write_text('{"language":"Dutch"}')
        self.page = self.root / "docs/example.md"
        self.page.parent.mkdir()
        self.cache = self.root / ".translation-cache"
        self.output = self.root / "result.json"
        self.batches = []
        self.respond = lambda rows: None
        self.enterContext(patch("urllib.request.urlopen", side_effect=self.request))
        self.sleep = self.enterContext(patch("time.sleep"))
        self.enterContext(
            patch.dict(os.environ, OPENAI_KEY="test-private-key", OPENAI_API_KEY="")
        )

    def messages(self, size):
        component = self.root / "src/components/Example.js"
        component.parent.mkdir(parents=True, exist_ok=True)
        component.write_text(
            "".join(
                f"translate({{id:'sample.{i}', message:'Example {i} {{count}}'}});\n"
                for i in range(size)
            )
        )

    def request(self, request, timeout):
        units = json.loads(json.loads(request.data)["input"][1]["content"][0]["text"])
        self.batches.append([u["id"] for u in units])
        rows = [{"id": u["id"], "target": u["source"]} for u in units]
        self.respond(rows)
        payload = {
            "output_text": json.dumps({"translations": rows}),
            "usage": {
                "input_tokens": 100,
                "input_tokens_details": {"cached_tokens": 20},
                "output_tokens": 10,
            },
        }
        return io.BytesIO(json.dumps(payload).encode())

    def invoke(self, *options, code=0):
        argv = [
            "translate",
            "--root",
            str(self.root),
            "--locale",
            "nl",
            "--output",
            str(self.output),
            *options,
        ]
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            patch.object(sys, "argv", argv),
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            try:
                status = translate.main()
            except SystemExit as error:
                status = error.code
        self.assertNotIn("test-private-key", stdout.getvalue() + stderr.getvalue())
        self.assertEqual(status, code, stderr.getvalue()[-600:])
        if not code:
            return json.loads(stdout.getvalue())

    def progress(self):
        return json.loads((self.cache / "nl.progress.json").read_text())

    def test_interruption_in_group_96_preserves_95_groups_and_can_reexport_offline(
        self,
    ):
        self.messages(3801)

        def interrupt(rows):
            if len(self.batches) == 96:
                raise KeyboardInterrupt

        self.respond = interrupt
        self.invoke("--allow-network", code=130)
        self.assertFalse(self.output.exists())
        self.assertEqual(self.progress()["saved"], 3800)
        plan = self.invoke("--plan")
        self.assertEqual(plan["summary"]["remaining_units"], 1)
        self.assertEqual(len(self.batches), 96)
        result = self.invoke("--allow-network", "--batch-size", "4")
        self.assertEqual(self.batches[95:], [self.batches[95]] * 2)
        self.assertEqual(result["usage"]["input_tokens"], 100)
        self.assertEqual(result["cumulative_usage"]["input_tokens"], 9600)
        self.assertEqual(result["cumulative_usage"]["unknown_usage"], 1)
        self.output.unlink()
        os.environ.pop("OPENAI_KEY")
        offline = self.invoke("--allow-network")
        self.assertEqual(offline["network_calls"], 0)
        self.assertEqual(offline["cost"]["estimated_usd"], 0)
        self.assertEqual(len(json.loads(self.output.read_text())["translations"]), 3801)
        self.assertEqual(len(self.batches), 97)

    def test_only_suspect_drafts_get_a_second_pass_and_are_cached(self):
        self.page.write_text("Read [collect logs](/help).\n\nSecond sentence.\n")

        def revise(rows):
            if len(self.batches) == 2:
                rows[0]["target"] = "Lees ⟦P0⟧logboeken verzamelen⟦P1⟧."

        self.respond = revise
        result = self.invoke("--allow-network")
        self.assertEqual(self.batches[1:], [[self.batches[0][0]]])
        self.assertEqual(result["usage"]["batches"], 2)
        self.assertIn("logboeken", self.output.read_text())
        self.assertEqual(self.invoke("--allow-network")["network_calls"], 0)

    def test_last_attempt_does_not_skip_required_ai_review(self):
        self.page.write_text("Do not wait 30 seconds.\n")

        def late(rows):
            rows[0]["target"] = (
                "" if len(self.batches) < 3 else "Wacht geen 30 seconden."
            )

        self.respond = late
        self.invoke("--allow-network", code=2)
        self.assertEqual(self.progress()["saved"], 0)
        self.assertFalse(self.output.exists())

    def test_persistent_marker_error_saves_neighbors_and_counts_all_usage(self):
        self.messages(42)

        def damage(rows):
            if len(self.batches) <= 3:
                rows[-1]["target"] = "Missing marker"

        self.respond = damage
        self.invoke("--allow-network", code=2)
        self.assertFalse(self.output.exists())
        failed = [self.batches[0][-1]]
        self.assertEqual(self.batches[1:3], [failed, failed])
        self.assertEqual(self.progress()["saved"], 41)
        self.assertEqual(self.progress()["usage"]["cached_input_tokens"], 80)
        self.assertAlmostEqual(self.progress()["usage"]["estimated_usd"], 4 * 0.0001065)
        result = self.invoke("--allow-network")
        self.assertEqual(self.batches[4:], [failed])
        self.assertEqual(result["cumulative_usage"]["batches"], 5)
        self.assertEqual(result["usage"]["batches"], 1)
        self.assertEqual(self.progress()["rejected"], {})

    def test_structure_is_validated_before_export_and_only_bad_unit_is_retried(self):
        self.page.write_text("First example.\n\nAnother example.\n")

        def damage(rows):
            if len(self.batches) == 1:
                rows[1]["target"] = "## Unwanted heading"

        self.respond = damage
        self.invoke("--allow-network")
        self.assertEqual(self.batches[1:], [[self.batches[0][1]]])
        self.assertNotIn("Unwanted heading", self.output.read_text())

    def test_planning_checks_context_without_creating_a_cache_or_request(self):
        self.page.write_text("First example.\n")
        other = self.page.with_name("second.md")
        other.write_text("Other example.\n")
        self.assertEqual(self.invoke()["summary"]["remaining_units"], 2)
        self.assertFalse(self.cache.exists())
        self.assertFalse(self.batches)
        self.invoke("--allow-network")
        self.page.write_text("Changed example.\n")
        self.assertEqual(self.invoke()["summary"]["reused_units"], 1)
        self.assertEqual(self.invoke("--model", "other")["summary"]["reused_units"], 0)
        self.glossary.write_text('{"language":"Dutch","version":2}')
        self.assertEqual(self.invoke()["summary"]["reused_units"], 0)
        self.assertEqual(len(self.batches), 1)

    def test_lock_prevents_concurrent_spending(self):
        self.messages(1)
        with checkpoint(self.cache / "nl.sqlite3", [], {}):
            self.invoke("--allow-network", code=2)
            self.assertFalse(self.batches)
        self.invoke("--allow-network")
        self.assertEqual(len(self.batches), 1)

    def test_transport_retries_are_bounded_and_credentials_are_not_logged(self):
        self.messages(2)

        def fail(rows):
            raise HTTPError(
                "mock",
                503 if len(self.batches) <= 3 else 401,
                "test-private-key",
                {},
                None,
            )

        self.respond = fail
        self.invoke("--allow-network", code=2)
        self.assertEqual(self.progress()["usage"]["unknown_usage"], 3)
        self.assertEqual(self.sleep.call_count, 2)
        self.invoke("--allow-network", code=2)
        self.assertEqual(len(self.batches), 4)
        self.assertNotIn(b"test-private-key", (self.cache / "nl.sqlite3").read_bytes())
        self.assertFalse(self.output.exists())

    def test_incomplete_and_duplicate_answers_cannot_be_cached_as_success(self):
        units = [{"id": str(i), "source": "A ⟦P0⟧ B ⟦P1⟧"} for i in range(5)]
        rows = [{"id": u["id"], "target": u["source"]} for u in units]
        rows[0]["target"] = "B ⟦P1⟧ A ⟦P0⟧"
        rows[1]["target"] = ""
        rows[2] = rows[3]
        payload = {"output_text": json.dumps({"translations": rows})}
        result = parse_response(units, payload, "unknown-model")
        self.assertEqual(result.translations, [rows[4]])
        self.assertFalse(result.usage_reported)
        self.assertEqual(set(result.rejected), {"0", "1", "2", "3"})
        payload.update(
            status="incomplete", usage={"input_tokens": 42, "output_tokens": 6}
        )
        result = parse_response(units, payload, "unknown-model")
        self.assertEqual(len(result.rejected), 5)
        self.assertEqual(result.input_tokens, 42)
        self.assertIsNone(result.estimated_cost_usd)

    def test_interrupted_before_structure_check_repairs_full_cache_on_first_resume(
        self,
    ):
        self.page.write_text("First example.\n\nAnother example.\n")

        def damage(rows):
            if len(self.batches) == 1:
                rows[1]["target"] = "## Unwanted heading"

        self.respond = damage
        with patch(
            "scripts.docs.translation_pipeline.engine.structural_errors",
            side_effect=KeyboardInterrupt,
        ):
            self.invoke("--allow-network", code=130)
        self.assertEqual(self.progress()["saved"], 2)
        self.assertEqual(self.invoke("--plan")["summary"]["remaining_units"], 1)
        self.invoke("--allow-network")
        self.assertEqual(self.batches[1:], [[self.batches[0][1]]])
        self.assertEqual(self.progress()["reused"], 1)

    def test_repeated_unreadable_single_item_batches_stop_early(self):
        self.messages(3)

        def empty(request, timeout):
            return io.BytesIO(
                b'{"output_text":"broken","usage":{"input_tokens":20,"output_tokens":5}}'
            )

        with patch("urllib.request.urlopen", side_effect=empty) as mock:
            self.invoke("--allow-network", "--batch-size", "1", code=2)
        self.assertEqual(mock.call_count, 3)
        self.assertEqual(self.progress()["usage"]["input_tokens"], 60)
        self.assertFalse(self.output.exists())

    def test_partial_read_then_success_reports_only_a_known_subtotal(self):
        from http.client import IncompleteRead

        self.messages(1)

        def interrupt(rows):
            if len(self.batches) == 1:
                raise IncompleteRead(b"partial")

        self.respond = interrupt
        usage = self.invoke("--allow-network")["usage"]
        self.assertEqual(usage["unknown_usage"], 1)
        self.assertIsNone(usage["estimated_usd"])
        self.assertAlmostEqual(usage["known_usd"], 0.0001065)
        self.assertEqual(self.batches, [self.batches[0]] * 2)

    def test_malformed_unicode_isolated_to_a_single_target(self):
        self.messages(3)

        def damage(rows):
            if len(self.batches) == 1:
                rows[1]["target"] += "\ud800"

        self.respond = damage
        result = self.invoke("--allow-network")
        self.assertEqual(self.batches[1:], [[self.batches[0][1]]])
        self.assertEqual(result["usage"]["input_tokens"], 200)

    def test_output_must_not_replace_the_database(self):
        self.messages(2)
        self.output = self.cache / "nl.sqlite3"
        self.invoke("--allow-network", code=2)
        self.assertFalse(self.batches)
        self.assertFalse(self.output.exists())
