"""Small independent controls for driver sector labels and replay checkpoints."""

from importlib.util import find_spec
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts.season_quality import sector_laps

requires_ha = unittest.skipUnless(find_spec("homeassistant"), "Requires HA")


def split(index, value):
    return {"Sectors": {str(index): {"Value": value}}}


class SectorLapTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.label = "2030-03-01_Example_Grand_Prix/2030-03-02_Qualifying"
        self.folder = self.root / self.label
        self.folder.mkdir(parents=True)
        self.write("SessionInfo", [(0, {"Key": 123, "Type": "Qualifying"})])
        self.write("TrackStatus", [(0, {"Status": "1"})])
        self.write("TimingAppData", [(0, {"Lines": {"42": {"Stints": []}}})])
        self.rows = [
            (0, {"NumberOfLaps": 1, "PitOut": True}),
            (300, split(1, "30.000")),
            (500, {"NumberOfLaps": 2}),
            (600, split(2, "20.000")),
            (800, split(0, "40.000")),
            (950, split(1, "30.000")),
            (990, {"InPit": True}),
            (1000, {**split(2, "22.000"), "LastLapTime": {"Value": "1:32.000"}}),
        ]

    def write(self, name, frames):
        with (self.folder / f"{name}.txt").open("w") as stream:
            stream.write("URL: offline\n")
            for ms, data in frames:
                stream.write(f"00:00:{ms / 1000:06.3f}{json.dumps(data)}\n")

    def check(self):
        self.write(
            "TimingData", [(ms, {"Lines": {"42": row}}) for ms, row in self.rows]
        )
        return sector_laps.run(self.root, [self.label])

    @requires_ha
    def test_out_lap_before_last_split_and_pit_entry_before_count(self):
        report = self.check()
        self.assertEqual(report["findings"], [])
        counts = report["counts"]
        self.assertEqual(counts["sessions"], 1)
        self.assertEqual(counts["checked_splits"], 5)
        self.assertGreaterEqual(counts["checkpoint_checks"], 3)
        self.assertEqual(report["per_session"][self.label]["source_splits"], 5)

    @requires_ha
    def test_lap_jump_uses_explicit_finish_even_when_splits_add_up(self):
        self.rows[-1][1]["NumberOfLaps"] = 4
        report = self.check()
        self.assertEqual(report["findings"], [])
        self.assertEqual(report["counts"]["counter_jumps"], 1)
        self.assertEqual(report["counts"]["checked_splits"], 5)

    @requires_ha
    def test_flag_hides_progress_without_dropping_the_split_evidence(self):
        self.write("TrackStatus", [(0, {"Status": "1"}), (980, {"Status": "2"})])
        report = self.check()
        self.assertEqual(report["findings"], [])
        self.assertEqual(report["counts"]["hidden"], 1)
        self.assertEqual(report["counts"]["checked_splits"], 5)

    @requires_ha
    def test_wrong_sensor_lap_with_unchanged_split_count(self):
        from custom_components.f1_sensor.sensor import F1DriverPositionsSensor

        update = F1DriverPositionsSensor._update_from_coordinator

        def shifted(sensor, **kwargs):
            result = update(sensor, **kwargs)
            for driver in sensor.extra_state_attributes["drivers"]:
                if driver.get("sector_3_lap") == 3:
                    driver["sector_3_lap"] = 2
            return result

        with patch.object(F1DriverPositionsSensor, "_update_from_coordinator", shifted):
            report = self.check()
        self.assertEqual(report["counts"]["checked_splits"], 5)
        finding = next(
            f for f in report["findings"] if f["code"] == "sector_lap.source"
        )
        self.assertEqual((finding["session"], finding["driver"]), (self.label, "42"))
        self.assertEqual((finding["line"], finding["time"]), (9, "00:00:01.000"))
        self.assertNotEqual(finding["expected"], finding["actual"])

    @requires_ha
    def test_no_usable_split_is_an_incomplete_check(self):
        self.rows = [(0, {"NumberOfLaps": 1})]
        with self.assertRaisesRegex(ValueError, "TimingData"):
            self.check()

    def test_partial_snapshot_and_old_or_inconsistent_sums_are_unproven(self):
        from collections import Counter

        evidence = sector_laps._Evidence()
        counts = Counter()
        self.assertEqual(
            evidence.observe(
                {
                    "NumberOfLaps": 3,
                    "Sectors": [
                        {"Value": ""},
                        {"Value": "30.000"},
                        {"Value": "20.000"},
                    ],
                },
                0,
                1,
                counts,
            ),
            {},
        )
        evidence.observe(split(0, "40.000"), 200, 2, counts)
        evidence.observe(split(1, "30.000"), 400, 3, counts)
        evidence.observe({"LastLapTime": {"Value": "1:30.000"}}, 600, 4, counts)
        self.assertEqual(evidence.observe(split(2, "20.001"), 800, 5, counts), {})
        self.assertEqual(evidence.observe(split(2, "20.000"), 3000, 6, counts), {})
        self.assertEqual(counts["unproven"], 4)

    @requires_ha
    def test_wrong_checkpoint_can_fail_before_s3_arrives(self):
        restore = sector_laps._restore

        async def broken(*args):
            row = await restore(*args)
            if row["completed_laps"] == 2 and row["sector_3"] is None:
                row["sector_3_lap"] = 1
            return row

        with patch.object(sector_laps, "_restore", broken):
            findings = self.check()["findings"]
        self.assertEqual(
            [(r["code"], r["line"]) for r in findings], [("sector_lap.checkpoint", 4)]
        )

    @requires_ha
    def test_tied_counter_and_finish_keep_source_order(self):
        self.rows[3] = (500, split(2, "20.000"))
        report = self.check()
        self.assertEqual(report["findings"], [])
        self.assertEqual(report["counts"]["late_s3"], 1)

    def test_only_explicit_empty_finish_is_a_pit_exit_clear(self):
        for sectors, clear in [
            ({"1": {"Value": ""}}, False),
            ({"2": {"PersonalFastest": False}}, False),
            ({"2": {"Stopped": True}}, False),
            ({"2": {"Value": ""}}, True),
            ([{}, {}, {"Value": ""}], True),
        ]:
            with self.subTest(sectors=sectors):
                row = {"PitOut": True, "Sectors": sectors}
                self.assertEqual(sector_laps._pit_exit_clear(row), clear)

    @requires_ha
    def test_stale_finish_on_pit_exit_is_checked_against_source(self):
        self.rows.append(
            (
                1200,
                {
                    "PitOut": True,
                    "InPit": False,
                    "NumberOfLaps": 3,
                    "Sectors": {"1": {"Value": ""}, "2": {"Value": ""}},
                },
            )
        )
        project = sector_laps._project

        def stale(sensor, driver):
            view = project(sensor, driver)
            if view["completed_laps"] == 3:
                view.update(sector_3=22.0, sector_3_lap=3)
            return view

        with patch.object(sector_laps, "_project", stale):
            findings = self.check()["findings"]
        self.assertEqual(
            [(r["code"], r["line"]) for r in findings],
            [("sector_lap.pit_exit_clear", 10)],
        )
        self.assertIsNone(findings[0]["expected"]["continuous"]["sector_3_lap"])

    @requires_ha
    def test_nested_only_corruption_even_when_both_playback_paths_agree(self):
        from custom_components.f1_sensor.sensor import F1DriverPositionsSensor

        update = F1DriverPositionsSensor._update_from_coordinator

        def shifted(sensor, **kwargs):
            result = update(sensor, **kwargs)
            for driver in sensor.extra_state_attributes["drivers"]:
                detail = driver["sectors"]["current"][field]
                if detail["lap"] == 3:
                    detail[key] = bad
            return result

        for field, key, bad in [
            ("sector_1", "time", 39.9),
            ("sector_2", "lap", 4),
            ("sector_3", "lap", 2),
        ]:
            with (
                self.subTest(field=field, key=key, bad=bad),
                patch.object(
                    F1DriverPositionsSensor, "_update_from_coordinator", shifted
                ),
            ):
                report = self.check()
                finding = next(
                    f for f in report["findings"] if f["code"] == "sector_lap.source"
                )
                nested = f"sectors.current.{field}.{key}"
                self.assertEqual(
                    finding["expected"][field + "_lap"],
                    finding["actual"][field + "_lap"],
                )
                self.assertNotEqual(
                    finding["expected"][nested], finding["actual"][nested]
                )

    @requires_ha
    def test_restored_nested_time_checked_at_a_counter(self):
        restore = sector_laps._restore

        async def broken(*args):
            row = await restore(*args)
            if row["completed_laps"] == 2 and row["sector_3"] is None:
                row["sectors.current.sector_2.time"] = 29.5
            return row

        with patch.object(sector_laps, "_restore", broken):
            findings = self.check()["findings"]
        self.assertIn(4, [f["line"] for f in findings])

    @requires_ha
    def test_pit_exit_checks_nested_finish_in_both_channels(self):
        self.rows.append(
            (
                1200,
                {
                    "PitOut": True,
                    "NumberOfLaps": 3,
                    "Sectors": {str(i): {"Value": ""} for i in range(3)},
                },
            )
        )
        project = sector_laps._project

        def stale(sensor, driver):
            view = project(sensor, driver)
            if view["completed_laps"] == 3:
                view["sectors.current.sector_3.lap"] = 3
            return view

        with patch.object(sector_laps, "_project", stale):
            findings = self.check()["findings"]
        finding = next(f for f in findings if f["code"] == "sector_lap.pit_exit_clear")
        for channel in ("continuous", "checkpoint"):
            self.assertEqual(
                finding["actual"][channel]["sectors.current.sector_3.lap"], 3
            )
            self.assertIsNone(
                finding["expected"][channel]["sectors.current.sector_3.lap"]
            )

    def test_mixed_session_identity_is_incomplete(self):
        self.write("SessionInfo", [(0, {"Key": 123}), (800, {"Key": 456})])
        with self.assertRaisesRegex(ValueError, "SessionInfo"):
            sector_laps._events(self.folder)

    @requires_ha
    def test_equal_counts_cannot_hide_a_different_unproven_split(self):
        import hashlib

        self.rows[-1] = (1000, split(2, "22.000"))
        first = self.check()
        self.rows[-1] = (1000, split(2, "22.001"))
        second = self.check()
        self.assertEqual(first["counts"]["unproven"], 1)
        self.assertEqual(first["counts"], second["counts"])
        self.assertEqual(
            first["unproven_sha256"][self.label],
            hashlib.sha256(b'[["42",9,3,1000,22000]]').hexdigest(),
        )
        self.assertNotEqual(first["unproven_sha256"], second["unproven_sha256"])

    @requires_ha
    def test_session_mismatch_is_visible_even_with_the_same_driver_and_split(self):
        project = sector_laps._project

        def wrong_session(sensor, driver):
            view = project(sensor, driver)
            view["session_key"] = "999"
            return view

        with patch.object(sector_laps, "_project", wrong_session):
            findings = self.check()["findings"]
        row = next(r for r in findings if r["code"] == "sector_lap.source")
        self.assertEqual(row["expected"]["session_key"], "123")
        self.assertEqual(row["actual"]["session_key"], "999")
