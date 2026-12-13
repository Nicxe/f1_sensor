"""Small archive controls for restoration and redelivery of Race Control decisions."""

from importlib.util import find_spec
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts.season_quality import restart

requires_ha = unittest.skipUnless(
    find_spec("homeassistant"), "Requires the HA test environment"
)

PENALTY = {
    "Utc": "2026-07-05T15:00:00",
    "Message": "FIA STEWARDS: 5 SECOND TIME PENALTY FOR CAR 18 (STR) - TRACK LIMITS",
}
WARNING = {
    "Utc": "2026-07-05T15:01:00",
    "Message": "BLACK AND WHITE FLAG FOR CAR 18 (STR) - TRACK LIMITS",
}


class RestartTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.folder = self.root / "2026-07-03_British_Grand_Prix" / "2026-07-05_Race"
        self.folder.mkdir(parents=True)
        self.info = self.folder / "SessionInfo.txt"
        self.info.write_text('00:00:00.000{"Key":123}\n')
        self.messages = self.folder / "RaceControlMessages.txt"
        first = json.dumps({"Messages": [PENALTY]})
        batch = json.dumps({"Messages": {"1": PENALTY, "2": WARNING}})
        self.messages.write_text(f"00:00:01.000{first}\n00:00:02.000{batch}\n")

    def test_missing_recording_or_identity_is_incomplete(self):
        with self.assertRaisesRegex(ValueError, "No recorded"):
            restart.run(self.folder)
        for data in ("", "{}", '{"Key":null}', '{"Key":"  "}'):
            with self.subTest(data=data):
                self.info.write_text("00:00:00.000" + data + "\n" if data else "")
                with self.assertRaisesRegex(ValueError, "SessionInfo"):
                    restart.run(self.root)

    def test_empty_or_malformed_race_control_cannot_pass(self):
        for data in ("", "{}", '{"Messages":[]}', '{"Messages":[{}]}'):
            with self.subTest(data=data):
                self.messages.write_text("00:00:01.000" + data + "\n" if data else "")
                with self.assertRaisesRegex(ValueError, "RaceControlMessages"):
                    restart.run(self.root)

    def test_missing_time_or_ambiguous_offence_cannot_pass(self):
        for message in (
            {"Message": PENALTY["Message"]},
            {**WARNING, "Message": "CAR 18 (STR) TRACK LIMITS - UNKNOWN SANCTION"},
        ):
            with self.subTest(message=message):
                frame = json.dumps({"Messages": [message]})
                self.messages.write_text(f"00:00:01.000{frame}\n")
                with self.assertRaisesRegex(ValueError, "RaceControlMessages:1"):
                    restart.run(self.root)

    @requires_ha
    def test_source_rows_are_checked_even_if_sensor_silently_ignores_them(self):
        from custom_components.f1_sensor.sensor import (
            F1InvestigationsSensor,
            F1TrackLimitsSensor,
        )

        with (
            patch.object(F1TrackLimitsSensor, "_process_message", return_value=False),
            patch.object(
                F1InvestigationsSensor, "_process_message", return_value=False
            ),
        ):
            result = restart.run(self.root)
        self.assertCountEqual(
            [r["code"] for r in result["findings"]],
            ["restart.admission", "restart.admission", "restart.source"],
        )
        self.assertEqual(result["counts"]["other_session"], 0)

    @requires_ha
    def test_repeated_penalty_and_separate_warning_with_real_sensors(self):
        result = restart.run(self.root)
        self.assertEqual(result["findings"], [])
        counts = result["counts"]
        self.assertEqual(counts["sessions"], 1)
        self.assertEqual(counts["messages"], 3)
        self.assertEqual(counts["track_limits"], 2)
        self.assertEqual(counts["investigations"], 1)
        self.assertEqual(counts["other_session"], 3)
        session = str(self.folder.relative_to(self.root))
        self.assertEqual(result["per_session"][session]["track_limits"], 2)

    @requires_ha
    def test_missing_restore_detected_even_when_resend_reconstructs_penalty(self):
        from custom_components.f1_sensor.sensor import F1InvestigationsSensor

        async def ignore_restore(_sensor):
            pass

        with patch.object(F1InvestigationsSensor, "_restore_from_last", ignore_restore):
            result = restart.run(self.root)
        self.assertIn("restart.restore", {r["code"] for r in result["findings"]})

    @requires_ha
    def test_numeric_zero_must_not_replace_false_during_restore(self):
        from custom_components.f1_sensor.sensor import F1TrackLimitsSensor

        restore = F1TrackLimitsSensor._restore_from_last
        view = restart._view

        async def change_type(sensor):
            await restore(sensor)
            sensor.test_restored = True

        def with_flag(sensor):
            return {
                **view(sensor),
                "nested": [
                    {"flag": 0 if getattr(sensor, "test_restored", False) else False}
                ],
            }

        with (
            patch.object(F1TrackLimitsSensor, "_restore_from_last", change_type),
            patch.object(restart, "_view", with_flag),
        ):
            result = restart.run(self.root)
        self.assertTrue(
            any(
                row["code"] == "restart.restore" and "nested" in row["fields"]
                for row in result["findings"]
            )
        )

    @requires_ha
    def test_private_receipt_loss_repeats_a_penalty(self):
        from custom_components.f1_sensor.sensor import F1InvestigationsSensor

        with patch.object(F1InvestigationsSensor, "extra_restore_state_data", None):
            result = restart.run(self.root)
        findings = result["findings"]
        self.assertTrue(
            any(
                r["code"] == "restart.redelivery"
                and r["line"] == 1
                and "penalties" in r["fields"]
                for r in findings
            )
        )

    @requires_ha
    def test_session_leak_is_not_an_ordinary_restore(self):
        from custom_components.f1_sensor.sensor import F1TrackLimitsSensor

        restore = F1TrackLimitsSensor._restore_from_last

        async def accept_previous(sensor):
            sensor.coordinator.session_key = "123"
            await restore(sensor)

        with patch.object(F1TrackLimitsSensor, "_restore_from_last", accept_previous):
            result = restart.run(self.root)
        self.assertTrue(
            any(
                r["code"] == "restart.other_session" and r["dataset"] == "track_limits"
                for r in result["findings"]
            )
        )
