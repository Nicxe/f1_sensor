"""Small offline controls for the season audit. No HA or recordings required."""

from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.season_audit.__main__ import compare_replay
from scripts.season_audit.archive import inventory, race_start_ms, records


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.meeting = self.root / "2026-10-09_Singapore_Grand_Prix"
        self.race = self.meeting / "2026-10-11_Race"
        self.race.mkdir(parents=True)

    def test_inventory_excludes_testing_and_reports_missing_or_empty_inputs(self):
        (self.root / "2026-02-11_Pre-Season_Testing" / "2026-02-11_Race").mkdir(
            parents=True
        )
        quali = self.meeting / "2026-10-09_Sprint_Qualifying"
        quali.mkdir()
        (self.race / "TimingData.txt").write_text("URL: source\n\n")
        (self.race / "SessionStatus.txt").write_text(
            '00:00:01.123{"Status":"Started"}\n'
        )
        result = inventory(self.root, 2026)
        self.assertEqual(result["by_type"], {"Race": 1, "Sprint_Qualifying": 1})
        missing = result["missing_streams"]
        race = missing[str(self.race.relative_to(self.root))]
        self.assertIn("TimingData", race)
        self.assertNotIn("SessionStatus", race)
        self.assertIn("LapCount", race)
        self.assertNotIn("LapCount", missing[str(quali.relative_to(self.root))])

    def test_wrong_year_and_empty_archive_cannot_pass(self):
        with self.assertRaisesRegex(ValueError, "Expected 2025"):
            inventory(self.root, 2025)
        with self.assertRaisesRegex(ValueError, "No recorded"):
            inventory(self.race, 2026)

    def test_line_reference_and_multi_day_offset(self):
        (self.race / "TimingData.txt").write_text(
            '\ufeffURL: source\n\n00:00:00.001{}\n1.01:02:03.004{"Position":5}\n',
            encoding="utf-8",
        )
        self.assertEqual(
            list(records(self.race, "TimingData", ('"Position"',))),
            [(90123004, 4, "1.01:02:03.004", {"Position": 5})],
        )

    def test_previous_day_start_and_red_flag_restart_are_not_the_race_start(self):
        (self.race / "SessionStatus.txt").write_text(
            '00:01:00.000{"Status":"Started"}\n'
            '1.00:02:00.000{"Status":"Started"}\n'
            '1.00:32:00.000{"Status":"Started"}\n'
        )
        (self.race / "SessionData.txt").write_text(
            '00:01:00.000{"StatusSeries":{"1":{"SessionStatus":"Started","Utc":"2026-10-10T12:00:00Z"}}}\n'
            '1.00:02:00.000{"StatusSeries":[{"SessionStatus":"Started","Utc":"2026-10-10T12:00:00Z"},'
            '{"SessionStatus":"Started","Utc":"2026-10-11T12:01:00Z"}]}\n'
        )
        self.assertEqual(
            race_start_ms(
                self.race, datetime.fromisoformat("2026-10-11T20:00:00+08:00")
            ),
            86520000,
        )

    def test_bad_line_points_to_source(self):
        (self.race / "TimingData.txt").write_text("URL: source\n\nbroken\n")
        with self.assertRaisesRegex(ValueError, "TimingData.txt:3"):
            list(records(self.race, "TimingData"))


class SubscriptionTests(unittest.TestCase):
    def compare(self, **changes):
        row = {
            "status": "ready",
            "card": "0",
            "sensor": "0",
            "air_temperature": [0, 0],
            "track_temperature": [1, 1],
        }
        return compare_replay(
            {
                "connected": {"120": {"track_weather": row}},
                "continuous": {"120": {"track_weather": row}},
                "late": {"120": {"track_weather": {**row, **changes}}},
            }
        )

    def test_zero_is_valid_and_loading_is_reported(self):
        self.assertEqual(
            self.compare(), ({}, {"connected": 1, "late": 1, "continuous": 1})
        )
        self.assertEqual(
            self.compare(status="loading", card="None")[0],
            {"late_vs_sensor.track_weather": 1},
        )

    def test_attribute_only_mismatch(self):
        self.assertEqual(
            self.compare(track_temperature=[1, 2])[0],
            {"late_vs_sensor.track_temperature": 1},
        )

    def test_absence_on_either_side_is_visible(self):
        self.assertEqual(
            self.compare(sensor="unknown")[0], {"availability_changed.track_weather": 1}
        )
        with self.assertRaisesRegex(ValueError, "No comparable"):
            compare_replay(
                {key: {"120": {}} for key in ("connected", "late", "continuous")}
            )

    def test_seek_can_agree_with_late_card_and_still_lose_driver_values(self):
        def sample(position, best, card_best):
            return {
                "60": {
                    "driver_positions": {
                        "sensor": "22",
                        "card": "22",
                        "status": "ready",
                        "grid_position": [{"1": position}, {"1": position}],
                        "best_sectors": [
                            {"1": [best, None, None]},
                            {"1": [card_best, None, None]},
                        ],
                    }
                }
            }

        problems, _ = compare_replay(
            {
                "connected": sample(1, None, None),
                "late": sample(1, None, 25.0),
                "continuous": sample(5, 24.0, 24.0),
            }
        )
        self.assertEqual(
            problems,
            {
                "continuous_vs_seek.grid_position": 1,
                "continuous_vs_seek.best_sectors": 1,
                "late_vs_sensor.best_sectors": 1,
            },
        )

    def test_missing_time_or_product_is_an_incomplete_scan(self):
        point = {"60": {"pitstops": {"sensor": "0", "card": "0", "status": "ready"}}}
        for continuous in ({"120": point["60"]}, {"60": {}}):
            with self.subTest(continuous=continuous), self.assertRaises(ValueError):
                compare_replay(
                    {"connected": point, "late": point, "continuous": continuous}
                )

    def test_seek_unavailable_while_playback_shows_zero(self):
        def point(value):
            return {
                "60": {"pitstops": {"sensor": value, "card": "0", "status": "ready"}}
            }

        issues, _ = compare_replay(
            {
                "connected": point("unavailable"),
                "late": point("unavailable"),
                "continuous": point("0"),
            }
        )
        self.assertEqual(issues, {"continuous_vs_seek_availability.pitstops": 1})

    def test_equal_display_with_a_different_clock_anchor(self):
        def sample(start):
            return {
                "120": {
                    "race_time_to_three_hour_limit": {
                        "sensor": "2:57:59",
                        "card": "2:57:59",
                        "status": "ready",
                        "race_start_utc": [start, start],
                        "race_three_hour_cap_utc": [None, None],
                    }
                }
            }

        issues, _ = compare_replay(
            {
                "connected": sample("12:03:38"),
                "late": sample("12:03:38"),
                "continuous": sample("12:03:39"),
            }
        )
        self.assertEqual(issues, {"continuous_vs_seek.race_start_utc": 1})
