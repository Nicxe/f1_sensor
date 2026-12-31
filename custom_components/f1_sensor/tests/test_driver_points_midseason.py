"""Driver progression through the HA entity and modular card data store."""

from datetime import date, timedelta
from itertools import accumulate
from types import SimpleNamespace

import pytest
from yarl import URL

from custom_components.f1_sensor.const import DOMAIN, SUPPORTED_SENSOR_KEYS
from custom_components.f1_sensor.jolpica import JolpicaClient
from custom_components.f1_sensor.static_data_models import DriverPointsProgressionModel
from custom_components.f1_sensor.tests.ha_helpers import MockConfigEntry

_KEY = "driver_points_progression"


def _result(code, position, points):
    return {
        "Driver": {"code": code, "driverId": code.lower(), "familyName": code},
        "Constructor": {"constructorId": "team"},
        "position": str(position),
        "points": str(points),
    }


@pytest.fixture
def midseason_results(monkeypatch):
    """Hirakawa scores only in Mexico. A second entrant wins after a sprint debut."""
    schedule = [
        {
            "season": "2026",
            "round": str(number),
            "raceName": "Mexico City Grand Prix" if number == 19 else f"GP {number}",
            "date": (date(2026, 3, 12) + timedelta(days=13 * (number - 1))).isoformat(),
            "time": "15:00:00Z",
        }
        for number in range(1, 24)
    ]
    races = [{**race, "Results": [_result("REG", 1, 25)]} for race in schedule]
    races[15]["Results"] = [_result("NEW", 1, 25), _result("REG", 2, 18)]
    races[18]["Results"].append(_result("HIR", 10, 1))
    sprints = [{**schedule[14], "SprintResults": [_result("NEW", 6, 3)]}]
    standings = [_result("REG", 1, 568), _result("NEW", 2, 28), _result("HIR", 3, 1)]

    async def get_json(_client, url, **kwargs):
        request = URL(url)
        if request.path == "/f1/alpha/core/sessions/":
            return {"metadata": {"total_pages": 1}, "data": []}
        limit = request.query["limit"]
        metadata = {"limit": limit, "offset": "0"}
        if request.name == "driverstandings.json":
            row = {"season": "2026", "round": "23", "DriverStandings": standings}
            metadata["StandingsTable"] = {"season": "2026", "StandingsLists": [row]}
            metadata["total"] = str(len(standings))
        else:
            rows, total = {
                "current.json": (schedule, len(schedule)),
                "results.json": (races, sum(len(r["Results"]) for r in races)),
                "sprint.json": (sprints, 1),
            }[request.name]
            metadata["RaceTable"] = {"season": "2026", "Races": rows[: int(limit)]}
            metadata["total"] = str(total)
        return {"MRData": metadata}

    monkeypatch.setattr(JolpicaClient, "async_get_json", get_json)


@pytest.mark.parametrize(
    ("code", "points", "wins"),
    [
        ("REG", [25] * 15 + [18] + [25] * 7, [1] * 15 + [0] + [1] * 7),
        ("HIR", [0] * 18 + [1] + [0] * 4, [0] * 23),
        ("NEW", [0] * 14 + [3, 25] + [0] * 7, [0] * 15 + [1] + [0] * 7),
    ],
)
async def test_midseason_driver_points_in_sensor_and_card(
    hass, freezer, enable_custom_integrations, midseason_results, code, points, wins
):
    """A driver's first scoring round must agree with the shared chart labels."""
    freezer.move_to("2026-12-29T12:00:00Z")
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=4,
        data={"sensor_name": "F1", "data_choice_version": 1},
        options={"disabled_sensors": sorted(SUPPORTED_SENSOR_KEYS - {_KEY})},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    try:
        await hass.async_block_till_done(wait_background_tasks=True)
        entity = hass.states.get(f"sensor.f1_{_KEY}")
        card = entry.runtime_data.card_data.snapshot(_KEY)
        assert entity.state == "23"
        assert card["status"] == "ready"
        for attrs in (entity.attributes, card["payload"]["attributes"]):
            chart = attrs["series"]
            driver = attrs["drivers"][code]
            curve = next(row for row in chart["series"] if row["key"] == code)
            assert chart["labels"] == [f"R{n}" for n in range(1, 24)]
            assert driver["totals"] == {"points": sum(points), "wins": sum(wins)}
            assert driver["points_per_round"] == points
            assert driver["wins_per_round"] == wins
            assert driver["cumulative_points"] == list(accumulate(points))
            assert curve["data"] == list(accumulate(points))
    finally:
        assert await hass.config_entries.async_unload(entry.entry_id)


def _progression(races):
    coordinator = SimpleNamespace(data={"MRData": {"RaceTable": {"Races": races}}})
    model = DriverPointsProgressionModel(coordinator, "points", "entry", "F1")
    return model.snapshot().attributes


@pytest.mark.parametrize("debut", range(1, 25))
def test_debut_at_any_round_including_a_return_after_a_gap(debut):
    """Late entrants keep their own history, including when sharing a team."""
    races = []
    for number in range(1, 25):
        rows = [_result("REG", 2, 18)]
        if number == debut:
            rows.append(_result("WIN", 1, 25))
            rows.append(_result("SUB", 12, 0))
        elif number == debut + 2:
            rows.append(_result("WIN", 3, 15))
            rows.append(_result("SUB", 10, 1))
        races.append({"round": str(number), "Results": rows})

    drivers = _progression(races)["drivers"]
    scores = [0] * 24
    scores[debut - 1] = 25
    substitute = [0] * 24
    if debut + 2 <= 24:
        scores[debut + 1] = 15
        substitute[debut + 1] = 1
    assert drivers["WIN"]["points_per_round"] == scores
    assert drivers["WIN"]["cumulative_points"] == list(accumulate(scores))
    assert drivers["WIN"]["wins_per_round"] == [int(p == 25) for p in scores]
    assert drivers["SUB"]["points_per_round"] == substitute
    assert drivers["REG"]["points_per_round"] == [18] * 24


def test_debut_uses_published_rounds_and_driver_id_without_a_code():
    """Gaps in the results feed do not create extra positions on the chart."""
    entrant = {"Driver": {"driverId": "late"}, "positionText": "1", "points": "25"}
    attrs = _progression(
        [
            {"round": "1", "Results": [_result("REG", 1, 25)]},
            {"round": "4", "Results": [entrant]},
            {"round": "6", "Results": [_result("REG", 1, 25)]},
        ]
    )
    assert attrs["series"]["labels"] == ["R1", "R4", "R6"]
    assert attrs["drivers"]["late"]["points_per_round"] == [0, 25, 0]
    assert attrs["drivers"]["late"]["wins_per_round"] == [0, 1, 0]
    assert attrs["drivers"]["REG"]["cumulative_points"] == [25, 25, 50]
