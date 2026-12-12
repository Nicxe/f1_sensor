"""Per-constructor season inputs, independent of fixed teammate pairs."""

from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from custom_components.f1_sensor.team_statistics import (
    TeamGPStatsModel,
    TeamQualifyingModel,
    TeamSprintStatsModel,
)


def _recording(name):
    return json.loads((Path(__file__).parent / "fixtures" / name).read_text())


def _source(collection, *rows):
    race = {"season": "2026", "round": "3", collection: list(rows)}
    return SimpleNamespace(
        data={"MRData": {"RaceTable": {"season": "2026", "Races": [race]}}},
        requested_season="2026",
        last_update_success=True,
    )


def _entry(driver, position, team="mclaren", **values):
    return {
        "Driver": {"driverId": driver},
        "Constructor": {"constructorId": team},
        "position": str(position),
        **values,
    }


def _teams(race):
    return {team["id"]: team["cars"] for team in race["teams"]}


def test_published_gp_distinguishes_classification_status_and_missing_lap_ranks():
    data = _recording("jolpica_2026_australia_results.json")
    result = TeamGPStatsModel(SimpleNamespace(data=data)).snapshot()
    assert result.value == 1
    assert result.attributes["season"] == 2026
    (race,) = result.attributes["rounds"]
    assert race["round"] == 1
    assert race["race_name"] == "Australian Grand Prix"
    assert race["winner_laps"] == 58
    teams = _teams(race)
    assert len(teams) == 11
    assert teams["mercedes"][0] == {
        "id": "russell",
        "code": "RUS",
        "classified": True,
        "position": 1,
        "grid": 1,
        "points": 25,
        "laps": 58,
        "status": "finished",
        "fastest": False,
    }
    assert teams["red_bull"][0]["fastest"] is True
    assert [row["status"] for row in teams["aston_martin"]] == ["finished", "dnf"]
    assert all(
        row["position"] is None and row["classified"] is False
        for row in teams["aston_martin"]
    )
    piastri = teams["mclaren"][1]
    assert piastri["status"] == "dns"
    assert piastri["position"] is piastri["fastest"] is None
    assert piastri["laps"] == piastri["points"] == 0


def test_seat_changes_and_single_car_keep_their_actual_constructor():
    data = _recording("jolpica_2025_teammate_duels.json")
    data["MRData"]["RaceTable"]["Races"].reverse()
    result = TeamGPStatsModel(SimpleNamespace(data=data)).snapshot()
    races = result.attributes["rounds"]
    assert [race["round"] for race in races] == [2, 3, 9, 10, 17, 22]
    assert [{car["id"] for car in _teams(race)["red_bull"]} for race in races[:2]] == [
        {"max_verstappen", "lawson"},
        {"max_verstappen", "tsunoda"},
    ]
    (alonso,) = _teams(races[2])["aston_martin"]
    assert alonso["id"] == "alonso"
    assert alonso["points"] is alonso["laps"] is alonso["grid"] is None
    norris = _teams(races[3])["mclaren"][1]
    assert norris["position"] == 18 and norris["status"] == "dnf"
    assert [car["status"] for car in _teams(races[-1])["mclaren"]] == ["dsq", "dsq"]


def test_sprint_preserves_unknowns_and_does_not_infer_gp_results():
    source = _source(
        "SprintResults",
        _entry("norris", 1, positionText="1", points="7.5", status="Finished"),
        _entry(
            "piastri",
            20,
            positionText="R",
            points="NaN",
            status="Retired",
            laps="0",
            grid="0",
        ),
    )
    (race,) = TeamSprintStatsModel(source).snapshot().attributes["rounds"]
    assert race["winner_laps"] is None
    first, second = _teams(race)["mclaren"]
    assert first["points"] == 7.5
    assert second["status"] == "unknown_status"
    assert second["grid"] is second["points"] is second["fastest"] is None
    assert TeamGPStatsModel(source).snapshot().value is None


def test_qualifying_signed_gap_uses_last_shared_segment_across_constructors():
    source = _source(
        "QualifyingResults",
        _entry("norris", 2, Q1="1:23.400", Q2="1:22.800", Q3="1:22.125"),
        _entry("piastri", 11, Q1="1:23.100", Q2="1:22.500"),
        _entry("russell", 1, "mercedes", Q1="1:23.000", Q2="1:22.600", Q3="1:22.000"),
        _entry("antonelli", 16, "mercedes", Q1="1:23.333"),
        _entry("alonso", 20, "aston_martin", Q1="1:72.000"),
    )
    (race,) = TeamQualifyingModel(source).snapshot().attributes["rounds"]
    teams = _teams(race)
    assert teams["mclaren"][0] == {
        "id": "norris",
        "code": None,
        "position": 2,
        "q2": True,
        "q3": True,
        "gap_ms": 125,
    }
    assert teams["mclaren"][1]["gap_ms"] == -100
    assert teams["mclaren"][1]["q3"] is False
    assert [car["gap_ms"] for car in teams["mercedes"]] == [0, 333]
    (invalid,) = teams["aston_martin"]
    assert invalid["position"] is invalid["q2"] is invalid["gap_ms"] is None


@pytest.mark.parametrize(
    "change",
    [{"position": "2"}, {"status": "DSQ"}, {"Q1": ""}, {"positionText": "D"}],
)
def test_qualifying_without_a_trustworthy_p1_has_no_reference_gap(change):
    source = _source(
        "QualifyingResults",
        {**_entry("norris", 1, Q1="1:25.100"), **change},
        _entry("piastri", 2, Q1="1:25.300"),
    )
    (race,) = TeamQualifyingModel(source).snapshot().attributes["rounds"]
    assert all(car["gap_ms"] is None for car in _teams(race)["mclaren"])


@pytest.mark.parametrize(
    "change",
    [
        {"Driver": {}},
        {"Driver": {"driverId": "piastri"}},
        {"Constructor": None},
        {"number": "81"},
        {},
    ],
)
def test_ambiguous_lineups_cannot_double_count_a_car(change):
    source = _source(
        "Results",
        {**_entry("norris", 1, number="4", positionText="1"), **change},
        _entry("piastri", 2, number="81", positionText="2"),
    )
    if not change:
        source.data["MRData"]["RaceTable"]["Races"][0]["Results"].append(None)
    snapshot = TeamGPStatsModel(source).snapshot()
    assert snapshot.value is None
    assert snapshot.attributes == {"season": None, "rounds": []}


def test_duplicate_winner_and_fastest_lap_are_ambiguous():
    source = _source(
        "Results",
        *(
            _entry(driver, 1, positionText="1", laps="51", FastestLap={"rank": "1"})
            for driver in ("norris", "piastri")
        ),
    )
    (race,) = TeamGPStatsModel(source).snapshot().attributes["rounds"]
    assert race["winner_laps"] is None
    for car in _teams(race)["mclaren"]:
        assert car["fastest"] is car["position"] is car["classified"] is None


def test_snapshot_isolated_from_consumers_and_rebuilt_on_correction():
    source = _source("Results", _entry("norris", 1, positionText="1", points="25"))
    model = TeamGPStatsModel(source)
    model.snapshot().attributes["rounds"].clear()
    assert len(model.snapshot().attributes["rounds"]) == 1
    source.data = deepcopy(source.data)
    race = source.data["MRData"]["RaceTable"]["Races"][0]
    race["Results"][0].update(positionText="D", points="0")
    (updated,) = model.snapshot().attributes["rounds"]
    assert _teams(updated)["mclaren"][0]["status"] == "dsq"
    source.requested_season = "2027"
    assert model.snapshot().value is None
    source.data = {"MRData": {"RaceTable": {"season": "2027", "Races": []}}}
    empty = model.snapshot()
    assert empty.value == 0
    assert empty.attributes == {"season": 2027, "rounds": []}
    source.last_update_success = False
    assert model.snapshot().value is None


def test_sprint_schedule_changes_without_a_new_gp_result():
    source = _source("Results", _entry("norris", 1, positionText="1"))
    model = TeamGPStatsModel(source)

    def sprint_scheduled():
        return model.snapshot().attributes["rounds"][0]["sprint_scheduled"]

    assert sprint_scheduled() is None
    race = {"season": "2026", "round": "3"}
    source.season_calendar = {"MRData": {"RaceTable": {"Races": [race]}}}
    assert sprint_scheduled() is False
    source.season_calendar = {
        "MRData": {"RaceTable": {"Races": [{**race, "Sprint": {"date": "2026-03-28"}}]}}
    }
    assert sprint_scheduled() is True
    source.season_calendar = {
        "MRData": {"RaceTable": {"Races": [{**race, "Sprint": None}]}}
    }
    assert sprint_scheduled() is None
    source.season_calendar = {
        "MRData": {"RaceTable": {"Races": [{**race, "season": "2025"}]}}
    }
    assert sprint_scheduled() is None
