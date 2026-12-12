"""Offline checks for grid evidence. No Home Assistant or recordings required."""

from collections import Counter
import unittest

from scripts.season_audit.positions import _check_grid


def _check(events, sensor, reference):
    raw = []
    for line, event in enumerate(events, 1):
        if isinstance(event, str):
            stream, msg = "SessionStatus", {"Status": event}
        else:
            stream = (
                "TimingData"
                if "NumberOfLaps" in next(iter(event.values()))
                else "TimingAppData"
            )
            msg = {"Lines": event}
        raw.append((line, 0, line, stream, str(line), msg))
    output = {rn: {"grid_position": pos} for rn, pos in sensor.items()}
    modular = (
        {
            "grid": [
                {"racing_number": rn, "grid_position": pos}
                for rn, pos in reference.items()
            ]
        }
        if reference
        else None
    )
    stats = Counter()
    problems = {}
    _check_grid(
        raw,
        output,
        modular,
        reference,
        stats,
        lambda key, **values: problems.update({key: values}),
    )
    return stats, problems


class GridTests(unittest.TestCase):
    def test_corrected_duplicate_and_original_error(self):
        events = [
            "Inactive",
            {"1": {"GridPos": "1", "Line": 1}},
            {"1": {"Line": 5}, "3": {"GridPos": 1, "Line": 1}},
            "Started",
            {"1": {"Line": 6}},
        ]
        grid = {"1": 5, "3": 1}
        stats, problems = _check(events, {"1": "5", "3": "1"}, grid)
        self.assertEqual(problems, {})
        self.assertEqual(stats["corrected_grid_entries"], 1)
        self.assertEqual(stats["resolved_duplicate_grid_sessions"], 1)
        _, original = _check(events, {"1": "1", "3": "1"}, grid)
        mismatch = original["sensor_vs_explicit_grid"]
        self.assertEqual(
            (mismatch["driver"], mismatch["expected"], mismatch["line"]), ("1", 5, 3)
        )
        _, missing = _check(events, grid, {})
        self.assertEqual(missing["modular_grid_reference_mismatch"]["line"], 3)

    def test_prestart_line_can_arrive_before_either_grid_position(self):
        events = [
            "Inactive",
            {"1": {"Line": 5}},
            {"1": {"GridPos": 1}, "3": {"GridPos": 1}},
        ]
        grid = {"1": 5, "3": 1}
        self.assertEqual(_check(events, grid, grid)[1], {})

    def test_line_without_explicit_grid_is_not_itself_a_slot_or_clear(self):
        events = ["Inactive", {"1": {"Line": 5}, "3": {"GridPos": 1}}]
        stats, problems = _check(events, {"1": 4, "3": 1}, {"3": 1})
        self.assertEqual(stats["grid_entries"], 1)
        self.assertEqual(problems, {})

    def test_unresolved_duplicates_and_pit_lane(self):
        initial = {
            "1": {"GridPos": 1},
            "3": {"GridPos": 1},
            "4": {"GridPos": 2},
            "7": {"GridPos": "0"},
            "8": {"GridPos": 0},
        }
        grid = {"1": None, "3": None, "4": 2, "7": 0, "8": 0}
        for changes in [
            [{"1": {"Line": 2}}],
            [{"1": {"Line": 5}, "3": {"Line": 5}}],
            ["Started", "Inactive", {"1": {"Line": 5}}],
        ]:
            with self.subTest(changes=changes):
                events = ["Inactive", initial, *changes]
                stats, problems = _check(events, grid, {})
                self.assertEqual(problems, {})
                self.assertEqual(stats["unresolved_duplicate_grid_sessions"], 1)
                _, leaked = _check(events, {**grid, "1": 5}, {"1": 5})
                self.assertIn("ambiguous_modular_grid_not_withheld", leaked)
                self.assertIn("sensor_vs_explicit_grid", leaked)

    def test_late_update_only_fills_unresolved_grid_and_respects_clear(self):
        events = [
            "Started",
            {"1": {"GridPos": 1}, "3": {"GridPos": 1}, "7": {"GridPos": 0}},
            {"1": {"NumberOfLaps": 2}, "7": {"NumberOfLaps": 1}},
            {"1": {"GridPos": 5}, "7": {"GridPos": 4}},
            {"1": {"GridPos": 6}},
        ]
        grid = {"1": 5, "3": 1, "7": 0}
        self.assertEqual(_check(events, grid, grid)[1], {})
        events.append({"1": {"GridPos": None}})
        remaining = {"3": 1, "7": 0}
        self.assertEqual(_check(events, remaining, remaining)[1], {})
        self.assertIn("sensor_vs_explicit_grid", _check(events, grid, remaining)[1])
