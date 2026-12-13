"""Value-level controls for the offline driver and starting-grid probes."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.season_audit.grid_reference import details, reference


class DriverReferenceTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name)
        self.stream("SessionInfo", (0, {"Key": 5}))
        self.stream(
            "SessionStatus", (0, {"Status": "Inactive"}), (3, {"Status": "Started"})
        )
        self.stream(
            "DriverList",
            (
                0,
                {
                    "50": {
                        "RacingNumber": "50",
                        "Tla": "HIR",
                        "FullName": "Ryo HIRAKAWA",
                    },
                    "3": {"RacingNumber": "3", "Tla": "VER"},
                },
            ),
            (5, {"50": {"TeamName": "Haas F1 Team", "Reference": "RYOHIR01"}}),
        )
        self.stream(
            "TimingAppData",
            (1, {"Lines": {"50": {"Line": 2}, "3": {"Line": 1}}}),
            (2, {"Lines": {"50": {"GridPos": 1}, "3": {"GridPos": 1}}}),
            (4, {"Lines": {"50": {"Line": 1}}}),
        )
        self.stream(
            "TimingData",
            (1, {"Lines": {"50": {"Position": "2"}, "3": {"Position": "1"}}}),
            (4, {"Lines": {"50": {"Position": "1"}, "3": {"Position": "2"}}}),
            (5, {"Lines": {"50": {"NumberOfLaps": 1}}}),
        )
        self.stream(
            "LapCount", (1, {"CurrentLap": 1, "TotalLaps": 52}), (5, {"CurrentLap": 2})
        )

    def stream(self, name, *rows):
        (self.folder / f"{name}.txt").write_text(
            "".join(
                f"00:00:{second:02d}.000{json.dumps(data)}\n" for second, data in rows
            )
        )

    def test_driver_count_alone_misses_late_identity(self):
        data = reference(self.folder, 3000, (2, 1))
        early, late = (data[s]["driver_list"] for s in ("1", "2"))
        self.assertEqual(early["state"], late["state"])
        self.assertIsNone(early["attrs"]["drivers"]["50"]["team"])
        self.assertEqual(late["attrs"]["drivers"]["50"]["team"], "Haas F1 Team")
        self.assertEqual(late["attrs"]["drivers"]["50"]["tla"], "HIR")
        self.assertIn("DriverList:2", late["source"])
        observed = [
            {"racing_number": n, **row} for n, row in late["attrs"]["drivers"].items()
        ]
        self.assertEqual(details("driver_list", {"drivers": observed}), late["attrs"])
        next(row for row in observed if row["racing_number"] == "50")["reference"] = (
            None
        )
        self.assertNotEqual(
            details("driver_list", {"drivers": observed}), late["attrs"]
        )

    def test_grid_running_order_and_lap_are_independent(self):
        data = reference(self.folder, 3000, (2, 0))
        start, after = (data[s]["driver_positions"] for s in ("0", "2"))
        self.assertEqual((start["state"], after["state"]), ("1", "2"))
        self.assertEqual(after["attrs"]["total_laps"], 52)
        self.assertEqual(start["attrs"]["drivers"]["50"]["current_position"], "2")
        row = after["attrs"]["drivers"]["50"]
        self.assertEqual(
            (row["current_position"], row["grid_position"], row["completed_laps"]),
            ("1", "2", 1),
        )
        grid = after["card_attrs"]["starting_grid_reference"]
        self.assertEqual(grid["session_key"], "5")
        self.assertEqual(
            grid["grid"],
            [
                {"racing_number": "3", "grid_position": 1},
                {"racing_number": "50", "grid_position": 2},
            ],
        )
        self.assertNotIn(
            "starting_grid_reference", details("driver_positions", {}, channel="sensor")
        )
        self.assertNotEqual(
            details("driver_positions", {}, channel="card")["starting_grid_reference"],
            grid,
        )

    def test_replay_does_not_replace_the_current_weekend(self):
        expected = reference(self.folder, 3000, (2,))["2"]["starting_grid"]
        self.assertIsNone(expected["state"])
        self.assertEqual(expected["attrs"], details("starting_grid", {}))
        self.assertNotEqual(
            expected["attrs"],
            details("starting_grid", {"grid": [{"racing_number": "3"}]}),
        )

    def test_explicit_clears_and_unresolved_slots_do_not_leak_a_reference(self):
        self.stream(
            "TimingAppData",
            (1, {"Lines": {"50": {"GridPos": 1}, "3": {"GridPos": 1}}}),
            (4, {"Lines": {"50": {"GridPos": None}}}),
        )
        data = reference(self.folder, 3000, (0, 1))
        at_start = data["0"]["driver_positions"]
        self.assertIsNone(at_start["card_attrs"]["starting_grid_reference"])
        self.assertIsNone(at_start["attrs"]["drivers"]["50"]["grid_position"])
        self.assertEqual(
            data["1"]["driver_positions"]["attrs"]["drivers"]["3"]["grid_position"], "1"
        )
        self.assertIsNone(
            data["1"]["driver_positions"]["attrs"]["drivers"]["50"]["grid_position"]
        )

    def test_missing_position_source_is_a_gap(self):
        (self.folder / "TimingData.txt").unlink()
        at_start = reference(self.folder, 3000, (0,))["0"]
        self.assertIn("gap", at_start["driver_positions"])
        self.assertEqual(at_start["driver_list"]["state"], "2")
