"""Grand Prix teammate comparisons using published Jolpica result rows."""

from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from custom_components.f1_sensor import teammate_duels
from custom_components.f1_sensor.teammate_duels import TeammateDuelsModel


@pytest.fixture
def results():
    """Recorded 2025 team lineups at a seat change, missing entry, retirement and DSQs."""
    path = Path(__file__).parent / "fixtures" / "jolpica_2025_teammate_duels.json"
    return json.loads(path.read_text())


@pytest.fixture
def coordinator(results):
    return SimpleNamespace(
        data=results, requested_season="2025", last_update_success=True
    )


def _for_pair(model, team, *drivers):
    return model.pair_details(2025, team, drivers)


def test_published_outcomes_pair_changes_and_incomplete_lineup(coordinator):
    model = TeammateDuelsModel(coordinator)
    summary = model.snapshot()
    assert summary.value == model.state == 3
    assert summary.attributes["season"] == 2025
    assert summary.attributes["round_count"] == 6
    mclaren, first_red_bull, second_red_bull = summary.attributes["pairs"]
    assert mclaren["drivers"] == [
        {"id": "norris", "code": "NOR", "name": "Lando Norris"},
        {"id": "piastri", "code": "PIA", "name": "Oscar Piastri"},
    ]
    assert mclaren["wins"] == [0, 1]
    assert (mclaren["counted"], mclaren["excluded"]) == (1, 2)
    assert "results" not in mclaren
    details = _for_pair(model, "mclaren", "norris", "piastri")
    assert details["revision"] == mclaren["revision"]
    assert details["driver_ids"] == ["norris", "piastri"]
    assert details["results"] == [
        {
            "round": 10,
            "race_name": "Canadian Grand Prix",
            "positions": ["18", "4"],
            "winner": "piastri",
            "reason": None,
        },
        {
            "round": 17,
            "race_name": "Azerbaijan Grand Prix",
            "positions": ["7", "R"],
            "winner": None,
            "reason": "unclassified",
        },
        {
            "round": 22,
            "race_name": "Las Vegas Grand Prix",
            "positions": ["D", "D"],
            "winner": None,
            "reason": "unclassified",
        },
    ]
    assert [row["id"] for row in first_red_bull["drivers"]] == [
        "lawson",
        "max_verstappen",
    ]
    assert first_red_bull["wins"] == [0, 1]
    assert [row["id"] for row in second_red_bull["drivers"]] == [
        "max_verstappen",
        "tsunoda",
    ]
    assert second_red_bull["wins"] == [1, 0]
    assert summary.attributes["unpaired"] == [
        {
            "round": 9,
            "constructor_id": "aston_martin",
            "constructor_name": "Aston Martin",
            "driver_ids": ["alonso"],
            "reason": "incomplete_lineup",
        }
    ]
    assert model.pair_details(2026, "mclaren", ["norris", "piastri"]) is None
    assert _for_pair(model, "mclaren", "piastri", "norris") is None


@pytest.mark.parametrize(
    ("position", "mark", "expected"),
    [
        ("1", None, "missing_classification"),
        ("10", "F", "unclassified"),
        ("10", "W", "unclassified"),
        ("10", "oops", "ambiguous_position"),
        ("10", "11", "ambiguous_position"),
        ("12", "12", "ambiguous_position"),
        (True, True, "missing_classification"),
    ],
)
def test_unusable_or_conflicting_classification_is_explained(
    coordinator, position, mark, expected
):
    race = coordinator.data["MRData"]["RaceTable"]["Races"][0]
    race["Results"][0].update(position=position, positionText=mark)
    detail = _for_pair(
        TeammateDuelsModel(coordinator), "red_bull", "lawson", "max_verstappen"
    )
    assert detail["results"][0]["reason"] == expected
    assert detail["results"][0]["winner"] is None


@pytest.mark.parametrize("change", ["duplicate", "absent", "three", "two_teams"])
def test_uncertain_lineup_cannot_create_a_win(coordinator, change):
    race = coordinator.data["MRData"]["RaceTable"]["Races"][0]
    rows = race["Results"]
    if change == "three":
        rows.append(deepcopy(rows[0]))
    elif change == "two_teams":
        extra = deepcopy(rows[0])
        extra["Constructor"]["constructorId"] = "other"
        rows.append(extra)
    else:
        rows[1]["Driver"]["driverId"] = (
            rows[0]["Driver"]["driverId"] if change == "duplicate" else None
        )
    model = TeammateDuelsModel(coordinator)
    assert model.state == 2
    rejected = next(
        record
        for record in model.extra_state_attributes["unpaired"]
        if record["round"] == 2 and record["constructor_id"] == "red_bull"
    )
    assert rejected["reason"] == (
        "incomplete_lineup" if change == "three" else "ambiguous_driver_identity"
    )
    assert _for_pair(model, "red_bull", "lawson", "max_verstappen") is None


@pytest.mark.parametrize(
    "invalid",
    [
        "missing_season",
        "mixed_year",
        "unknown_round",
        "duplicate_gp",
        "invalid_results",
        "missing_team",
        "invalid_row",
        "invalid_race",
        "old_year",
        "pre_f1",
        "unknown_table",
    ],
)
def test_unusable_source_does_not_publish_a_season_score(coordinator, invalid):
    table = coordinator.data["MRData"]["RaceTable"]
    race = table["Races"][0]
    if invalid == "missing_season":
        race.pop("season")
    elif invalid == "mixed_year":
        race["season"] = "2024"
    elif invalid == "unknown_round":
        race["round"] = None
    elif invalid == "duplicate_gp":
        table["Races"].append(deepcopy(race))
    elif invalid == "invalid_results":
        race["Results"] = []
    elif invalid == "missing_team":
        race["Results"][0].pop("Constructor")
    elif invalid == "invalid_row":
        race["Results"][0] = None
    elif invalid == "invalid_race":
        table["Races"][0] = {}
    elif invalid == "old_year":
        coordinator.requested_season = "2026"
    elif invalid == "pre_f1":
        table.update(season="1900", Races=[])
    else:
        coordinator.data = {}
    model = TeammateDuelsModel(coordinator)
    assert model.state is None
    assert model.extra_state_attributes == {
        "season": None,
        "round_count": 0,
        "pairs": [],
        "unpaired": [],
    }
    assert _for_pair(model, "mclaren", "norris", "piastri") is None


def test_source_season_and_explicit_empty_table(coordinator):
    table = coordinator.data["MRData"]["RaceTable"]
    table.pop("season")
    assert TeammateDuelsModel(coordinator).extra_state_attributes["season"] == 2025
    coordinator.data = {"MRData": {"RaceTable": {"season": "2025", "Races": []}}}
    model = TeammateDuelsModel(coordinator)
    assert model.state == 0
    assert model.extra_state_attributes == {
        "season": 2025,
        "round_count": 0,
        "pairs": [],
        "unpaired": [],
    }
    coordinator.data = {"MRData": {"RaceTable": {"Races": []}}}
    assert model.state is None


def test_shared_projections_are_isolated_and_invalidate_correctly(coordinator):
    first, second = TeammateDuelsModel(coordinator), TeammateDuelsModel(coordinator)
    with patch.object(teammate_duels, "_build", wraps=teammate_duels._build) as build:
        assert first.state == second.snapshot().value == 3
        first.extra_state_attributes["pairs"].clear()
        old = _for_pair(first, "mclaren", "norris", "piastri")
        unaffected = _for_pair(first, "red_bull", "lawson", "max_verstappen")
        old["results"].clear()
        assert len(_for_pair(second, "mclaren", "norris", "piastri")["results"]) == 3
        build.assert_called_once()
        replacement = deepcopy(coordinator.data)
        replacement["MRData"]["RaceTable"]["Races"][-1]["Results"][0][
            "positionText"
        ] = "R"
        coordinator.data = replacement
        assert first.state == 3
        current = _for_pair(second, "mclaren", "norris", "piastri")
        assert current["revision"] != old["revision"]
        assert current["results"][-1]["positions"] == ["R", "D"]
        assert _for_pair(second, "red_bull", "lawson", "max_verstappen") == unaffected
        assert build.call_count == 2
        coordinator.last_update_success = False
        assert first.state is None
        assert _for_pair(second, "mclaren", "norris", "piastri") is None
        coordinator.last_update_success = True
        assert first.state == 3
        assert build.call_count == 2
