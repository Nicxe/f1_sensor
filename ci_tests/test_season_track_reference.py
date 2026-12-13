"""Public Track Limits must identify the reported driver and infringement."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.season_audit.track_reference import boundary_points, details, reference


class TrackReferenceTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name)
        (self.folder / "SessionInfo.txt").write_text(
            '00:00:00.000{"StartDate":"2026-05-23T12:00:00","GmtOffset":"-04:00:00"}\n'
        )
        self.feed = self.folder / "RaceControlMessages.txt"

    def record(self, *rows):
        self.feed.write_text(
            "".join(
                f"00:00:{second:06.3f}" + json.dumps({"Messages": messages}) + "\n"
                for second, messages in rows
            )
        )

    def read(self, *seconds):
        return [
            row["track_limits"]
            for row in reference(self.folder, 5000, seconds).values()
        ]

    def test_driver_lap_and_place_are_independent_of_report_lap_and_time(self):
        pit = {
            "Utc": "2026-05-23T16:34:49",
            "Lap": 23,
            "Message": "CAR 18 (STR) TIME 1:17.977 DELETED - TRACK LIMITS AT PIT ENTRY LAP 22 12:32:14",
        }
        turn = {
            "Utc": "2026-05-23T16:36:28",
            "Lap": 23,
            "Message": "CAR 18 (STR) TIME 1:17.977 DELETED - TRACK LIMITS AT TURN 14 LAP 22 12:32:12",
        }
        self.record(
            (0, [{"Utc": "2026-05-23T15:52:00", "Message": "GREEN LIGHT"}]),
            (6.321, {"0": pit}),
            (7, [pit]),
            (10, [turn]),
        )
        both, before, at = self.read(5, 1.320, 1.321)
        self.assertEqual([x["state"] for x in (before, at, both)], ["0", "1", "2"])
        self.assertEqual(at["source"], "RaceControlMessages:2")
        driver = both["attrs"]["by_driver"]["STR"]
        self.assertEqual(driver["racing_number"], "18")
        self.assertEqual(
            [(v["lap"], v["turn"]) for v in driver["violations"]],
            [(22, None), (22, 14)],
        )
        # A wrong driver must fail even when both public channels share the count.
        attrs = {**both["attrs"], "by_driver": {"ALO": driver}}
        self.assertNotEqual(details("track_limits", attrs), both["attrs"])
        points = boundary_points(self.folder, 5000, until_ms=5000)
        self.assertEqual(
            [p["offset_ms"] for p in points], [1320, 1321, 2321, 4999, 5000]
        )
        self.assertEqual(points[1]["driver"], "18")
        self.assertEqual(points[1]["line"], 2)
        self.assertEqual(points[1]["phase"], "time_deleted")

    def test_consequences_of_one_incident_do_not_duplicate_the_count(self):
        def message(second, text):
            return {"Utc": f"2026-05-23T16:30:{second:02d}", "Lap": 71, "Message": text}

        deletion = "CAR 31 (OCO) TIME 1:17.875 DELETED - TRACK LIMITS AT TURN 10 LAP 64"
        following = (
            "CAR 31 (OCO) TIME 1:16.050 DELETED - TRACK LIMITS AT TURN 10 (NEXT LAP)"
        )
        warning = "BLACK AND WHITE FLAG FOR CAR 31 (OCO) - TRACK LIMITS"
        penalty = "5 SECOND TIME PENALTY FOR CAR 31 (OCO) - TRACK LIMITS"
        self.record(
            (5, [message(1, deletion), message(2, following)]),
            (7, [message(3, warning), message(4, warning)]),
            (8, [message(5, "FIA STEWARDS: " + penalty)]),
            (10, [message(6, "FIA STEWARDS: PENALTY SERVED - " + penalty)]),
        )
        one, all_events = self.read(0, 5)
        self.assertEqual(one["state"], "1")
        self.assertEqual(all_events["state"], "2")
        attrs = all_events["attrs"]
        self.assertEqual(attrs["total_deletions"], 1)
        self.assertEqual(attrs["total_warnings"], 1)
        self.assertEqual(attrs["total_penalties"], 1)
        driver = attrs["by_driver"]["OCO"]
        self.assertEqual(driver["penalty"], "5 SECOND TIME PENALTY")
        self.assertEqual([v["lap"] for v in driver["violations"]], [64, 71, 71, 71])
        self.assertEqual(driver["violations"][0]["turn"], 10)

    def test_missing_stale_and_unreadable_evidence_cannot_certify_zero(self):
        self.record(
            (0, []),
            (6, [{"Utc": "2026-05-22T16:34:49", "Message": "TRACK LIMITS"}]),
            (7, [{"Utc": "2026-05-23T16:34:49", "Message": "TRACK LIMITS UNKNOWN"}]),
        )
        for result in self.read(0, 1, 2):
            self.assertIn("gap", result)
