"""Small races independent of HA, the production models and the local archive."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.season_audit.context_reference import details, reference


class ContextReferenceTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.race = Path(directory.name)
        self.info = {
            "Name": "Race",
            "Type": "Race",
            "Key": 11353,
            "Meeting": {
                "Key": 1292,
                "Name": "Dutch Grand Prix",
                "Circuit": {"Key": 55},
            },
            "StartDate": "2026-08-23T15:00:00",
            "EndDate": "2026-08-23T17:00:00",
            "GmtOffset": "02:00:00",
        }
        self.write("SessionInfo", (0, self.info))

    def write(self, name, *rows):
        (self.race / f"{name}.txt").write_text(
            "".join(
                f"00:00:{second:02d}.000{json.dumps(row)}\n" for second, row in rows
            ),
            encoding="utf-8",
        )

    def test_suspension_stops_race_clock_but_not_three_hour_limit(self):
        self.write(
            "SessionData",
            (
                5,
                {
                    "StatusSeries": {
                        "1": {
                            "SessionStatus": "Started",
                            "Utc": "2026-08-22T13:00:00Z",
                        },
                        "2": {
                            "SessionStatus": "Started",
                            "Utc": "2026-08-23T13:00:00.500Z",
                        },
                    }
                },
            ),
            (
                40,
                {
                    "StatusSeries": [
                        {"SessionStatus": "Started", "Utc": "2026-08-23T13:00:35Z"}
                    ]
                },
            ),
        )
        self.write(
            "SessionStatus",
            (5, {"Status": "Started"}),
            (15, {"Status": "Aborted"}),
            (40, {"Status": "Started"}),
        )
        self.write(
            "Heartbeat",
            (10, {"Utc": "2026-08-23T13:00:05.800Z"}),
            (29, {"Utc": "2026-08-23T13:00:24.900Z"}),
        )
        self.write(
            "ExtrapolatedClock",
            (
                5,
                {
                    "Utc": "2026-08-23T13:00:00.500Z",
                    "Remaining": "02:00:00",
                    "Extrapolating": True,
                },
            ),
            (
                15,
                {
                    "Utc": "2026-08-23T13:00:10.500Z",
                    "Remaining": "01:59:50",
                    "Extrapolating": False,
                },
            ),
        )
        results = reference(self.race, 5000, (25, 5))
        self.assertEqual(len(results["5"]), 10)
        before, during = results["5"], results["25"]
        self.assertEqual(before["session_time_elapsed"]["state"], "0:00:05")
        self.assertEqual(before["race_time_to_three_hour_limit"]["state"], "2:59:54")
        self.assertEqual(before["current_session"]["state"], "Race")
        self.assertEqual(during["session_status"]["state"], "suspended")
        self.assertIsNone(during["current_session"]["state"])
        self.assertFalse(during["current_session"]["attrs"]["active"])
        self.assertEqual(during["current_session"]["attrs"]["session_key"], 11353)
        self.assertEqual(during["session_time_elapsed"]["state"], "0:00:10")
        self.assertEqual(during["session_time_remaining"]["state"], "1:59:50")
        self.assertEqual(during["race_time_to_three_hour_limit"]["state"], "2:59:35")
        self.assertEqual(
            during["race_time_to_three_hour_limit"]["attrs"]["race_start_utc"],
            "2026-08-23T13:00:00+00:00",
        )

    def test_measurements_keep_deltas_and_exclude_future_samples(self):
        self.write(
            "LapCount",
            (0, {"TotalLaps": 71, "CurrentLap": 1}),
            (10, {"TotalLaps": 70}),
            (15, {"CurrentLap": 2}),
        )
        self.write(
            "WeatherData",
            (0, {"AirTemp": "24.5", "TrackTemp": "37", "Rainfall": "0"}),
            (10, {"TrackTemp": "38"}),
            (15, {"AirTemp": "24.6"}),
        )
        self.write(
            "TrackStatus",
            (0, {"Status": 1}),
            (10, {"Status": "7"}),
            (15, {"Status": "5"}),
        )
        results = reference(self.race, 0, (15, 10, 9))
        self.assertEqual(results["9"]["track_status"]["state"], "CLEAR")
        self.assertEqual(results["10"]["track_status"]["state"], "VSC")
        self.assertEqual(results["15"]["track_status"]["state"], "RED")
        self.assertEqual(results["10"]["race_lap_count"]["state"], "1")
        self.assertEqual(results["10"]["race_lap_count"]["attrs"]["total_laps"], 70)
        self.assertEqual(results["15"]["race_lap_count"]["state"], "2")
        weather = results["10"]["track_weather"]
        self.assertEqual(weather["state"], "24.5")
        self.assertEqual(weather["attrs"]["track_temperature"], 38.0)
        self.assertEqual(weather["source"], "WeatherData:2")
        # A shared wrong field must remain visible even if the primary value agrees.
        public = {
            **weather["attrs"],
            "track_temperature": 37.0,
            "friendly_name": "Track weather",
        }
        self.assertNotEqual(details("track_weather", public), weather["attrs"])

    def test_sprint_uses_session_name_and_does_not_inherit_the_race_limit(self):
        self.write("SessionInfo", (0, {**self.info, "Name": "Sprint"}))
        self.write("SessionStatus", (0, {"Status": "Started"}))
        self.write(
            "RaceControlMessages",
            (
                1,
                {
                    "Messages": [
                        {
                            "Utc": "2026-08-23T12:45:00Z",
                            "Message": "RISK OF RAIN FOR THE F1 SPRINT IS 80%",
                        },
                        {
                            "Utc": "2026-08-23T12:49:00Z",
                            "Message": "LOW GRIP CONDITIONS",
                        },
                    ]
                },
            ),
        )
        self.write(
            "ExtrapolatedClock",
            (
                0,
                {
                    "Utc": "2026-08-23T13:00:00Z",
                    "Remaining": "01:00:00",
                    "Extrapolating": True,
                },
            ),
            (18, {"Utc": "2026-08-23T13:00:18Z", "Extrapolating": False}),
            (32, {"Utc": "2026-08-23T13:00:32Z", "Extrapolating": True}),
        )
        self.write(
            "Heartbeat",
            (10, {"Utc": "2026-08-23T13:00:10Z"}),
            (25, {"Utc": "2026-08-23T13:00:25Z"}),
            (40, {"Utc": "2026-08-23T13:00:40Z"}),
        )
        results = reference(self.race, 0, (10, 25, 40))
        first = results["10"]
        self.assertEqual(first["current_session"]["state"], "Sprint")
        self.assertEqual(first["session_rain_risk"]["state"], "80")
        self.assertEqual(first["straight_mode"]["state"], "low_grip")
        self.assertEqual(first["session_time_elapsed"]["state"], "0:00:10")
        self.assertEqual(first["session_time_remaining"]["state"], "0:59:50")
        self.assertIsNone(first["race_time_to_three_hour_limit"]["state"])
        self.assertEqual(
            first["race_time_to_three_hour_limit"]["status"], "unavailable"
        )
        self.assertEqual(results["25"]["session_time_elapsed"]["state"], "0:00:18")
        self.assertEqual(results["40"]["session_time_elapsed"]["state"], "0:00:26")

    def test_rain_is_a_dated_assessment_and_modes_follow_declarations(self):
        def message(utc, text):
            return {"Utc": "2026-08-23T" + utc, "Message": text}

        self.write(
            "RaceControlMessages",
            (
                1,
                {
                    "Messages": [
                        message("11:59:59", "RISK OF RAIN FOR THE F1 RACE IS 80%"),
                        message("12:20:00", "RISK OF RAIN FOR THE F1 SPRINT IS 90%"),
                    ]
                },
            ),
            (
                8,
                {
                    "Messages": {
                        "2": message("12:35:00", "RISK OF RAIN FOR THE F1 RACE IS 0%"),
                        "3": message("12:40:00", "LOW GRIP CONDITIONS"),
                    }
                },
            ),
            (
                10,
                {
                    "Messages": [
                        message("12:30:00", "RISK OF RAIN FOR THE F1 RACE IS 20%"),
                        message("12:45:00", "NORMAL GRIP CONDITIONS"),
                        message("12:46:00", "OVERTAKE ENABLED"),
                    ]
                },
            ),
        )
        results = reference(self.race, 0, (1, 8, 10))
        self.assertIsNone(results["1"]["session_rain_risk"]["state"])
        self.assertEqual(results["10"]["session_rain_risk"]["state"], "0")
        self.assertEqual(
            results["10"]["session_rain_risk"]["attrs"]["session_key"], "11353"
        )
        self.assertEqual(results["8"]["straight_mode"]["state"], "low_grip")
        self.assertEqual(results["10"]["straight_mode"]["state"], "normal_grip")
        self.assertTrue(results["10"]["straight_mode"]["attrs"]["overtake_enabled"])

    def test_no_zones_differs_from_no_declaration_or_unknown_map(self):
        self.write(
            "RaceControlMessages",
            (0, {"Messages": []}),
            (
                2,
                {
                    "Messages": [
                        {
                            "Utc": "2026-08-23T13:00:02Z",
                            "Message": "NORMAL GRIP CONDITIONS",
                        }
                    ]
                },
            ),
        )
        self.info["Meeting"].update(Key=1286, Circuit={"Key": 22})
        self.write("SessionInfo", (0, self.info))
        self.assertEqual(
            reference(self.race, 0, (0,))["0"]["straight_mode"]["state"], "disabled"
        )
        self.info["Meeting"]["Key"] = 999
        self.write("SessionInfo", (0, self.info))
        results = reference(self.race, 0, (0, 2))
        self.assertEqual(results["0"]["straight_mode"]["status"], "loading")
        self.assertIn("gap", results["2"]["straight_mode"])
        self.assertIn("gap", results["2"]["session_time_remaining"])

    def test_missing_or_unusable_context_does_not_confirm_a_value(self):
        self.write("SessionInfo", (0, {"Name": "Race"}))
        results = reference(self.race, 0, (1,))
        self.assertTrue(all("gap" in item for item in results["1"].values()))
