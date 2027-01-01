"""Exercise the local guide with an isolated checkout and simulated OS and HTTP calls."""

from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts.docs.translation_pipeline import keychain, local, manifest
from scripts.docs.translation_pipeline.provider import DEFAULT_MODEL, OpenAIProvider


class LocalGuideTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        for name in ("i18n/glossary", "docs", "node_modules/lunr-languages"):
            (self.root / name).mkdir(parents=True)
        for code in ("nl", "sv", "th"):
            (self.root / f"node_modules/lunr-languages/lunr.{code}.js").touch()
        (self.root / "i18n/locales.json").write_text('{"en":{}, "sv":{"label":"SV"}}')
        (self.root / "i18n/glossary/template.json").write_text('{"version":1}')
        self.source = self.root / "docs/example.md"
        self.source.write_text("# First example\n\nRead `sensor.f1_status` here.\n")
        # This fixture has no site config. Catalog discovery is exercised separately.
        self.enterContext(
            patch.object(
                local.catalogs,
                "prepare",
                side_effect=lambda root, plan: plan.update(config={}, catalogs={}),
            )
        )
        self.output = io.StringIO()
        self.enterContext(redirect_stdout(self.output))
        self.fetch = self.enterContext(
            patch.object(
                keychain,
                "local_provider",
                return_value=OpenAIProvider(
                    environ={"OPENAI_KEY": "fake-local-secret"}
                ),
            )
        )
        self.http = self.enterContext(
            patch("urllib.request.urlopen", side_effect=self.reply)
        )

    def reply(self, request, timeout):
        units = json.loads(json.loads(request.data)["input"][1]["content"][0]["text"])
        rows = [
            {
                "id": u["id"],
                "target": u["source"].replace("First example", "Eerste voorbeeld"),
            }
            for u in units
        ]
        payload = {
            "output_text": json.dumps({"translations": rows}),
            "usage": {"input_tokens": 100, "output_tokens": 30},
        }
        return io.BytesIO(json.dumps(payload).encode())

    def guide(self, *answers):
        with patch("builtins.input", side_effect=answers):
            local.guide(self.root)

    def untouched(self):
        self.assertEqual(local.catalog(self.root), {"en": {}, "sv": {"label": "SV"}})
        self.assertFalse((self.root / "i18n/nl").exists())
        self.assertFalse((self.root / "i18n/glossary/nl.json").exists())
        self.assertFalse(manifest.manifest_path(self.root, "nl").exists())

    def test_plan_and_cancel_have_no_side_effects(self):
        local.create(self.root, "nl", plan_only=True)
        self.guide("1", "nl", "")
        self.assertIn("Nederländska", self.output.getvalue())
        self.assertIn("USD", self.output.getvalue())
        self.fetch.assert_not_called()
        self.http.assert_not_called()
        self.untouched()
        self.assertFalse((self.root / ".translation-cache").exists())

    def test_temporary_key_is_requested_once_after_approval_and_never_saved(self):
        secret = "fake-one-run-credential"
        with (
            patch.object(sys.stdin, "isatty", return_value=True),
            patch.dict(os.environ, OPENAI_KEY="unused", OPENAI_API_KEY="also-unused"),
            patch.object(keychain.getpass, "getpass", return_value=secret) as prompt,
            patch.object(local, "BATCH_SIZE", 1),
        ):
            self.guide("4", "nl", "n")
            prompt.assert_not_called()
            self.guide("4", "nl", "j", "n")
            prompt.assert_called_once()
            self.assertEqual(os.environ["OPENAI_KEY"], "unused")
            self.fetch.assert_not_called()
            self.assertEqual(self.http.call_count, 2)
            for call in self.http.call_args_list:
                self.assertEqual(
                    call.args[0].get_header("Authorization"), f"Bearer {secret}"
                )
        self.assertNotIn(secret, self.output.getvalue())
        for path in self.root.rglob("*"):
            if path.is_file():
                self.assertNotIn(secret.encode(), path.read_bytes())

    def test_existing_unknown_and_unsupported_languages_never_reach_provider(self):
        for code in ("sv", "en", "../nl", "th", "xx"):
            with self.assertRaises(ValueError):
                self.guide("1", code)
        self.untouched()
        self.fetch.assert_not_called()

    def test_manual_review_is_flagged_before_payment(self):
        (self.root / "docs/empty.md").write_text("```js\nconst x = 1;\n```\n")
        with self.assertRaisesRegex(ValueError, "empty.md"):
            self.guide("1", "nl", "j")
        self.fetch.assert_not_called()
        self.untouched()

    def test_resume_and_register_complete_unreviewed_draft(self):
        def interrupt(request, timeout):
            if self.http.call_count == 2:
                raise KeyboardInterrupt
            return self.reply(request, timeout)

        self.http.side_effect = interrupt
        with patch.object(local, "BATCH_SIZE", 1):
            with self.assertRaises(KeyboardInterrupt):
                self.guide("1", "nl", "ja")
            self.untouched()
            with patch.object(local, "serve") as serve:
                self.guide("1", "NL", "j", "j")
                serve.assert_called_once_with(self.root, "nl")
        self.assertEqual(self.http.call_count, 3)
        self.assertIn("1 sparade", self.output.getvalue())
        self.assertNotIn("fake-local-secret", self.output.getvalue())
        self.assertEqual(local.catalog(self.root)["nl"]["label"], "Nederlands")
        target = manifest.target_path(self.root, "docs/example.md", "nl")
        self.assertIn("Eerste voorbeeld", target.read_text())
        self.assertIn("`sensor.f1_status`", target.read_text())
        entries = manifest.load(self.root, "nl")
        self.assertFalse(entries[target.relative_to(self.root).as_posix()]["reviewed"])
        self.assertTrue(
            local.glossary_for(self.root, "nl", "Dutch")["language"] == "Dutch"
        )

    def test_failed_registration_rolls_back_and_reuses_all_work_without_key(self):
        original = local.write_json

        def fail_registry(path, data):
            if path.name == "locales.json":
                raise OSError("test failure")
            original(path, data)

        with (
            patch.object(local, "write_json", side_effect=fail_registry),
            self.assertRaises(OSError),
        ):
            self.guide("1", "nl", "j")
        self.untouched()
        self.fetch.reset_mock()
        with patch.object(keychain, "prompt_provider") as prompt:
            self.guide("4", "nl", "j", "n")
            prompt.assert_not_called()
        self.fetch.assert_not_called()
        self.assertEqual(self.http.call_count, 1)
        self.assertIn("nl", local.catalog(self.root))

    def test_new_page_during_generation_prevents_incomplete_registration(self):
        def add_page(request, timeout):
            (self.root / "docs/new.md").write_text("New page.\n")
            return self.reply(request, timeout)

        self.http.side_effect = add_page
        with self.assertRaisesRegex(ValueError, "ändrats"):
            self.guide("1", "nl", "j")
        self.untouched()
        self.http.side_effect = self.reply
        self.guide("1", "nl", "j", "n")
        self.assertEqual(len(manifest.load(self.root, "nl")), 2)
        self.assertEqual(self.http.call_count, 2)

    def test_preview_uses_loopback_and_does_not_inherit_api_credentials(self):
        with (
            patch.dict(os.environ, OPENAI_KEY="secret", OPENAI_API_KEY="secret"),
            patch("subprocess.run") as run,
        ):
            self.guide("2", "sv")
        args = run.call_args.args[0]
        self.assertEqual(args[args.index("--locale") + 1], "sv")
        self.assertIn("127.0.0.1", args)
        self.assertNotIn("OPENAI_KEY", run.call_args.kwargs["env"])
        self.assertNotIn("OPENAI_API_KEY", run.call_args.kwargs["env"])
        self.assertIn("/f1_sensor/sv/", self.output.getvalue())
        self.fetch.assert_not_called()


class KeychainTests(unittest.TestCase):
    def test_hidden_input_refuses_plaintext_fallback_and_invalid_keys(self):
        with (
            patch.object(sys.stdin, "isatty", return_value=False),
            patch.object(keychain.getpass, "getpass") as prompt,
        ):
            with self.assertRaisesRegex(ValueError, "Terminal"):
                keychain.prompt_provider(DEFAULT_MODEL)
            prompt.assert_not_called()
        with patch.object(sys.stdin, "isatty", return_value=True):
            with patch.object(
                keychain.getpass, "getpass", keychain.getpass.fallback_getpass
            ):
                with self.assertRaisesRegex(ValueError, "Dold inmatning"):
                    keychain.prompt_provider(DEFAULT_MODEL)
            for invalid in ("", "two words", "a\nb", "bad\x01key"):
                with (
                    patch.object(keychain.getpass, "getpass", return_value=invalid),
                    self.assertRaises(ValueError),
                ):
                    keychain.prompt_provider(DEFAULT_MODEL)

    def test_macos_prompts_directly_and_no_secret_is_passed_as_an_argument(self):
        with (
            patch.object(sys, "platform", "darwin"),
            patch.object(sys.stdin, "isatty", return_value=True),
            patch("subprocess.run") as run,
            redirect_stdout(io.StringIO()) as output,
        ):
            run.return_value = subprocess.CompletedProcess(
                [], 0, stdout=b"fake-local-secret\n"
            )
            keychain.save_key()
            self.assertEqual(run.call_args.args[0][-1], "-w")
            self.assertNotIn("input", run.call_args.kwargs)
            provider = keychain.local_provider(DEFAULT_MODEL)
            self.assertEqual(provider.api_key, "fake-local-secret")
            self.assertTrue(run.call_args.kwargs["capture_output"])
            self.assertNotIn(
                "fake-local-secret", str(run.call_args_list) + output.getvalue()
            )

    def test_cancelled_keychain_access_never_silently_switches_accounts(self):
        with (
            patch.object(sys, "platform", "darwin"),
            patch.dict(os.environ, OPENAI_KEY="other-key"),
            patch("subprocess.run") as run,
        ):
            run.return_value = subprocess.CompletedProcess([], 1, stderr=b"private")
            with self.assertRaisesRegex(ValueError, "åtkomsten"):
                keychain.local_provider(DEFAULT_MODEL)
            run.return_value = subprocess.CompletedProcess([], 44)
            with redirect_stdout(io.StringIO()):
                self.assertEqual(
                    keychain.local_provider(DEFAULT_MODEL).api_key, "other-key"
                )
