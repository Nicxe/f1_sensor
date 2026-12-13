"""Small recorded-stream counterexamples without importing Home Assistant."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.season_audit.officials_reference import (
    details,
    investigation_points,
    reference,
    track_points,
)


class OfficialsReferenceTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name)
        self.stream(
            "SessionInfo",
            (0, {"StartDate": "2026-06-07T15:00:00", "GmtOffset": "02:00:00"}),
        )

    def stream(self, name, *rows):
        (self.folder / f"{name}.txt").write_text(
            "".join(
                f"00:00:{second:02d}.000{json.dumps(data)}\n" for second, data in rows
            ),
            encoding="utf-8",
        )

    def test_decision_is_for_the_later_of_two_incidents_for_car_11(self):
        # Monaco. Both outcomes total two, but a first-driver match dismisses
        # an unrelated deferred investigation.
        initial = "2026-06-07T12:22:10"
        current = "2026-06-07T13:10:09"
        self.stream(
            "RaceControlMessages",
            (
                0,
                {
                    "Messages": [
                        {"Utc": initial, "Message": "CAR 11 (PER) NOTED (14:20:23)"},
                        {
                            "Utc": "2026-06-07T12:32:11",
                            "Message": "CAR 11 (PER) WILL BE INVESTIGATED AFTER THE RACE (14:20:23)",
                        },
                        {"Utc": current, "Message": "CAR 11 (PER) NOTED (15:03:08)"},
                        {
                            "Utc": "2026-06-07T13:10:19",
                            "Message": "CAR 11 (PER) UNDER INVESTIGATION (15:03:08)",
                        },
                    ]
                },
            ),
            (
                1,
                {
                    "Messages": {
                        "4": {
                            "Utc": "2026-06-07T13:14:10",
                            "Message": "FIA STEWARDS: DRIVE THROUGH PENALTY FOR CAR 11 (PER) - FALSE START (15:03:08)",
                        }
                    }
                },
            ),
            (
                2,
                {
                    "Messages": [
                        {
                            "Utc": "2026-06-07T13:16:10",
                            "Message": "FIA STEWARDS: PENALTY SERVED - DRIVE THROUGH PENALTY FOR CAR 11 (PER)",
                        }
                    ]
                },
            ),
        )
        result = reference(self.folder, 0, (0, 1, 2))
        ruling = result["1"]["investigations"]
        self.assertEqual(ruling["state"], "2")
        self.assertEqual(
            ruling["attrs"]["active"], [["deferred", ["11"], initial, None]]
        )
        self.assertEqual(
            ruling["attrs"]["penalties"],
            [["11", "DRIVE THROUGH PENALTY", "2026-06-07T13:14:10"]],
        )
        self.assertEqual(result["2"]["investigations"]["state"], "1")
        wrong = details(
            "investigations",
            {
                "under_investigation": [{"racing_numbers": ["11"], "utc": current}],
                "penalties": [
                    {"racing_number": "11", "penalty": "DRIVE THROUGH PENALTY"}
                ],
            },
        )
        self.assertNotEqual(wrong, ruling["attrs"])

    def test_duplicate_and_out_of_session_message_in_mixed_batch(self):
        current = {
            "Utc": "2026-06-07T13:00:00",
            "Message": "TURN 4 INCIDENT INVOLVING CARS 3 (VER) AND 1 (NOR) NOTED",
        }
        resolved = {
            "Utc": "2026-06-07T13:00:01",
            "Message": "TURN 4 CARS 1 (NOR) AND 3 (VER) NO FURTHER ACTION",
        }
        old = {"Utc": "2026-06-06T15:00:00", "Message": "CAR 10 (GAS) NOTED"}
        self.stream(
            "RaceControlMessages",
            (0, {"Messages": [current]}),
            (1, {"Messages": [resolved, current, old]}),
        )
        points = reference(self.folder, 0, (1, 0))
        self.assertEqual(points["0"]["investigations"]["state"], "1")
        self.assertEqual(points["1"]["investigations"]["state"], "0")
        self.assertEqual(points["1"]["race_control"]["state"], resolved["Message"])
        self.assertEqual(
            points["1"]["race_control"]["attrs"]["utc"], "2026-06-07T13:00:01+00:00"
        )

    def rulings(self, *messages):
        self.stream(
            "RaceControlMessages",
            *(
                (
                    i,
                    {
                        "Messages": [
                            {"Utc": f"2026-06-07T13:00:{i:02d}", "Message": text}
                        ]
                    },
                )
                for i, text in enumerate(messages)
            ),
        )
        return [expected for _, _, _, expected in investigation_points(self.folder)]

    def test_two_parallel_notes_and_separate_rulings_can_disappear_before_replay_sample(
        self,
    ):
        points = self.rulings(
            "TURN 1 INCIDENT INVOLVING CAR 12 (ANT) NOTED (15:03:12)",
            "TURN 3 INCIDENT INVOLVING CAR 12 (ANT) NOTED (15:03:42)",
            "FIA STEWARDS: TURN 1 INCIDENT INVOLVING CAR 12 (ANT) NO FURTHER ACTION (15:03:12)",
            "FIA STEWARDS: TURN 3 INCIDENT INVOLVING CAR 12 (ANT) NO FURTHER ACTION (15:03:42)",
        )
        self.assertEqual([p["state"] for p in points], ["1", "2", "1", "0"])
        self.assertEqual(points[2]["source"], "RaceControlMessages:3")
        self.assertEqual(
            points[2]["attrs"]["active"],
            [["noted", ["12"], "2026-06-07T13:00:01", None]],
        )

    def test_driver_correction_and_warning_are_one_complete_case(self):
        points = self.rulings(
            "TURN 4 INCIDENT INVOLVING CAR 22 (TSU) NOTED - ESCAPE ROAD (12:41:57)",
            "UPDATE: TURN 4 INCIDENT INVOLVING CAR 23 (ALB) NOTED - ESCAPE ROAD (12:41:57)",
            "FIA STEWARDS: UPDATE: TURN 4 INCIDENT INVOLVING CAR 23 (ALB) UNDER INVESTIGATION - ESCAPE ROAD (12:41:57)",
            "FIA STEWARDS: WARNING FOR CAR 23 (ALB) - ESCAPE ROAD (12:41:57)",
        )
        self.assertEqual([p["state"] for p in points], ["1", "1", "1", "0"])
        self.assertEqual(
            points[2]["attrs"]["active"],
            [["under_investigation", ["23"], "2026-06-07T13:00:00", None]],
        )

    def test_warning_only_resolves_the_matching_case(self):
        points = self.rulings(
            "INCIDENT INVOLVING CARS 55 (SAI) AND 77 (BOT) NOTED - STARTING PROCEDURE (12:02:45)",
            "INCIDENT INVOLVING CAR 23 (ALB) NOTED - STARTING PROCEDURE (12:02:45)",
            "FIA STEWARDS: WARNING FOR CAR 55 (SAI) - SPEEDING (12:02:45)",
            "FIA STEWARDS: WARNING FOR CAR 55 (SAI) - STARTING PROCEDURE (12:02:45)",
        )
        self.assertEqual([p["state"] for p in points], ["1", "2", "2", "1"])
        self.assertEqual(points[-1]["attrs"]["active"][0][1], ["23"])

    def test_corrected_time_and_additional_driver_keep_the_first_note(self):
        points = self.rulings(
            "TURN 17 INCIDENT INVOLVING CAR 10 (GAS) NOTED (15:03:43)",
            "UPDATE TURN 17 INCIDENT INVOLVING CAR 10 (GAS) NOTED (15:04:43)",
            "FIA STEWARDS: TURN 17 INCIDENT INVOLVING CAR 10 (GAS) UNDER INVESTIGATION (15:04:43)",
            "FIA STEWARDS: UPDATE: TURN 17 INCIDENT INVOLVING CARS 30 (LAW) AND 10 (GAS) UNDER INVESTIGATION",
            "FIA STEWARDS: TURN 17 INCIDENT INVOLVING CARS 30 (LAW) AND 10 (GAS) WILL BE INVESTIGATED AFTER THE RACE",
        )
        self.assertEqual([p["state"] for p in points], ["1"] * 5)
        self.assertEqual(
            points[-1]["attrs"]["active"],
            [["deferred", ["10", "30"], "2026-06-07T13:00:00", None]],
        )

    def test_update_can_remove_a_driver_at_same_turn_and_time(self):
        points = self.rulings(
            "TURN 13 INCIDENT INVOLVING CARS 11 (PER) AND 14 (ALO) NOTED (16:03:41)",
            "UPDATE: TURN 13 INCIDENT INVOLVING CAR 11 (PER) NOTED - FAILING TO FOLLOW RACE DIRECTORS INSTRUCTIONS (16:03:41)",
            "FIA STEWARDS: TURN 13 INCIDENT INVOLVING CAR 11 (PER) WILL BE INVESTIGATED AFTER THE SESSION (16:03:41)",
        )
        self.assertEqual(
            points[1]["attrs"]["active"],
            [["noted", ["11"], "2026-06-07T13:00:00", None]],
        )
        self.assertEqual(
            points[2]["attrs"]["active"],
            [["deferred", ["11"], "2026-06-07T13:00:00", None]],
        )

    def test_identical_notes_at_separate_times_are_distinct(self):
        note = "TURN 6 INCIDENT INVOLVING CARS 10 (GAS) AND 3 (VER) NOTED"
        closed = "FIA STEWARDS: TURN 6 INCIDENT INVOLVING CARS 10 (GAS) AND 3 (VER) NO FURTHER ACTION"
        points = self.rulings(note, note, closed, closed)
        self.assertEqual([p["state"] for p in points], ["1", "2", "1", "0"])

    def test_distinct_penalty_receipts_and_unresolvable_service(self):
        first = "5 SECOND TIME PENALTY FOR CAR 18 (STR) - TRACK LIMITS"
        second = first + " (5TH OFFENCE)"
        prefix = "FIA STEWARDS: "
        receipt = prefix + "PENALTY SERVED - "
        points = self.rulings(
            prefix + first, prefix + second, receipt + first, receipt + second
        )
        self.assertEqual([p["state"] for p in points], ["1", "2", "1", "0"])
        ambiguous = self.rulings(
            prefix + first,
            prefix + second,
            receipt + "5 SECOND TIME PENALTY FOR CAR 18 (STR)",
        )
        self.assertIn("gap", ambiguous[-1])

    def test_next_lap_must_link_to_an_unused_violation_even_when_out_of_order(self):
        self.rulings(
            "CAR 87 (BEA) TIME 1:39.035 DELETED - TRACK LIMITS AT TURN 20 LAP 9 12:47:41",
            "CAR 87 (BEA) TIME 1:37.591 DELETED - TRACK LIMITS AT TURN 20 LAP 12 13:05:41",
            "CAR BEA TIME 2:48.049 DELETED - TRACK LIMITS AT TURN 20 (NEXT LAP)",
            "CAR 87 (BEA) LAP DELETED - TRACK LIMITS AT TURN 20 (NEXT LAP PIT) 12:47:41",
            "CAR 87 (BEA) LAP DELETED - TRACK LIMITS AT TURN 20 (NEXT LAP PIT)",
        )
        points = [p for _, _, _, p in track_points(self.folder)]
        self.assertEqual(points[2]["primary_line"], 2)
        self.assertEqual(points[3]["primary_line"], 1)
        self.assertEqual(points[3]["state"], "2")
        self.assertIn("gap", points[4])

    def test_next_lap_with_wrong_time_or_driver_has_no_matching_primary(self):
        self.rulings(
            "CAR 87 (BEA) TIME 1:39.035 DELETED - TRACK LIMITS AT TURN 20 LAP 9 12:47:41",
            "CAR 87 (BEA) LAP DELETED - TRACK LIMITS AT TURN 20 (NEXT LAP PIT) 12:48:41",
            "CAR 27 (HUL) LAP DELETED - TRACK LIMITS AT TURN 20 (NEXT LAP PIT)",
            "CAR 87 (BEA) LAP DELETED - TRACK LIMITS AT TURN 19 (NEXT LAP PIT)",
        )
        points = [p for _, _, _, p in track_points(self.folder)]
        self.assertTrue(all("gap" in p for p in points[1:]))

    def test_same_lap_different_places_and_two_penalties_for_one_driver(self):
        penalty = "5 SECOND TIME PENALTY FOR CAR 18 (STR) - TRACK LIMITS"
        self.rulings(
            "CAR 18 (STR) TIME 1:17.977 DELETED - TRACK LIMITS AT PIT ENTRY LAP 22 12:32:14",
            "CAR 18 (STR) TIME 1:17.977 DELETED - TRACK LIMITS AT TURN 14 LAP 22 12:32:12",
            "BLACK AND WHITE FLAG FOR CAR 18 (STR) - TRACK LIMITS",
            "FIA STEWARDS: " + penalty,
            "FIA STEWARDS: " + penalty + " (5TH OFFENCE)",
            "FIA STEWARDS: PENALTY SERVED - " + penalty,
        )
        points = [p for _, _, _, p in track_points(self.folder)]
        self.assertEqual(points[0]["attrs"]["violations"][0][2:4], [22, None])
        self.assertEqual(points[1]["attrs"]["violations"][1][2:4], [22, 14])
        self.assertEqual(points[-1]["state"], "3")
        self.assertEqual(points[-1]["attrs"]["total_penalties"], 1)
        self.assertEqual(len(points[-1]["attrs"]["violations"]), 5)
        self.assertEqual(points[-2]["attrs"], points[-1]["attrs"])

    def test_empty_lap_and_partial_correction_preserve_stop_identity(self):
        slip = {
            "Timestamp": "2026-03-08T04:20:01Z",
            "PitStop": {
                "RacingNumber": "43",
                "Lap": "",
                "PitLaneTime": "27.733",
                "PitStopTime": "12.5",
            },
        }
        corrected = {"Timestamp": slip["Timestamp"], "PitStop": {"Lap": "17"}}
        self.stream("TimingData", (0, {}))
        self.stream(
            "PitStopSeries",
            (0, {"PitTimes": {"43": [slip]}}),
            (1, {"PitTimes": {"43": [corrected]}}),
        )
        result = reference(self.folder, 0, (0, 1))
        self.assertEqual(
            result["0"]["pitstops"]["attrs"]["stops"], {"43": [[None, 12.5, 27.733]]}
        )
        self.assertEqual(
            result["1"]["pitstops"]["attrs"]["stops"], {"43": [[17, 12.5, 27.733]]}
        )

    def test_pending_stop_then_detailed_slip_and_duplicate(self):
        self.stream("TimingData", (0, {"Lines": {"23": {"NumberOfPitStops": 1}}}))
        slip = {
            "Timestamp": "2026-06-07T13:05:11Z",
            "PitStop": {
                "RacingNumber": "23",
                "Lap": "2",
                "PitStopTime": "3.1",
                "PitLaneTime": "24.511",
            },
        }
        self.stream(
            "PitStopSeries",
            (1, {"PitTimes": {"23": [slip]}}),
            (2, {"PitTimes": {"23": {"0": slip}}}),
        )
        result = reference(self.folder, 0, (0, 2))
        self.assertEqual(
            result["0"]["pitstops"]["attrs"], {"counts": {"23": 1}, "stops": {}}
        )
        self.assertEqual(
            result["2"]["pitstops"]["attrs"],
            {"counts": {"23": 1}, "stops": {"23": [[2, 3.1, 24.511]]}},
        )
        self.assertEqual(result["2"]["pitstops"]["state"], "1")

    def test_prediction_updates_retain_partial_rows_and_other_group(self):
        self.stream("DriverList", (0, {"27": {"Tla": "HUL"}, "44": {"Tla": "HAM"}}))
        self.stream(
            "ChampionshipPrediction",
            (
                0,
                {
                    "Drivers": {
                        "27": {"PredictedPosition": 1, "PredictedPoints": 30},
                        "44": {"PredictedPosition": 2, "PredictedPoints": 28},
                    },
                    "Teams": {
                        "Ferrari": {
                            "TeamName": "Ferrari",
                            "PredictedPosition": 1,
                            "PredictedPoints": 30,
                        }
                    },
                },
            ),
            (1, {"Drivers": {"44": {"PredictedPosition": 1, "PredictedPoints": 31}}}),
            (2, {"Drivers": {"27": {"PredictedPosition": 2}}}),
        )
        result = reference(self.folder, 0, (0, 1, 2))
        self.assertEqual(result["0"]["championship_prediction_drivers"]["state"], "HUL")
        self.assertIn("gap", result["1"]["championship_prediction_drivers"])
        latest = result["2"]["championship_prediction_drivers"]
        self.assertEqual(latest["state"], "HAM")
        self.assertEqual(latest["attrs"]["standings"], {"27": [2, 30], "44": [1, 31]})
        self.assertEqual(
            result["2"]["championship_prediction_teams"],
            result["0"]["championship_prediction_teams"],
        )

    def test_missing_radio_and_empty_prefix_are_different(self):
        self.assertIn("gap", reference(self.folder, 0, (0,))["0"]["team_radio"])
        self.stream(
            "TeamRadio",
            (
                2,
                {
                    "Captures": {
                        "2": {
                            "Utc": "2026-06-07T15:00:00.900+02:00",
                            "RacingNumber": "23",
                        }
                    }
                },
            ),
        )
        result = reference(self.folder, 1000, (0, 1))
        self.assertIsNone(result["0"]["team_radio"]["state"])
        self.assertEqual(
            result["1"]["team_radio"]["state"], "2026-06-07T13:00:00+00:00"
        )
        self.assertEqual(
            result["1"]["team_radio"]["attrs"],
            details("team_radio", {"racing_number": "23", "clip_url": "excluded"}),
        )
