"""Season comparison sections use actual teammates in each published session."""

from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from custom_components.f1_sensor.teammate_duels import (
    TeammateDuelsModel,
    TeammateGPStatsModel,
    TeammateQualifyingModel,
    TeammateSprintModel,
)


def _entry(driver, position, team="mclaren", **values):
    return {
        "Driver": {"driverId": driver},
        "Constructor": {"constructorId": team},
        "position": str(position),
        **values,
    }


def _coordinator(source, *rounds):
    races = [
        {"season": "2025", "round": str(number), source: entries}
        for number, entries in enumerate(rounds, start=1)
    ]
    return SimpleNamespace(
        data={"MRData": {"RaceTable": {"season": "2025", "Races": races}}},
        last_update_success=True,
        requested_season="2025",
    )


def _lap(rank, time):
    return {"rank": str(rank), "Time": {"time": time}}


def test_gp_stats_include_classified_retirement_and_separate_pair_score():
    source = _coordinator(
        "Results",
        [
            _entry(
                "piastri",
                4,
                positionText="4",
                status="Finished",
                grid="3",
                points="12",
                FastestLap=_lap(3, "1:14.255"),
            ),
            _entry(
                "norris",
                18,
                positionText="18",
                status="Retired",
                laps="66",
                grid="7",
                points="0",
                FastestLap=_lap(2, "1:14.229"),
            ),
        ],
        [
            _entry(
                "norris",
                1,
                positionText="1",
                status="Finished",
                grid="2",
                points="25",
                FastestLap=_lap(1, "1:20.050"),
            ),
            _entry(
                "piastri",
                20,
                positionText="R",
                status="Retired",
                laps="7",
                grid="0",
                points="0",
            ),
        ],
    )
    duel = TeammateDuelsModel(source)
    stats_model = TeammateGPStatsModel(source)
    first = stats_model.snapshot().attributes["pairs"][0]
    original = duel.snapshot().attributes["pairs"][0]
    assert first["wins"] == original["wins"] == [0, 1]
    assert (first["counted"], first["excluded"]) == (1, 1)
    assert "stats" not in original
    stats = first["stats"]
    assert stats["points"] == [25, 12]
    assert stats["victories"] == stats["podiums"] == [1, 0]
    assert stats["points_finishes"] == [1, 1]
    assert stats["avg_grid"] == [4.5, 3]
    assert stats["grid_samples"] == [2, 1]
    assert stats["avg_finish"] == [9.5, 4]
    assert stats["finish_samples"] == stats["positions_samples"] == [2, 1]
    assert stats["positions_gained"] == [-10, -1]
    assert stats["fastest_laps"] == [1, 0]
    assert stats["faster_laps"] == [1, 0]
    assert stats["faster_lap_samples"] == 1
    assert stats["dnf"] == [1, 1]
    assert stats["unclassified"] == [0, 1]
    stats["points"][0] = 100
    assert TeammateGPStatsModel(source).snapshot().attributes["pairs"][0]["stats"][
        "points"
    ] == [25, 12]
    source.data = deepcopy(source.data)
    source.data["MRData"]["RaceTable"]["Races"][1]["Results"][0]["points"] = "12.5"
    corrected = stats_model.snapshot().attributes["pairs"][0]
    assert corrected["stats"]["points"] == [12.5, 12]
    assert corrected["revision"] != first["revision"]
    assert duel.snapshot().attributes["pairs"][0] == original


def test_2026_did_not_start_is_distinct_from_unclassified_lapped_and_retired():
    path = Path(__file__).parent / "fixtures" / "jolpica_2026_australia_results.json"
    data = json.loads(path.read_text())
    model = TeammateGPStatsModel(SimpleNamespace(data=data))
    pairs = {
        p["constructor_id"]: p["stats"] for p in model.snapshot().attributes["pairs"]
    }
    assert pairs["mclaren"]["dns"] == [0, 1]
    assert pairs["mclaren"]["dnf"] == [0, 0]
    assert pairs["aston_martin"]["dnf"] == [1, 0]
    assert pairs["aston_martin"]["unclassified"] == [1, 1]
    assert pairs["aston_martin"]["avg_finish"] == [None, None]


def test_unknown_values_do_not_create_spurious_zeros_or_retirements():
    source = _coordinator(
        "Results",
        [
            _entry(
                "norris",
                20,
                positionText="R",
                status="Retired",
                laps="0",
                points="NaN",
                grid="0",
            ),
            _entry(
                "piastri",
                19,
                positionText="D",
                status="Disqualified",
                points="0",
                FastestLap={"Time": "bad"},
            ),
        ],
    )
    stats = TeammateGPStatsModel(source).snapshot().attributes["pairs"][0]["stats"]
    assert stats["points"] == stats["points_finishes"] == [None, 0]
    assert stats["dnf"] == [None, 0]
    assert stats["dsq"] == [None, 1]
    assert stats["unknown_status"] == [1, 0]
    assert stats["avg_grid"] == stats["positions_gained"] == [None, None]
    assert stats["fastest_laps"] == stats["faster_laps"] == [None, None]


def test_qualifying_uses_published_places_and_last_common_timed_segment():
    source = _coordinator(
        "QualifyingResults",
        [
            _entry("norris", 3, Q1="1:30.000", Q2="1:29.000", Q3="1:28.500"),
            _entry("piastri", 2, Q1="1:31.000", Q2="1:29.600", Q3="1:28.300"),
        ],
        [
            _entry("piastri", 11, Q1="1:25.500", Q2="1:24.700", Q3=""),
            _entry("norris", 1, Q1="1:25.000", Q2="1:24.000", Q3="1:23.500"),
        ],
        [
            _entry("piastri", 16, Q1="1:11.000"),
            _entry("norris", 8, Q1="1:10.800", Q2="1:10.500", Q3=""),
        ],
    )
    pair = TeammateQualifyingModel(source).snapshot().attributes["pairs"][0]
    assert pair["wins"] == [2, 1]
    assert pair["stats"] == {
        "avg_position": [4, pytest.approx(29 / 3, abs=0.01)],
        "first_places": [1, 0],
        "q2_times": [3, 2],
        "q3_times": [2, 1],
        "gap_seconds": -0.2,
        "gap_percent": pytest.approx(-0.282485876),
        "gap_samples": 3,
    }


def test_qualifying_gap_medians_can_favour_different_drivers():
    """Use Audi's times from 2026 rounds 10–11, where the smaller Q2 gap is larger in percent."""
    source = _coordinator(
        "QualifyingResults",
        [
            _entry("bortoleto", 9, "audi", Q1="1:46.609", Q2="1:46.082", Q3="1:45.628"),
            _entry("hulkenberg", 14, "audi", Q1="1:46.893", Q2="1:46.671"),
        ],
        [
            _entry(
                "hulkenberg", 10, "audi", Q1="1:18.796", Q2="1:18.639", Q3="1:18.686"
            ),
            _entry("bortoleto", 14, "audi", Q1="1:19.069", Q2="1:19.105"),
        ],
    )
    stats = TeammateQualifyingModel(source).snapshot().attributes["pairs"][0]["stats"]
    assert stats["gap_samples"] == 2
    assert stats["gap_seconds"] == -0.0615
    assert stats["gap_percent"] == pytest.approx(0.018675215)


def test_qualifying_gap_recovers_from_missing_time_to_exact_tie():
    source = _coordinator(
        "QualifyingResults",
        [_entry("norris", 1, Q1="1:20.000"), _entry("piastri", 2, Q1="0:00.000")],
    )
    model = TeammateQualifyingModel(source)
    before = model.snapshot().attributes["pairs"][0]
    assert before["stats"]["gap_percent"] is None
    source.data = deepcopy(source.data)
    rows = source.data["MRData"]["RaceTable"]["Races"][0]["QualifyingResults"]
    rows[1]["Q1"] = "1:20.000"
    after = model.snapshot().attributes["pairs"][0]
    assert after["revision"] != before["revision"]
    assert after["stats"]["gap_samples"] == 1
    assert after["stats"]["gap_seconds"] == after["stats"]["gap_percent"] == 0


@pytest.mark.parametrize(
    "change",
    [
        {"Q1": ""},
        {"Q1": "1:72.800"},
        {"Q1": None},
        {"Q1": "NaN"},
        {"status": "Disqualified"},
        {"positionText": "D"},
        {"position": "0"},
        {"is_classified": False},
        {"position": "3"},
    ],
)
def test_ambiguous_qualifying_never_guesses_a_winner_or_time_gap(change):
    source = _coordinator(
        "QualifyingResults",
        [
            _entry("piastri", 2, Q1="1:29.600"),
            {**_entry("norris", 1, Q1="1:29.000"), **change},
            _entry("verstappen", 3, "red_bull", Q1="1:30.000"),
        ],
    )
    pair = TeammateQualifyingModel(source).snapshot().attributes["pairs"][0]
    assert pair["wins"] == [0, 0]
    assert (pair["counted"], pair["excluded"]) == (0, 1)
    assert pair["stats"]["gap_seconds"] is None
    assert pair["stats"]["gap_percent"] is None
    assert pair["stats"]["gap_samples"] == 0
    assert pair["stats"]["avg_position"] == [None, None]


def test_sprint_team_change_separate_lineups_and_points_on_excluded_round():
    source = _coordinator(
        "SprintResults",
        [
            _entry("a", 1, positionText="1", points="8", status="Finished"),
            _entry("b", 2, positionText="2", points="7", status="Finished"),
        ],
        [
            _entry("c", 1, positionText="1", points="8", status="Finished"),
            _entry("a", 20, positionText="R", points="0", status="Retired", laps="5"),
        ],
        [_entry("b", 1, positionText="1", points="8", status="Finished")],
    )
    model = TeammateSprintModel(source)
    values = model.snapshot().attributes
    first, second = values["pairs"]
    assert first["wins"] == [1, 0]
    assert first["stats"]["points"] == [8, 7]
    assert second["wins"] == [0, 0]
    assert second["stats"]["points"] == [0, 8]
    assert second["stats"]["dnf"] == [1, 0]
    assert values["unpaired"][0]["round"] == 3
    source.last_update_success = False
    assert model.state is None
    source.last_update_success = True
    source.requested_season = "2026"
    assert model.snapshot().attributes["pairs"] == []
    assert TeammateQualifyingModel(source).state is None
