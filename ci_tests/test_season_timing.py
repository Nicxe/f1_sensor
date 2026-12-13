"""Check timing reruns without Home Assistant or private recordings."""

from copy import deepcopy
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts.season_quality import timing


class TimingTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.race = "2026-06-07_Race"
        self.label = f"2026-06-05_Monaco_Grand_Prix/{self.race}"
        self.folder = self.root / self.label
        self.folder.mkdir(parents=True)
        reference = {
            "state": "1",
            "source": "RaceControlMessages:19",
            "attrs": {"active": [["deferred", ["11"]]]},
        }
        row = {
            "sensor": "1",
            "card": "1",
            "status": "ready",
            "details": [deepcopy(reference["attrs"]), deepcopy(reference["attrs"])],
        }
        self.sources = {
            sec: {"investigations": reference} for sec in ("60", "120", "748")
        }
        self.points = {sec: {"investigations": deepcopy(row)} for sec in self.sources}
        self.replay = {"sessions": {self.label: {"continuous": self.points}}}

    def check(self, *runs):
        with (
            patch.object(timing, "_probe", side_effect=runs),
            patch.object(timing, "_references", return_value=self.sources),
        ):
            return timing.run(self.root, self.replay, [self.race], len(runs))

    def test_intermediate_incorrect_car_with_same_count_survives_later_pass(self):
        wrong = deepcopy(self.points)
        wrong["748"]["investigations"]["details"][1]["active"] = [["noted", ["63"]]]
        report = self.check(self.points, wrong, self.points)
        self.assertEqual(report["counts"]["runs"], 3)
        self.assertEqual(report["counts"]["unstable"], 1)
        self.assertEqual(report["counts"]["mismatches"], 2)
        self.assertEqual({f["attempt"] for f in report["findings"]}, {2})
        self.assertTrue(
            any(
                f.get("channel") == "card" and f["actual"] == "63"
                for f in report["findings"]
            )
        )

    def test_original_is_checked_even_if_all_repeats_agree(self):
        corrected = deepcopy(self.points)
        self.points["120"]["investigations"]["card"] = "0"
        report = self.check(corrected, corrected)
        self.assertEqual(report["counts"]["unstable"], 1)
        self.assertEqual(report["counts"]["mismatches"], 1)
        self.assertTrue(
            any(f["attempt"] == 0 and f["actual"] == "0" for f in report["findings"])
        )

    def test_consistent_wrong_values_are_not_stable_passes(self):
        row = self.points["60"]["investigations"]
        row["card"] = row["sensor"] = "0"
        report = self.check(self.points, self.points)
        self.assertEqual(report["counts"]["unstable"], 0)
        self.assertEqual(report["counts"]["mismatches"], 6)
        self.assertEqual({f["channel"] for f in report["findings"]}, {"card", "sensor"})

    def test_boolean_and_equal_number_are_distinct_on_another_product(self):
        for sec, products in self.sources.items():
            products["track_limits"] = {
                "state": "0",
                "source": "RaceControlMessages:21",
                "attrs": {"total_warnings": 0},
            }
            self.points[sec]["track_limits"] = {
                "sensor": "0",
                "card": "0",
                "status": "ready",
                "details": [{"total_warnings": 0}, {"total_warnings": 0}],
            }
        changed = deepcopy(self.points)
        changed["120"]["track_limits"]["details"][0]["total_warnings"] = False
        result = self.check(changed, self.points)
        self.assertEqual(result["counts"]["unstable"], 1)
        self.assertEqual(result["counts"]["mismatches"], 1)
        self.assertEqual({f["dataset"] for f in result["findings"]}, {"track_limits"})
        self.assertTrue(all(f["actual"] is False for f in result["findings"]))

    def test_gap_is_counted_once_and_excluded_from_comparisons(self):
        self.sources["120"]["investigations"] = {"gap": "Missing RaceControlMessages"}
        result = self.check(self.points)
        self.assertEqual(result["counts"]["gaps"], 1)
        self.assertEqual(result["counts"]["source_checks"], 8)
        self.assertEqual(result["findings"][0]["code"], "timing_gap")

    def test_missing_default_is_visible_and_custom_race_replaces_defaults(self):
        with (
            patch.object(timing, "_probe", return_value=self.points),
            patch.object(timing, "_references", return_value=self.sources),
        ):
            result = timing.run(self.root, self.replay, [], 1)
        self.assertEqual(result["counts"]["sessions"], 1)
        self.assertEqual(result["findings"][0]["code"], "missing_timing_session")
        self.assertIn("Hungar", result["findings"][0]["session"])
        self.assertEqual(self.check(self.points)["findings"], [])

    def test_incomplete_measurements_are_fatal(self):
        for key in ("60", "investigations", "details"):
            partial = deepcopy(self.points)
            if key == "60":
                del partial[key]
            elif key == "investigations":
                del partial["60"][key]
            else:
                partial["60"]["investigations"][key].pop()
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.check(partial)

    def test_invalid_requests_cannot_skip_all_probes(self):
        for names, n in [
            (["2025-01-01_Race"], 1),
            ([self.race, self.race], 2),
            ([], 0),
        ]:
            with self.subTest(names=names, repeats=n), self.assertRaises(ValueError):
                timing.run(self.root, self.replay, names, n)

    def test_probe_uses_fresh_continuous_process_and_propagates_failures(self):
        def fake_process(command, *, env, **kwargs):
            self.assertTrue(command[-1].endswith("test_archive_replay[continuous]"))
            self.assertEqual(env["PYTHONHASHSEED"], "2")
            self.assertNotIn("F1_AUDIT_PROBES", env)
            self.assertTrue(kwargs["check"])
            (Path(env["F1_AUDIT_OUTPUT"]) / "continuous.json").write_text(
                json.dumps(self.points)
            )

        with (
            patch.dict("os.environ", {"F1_AUDIT_PROBES": "stale"}),
            patch.object(subprocess, "run", side_effect=fake_process),
        ):
            self.assertEqual(timing._probe(self.folder, 2), self.points)
        with patch.object(
            subprocess, "run", side_effect=subprocess.CalledProcessError(1, ["pytest"])
        ):
            with self.assertRaises(subprocess.CalledProcessError):
                timing._probe(self.folder, 2)
