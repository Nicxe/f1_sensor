"""Source limits are explicit, scoped to recorded bytes and cannot exempt defects."""

from copy import deepcopy
import unittest

from scripts.season_quality.assessment import assess, review_for_year, validate_deep

S = "2026-03-08_One_Grand_Prix/2026-03-08_Race"
GAP = {
    "session": S,
    "dataset": "team_radio",
    "seconds": "60",
    "reason": "Missing TeamRadio",
}
ROW = {"code": "sector_source_gap", "driver": "5", "stats": "23.127", "reported": None}


class AssessTests(unittest.TestCase):
    def setUp(self):
        self.hashes = {S: "f" * 64}
        self.review = {S: {"sha256": self.hashes[S]}}
        self.missing = {}
        self.checks = {
            name: {"findings": []}
            for name in ("sector_laps", "radio", "tyres", "restart", "timing", "replay")
        }
        self.checks["replay"].update(sessions={}, source_gaps=[])
        self.checks["radio"]["per_session"] = {S: {}}

    def result(self, **kw):
        return assess(self.hashes, self.missing, self.checks, self.review, **kw)[
            "status"
        ]

    def sector(self):
        self.review[S]["sectors"] = [ROW]
        self.checks["tyres"]["findings"] = [dict(ROW, session=S)]

    def radio(self):
        self.review[S]["missing_radio"] = True
        self.missing[S] = ["TeamRadio"]
        self.checks["replay"]["source_gaps"] = [GAP]
        empty = {
            "status": "ready",
            "card": "None",
            "sensor": "unavailable",
            "details": [{"racing_number": None}] * 2,
        }
        self.checks["replay"]["sessions"] = {
            S: {
                mode: {"60": {"team_radio": dict(empty)}}
                for mode in ("late", "continuous", "connected")
            }
        }
        self.checks["timing"]["findings"] = [dict(GAP, code="timing_gap", attempt=0)]

    def test_exact_sector_only_and_changed_recording(self):
        self.assertEqual(self.result(), "pass")
        self.sector()
        self.assertEqual(self.result(), "pass_with_known_limits")
        self.hashes[S] = "e" * 64
        self.assertEqual(self.result(), "review")
        self.hashes[S] = "f" * 64
        self.checks["tyres"]["findings"][0]["reported"] = 0
        self.assertEqual(self.result(), "review")
        self.checks["tyres"]["findings"][0]["reported"] = False
        self.assertEqual(self.result(), "review")
        self.checks["tyres"]["findings"].clear()
        self.assertEqual(self.result(), "review")

    def test_repeated_finding_or_new_signal(self):
        self.sector()
        self.checks["tyres"]["findings"] *= 2
        self.assertEqual(self.result(), "review")
        self.sector()
        self.checks["tyres"]["findings"].append(dict(ROW, session=S, driver="11"))
        self.assertEqual(self.result(), "review")

    def test_missing_radio_is_not_a_comparison_match(self):
        self.radio()
        self.assertEqual(self.result(), "pass_with_known_limits")
        self.review.clear()
        self.assertEqual(self.result(), "review")
        self.checks["replay"]["sessions"][S]["late"]["60"]["team_radio"]["card"] = "old"
        self.assertEqual(self.result(), "fail")

    def test_same_row_count_different_contents_and_unstable_are_failures(self):
        self.radio()
        for group, code in (
            ("radio", "radio.timestamp"),
            ("sector_laps", "sector_lap.checkpoint"),
            ("replay", "source_mismatch.team_radio"),
            ("timing", "timing_unstable"),
            ("restart", "restart.restore"),
        ):
            with self.subTest(group=group):
                self.checks[group]["findings"].append(
                    {"session": S, "code": code, "expected": 1, "actual": 2}
                )
                self.assertEqual(self.result(), "fail")
                self.checks[group]["findings"].pop()

    def test_changed_gap_and_positive_evidence(self):
        self.radio()
        self.checks["replay"]["source_gaps"] = [dict(GAP, reason="unreadable")]
        self.assertEqual(self.result(), "review")
        self.checks["replay"]["source_gaps"] = []
        self.assertEqual(self.result(), "review")
        self.missing.clear()
        self.assertEqual(self.result(), "review")

    def test_incomplete_or_different_scope(self):
        self.review["other"] = {"sha256": "a" * 64}
        self.assertEqual(self.result(), "pass")
        self.assertEqual(self.result(full=True), "fail")
        self.assertEqual(self.result(incomplete=True), "fail")
        self.assertEqual(self.result(changes=True), "review")
        self.missing[S] = ["TimingData"]
        self.assertEqual(self.result(), "fail")

    def test_review_ledger_scope(self):
        review = review_for_year(2026)
        self.assertEqual(len(review), 115)
        self.assertEqual(
            sum(r.get("missing_radio", False) for r in review.values()), 23
        )
        self.assertEqual(sum(len(r.get("sectors", ())) for r in review.values()), 5)
        self.assertEqual(review_for_year(2099), {})

    def test_empty_incomplete_and_misplaced_probes(self):
        valid = {"counts": {"sessions": 1}, "per_session": {S: {}}, "findings": []}
        valid_pair = {name: deepcopy(valid) for name in ("radio", "sector_laps")}
        for mutation in (
            {"per_session": {"other": {}}},
            {"counts": {"sessions": 0}},
            {"findings": [{"session": "other", "code": "unexpected"}]},
        ):
            pair = deepcopy(valid_pair)
            pair["radio"].update(mutation)
            with self.assertRaises(ValueError):
                validate_deep([S], pair)
        with self.assertRaises(ValueError):
            validate_deep([], valid_pair)
        with self.assertRaises(ValueError):
            validate_deep([S], {"radio": valid})
