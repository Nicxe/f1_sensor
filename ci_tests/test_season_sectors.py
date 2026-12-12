"""Small independent controls for interpreting the recorded sector bests."""

import unittest

from scripts.season_audit.sectors import SectorEvidence, sector_check


class SectorEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.data = SectorEvidence()
        self.lap(1)
        self.deletion = "CAR 30 (LAW) TIME 1:30.000 DELETED - TRACK LIMITS LAP 1"

    def lap(self, number, first="30.000", last="30.000", total="1:30.000"):
        self.data.timing({"Sectors": [{"Value": first}, {"Value": "30.000"}]}, 4, "1")
        self.data.timing(
            {
                "Sectors": {"2": {"Value": last}},
                "NumberOfLaps": number,
                "LastLapTime": {"Value": total},
            },
            5,
            "1",
        )

    def control(self, text):
        self.data.notice(text, 9)

    def test_driver_lap_overrides_leader_lap_and_can_be_reinstated_by_time(self):
        self.control(self.deletion)
        proof = self.data.compare(2, "30.000", None)
        self.assertEqual(proof["reason"], "deleted_lap_and_time")
        self.assertEqual((proof["source_lap"], proof["control_line"]), (1, 9))
        self.control("CAR 30 (LAW) TIME 1:30.000 WILL BE REINSTATED")
        self.assertEqual(self.data.compare(2, "30.000", None)["reason"], "unresolved")

    def test_time_only_requires_a_unique_lap_even_when_splits_differ(self):
        self.control("CAR 30 (LAW) TIME 1:30.000 DELETED - DOUBLE YELLOW")
        self.assertEqual(self.data.compare(0, "30.000", None)["reason"], "deleted_time")
        self.lap(2, "31.000", "29.000")
        self.assertEqual(self.data.compare(0, "30.000", None)["reason"], "unresolved")

    def test_inconsistent_lap_or_time_does_not_explain_a_difference(self):
        for text in (
            self.deletion.replace("LAP 1", "LAP 2"),
            self.deletion.replace("1:30", "1:31"),
        ):
            self.control(text)
        self.assertEqual(self.data.compare(1, "30.000", None)["reason"], "unresolved")

    def test_pit_lap_needs_pit_evidence_and_does_not_erase_a_valid_equal_time(self):
        self.data.timing(
            {"Sectors": [{"Value": "31.000"}, {"Value": "30.000"}]}, 8, "1"
        )
        self.control("CAR 30 (LAW) LAP DELETED - TRACK LIMITS LAP 2")
        self.assertEqual(self.data.compare(0, "31.000", None)["reason"], "unresolved")
        self.data.timing({"InPit": True}, 10, "1")
        self.assertEqual(
            self.data.compare(0, "31.000", None)["reason"], "deleted_pit_lap"
        )
        self.assertEqual(self.data.compare(1, "30.000", None)["reason"], "unresolved")

    def test_no_sector_in_the_recording_is_a_gap(self):
        self.assertEqual(self.data.compare(0, "28.000", None)["reason"], "source_gap")

    def test_a_faster_valid_replacement_must_be_visible_even_after_a_deletion(self):
        self.control(self.deletion)
        self.lap(2, "31.000", total="1:31.000")
        proof = self.data.compare(0, "30.000", "32.000")
        self.assertEqual(proof["faster_candidate"]["lap"], 2)
        self.assertNotIn("faster_candidate", self.data.compare(0, "30.000", "31.000"))

    def test_incomplete_or_inconsistent_splits_cannot_prove_a_deletion(self):
        self.lap(2, "32.000", total="1:35.000")
        self.control("CAR 30 (LAW) TIME 1:35.000 DELETED - LAP 2")
        self.assertEqual(self.data.compare(0, "32.000", None)["reason"], "unresolved")

    def test_pit_exit_clear_resets_display_but_keeps_historical_evidence(self):
        self.data.timing({"Sectors": [{"Value": "31.000"}]}, 6, "1")
        self.data.timing({"InPit": True}, 7, "1")
        self.data.timing(
            {"InPit": False, "NumberOfLaps": 2, "Sectors": [{"Value": ""}]}, 8, "1"
        )
        self.control("CAR 30 (LAW) LAP DELETED - TRACK LIMITS LAP 2")
        self.assertEqual(
            sector_check(self.data, 0, "31.000", "30.000")[1]["reason"],
            "deleted_pit_lap",
        )

    def test_agreement_with_stats_can_hide_a_deleted_best(self):
        self.control(self.deletion)
        self.assertEqual(
            sector_check(self.data, 0, "30.000", "30.000")[0], "retained_deleted_sector"
        )
        self.assertIsNone(sector_check(self.data, 0, "30.000", None)[0])
        self.assertEqual(
            sector_check(self.data, 0, "27.000", None)[0], "sector_source_gap"
        )

    def test_unobserved_replacement_cannot_be_accepted(self):
        self.control(self.deletion)
        self.lap(2, "31.000", total="1:31.000")
        self.assertEqual(
            sector_check(self.data, 0, "30.000", "29.000")[0], "replacement_source_gap"
        )

    def test_notice_without_time_or_pit_evidence_keeps_a_possible_alternative(self):
        self.control(self.deletion)
        self.lap(2, "31.000", total="1:31.000")
        self.control("CAR 30 (LAW) LAP DELETED - LAP 2")
        self.assertEqual(
            sector_check(self.data, 0, "30.000", None)[0], "faster_complete_sector"
        )

    def test_reinstatement_restores_a_replacement_candidate(self):
        self.control(self.deletion)
        self.lap(2, "31.000", total="1:31.000")
        self.data.timing({"LastLapTime": {"Deleted": True}}, 10, "1")
        self.control("CAR 30 (LAW) TIME 1:31.000 DELETED - LAP 2")
        self.assertIsNone(sector_check(self.data, 0, "30.000", None)[0])
        self.control("CAR 30 (LAW) TIME 1:31.000 WILL BE REINSTATED")
        self.data.timing({"LastLapTime": {"Deleted": False}}, 12, "1")
        self.assertEqual(
            sector_check(self.data, 0, "30.000", None)[0], "faster_complete_sector"
        )

    def test_notice_from_before_the_first_lap_cannot_cancel_a_future_time(self):
        self.data = SectorEvidence()
        self.control("CAR 30 (LAW) TIME 1:30.000 DELETED - DOUBLE YELLOW")
        self.lap(1)
        self.assertIsNone(sector_check(self.data, 1, "30.000", "30.000")[0])
