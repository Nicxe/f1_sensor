"""Offline controls for comparing two independently scanned revisions."""

from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from scripts.compare_seasons import _copy_test_profile, _digest, _snapshot
from scripts.season_audit import REPLAY_MODES
from scripts.season_audit.__main__ import _timer_errors
from scripts.season_audit.archive import COMMON, RACE_ONLY
from scripts.season_comparison import compare, markdown
from scripts.season_track_limits import compare_limits, reference

RACE = "2026-03-06_Australian_Grand_Prix/2026-03-08_Race"
OTHER = "2026-03-06_Australian_Grand_Prix/2026-03-07_Qualifying"


class ProfileTests(unittest.TestCase):
    def test_a_legacy_checkout_uses_the_runner_fixtures_without_changing_product(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            clone = root / "legacy"
            clone.mkdir()
            component = clone / "custom_components"
            component.mkdir()
            (component / "example.py").write_text("legacy")
            for name in ("conftest.py", "pyproject.toml"):
                (root / name).write_text("current")
                (clone / name).write_text("legacy")
            _copy_test_profile(root, clone)
            self.assertEqual((clone / "conftest.py").read_text(), "current")
            self.assertEqual((clone / "pyproject.toml").read_text(), "current")
            self.assertEqual((component / "example.py").read_text(), "legacy")


class SeasonFixture:
    def setUp(self):
        labels = [RACE, OTHER]
        coverage = {
            "sessions": 2,
            "weekends": 1,
            "by_type": {"Race": 1, "Qualifying": 1},
            "missing_streams": {},
        }
        self.meta = {
            "year": 2026,
            "sessions": labels,
            "coverage": coverage,
            "refs": {"baseline": "v1", "candidate": "dev"},
            "revisions": {"baseline": "a", "candidate": "b"},
        }
        row = {"sensor": "0", "card": "0", "status": "ready"}
        points = {k: {"pitstops": row.copy()} for k in ("60", "120", "748")}
        empty = {"findings": [], "counts": {}, "deviations": {}}
        self.old = {
            "revision": "a",
            "component_tree": "old",
            "component_dirty": False,
            "result": "no differences observed",
            "errors": {},
            "coverage": deepcopy(coverage),
            "year": 2026,
            "ha_version": "2026.9.0",
            "elapsed_seconds": 12,
            "resources": {"cpu_seconds": 10.0, "peak_process_mib": 500.0},
            "checks": {
                "session": {
                    "findings": [],
                    "counts": {},
                    "scanned": labels,
                    "observations": {},
                },
                "positions": dict(deepcopy(empty), per_session={RACE: {}}),
                "tyres": dict(
                    deepcopy(empty),
                    per_session={label: {"counts": {}} for label in labels},
                ),
                "feeds": dict(deepcopy(empty), scanned=labels),
                "replay": dict(
                    deepcopy(empty),
                    sessions={RACE: {key: deepcopy(points) for key in REPLAY_MODES}},
                ),
            },
        }
        self.new = deepcopy(self.old)
        self.new.update(revision="b", component_tree="new")


class ComparisonTests(SeasonFixture, unittest.TestCase):
    def compare(self):
        return compare(self.meta, self.old, self.new)

    def test_missing_event_repeat_and_channel_cannot_pass_as_complete(self):
        point = {
            "offset_ms": 100,
            "product": "current_tyres",
            "driver": "31",
            "line": 2,
            "phase": "confirmed_after",
        }
        self.meta["event_plan"] = {RACE: [point, point.copy()]}
        for report in (self.old, self.new):
            group = report["checks"]["replay"]
            for path in group["sessions"][RACE].values():
                for rows in path.values():
                    rows["pitstops"]["details"] = [{}, {}]
            group.update(
                source_gaps=[],
                source_counts={"pitstops": 18},
                boundary_counts={"current_tyres": 10},
                boundaries={
                    RACE: {
                        mode: [
                            {**point, "rows": [{}, {}]}
                            for _ in range(1 if mode == "continuous" else 2)
                        ]
                        for mode in REPLAY_MODES
                    }
                },
            )
        result = compare(self.meta, self.old, self.new)
        self.assertEqual(result["reference_checks"]["current_tyres"]["events"], 10)
        self.assertIn("Independent checks", markdown(result))
        group = self.new["checks"]["replay"]
        group["boundaries"][RACE]["connected"].pop()
        with self.assertRaises(ValueError):
            compare(self.meta, self.old, self.new)
        group["sessions"][RACE]["late"]["60"]["pitstops"]["details"].pop()
        with self.assertRaisesRegex(ValueError, "Incomplete candidate fields"):
            compare(self.meta, self.old, self.new)

    def test_absent_evidence_cannot_turn_into_success(self):
        for report in (self.old, self.new):
            report["checks"]["replay"]["source_gaps"] = [
                {
                    "session": RACE,
                    "dataset": "team_radio",
                    "seconds": "60",
                    "reason": "Missing TeamRadio",
                }
            ]
        result = compare(self.meta, self.old, self.new)
        self.assertEqual(result["result"], "review")
        self.assertEqual(result["reference_checks"]["team_radio"]["gaps"], 1)
        self.new["checks"]["replay"]["source_gaps"].clear()
        with self.assertRaisesRegex(ValueError, "Different reference coverage"):
            compare(self.meta, self.old, self.new)

    def test_shift_in_coverage_survives_equal_totals(self):
        for report, values in ((self.old, [2, 3]), (self.new, [3, 2])):
            group = report["checks"]["tyres"]
            for session, value in zip([RACE, OTHER], values, strict=True):
                group["per_session"][session] = {"counts": {"splits": value}}
            group["counts"] = {"splits": 5}
        result = self.compare()
        self.assertEqual(result["counter_changes"], {})
        self.assertEqual(len(result["session_counter_changes"]), 2)
        self.assertEqual(result["result"], "review")

    def test_equal_snapshots_and_resource_cost(self):
        self.new["resources"]["peak_process_mib"] = 525
        result = self.compare()
        self.assertEqual(result["replay"]["counts"], {"unchanged": 9})
        self.assertEqual(result["resources"]["peak_process_mib"]["delta"], 25)
        self.assertIn("peak_process_mib", markdown(result))
        self.assertEqual(result["result"], "no differences observed")

    def test_new_and_cleared_trigger_do_not_cancel(self):
        a = {"code": "deleted", "session": OTHER, "driver": "7", "line": 2}
        for report, line in ((self.old, 3), (self.new, 4)):
            report["checks"]["tyres"].update(
                findings=[dict(a, line=line), a, a], deviations={"deleted": 3}
            )
        self.new["checks"]["tyres"]["findings"].reverse()
        changes = self.compare()["findings"]
        self.assertEqual(changes["counts"], {"new": 1, "cleared": 1, "unchanged": 2})
        self.assertEqual({row["session"] for row in changes["changes"]}, {OTHER})

    def test_same_trigger_different_evidence_is_visible(self):
        for report, value in ((self.old, 1), (self.new, 2)):
            report["checks"]["positions"].update(
                findings=[
                    {"session": RACE, "code": "grid", "driver": "7", "actual": value}
                ],
                deviations={"grid": 1},
            )
        self.assertEqual(self.compare()["findings"]["counts"], {"changed": 1})

    def test_zero_disappears_even_if_every_mode_agrees(self):
        for points in self.new["checks"]["replay"]["sessions"][RACE].values():
            points["120"]["pitstops"].update(
                sensor="unavailable", card="None", status="loading"
            )
        result = self.compare()
        self.assertEqual(result["result"], "review")
        self.assertEqual(result["replay"]["counts"], {"sensor_lost": 3, "unchanged": 6})
        self.assertEqual(result["replay"]["changes"][0]["seconds"], 120)
        self.assertEqual(
            result["replay"]["availability"]["sensor"], {"lost": 3, "both": 6}
        )
        self.assertEqual(
            result["replay"]["availability"]["card"], {"lost": 3, "both": 6}
        )
        self.assertEqual(
            compare(
                self.meta | {"revisions": {"baseline": "b", "candidate": "a"}},
                self.new,
                self.old,
            )["replay"]["counts"]["sensor_gained"],
            3,
        )

    def test_card_loss_value_change_and_missing_inputs_are_distinct(self):
        def points(report):
            return report["checks"]["replay"]["sessions"][RACE]["late"]

        points(self.new)["60"]["pitstops"].update(status="loading", card="None")
        points(self.new)["120"]["pitstops"].update(sensor="1", card="1")
        for report in (self.old, self.new):
            points(report)["748"]["pitstops"].update(
                sensor="unknown", card="None", status="loading"
            )
        self.assertEqual(
            self.compare()["replay"]["counts"],
            {"unchanged": 6, "card_lost": 1, "value_changed": 1, "unavailable_both": 1},
        )

    def test_cleared_findings_are_a_difference(self):
        self.old["checks"]["session"].update(
            findings=[{"code": "expired", "session": RACE, "line": 15}],
            observations={"expired": {"count": 1}},
        )
        self.assertEqual(self.compare()["result"], "review")

    def test_simultaneous_sensor_change_and_card_recovery(self):
        self.old["checks"]["replay"]["sessions"][RACE]["late"]["60"]["pitstops"].update(
            card="None", status="loading"
        )
        self.new["checks"]["replay"]["sessions"][RACE]["late"]["60"]["pitstops"].update(
            card="2", sensor="2"
        )
        result = self.compare()["replay"]
        self.assertEqual(result["counts"]["card_gained"], 1)
        self.assertEqual(result["sensor_changes"], {"pitstops": 1})
        self.assertEqual(result["changes"][0]["sensor_fields"], ["sensor"])

    def test_changed_sector_lap_is_evidence_but_pit_index_is_a_trigger(self):
        for report, num in ((self.old, 1), (self.new, 2)):
            report["checks"]["tyres"].update(
                findings=[
                    {
                        "code": "sector",
                        "driver": "4",
                        "session": RACE,
                        "sector": 2,
                        "lap": num,
                    },
                    {
                        "code": "pit_series_lap",
                        "session": RACE,
                        "driver": "4",
                        "index": num,
                    },
                ],
                deviations={"sector": 1, "pit_series_lap": 1},
            )
        by_code = self.compare()["findings"]["by_code"]
        self.assertEqual(by_code["tyres.sector"], {"changed": 1})
        self.assertEqual(by_code["tyres.pit_series_lap"], {"cleared": 1, "new": 1})

    def test_no_readable_sensor_in_a_mode_is_incomplete(self):
        for report in (self.old, self.new):
            for point in report["checks"]["replay"]["sessions"][RACE]["late"].values():
                point["pitstops"].update(
                    sensor="unknown", card="None", status="loading"
                )
        with self.assertRaises(ValueError):
            self.compare()

    def test_added_and_removed_datasets_remain_visible(self):
        for points in self.new["checks"]["replay"]["sessions"][RACE].values():
            for rows in points.values():
                rows["other"] = rows.pop("pitstops")
        self.assertEqual(
            self.compare()["replay"]["counts"],
            {"dataset_removed": 9, "dataset_added": 9},
        )

    def test_waiting_message_changes_without_a_sensor_reading(self):
        for report, status in ((self.old, "unavailable"), (self.new, "loading")):
            report["checks"]["replay"]["sessions"][RACE]["connected"]["60"][
                "pitstops"
            ].update(sensor="unavailable", card="None", status=status)
        replay = self.compare()["replay"]
        self.assertEqual(replay["counts"], {"unchanged": 8, "gap_status_changed": 1})
        self.assertEqual(replay["sensor_changes"], {})

    def test_shared_attributes_compared_separately_from_card_delivery(self):
        for report, value in ((self.old, 1), (self.new, 2)):
            report["checks"]["replay"]["sessions"][RACE]["late"]["748"][
                "pitstops"
            ].update(grid_position=[{"4": value}, {"4": value}])
        row = self.compare()["replay"]["changes"][0]
        self.assertEqual(row["sensor_fields"], ["grid_position"])
        self.assertEqual(row["change"], "value_changed")

    def test_incomplete_or_wrong_revision_cannot_pass(self):
        for update in (
            {"errors": {"replay": "failed"}},
            {"revision": "a"},
            {"year": 2025},
            {"component_dirty": True},
            {"ha_version": "2027.1"},
            {"result": "incomplete"},
            {"coverage": {}},
        ):
            with self.subTest(update=update), self.assertRaises(ValueError):
                compare(self.meta, self.old, self.new | update)

    def test_incomplete_replay_or_truncated_findings_cannot_pass(self):
        for check in ("replay", "positions", "feeds", "tyres"):
            new = deepcopy(self.new)
            group = new["checks"][check]
            if check == "replay":
                del group["sessions"][RACE]["late"]["748"]
            elif check == "positions":
                group["per_session"].clear()
            elif check == "feeds":
                group["scanned"] = [RACE, RACE]
            else:
                group["deviations"]["truncated"] = 5
            with self.subTest(check=check), self.assertRaises(ValueError):
                compare(self.meta, self.old, new)


class InputTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.recording = self.root / "archive" / RACE
        self.recording.mkdir(parents=True)
        for feed in COMMON + RACE_ONLY:
            if feed != "TeamRadio":
                (self.recording / f"{feed}.txt").write_text("00:00:00.001{}\n")
        self.target = self.root / "snapshot"

    def test_digest_covers_paths_and_contents_and_original_is_isolated(self):
        coverage = _snapshot(self.root / "archive", self.target, 2026)
        self.assertEqual(coverage["missing_streams"], {RACE: ["TeamRadio"]})

        def fingerprint():
            return _digest(self.target, self.target.rglob("*.txt"))

        first = fingerprint()
        (self.recording / "TimingData.txt").write_text("00:00:00.002{}\n")
        self.assertEqual(first, fingerprint())
        file = self.target / RACE / "TimingData.txt"
        file.write_text("00:00:00.002{}\n")
        self.assertNotEqual(first, fingerprint())
        second = fingerprint()
        file.rename(file.with_name("New.txt"))
        self.assertNotEqual(second, fingerprint())

    def test_incomplete_streams_are_rejected_before_launch(self):
        (self.recording / "WeatherData.txt").write_text("URL: source\n")
        with self.assertRaisesRegex(ValueError, "WeatherData"):
            _snapshot(self.root / "archive", self.target, 2026)


class RaceControlTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        (self.folder / "SessionInfo.txt").write_text(
            '00:00:00.000{"StartDate":"2026-11-01T14:00:00","GmtOffset":"-06:00:00"}\n'
        )
        (self.folder / "SessionStatus.txt").write_text(
            '00:01:00.000{"Status":"Started"}\n'
        )
        self.control = self.folder / "RaceControlMessages.txt"
        self.deleted = {
            "Utc": "2026-10-31T17:36:46",
            "Message": "CAR 10 (GAS) LAP DELETED - TRACK LIMITS AT TURN 12 LAP 2",
        }

    def test_previous_day_messages_in_later_batches_and_first_valid_deletion(self):
        fresh = dict(self.deleted, Utc="2026-11-01T20:04:17Z")
        self.control.write_text(
            "00:00:00.000"
            + json.dumps({"Messages": [self.deleted]})
            + "\n"
            + "00:01:15.000"
            + json.dumps(
                {"Messages": {"0": self.deleted, "1": {"Message": "GREEN LIGHT"}}}
            )
            + "\n"
            + "00:03:00.001"
            + json.dumps({"Messages": [self.deleted, fresh, fresh]})
            + "\n"
        )
        values = reference(self.folder)
        self.assertEqual([x["expected"] for x in values.values()], [0, 0, 1])
        self.assertEqual(values["748"]["excluded_lines"], [1])
        self.assertEqual(values["748"]["source_lines"], [3])

    def test_valid_pre_start_warnings_are_counted_once_per_driver(self):
        warning = {
            "Utc": "2026-11-01T19:00:00",
            "Message": "BLACK AND WHITE FLAG FOR CAR 4 (NOR) - TRACK LIMITS",
        }
        self.control.write_text(
            "00:00:01.000"
            + json.dumps(
                {
                    "Messages": [
                        self.deleted,
                        warning,
                        dict(warning, Utc="2026-11-01T19:55:30"),
                        dict(self.deleted, Utc="2026-11-01T13:50:00-06:00"),
                    ]
                }
            )
            + "\n"
        )
        self.assertEqual(reference(self.folder)["60"]["expected"], 2)

    def test_unverifiable_event_is_not_scored_as_zero(self):
        for item in (
            dict(self.deleted, Utc=None),
            dict(
                self.deleted,
                Utc="2026-11-01T20:00:00",
                Message="TRACK LIMITS UNDER REVIEW",
            ),
        ):
            self.control.write_text(
                "00:00:01.000" + json.dumps({"Messages": [item]}) + "\n"
            )
            self.assertIsNone(reference(self.folder)["60"]["expected"])

    def test_shared_sensor_error_becomes_new_card_error(self):
        def report(card):
            snapshot = {
                "track_limits": {"status": "ready", "card": card, "sensor": "2"}
            }
            return {
                "checks": {"replay": {"sessions": {RACE: {"late": {"60": snapshot}}}}}
            }

        result = compare_limits(
            {RACE: {"60": {"expected": 0}}}, report("0"), report("2")
        )
        self.assertEqual(
            result["counts"],
            {"sensor": {"wrong_to_wrong": 1}, "card": {"correct_to_wrong": 1}},
        )
        self.assertEqual(len(result["review"]), 2)


class TeardownTests(unittest.TestCase):
    def test_only_driver_list_timer_can_be_recorded_as_a_finding(self):
        error = "failed on teardown with &quot;Failed: Lingering timer after job &lt;Job call_later 59.0 HassJobType.Executor &lt;function F1DriverListSensor._handle_coordinator_update.&lt;locals&gt;._do_write at 0x123&gt;&gt;&quot;"
        cases = "".join(
            f'<testcase name="test_archive_replay[{mode}]">'
            + (f'<error message="{error}"/>' if mode == "late" else "")
            + "</testcase>"
            for mode in REPLAY_MODES
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "probe.xml"
            for body, expected in [
                (cases, ["late"]),
                (cases.replace("F1DriverListSensor", "Other"), []),
                (cases.replace("<error", "<failure"), []),
                (cases.replace("connected", "late"), []),
                (cases.replace("</testcase>", "<skipped/></testcase>"), []),
            ]:
                path.write_text(f"<testsuite>{body}</testsuite>")
                self.assertEqual(_timer_errors(path), expected)
