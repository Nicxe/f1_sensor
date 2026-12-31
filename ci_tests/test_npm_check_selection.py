"""Dependency updates select Node consumers without hiding mixed runtime changes."""

import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from scripts.ci_policy import JOBS, select_jobs


class NpmSelectionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        previous = Path.cwd()
        os.chdir(temporary.name)
        self.addCleanup(os.chdir, previous)
        self.git("init", "-b", "dev")
        self.git("config", "user.name", "CI Test")
        self.git("config", "user.email", "ci@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        self.package = {
            "name": "fixture",
            "scripts": {"build": "docusaurus build"},
            "dependencies": {"@docusaurus/core": "3.0.0"},
        }
        self.lock = {
            "name": "fixture",
            "lockfileVersion": 3,
            "packages": {
                "": copy.deepcopy(self.package),
                "node_modules/@docusaurus/core": {"version": "3.0.0"},
            },
        }
        self.write()
        self.base = self.commit()
        self.event = {"before": self.base}

    def git(self, *args):
        return subprocess.check_output(
            ["git", *args], text=True, stderr=subprocess.PIPE
        ).strip()

    def write(self):
        Path("package.json").write_text(json.dumps(self.package))
        Path("package-lock.json").write_text(json.dumps(self.lock))

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-m", "test snapshot")
        return self.git("rev-parse", "HEAD")

    def update_dependency(self):
        self.package["dependencies"]["@docusaurus/core"] = "3.1.0"
        self.lock["packages"][""]["dependencies"] = copy.deepcopy(
            self.package["dependencies"]
        )
        self.lock["packages"]["node_modules/@docusaurus/core"]["version"] = "3.1.0"
        self.write()

    def selected(self, files=None, *, event=None, trigger="push", worktree=True):
        result = select_jobs(
            files or ["package.json", "package-lock.json"],
            self.event if event is None else event,
            trigger,
            "dev",
            worktree=worktree,
        )
        return {key for key, value in result.items() if value}

    def assert_node_consumers(self, actual):
        self.assertEqual(
            actual,
            {
                "lint",
                "frontend",
                "translations",
                "documentation",
                "package",
                "automation",
                "audit",
            },
        )

    def assert_full(self, actual):
        self.assertEqual(actual, set(JOBS) - {"blueprints"})

    def test_committed_push_and_pr_snapshots_keep_all_node_consumers(self):
        self.update_dependency()
        head = self.commit()
        self.assert_node_consumers(self.selected(worktree=False))
        event = {"pull_request": {"base": {"sha": self.base}, "head": {"sha": head}}}
        self.assert_node_consumers(
            self.selected(event=event, trigger="pull_request", worktree=False)
        )

    def test_local_preflight_reads_staged_and_unstaged_configuration(self):
        self.update_dependency()
        self.git("add", "package.json", "package-lock.json")
        self.assert_node_consumers(self.selected())
        self.package["scripts"]["build"] = "python changed_builder.py"
        self.write()
        self.assert_full(self.selected())

    def test_lock_only_transitive_update_keeps_security_and_documentation(self):
        self.lock["packages"]["node_modules/minifier"] = {"version": "2.0.0"}
        self.write()
        self.assert_node_consumers(self.selected(["package-lock.json"]))

    def test_mixed_runtime_or_unknown_changes_restore_full_checks(self):
        self.update_dependency()
        for path in [
            "custom_components/f1_sensor/sensor.py",
            "requirements/ha-current.txt",
            "unknown.config",
        ]:
            with self.subTest(path=path):
                self.assert_full(self.selected(["package-lock.json", path]))

    def test_manifest_settings_and_lock_structure_changes_do_not_narrow_checks(self):
        original_package, original_lock = (
            copy.deepcopy(self.package),
            copy.deepcopy(self.lock),
        )
        changes = [
            lambda: self.package.update(scripts={"build": "python build.py"}),
            lambda: self.package.update(engines={"node": ">=99"}),
            lambda: self.package.update(dependencies=[]),
            lambda: self.lock.update(lockfileVersion=2),
            lambda: self.lock.update(packages={}),
            lambda: self.lock["packages"].update({"workspace": {"version": "1"}}),
            lambda: self.lock["packages"].update({"node_modules/tool": {"link": True}}),
            lambda: self.lock["packages"].update({"node_modules/tool": None}),
        ]
        for index, change in enumerate(changes):
            with self.subTest(index=index):
                self.package, self.lock = (
                    copy.deepcopy(original_package),
                    copy.deepcopy(original_lock),
                )
                change()
                self.write()
                self.assert_full(self.selected())

    def test_missing_invalid_or_symlink_inputs_do_not_narrow_checks(self):
        for value in ["invalid", "[]"]:
            Path("package-lock.json").write_text(value)
            self.assert_full(self.selected())
        Path("package-lock.json").unlink()
        self.assert_full(self.selected())
        Path("package-lock.json").symlink_to("package.json")
        self.assert_full(self.selected())
        self.assert_full(self.selected(event={"before": "f" * 40}))
        self.assert_full(self.selected(event={}))

    def test_full_and_scheduled_profiles_remain_full(self):
        self.update_dependency()
        for trigger in ["schedule", "workflow_dispatch"]:
            self.assert_full(self.selected(trigger=trigger))

    def test_dependabot_configuration_selects_automation(self):
        self.assertEqual(self.selected([".github/dependabot.yml"]), {"automation"})
