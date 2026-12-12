"""Small offline controls for the season audit. No HA or recordings required."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.season_audit.__main__ import compare_replay
from scripts.season_audit.archive import inventory, records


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
                "late": {"120": {"track_weather": {**row, **changes}}},
            }
        )

    def test_zero_is_valid_and_loading_is_reported(self):
        self.assertEqual(self.compare(), ({}, {"connected": 1, "late": 1}))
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
            compare_replay({"connected": {"120": {}}, "late": {"120": {}}})
