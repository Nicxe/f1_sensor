"""Small archived shapes for the recorded event and channel comparisons."""

from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from scripts.season_audit import REPLAY_MODES, boundaries, reference, tyre_reference


class DelayedSetTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.write(
            "SessionInfo",
            [(0, {"GmtOffset": "00:00:00", "StartDate": "2026-03-08T04:00:00"})],
        )
        self.write("RaceControlMessages", [])
        self.write("DriverList", [(0, {"30": {"Tla": "LAW"}})])
        self.write(
            "TimingData",
            [
                (
                    1,
                    {
                        "NumberOfLaps": 11,
                        "InPit": False,
                        "LastLapTime": {"Value": "1:38.100"},
                    },
                ),
                (2, {"InPit": True}),
                (3, {"InPit": False, "PitOut": True}),
                (7, {"NumberOfLaps": 12, "LastLapTime": {"Value": "1:36.200"}}),
                (8, {"NumberOfLaps": 13, "LastLapTime": {"Value": "1:36.000"}}),
            ],
        )
        self.write(
            "TimingAppData",
            [
                (
                    0,
                    {
                        "Stints": [
                            {
                                "Compound": "MEDIUM",
                                "TotalLaps": 11,
                                "New": "true",
                                "TyresNotChanged": "0",
                            }
                        ]
                    },
                ),
                (
                    4,
                    {
                        "Stints": {
                            "1": {
                                "Compound": "UNKNOWN",
                                "New": "false",
                                "TotalLaps": 0,
                                "StartLaps": 0,
                                "TyresNotChanged": "1",
                            }
                        }
                    },
                ),
                (6, {"Stints": {"1": {"Compound": "HARD"}}}),
                (
                    9,
                    {
                        "Stints": {
                            "1": {
                                "TotalLaps": 5,
                                "StartLaps": 3,
                                "TyresNotChanged": "0",
                            }
                        }
                    },
                ),
                (10, {"Stints": {"1": {"LapNumber": 13}}}),
            ],
        )
        self.write(
            "CurrentTyres",
            [
                (0, {"Compound": "MEDIUM"}),
                (4, {"Compound": "UNKNOWN"}),
                (6, {"Compound": "HARD"}),
                (11, {"Compound": "SOFT"}),
            ],
        )

    def write(self, stream, rows):
        lines = []
        for second, data in rows:
            if stream in {"TimingAppData", "TimingData"}:
                data = {"Lines": {"30": data}}
            elif stream == "CurrentTyres":
                data = {"Tyres": {"30": data}}
            lines.append(f"00:00:{second:02d}.000" + json.dumps(data) + "\n")
        (self.folder / f"{stream}.txt").write_text("".join(lines), encoding="utf-8")

    def test_exit_sets_start_even_when_used_set_is_confirmed_two_laps_later(self):
        (case,) = tyre_reference.changes(self.folder, 0)
        self.assertEqual((case["driver"], case["first"], case["age"]), ("30", 12, 3))
        points = boundaries.plan(self.folder, 0)
        rows = tyre_reference.expectations(self.folder, 0, points)

        def snapshot(when):
            return rows[when, "30"]["expected"]

        self.assertTrue(snapshot(2001)["in_pit"])
        self.assertFalse(snapshot(3001)["in_pit"])
        self.assertEqual(snapshot(5999)["compound"], "MEDIUM")
        self.assertEqual(snapshot(6001)["compound"], "HARD")
        self.assertEqual(
            snapshot(9001)["stints"][1],
            {
                "stint_index": 1,
                "compound": "HARD",
                "first_lap": 12,
                "last_lap": 13,
                "stint_laps": 2,
                "is_current": True,
            },
        )
        self.assertEqual(snapshot(9001)["stint_laps"], 5)
        self.assertEqual(snapshot(10001)["completed_laps"], 13)
        self.assertGreater(len(points), len(boundaries.targets(points, "continuous")))

    def test_same_wrong_first_lap_on_both_channels_is_reported_with_22_drivers(self):
        point = next(
            p
            for p in boundaries.plan(self.folder, 0)
            if p["phase"] == "confirmed_after"
        )
        actual = tyre_reference.expectations(self.folder, 0, [point])[9001, "30"][
            "expected"
        ]
        actual["stints"][1]["first_lap"] = 14
        row = {
            **point,
            "status": "ready",
            "card": "22",
            "sensor": "22",
            "rows": [actual, deepcopy(actual)],
        }
        paths = {mode: [row] for mode in REPLAY_MODES}
        findings = []
        counts = boundaries.compare(self.folder, 0, "race", [point], paths, findings)
        self.assertEqual(counts, {"current_tyres": 6})
        self.assertEqual(len(findings), 6)
        self.assertEqual({f["channel"] for f in findings}, {"sensor", "card"})
        for item in findings:
            self.assertEqual(
                (item["field"], item["expected"], item["actual"]),
                ("stints[1].first_lap", 12, 14),
            )
        paths["late"] = []
        with self.assertRaises(ValueError):
            boundaries.compare(self.folder, 0, "race", [point], paths, [])

    def test_simultaneous_confirmations_retain_both_drivers(self):
        a, b = [
            {"offset_ms": 9000, "driver": rn, "product": "current_tyres", "line": 2}
            for rn in ("30", "31")
        ]
        self.assertEqual(boundaries.targets([a, b, a], "continuous"), [a, b])
        self.assertEqual(boundaries.targets([a, b, a], "late"), [a, b, a])

    def test_best_times_follow_physical_set_and_later_correction(self):
        data = tyre_reference.reference(self.folder, 0, (11, 4, 8))

        def top(time):
            return data[str(time)]["tyre_statistics"]["attrs"]["best"]

        medium = {"MEDIUM": [["1:38.100", "30"]]}
        self.assertEqual(top(4), medium)
        self.assertEqual(
            data["4"]["current_tyres"]["attrs"]["compounds"], {"30": "MEDIUM"}
        )
        self.assertEqual(top(8), medium | {"HARD": [["1:36.000", "30"]]})
        self.assertEqual(top(11), medium | {"SOFT": [["1:36.000", "30"]]})

    def test_no_source_does_not_count_as_correct(self):
        (self.folder / "CurrentTyres.txt").unlink()
        samples = tyre_reference.reference(self.folder, 0, (60,))
        self.assertIn("gap", samples["60"]["current_tyres"])
        self.assertIn("gap", samples["60"]["tyre_statistics"])

    def test_zero_and_missing_fields_are_distinct(self):
        row = {
            "sensor": "0",
            "card": "0",
            "status": "ready",
            "details": [{"drivers": {"30": False}}, {}],
        }
        want = {"state": "0", "attrs": {"drivers": {"30": 0}}, "source": "TimingData:2"}
        findings = list(
            reference.compare_row(row, want, {"dataset": "driver_positions"})
        )
        self.assertEqual(
            [(f["channel"], f["field"]) for f in findings],
            [("sensor", "drivers.30"), ("card", "drivers")],
        )
