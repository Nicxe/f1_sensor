"""Offline controls for the raw radio -> replay -> sensor/WebSocket check."""

from copy import deepcopy
from datetime import datetime
import hashlib
from importlib.util import find_spec
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.season_quality import radio


def public(clip):
    uid = f"{clip['Utc']}|{clip['RacingNumber']}|{clip['Path']}"
    proxy = hashlib.sha256(uid.encode()).hexdigest()[:20]
    return {
        "utc": datetime.fromisoformat(clip["Utc"]).isoformat(timespec="seconds"),
        "path": clip["Path"],
        "racing_number": clip["RacingNumber"],
        "clip_url": f"/api/f1_sensor/team-radio/entry/{proxy}?authSig=secret",
    }


def view(clips):
    latest = clips[-1].raw
    attrs = {
        **public(latest),
        "raw_message": latest,
        "history": [public(c.raw) for c in reversed(clips)],
    }
    return {
        "sensor": attrs["utc"],
        "card": attrs["utc"],
        "status": "ready",
        "raw": (attrs, deepcopy(attrs)),
    }


class RadioTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.label = "2030-10-10_Test_Grand_Prix/2030-10-12_Race"
        self.folder = self.root / self.label
        self.folder.mkdir(parents=True)
        self.captures = [
            {
                "Path": f"TeamRadio/car{car}.mp3",
                "RacingNumber": car,
                "Utc": "2030-10-13T01:03:04.017Z",
            }
            for car in ("1", "3")
        ]
        self.feed = self.folder / "TeamRadio.txt"
        self.feed.write_text(
            "URL: example\n\n1.00:02:50.123"
            + json.dumps({"Captures": dict(enumerate(self.captures))})
            + "\n"
        )
        self.info = {
            "Meeting": {"Key": 234, "Name": "Test Grand Prix"},
            "Key": 345,
            "Type": "Race",
            "Name": "Race",
            "StartDate": "2030-10-12T20:00:00",
            "EndDate": "2030-10-12T22:00:00",
            "GmtOffset": "-05:00:00",
            "Path": f"2030/{self.label}/",
        }
        self.write_session(self.folder, self.info)
        self.source = radio.read_source(self.folder)

    def write_session(self, folder, info):
        (folder / "SessionInfo.txt").write_text(
            "00:00:00.000" + json.dumps(info) + "\n"
        )
        (folder / "SessionStatus.txt").write_text(
            '00:01:00.000{"Status":"Started"}\n00:40:00.000{"Status":"Finished"}\n'
        )
        (folder / "SessionData.txt").write_text(
            '00:01:00.000{"StatusSeries":[{"SessionStatus":"Started","Utc":"2030-10-12T01:00:00Z"},{"SessionStatus":"Started","Utc":"2030-10-13T01:00:00Z"}]}\n'
        )
        (folder / "ExtrapolatedClock.txt").write_text(
            '00:01:00.000{"Utc":"2030-10-13T01:00:00Z"}\n'
        )

    def test_tied_clips_dated_by_local_session_start_and_individual_utc(self):
        self.assertEqual([clip.ms for clip in self.source.clips], [244017, 244017])
        self.assertEqual(self.source.clips[0].line, 3)
        self.assertFalse(self.source.missing)
        self.feed.unlink()
        self.assertTrue(radio.read_source(self.folder).missing)
        self.feed.write_text('00:00:00.000{"Captures":[]}\n')
        self.assertFalse(radio.read_source(self.folder).missing)
        self.feed.write_text('00:00:00.000{"Captures":[{}]}\n')
        with self.assertRaisesRegex(ValueError, "TeamRadio"):
            radio.read_source(self.folder)

    def test_missing_clip_and_equal_count_substitution_are_detected(self):
        for key, wrong in (
            ("Path", "other"),
            ("RacingNumber", "4"),
            ("Utc", "2030-10-13T01:03:04.018Z"),
        ):
            with self.subTest(key=key):
                frames = deepcopy(self.captures)
                frames[0][key] = wrong
                report = radio.Report(self.label, self.source, "entry")
                report.check_index([(244017, row) for row in frames])
                self.assertEqual(report.counts["matched"], 1)
                self.assertEqual(report.findings[0]["line"], 3)
                self.assertEqual(report.findings[0]["session"], self.label)
        report = radio.Report(self.label, self.source, "entry")
        report.check_index([])
        self.assertEqual(len(report.findings), 2)
        report = radio.Report(self.label, self.source, "entry")
        report.check_index([(244117, row) for row in self.captures])
        self.assertEqual(report.counts["matched"], 0)

    def test_stale_history_or_missing_event_is_not_an_empty_public_view(self):
        report = radio.Report(self.label, self.source, "entry")
        report.observe(
            "stop",
            [],
            {
                "sensor": "unavailable",
                "card": "None",
                "status": "no_event",
                "raw": ({"history": [{"clip_url": "?authSig=secret"}]}, {}),
            },
        )
        self.assertEqual({f["channel"] for f in report.findings}, {"sensor", "card"})
        self.assertNotIn("secret", json.dumps(report.findings))

    def test_tied_clips_must_reach_each_public_channel_with_their_own_identity(self):
        for key in ("path", "racing_number", "utc", "clip_url"):
            with self.subTest(key=key):
                row = view(self.source.clips)
                row["raw"][1]["history"][1][key] = ""
                report = radio.Report(self.label, self.source, "entry")
                report.observe("delivery", self.source.clips, row)
                self.assertEqual(report.counts["sensor_matches"], 2)
                self.assertEqual(report.counts["card_matches"], 1)
                self.assertEqual([f["channel"] for f in report.findings], ["card"])

    def test_swapping_tied_clips_changes_index_even_when_all_ids_match(self):
        report = radio.Report(self.label, self.source, "entry")
        report.check_index([(244017, row) for row in reversed(self.captures)])
        self.assertEqual(report.counts["normalized"], 2)
        self.assertEqual(report.counts["matched"], 0)
        self.assertEqual(report.findings[0]["code"], "radio.index_order")

    def chronological(self, drivers=("1", "3", "4")):
        clips = [
            {
                "Path": f"TeamRadio/car{car}.mp3",
                "RacingNumber": car,
                "Utc": f"2030-10-13T01:03:{i:02}.017Z",
            }
            for i, car in enumerate(drivers)
        ]
        self.feed.write_text("00:00:00.000" + json.dumps({"Captures": clips}) + "\n")
        return radio.read_source(self.folder)

    def test_delivery_requires_all_prior_clips_in_order_on_each_channel(self):
        source = self.chronological()
        for order in ([0, 2, 1], [0, 1], [0, 1, 1], [0, 1, 2, 1]):
            with self.subTest(order=order):
                row = view(source.clips)
                for attrs in row["raw"]:
                    attrs["history"] = [attrs["history"][i] for i in order]
                report = radio.Report(self.label, source, "entry")
                report.observe("delivery", source.clips[-1:], row)
                self.assertEqual(
                    {f["channel"] for f in report.findings}, {"sensor", "card"}
                )

    def test_only_twenty_most_recent_deliveries_are_exposed_and_seek_may_restore_fewer(
        self,
    ):
        source = self.chronological([str(i) for i in range(1, 24)])
        report = radio.Report(self.label, source, "entry")
        report.observe("delivery", source.clips[-1:], view(source.clips[-20:]))
        report.observe("seek_250000", source.clips[-1:], view(source.clips[-2:]))
        self.assertEqual(report.findings, [])
        report.observe("delivery", source.clips[-1:], view(source.clips[-21:]))
        self.assertTrue(report.findings)

    def test_valid_signed_url_for_another_clip_must_fail_without_storing_the_signature(
        self,
    ):
        source = self.chronological()
        for location in ("latest", "history"):
            with self.subTest(location=location):
                row = view(source.clips)
                for attrs in row["raw"]:
                    item = attrs if location == "latest" else attrs["history"][1]
                    item["clip_url"] = attrs["history"][-1]["clip_url"]
                report = radio.Report(self.label, source, "entry")
                report.observe("delivery", source.clips[-1:], row)
                self.assertEqual(
                    {f["channel"] for f in report.findings}, {"sensor", "card"}
                )
                self.assertNotIn("secret", json.dumps(report.findings))

    def test_wrong_entry_for_an_otherwise_valid_clip_is_rejected_without_leaking_ids(
        self,
    ):
        for location in ("latest", "history"):
            with self.subTest(location=location):
                row = view(self.source.clips)
                for attrs in row["raw"]:
                    item = attrs if location == "latest" else attrs["history"][1]
                    item["clip_url"] = item["clip_url"].replace(
                        "/entry/", "/other-config-id/"
                    )
                report = radio.Report(self.label, self.source, "entry")
                report.observe("delivery", self.source.clips, row)
                self.assertEqual(
                    {f["channel"] for f in report.findings}, {"sensor", "card"}
                )
                for hidden in (
                    "other-config-id",
                    "/entry/",
                    "authSig",
                    "secret",
                    *(clip.clip_id for clip in self.source.clips),
                ):
                    self.assertNotIn(hidden, json.dumps(report.findings))

    def test_proxy_must_fetch_the_recorded_session_and_file(self):
        clip = self.source.clips[0]
        correct = f"https://livetiming.formula1.com/static/{self.info['Path']}TeamRadio/car1.mp3"
        report = radio.Report(self.label, self.source, "entry")
        report.check_media_source(self.source, clip, correct)
        self.assertEqual(report.findings, [])
        for bad in (
            correct.replace("Test", "Other"),
            correct.replace("car1", "car3"),
            correct + "?authSig=secret",
        ):
            with self.subTest(url=bad):
                report = radio.Report(self.label, self.source, "entry")
                report.check_media_source(self.source, clip, bad)
                self.assertEqual(report.findings[0]["code"], "radio.media_source")
                self.assertNotIn("secret", json.dumps(report.findings))

    @unittest.skipUnless(
        find_spec("homeassistant"), "Requires HA integration test environment"
    )
    def test_identical_repeated_capture_is_indexed_twice_but_only_visible_once(self):
        rows = [self.captures[0], self.captures[0]]
        self.feed.write_text("00:01:00.000" + json.dumps({"Captures": rows}) + "\n")
        result = radio.run(self.root, [self.label])
        self.assertEqual(result["findings"], [])
        for key in ("captures", "normalized", "matched"):
            self.assertEqual(result["counts"][key], 2)
        for key in (
            "visible_expected",
            "sensor_matches",
            "card_matches",
            "media_source_checks",
        ):
            self.assertEqual(result["counts"][key], 1)

    def test_empty_session_cannot_keep_driver_or_transcription_metadata(self):
        for key in (
            "driver_tla",
            "driver_name",
            "team_name",
            "team_color",
            "received_at",
            "transcription_error",
            "transcription_status",
            "transcription_ai_task_entity_id",
            "transcription_generated_at",
        ):
            with self.subTest(key=key):
                report = radio.Report(self.label, self.source, "entry")
                report.observe(
                    "handover",
                    [],
                    {
                        "sensor": "unavailable",
                        "card": "None",
                        "status": "ready",
                        "raw": ({key: "stale"}, {key: "stale"}),
                    },
                )
                self.assertEqual(
                    {f["channel"] for f in report.findings}, {"sensor", "card"}
                )

    def test_no_sessions_or_duplicate_probes_cannot_pass(self):
        for labels in ([], [self.label, self.label]):
            with self.assertRaises(ValueError):
                radio.run(self.root, labels)

    @unittest.skipUnless(
        find_spec("homeassistant"), "Requires HA integration test environment"
    )
    def test_delivery_never_skips_the_next_clip_within_clock_tolerance(self):
        rows = [
            {**self.captures[0], "Utc": f"2030-10-13T01:03:04.{ms:03}Z"}
            for ms in (17, 18, 20)
        ]
        self.feed.write_text("00:01:00.000" + json.dumps({"Captures": rows}) + "\n")
        result = radio.run(self.root, [self.label])
        self.assertEqual(result["findings"], [])
        self.assertEqual(result["counts"]["sensor_matches"], 3)
        self.assertEqual(result["counts"]["card_matches"], 3)

    @unittest.skipUnless(
        find_spec("homeassistant"), "Requires HA integration test environment"
    )
    def test_real_replay_and_empty_session_after_restore(self):
        other = self.label.replace("Test", "Other")
        folder = self.root / other
        folder.mkdir(parents=True)
        self.write_session(folder, {**self.info, "Key": 346, "Path": f"2030/{other}/"})
        result = radio.run(self.root, [other, self.label])
        self.assertEqual(result["findings"], [])
        self.assertEqual(set(result["per_session"]), {self.label, other})
        for name in (
            "captures",
            "normalized",
            "matched",
            "visible_expected",
            "media_source_checks",
            "sensor_matches",
            "card_matches",
        ):
            self.assertEqual(result["counts"][name], 2)
        for name in (
            "empty_sessions",
            "missing_streams",
            "restores",
            "handovers",
            "session_info_changes",
        ):
            self.assertEqual(result["counts"][name], 1)
