"""Portable controls for the offline flag probes."""

from datetime import UTC, datetime
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from scripts.season_quality.marshal_flags import _inputs, _scan, run


class MarshalAuditTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / "2026-10-30_Test_Grand_Prix" / "Race"
        self.folder.mkdir(parents=True)
        rows = {
            "SessionInfo": {
                "Name": "Race",
                "Key": 5,
                "StartDate": "2026-11-01T14:00:00",
                "GmtOffset": "-06:00:00",
            },
            "SessionStatus": {"Status": "Started"},
            "SessionData": {
                "StatusSeries": [
                    {"SessionStatus": "Started", "Utc": "2026-11-01T04:30:00Z"},
                    {"SessionStatus": "Started", "Utc": "2026-11-01T04:30:00Z"},
                    {"SessionStatus": "Started", "Utc": "2026-11-01T19:30:00.417Z"},
                ]
            },
            "TrackStatus": {"Status": "2"},
            "RaceControlMessages": {
                "Messages": {
                    "1": {
                        "Scope": "Sector",
                        "Sector": 12,
                        "Flag": "YELLOW",
                        "Utc": "2026-11-01T20:01:00",
                    }
                }
            },
        }
        for feed, row in rows.items():
            path = self.folder / f"legacy_{feed}.txt"
            previous = {
                "SessionStatus": '00:01:00.111{"Status":"Started"}\n',
                "TrackStatus": '00:01:03.111{"Status":"1"}\n',
            }.get(feed, "")
            timestamp = "1.02:03:04.600" if feed == "SessionData" else "1.02:03:04.567"
            path.write_text(previous + timestamp + json.dumps(row), encoding="utf-8")

    def test_early_start_on_local_date_and_equal_timestamp_order(self):
        key, start_ms, start, frames = _inputs(self.folder)
        self.assertEqual(key, "5")
        self.assertEqual(start_ms, 93784567)
        self.assertEqual(start, datetime(2026, 11, 1, 19, 30, tzinfo=UTC))
        self.assertEqual(
            [(ms, feed) for ms, feed, _ in frames],
            [
                (60111, "SessionStatus"),
                (63111, "TrackStatus"),
                (93784567, "SessionInfo"),
                (93784567, "SessionStatus"),
                (93784567, "TrackStatus"),
                (93784567, "RaceControlMessages"),
            ],
        )

    def test_unmatched_start_positions_are_incomplete_evidence(self):
        (self.folder / "legacy_SessionStatus.txt").write_text(
            '00:01:00.111{"Status":"Started"}', encoding="utf-8"
        )
        with self.assertRaisesRegex(ValueError, "start counts disagree"):
            _inputs(self.folder)

    def test_previous_day_clear_is_unknown(self):
        model = Mock()
        model.return_value.snapshot.flags = ()
        model.return_value.snapshot.status = "unknown"

        def premature_clear(feed, row, *, position_ms):
            if feed == "TrackStatus" and row["Status"] == "1":
                model.return_value.snapshot.status = "clear"

        model.return_value.observe.side_effect = premature_clear
        with self.assertRaisesRegex(AssertionError, "63111 ms: expected unknown"):
            _scan(self.folder, model)

    def test_consistently_empty_model_cannot_pass_by_matching_itself(self):
        model = Mock()
        model.return_value.snapshot.flags = ()
        model.return_value.snapshot.status = "unknown"
        with self.assertRaisesRegex(AssertionError, "expected .*12: 'YELLOW'"):
            _scan(self.folder, model)

    def test_delayed_track_reports_cannot_prove_clear(self):
        model = Mock()
        model.return_value.snapshot.flags = ()

        def clears_everything(feed, row, *, position_ms):
            if feed == "RaceControlMessages":
                model.return_value.snapshot.status = "clear"

        model.return_value.observe.side_effect = clears_everything
        for flag, expected in (("CLEAR", "active .*6: 'YELLOW'"), ("RED", "unknown")):
            with self.subTest(flag=flag):
                reports = [
                    {
                        "Scope": "Sector",
                        "Sector": 8,
                        "Flag": "YELLOW",
                        "Utc": "2026-11-01T20:01:00",
                    },
                    {
                        "Scope": "Sector",
                        "Sector": 6,
                        "Flag": "YELLOW",
                        "Utc": "2026-11-01T20:01:02Z",
                    },
                    {"Scope": "Track", "Flag": flag, "Utc": "2026-11-01T20:01:01"},
                ]
                (self.folder / "legacy_RaceControlMessages.txt").write_text(
                    "1.02:03:04.567" + json.dumps({"Messages": reports}),
                    encoding="utf-8",
                )
                model.return_value.snapshot.status = "unknown"
                with self.assertRaisesRegex(AssertionError, f"expected {expected}"):
                    _scan(self.folder, model)

    def test_missing_stream_and_incomplete_weekend_are_input_errors(self):
        (self.folder / "legacy_TrackStatus.txt").unlink()
        report = run(self.root, Mock())
        self.assertIn(self.folder.parent.name, report["errors"])
        self.assertIn(
            "TrackStatus",
            report["errors"][self.folder.relative_to(self.root).as_posix()],
        )
        self.assertFalse(report["findings"])
