"""Cross-run controls using synthetic local reports and no live services."""

from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from ci_tests.test_season_comparison import OTHER, RACE, SeasonFixture
from scripts.compare_seasons import write_comparison
from scripts.season_comparison import compare
from scripts.season_quality.assessment import evidence_digest
from scripts.season_quality.history import history, load_previous


def set_findings(scan, rows):
    scan["checks"]["tyres"].update(
        findings=rows, deviations={"gap": len(rows)} if rows else {}
    )


class QualityTests(SeasonFixture, unittest.TestCase):
    def setUp(self):
        super().setUp()
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.meta.update(
            recordings_sha256="files",
            runner_sha256="tools",
            python="3.14",
            platform="test",
        )
        self.probes = {
            "restart": {
                "counts": {
                    "sessions": 2,
                    "investigations": 2,
                    "track_limits": 3,
                    "other_session": 5,
                },
                "per_session": {
                    RACE: {"investigations": 2, "track_limits": 3, "other_session": 5},
                    OTHER: {},
                },
                "findings": [],
            },
            "timing": {
                "counts": {
                    "sessions": 1,
                    "runs": 3,
                    "unstable": 0,
                    "mismatches": 0,
                    "gaps": 0,
                    "source_checks": 24,
                },
                "per_session": {RACE: {"attempts": [{"attempt": i} for i in range(4)]}},
                "findings": [],
            },
        }
        self.plan = {"sha256": "probes", "repeats": 3, "races": [RACE.split("/")[-1]]}

    def save_old(self):
        for name, value in (
            ("inputs", self.meta),
            ("candidate", self.new),
            ("baseline", self.old),
            ("comparison", compare(self.meta, self.old, self.new)),
        ):
            (self.folder / f"{name}.json").write_text(json.dumps(value))
        return load_previous(self.folder)

    def extended(self):
        labels = self.meta["sessions"]
        self.meta["session_sha256"] = dict.fromkeys(labels, "a" * 64)
        self.meta["reviewed_sources"] = {s: {"sha256": "a" * 64} for s in labels}
        for name, row in {
            "radio": {
                "sessions": 1,
                "captures": 1,
                "visible_expected": 1,
                "media_source_checks": 1,
                "normalized": 1,
                "matched": 1,
                "sensor_matches": 1,
                "card_matches": 1,
                "missing_streams": 0,
                "empty_sessions": 0,
                "handovers": 0,
                "session_info_changes": 0,
                "restores": 0,
                "media_checks": 0,
                "empty_checks": 2,
            },
            "sector_laps": {
                "checked_splits": 2,
                "source_splits": 2,
                "sensor_checks": 2,
                "checkpoint_checks": 1,
                "unproven": 0,
                "mismatches": 0,
            },
        }.items():
            self.probes[name] = {
                "counts": {
                    **{k: len(labels) * n for k, n in row.items()},
                    "sessions": len(labels),
                },
                "per_session": {s: dict(row) for s in labels},
                "findings": [],
            }

        self.probes["sector_laps"]["unproven_sha256"] = dict.fromkeys(labels, "e" * 64)

    def test_same_count_changed_sector_evidence_cannot_pass(self):
        self.extended()
        evidence = [
            {
                "session": OTHER,
                "sectors": [
                    {"reported": "30.800", "reason": "deleted_time", "finding": None}
                ],
            }
        ]
        self.new["checks"]["tyres"]["sector_evidence"] = evidence
        self.write()
        previous = load_previous(self.folder)
        evidence[0]["sectors"][0]["reported"] = "30.810"
        self.assertEqual(self.write(previous), 1)
        report = json.loads((self.folder / "quality.json").read_text())
        self.assertEqual(report["assessment"]["status"], "review")
        self.assertEqual(
            report["history"]["coverage_changes"],
            [{"check": "tyres", "field": "sector_evidence"}],
        )

    def test_incomplete_outer_run_is_not_usable_as_reference(self):
        self.extended()
        self.write()
        (self.folder / "run.json").write_text(json.dumps({"result": "incomplete"}))
        with self.assertRaisesRegex(ValueError, "incomplete"):
            load_previous(self.folder)

    def test_equal_totals_different_unproven_row_or_coverage_is_not_approved(self):
        self.extended()
        laps = self.probes["sector_laps"]
        row = laps["per_session"][RACE]
        for data in (row, laps["counts"]):
            data["unproven"] += 1
            data["source_splits"] += 1
        review = self.meta["reviewed_sources"][RACE]
        review["evidence_sha256"] = evidence_digest(
            RACE, self.new["checks"] | self.probes
        )

        def result():
            self.write()
            return json.loads((self.folder / "quality.json").read_text())["assessment"][
                "status"
            ]

        self.assertEqual(result(), "pass_with_known_limits")
        laps["unproven_sha256"][RACE] = "a" * 64
        self.assertEqual(result(), "review")
        laps["unproven_sha256"][RACE] = "e" * 64
        for data in (row, laps["counts"]):
            data["checkpoint_checks"] -= 1
        self.assertEqual(result(), "review")

    def test_contradictory_radio_counters_cannot_pass(self):
        self.extended()
        radio = self.probes["radio"]
        for key in (
            "captures",
            "normalized",
            "matched",
            "sensor_matches",
            "card_matches",
        ):
            radio["per_session"][OTHER][key] = 0
            radio["counts"][key] -= 1
        with self.assertRaisesRegex(ValueError, "radio"):
            self.write()

    def test_exact_content_is_checked_even_if_all_totals_match(self):
        self.extended()
        self.write()
        report = self.folder / "quality.json"
        self.assertEqual(json.loads(report.read_text())["assessment"]["status"], "pass")
        previous = load_previous(self.folder)
        self.probes["radio"]["findings"] = [
            {
                "code": "radio.delivery",
                "session": RACE,
                "line": 3,
                "channel": "card",
                "actual": 3,
                "expected": 2,
            }
        ]
        self.assertEqual(self.write(previous), 1)
        summary = json.loads(report.read_text())
        self.assertEqual(summary["assessment"]["status"], "fail")
        self.assertEqual(summary["history"]["findings"]["counts"]["new"], 1)
        self.assertIn("radio.delivery", (self.folder / "quality.md").read_text())
        previous = load_previous(self.folder)
        self.probes["radio"]["findings"][0]["actual"] = 4
        self.write(previous)
        self.assertEqual(
            json.loads(report.read_text())["history"]["findings"]["counts"],
            {"changed": 1},
        )

    def test_full_selection_cannot_skip_a_reviewed_session(self):
        self.extended()
        self.meta["reviewed_sources"]["missing"] = {"sha256": "a" * 64}
        self.assertEqual(self.write(), 1)
        summary = json.loads((self.folder / "quality.json").read_text())
        self.assertEqual(summary["assessment"]["status"], "fail")

    def test_dropped_or_inconsistent_measurements_block_report(self):
        self.extended()
        self.probes["sector_laps"]["counts"]["checked_splits"] -= 1
        with self.assertRaisesRegex(ValueError, "sector_laps"):
            self.write()
        self.extended()
        del self.probes["radio"]["per_session"][OTHER]
        with self.assertRaisesRegex(ValueError, "radio"):
            self.write()

    def test_duplicate_raw_clip_is_one_visible_delivery(self):
        self.extended()
        radio = self.probes["radio"]
        for key in ("captures", "normalized", "matched"):
            radio["per_session"][OTHER][key] += 1
            radio["counts"][key] += 1
        self.assertEqual(self.write(), 0)
        radio["per_session"][OTHER]["media_source_checks"] = 0
        radio["counts"]["media_source_checks"] -= 1
        self.assertEqual(self.write(), 1)
        summary = json.loads((self.folder / "quality.json").read_text())
        self.assertEqual(summary["assessment"]["status"], "fail")

    def test_reviewed_source_limit_keeps_raw_evidence(self):
        self.extended()
        self.meta["reviewed_sources"][OTHER]["missing_radio"] = True
        self.meta["coverage"]["missing_streams"] = {OTHER: ["TeamRadio"]}
        for scan in (self.old, self.new):
            scan["coverage"] = deepcopy(self.meta["coverage"])
        radio = self.probes["radio"]
        row = radio["per_session"][OTHER]
        row.update(
            empty_checks=38, media_checks=10, visible_expected=0, media_source_checks=0
        )
        for key in (
            "captures",
            "normalized",
            "matched",
            "sensor_matches",
            "card_matches",
        ):
            row[key] = 0
        for key in (
            "empty_sessions",
            "missing_streams",
            "restores",
            "handovers",
            "session_info_changes",
        ):
            row[key] = 1
        radio["counts"] = {k: row[k] + radio["per_session"][RACE][k] for k in row}
        self.assertEqual(self.write(), 1)
        summary = json.loads((self.folder / "quality.json").read_text())
        self.assertEqual(summary["result"], "review")
        self.assertEqual(summary["assessment"]["status"], "pass_with_known_limits")
        for key in ("empty_checks", "media_checks"):
            row[key] -= 1
            radio["counts"][key] -= 1
            with self.assertRaisesRegex(ValueError, "radio"):
                self.write()
            row[key] += 1
            radio["counts"][key] += 1
        self.meta["session_sha256"][OTHER] = "b" * 64
        self.write()
        summary = json.loads((self.folder / "quality.json").read_text())
        self.assertEqual(summary["assessment"]["status"], "review")

    def test_compare_to_candidate_and_distinguish_returned_observations(self):
        row = {"session": OTHER, "code": "gap", "line": 2, "driver": "5"}
        set_findings(self.old, [row, row])
        set_findings(self.new, [row, dict(row, line=3)])
        previous = self.save_old()
        set_findings(
            self.new, [row, row, dict(row, line=3, actual="wrong"), dict(row, line=4)]
        )
        report = history(previous, self.meta, self.new, self.probes)
        self.assertEqual(
            report["findings"]["counts"],
            {"unchanged": 1, "new": 1, "returned": 1, "changed": 1},
        )
        self.assertEqual(report["probes"], "not measured previously")

    def test_same_count_different_value_type(self):
        self.new["checks"]["replay"]["sessions"][RACE]["connected"]["120"]["pitstops"][
            "sensor"
        ] = 0
        previous = self.save_old()
        replay = self.new["checks"]["replay"]
        replay["sessions"][RACE]["connected"]["120"]["pitstops"]["sensor"] = False
        report = history(previous, self.meta, self.new, self.probes)
        self.assertEqual(report["readings"][0]["mode"], "connected")
        self.assertEqual(report["readings"][0]["seconds"], "120")

    def test_missing_or_different_reference_never_claims_zero_new(self):
        previous = self.save_old()
        self.assertEqual(
            history(None, self.meta, self.new, self.probes)["status"], "not supplied"
        )
        for field in (
            "year",
            "coverage",
            "runner_sha256",
            "test_profile_sha256",
            "recordings_sha256",
            "python",
            "event_plan",
        ):
            with self.subTest(field=field):
                report = history(
                    previous,
                    dict(self.meta, **{field: "different"}),
                    self.new,
                    self.probes,
                )
                self.assertEqual(report["status"], "not comparable")
                self.assertNotIn("findings", report)
                self.assertIn(field, report["differences"])

    def test_incomplete_or_mixed_report_cannot_be_a_reference(self):
        self.save_old()
        marker = self.folder / "incomplete.json"
        marker.write_text("{}")
        with self.assertRaises(ValueError):
            load_previous(self.folder)
        marker.unlink()
        (self.folder / "candidate.json").write_text(json.dumps(self.old))
        with self.assertRaises(ValueError):
            load_previous(self.folder)

    def test_event_delta_survives_correct_second_visit(self):
        point = {
            "product": "current_tyres",
            "driver": "31",
            "offset_ms": 150,
            "line": 15,
            "phase": "confirmed_after",
        }
        self.meta["event_plan"] = {RACE: [point, point]}
        for scan in (self.old, self.new):
            replay = scan["checks"]["replay"]
            for path in replay["sessions"][RACE].values():
                for products in path.values():
                    products["pitstops"]["details"] = [{}, {}]
            replay.update(
                source_counts={"pitstops": 18},
                source_gaps=[],
                boundary_counts={"current_tyres": 10},
                boundaries={
                    RACE: {
                        mode: [
                            dict(point, rows=[{"first_lap": 1}, {"first_lap": 1}])
                            for _ in range(1 if mode == "continuous" else 2)
                        ]
                        for mode in replay["sessions"][RACE]
                    }
                },
            )
        previous = self.save_old()
        self.new["checks"]["replay"]["boundaries"][RACE]["late"][0]["rows"][1][
            "first_lap"
        ] = 2
        result = history(previous, self.meta, self.new, self.probes)
        self.assertEqual(len(result["readings"]), 1)
        self.assertEqual(result["readings"][0]["sample"], 0)
        self.assertEqual(result["readings"][0]["mode"], "late")

    def test_new_format_round_trip_and_evidence_tampering(self):
        self.assertEqual(self.write(), 0)
        first = load_previous(self.folder)
        self.assertEqual(self.write(first), 0)
        report = json.loads((self.folder / "quality.json").read_text())
        self.assertEqual(report["history"]["probes"], "compared")
        (self.folder / "probes.json").write_text("{}")
        with self.assertRaisesRegex(ValueError, "evidence"):
            load_previous(self.folder)

    def test_probe_plan_change_is_not_a_cleared_failure(self):
        self.probes["restart"]["findings"] = [
            {"code": "restart.restore", "session": RACE}
        ]
        self.assertEqual(self.write(), 1)
        first = load_previous(self.folder)
        self.probes["restart"]["findings"].clear()
        self.plan["sha256"] = "different"
        self.assertEqual(self.write(first), 1)
        trend = json.loads((self.folder / "quality.json").read_text())["history"]
        self.assertEqual(trend["probes"], "not comparable")
        self.assertNotIn("cleared", trend["findings"]["counts"])

    def test_batch_same_line_and_utc_different_message(self):
        item = {
            "session": RACE,
            "code": "restart.restore",
            "line": 2,
            "utc": "2026-03-08T01:00:00",
            "text": "CAR 11",
        }
        self.probes["restart"]["findings"] = [item]
        self.write()
        previous = load_previous(self.folder)
        item["text"] = "CAR 63"
        result = history(previous, self.meta, self.new, self.probes)
        self.assertEqual(result["findings"]["counts"], {"new": 1, "cleared": 1})

    def test_restart_and_timing_gaps_are_incomplete(self):
        for key in ("restart", "timing"):
            with self.subTest(key=key):
                group = self.probes[key]
                saved = deepcopy(group)
                if key == "timing":
                    group["per_session"][RACE]["attempts"].pop(1)
                else:
                    del group["per_session"][OTHER]
                with self.assertRaisesRegex(ValueError, "Incomplete"):
                    self.write()
                self.probes[key] = saved

    def test_wrong_timing_race_cannot_pass_by_count(self):
        self.plan["races"] = ["another_Race"]
        with self.assertRaisesRegex(ValueError, "timing"):
            self.write()

    def test_inconsistent_timing_counts_cannot_clear_review(self):
        counts = self.probes["timing"]["counts"]
        for field in ("mismatches", "unstable", "source_checks", "gaps"):
            with self.subTest(field=field):
                counts[field] += 1
                with self.assertRaisesRegex(ValueError, "timing"):
                    self.write()
                counts[field] -= 1

    def test_changed_restart_totals_must_be_accounted_for(self):
        self.probes["restart"]["counts"]["track_limits"] += 1
        with self.assertRaisesRegex(ValueError, "restart"):
            self.write()

    def write(self, previous=None, strict=True):
        self.meta["quality"] = self.plan
        for name, value in (
            ("inputs", self.meta),
            ("candidate", self.new),
            ("baseline", self.old),
        ):
            (self.folder / f"{name}.json").write_text(json.dumps(value))
        return write_comparison(
            self.folder,
            self.meta,
            {"baseline": self.old, "candidate": self.new},
            strict,
            probes=self.probes,
            previous=previous,
        )

    def test_probes_trigger_review_even_when_stable_comparison_passes(self):
        self.probes["timing"]["counts"]["unstable"] = 1
        self.probes["timing"]["findings"] = [
            {
                "code": "timing_unstable",
                "session": RACE,
                "attempt": 2,
                "seconds": "120",
                "dataset": "pitstops",
            }
        ]
        self.assertEqual(self.write(), 1)
        self.assertEqual(self.write(strict=False), 0)
        self.assertIn("timing_unstable", (self.folder / "quality.md").read_text())
        self.assertEqual(
            json.loads((self.folder / "quality.json").read_text())["result"], "review"
        )

    def test_changed_history_requires_review_even_if_stable_matches(self):
        previous = self.save_old()
        for scan in (self.old, self.new):
            scan["checks"]["replay"]["sessions"][RACE]["late"]["60"]["pitstops"][
                "card"
            ] = "2"
        self.assertEqual(self.write(previous), 1)

    def test_unavailable_radio_is_visible_without_replay_gap(self):
        self.meta["coverage"]["missing_streams"] = {OTHER: ["TeamRadio"]}
        for scan in (self.old, self.new):
            scan["coverage"] = self.meta["coverage"]
        self.assertEqual(self.write(), 1)
        self.assertIn("TeamRadio", (self.folder / "quality.md").read_text())
