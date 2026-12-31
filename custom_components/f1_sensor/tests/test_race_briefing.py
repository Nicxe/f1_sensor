"""Check historical briefing rows against representative Jolpica results."""

from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from homeassistant.util import dt as dt_util
import pytest

from custom_components.f1_sensor import F1NextRaceHistoryCoordinator
from custom_components.f1_sensor.const import DOMAIN
from custom_components.f1_sensor.race_briefing import briefing_race
from custom_components.f1_sensor.sensor import F1NextRaceSensor
from custom_components.f1_sensor.static_data_models import NextRaceModel


def _race(year: int) -> dict:
    return {
        "season": str(year),
        "round": "16",
        "date": f"{year}-09-01",
        "time": "13:00:00Z",
        "raceName": "Italian Grand Prix",
        "Circuit": {"circuitId": "monza"},
    }


def _row(name: str, position: int, team: str) -> dict:
    given, family = name.split()
    return {
        "position": str(position),
        "positionText": str(position),
        "status": "Finished",
        "Driver": {
            "driverId": family.lower(),
            "givenName": given,
            "familyName": family,
        },
        "Constructor": {"constructorId": team.lower(), "name": team},
        "laps": "53",
    }


@pytest.fixture
def result() -> dict:
    # First three at Monza 2024. The fastest lap belongs to the third finisher.
    winner = _row("Charles Leclerc", 1, "Ferrari")
    winner.update(grid="4", Time={"millis": "4480727", "time": "1:14:40.727"})
    second = _row("Oscar Piastri", 2, "McLaren")
    second.update(grid="2", Time={"millis": "4483391", "time": "+2.664"})
    third = _row("Lando Norris", 3, "McLaren")
    third.update(
        grid="1", FastestLap={"rank": "1", "lap": "53", "Time": {"time": "1:21.432"}}
    )
    return {**_race(2024), "Results": [third, winner, second]}


@pytest.mark.parametrize(
    "change",
    [
        {"season": "2023"},
        {"date": "2024-09-02"},
        {"round": "17"},
        {"Circuit": {"circuitId": "imola"}},
        {"Circuit": None},
        {"Results": []},
    ],
)
def test_briefing_requires_matching_visit(result, change):
    assert briefing_race(_race(2024), {**result, **change}, "monza") is None


@pytest.mark.parametrize(
    "change",
    [
        {"position": "2"},
        {"position": None},
        {"positionText": "D"},
        {"is_classified": False},
        {"status": "Disqualified"},
        {"status": "Retired"},
        {"Driver": None},
        {"Driver": {"driverId": "leclerc"}},
    ],
)
def test_briefing_never_infers_winner_from_list_order(result, change):
    result["Results"][1].update(change)
    assert briefing_race(_race(2024), result, "monza") is None


@pytest.mark.parametrize(
    "change",
    [
        {"status": "+1 Lap"},
        {"laps": "52"},
        {"laps": "bad"},
        {"Driver": {"driverId": "leclerc", "code": "LEC"}},
        {"Time": {"time": "+0.000"}},
        {"Time": {"time": "1:14:43.391"}},
        {"Time": {"time": "+1 Lap"}},
        {"Time": None},
        {"position": "3"},
    ],
)
def test_unverified_gap_is_not_zero(result, change):
    result["Results"][2].update(change)
    result["Results"][1]["grid"] = "0"
    race = briefing_race(_race(2024), result, "monza")
    assert race["winner"]["grid"] is None
    assert race["gap_ms"] is None
    assert race["fastest_lap"]["time"] == "1:21.432"


@pytest.mark.parametrize(
    "change",
    [
        {"Time": {"time": "1:61.012"}},
        {"Time": {"time": "0:00.000"}},
        {"Time": {}},
        {"lap": "0"},
        {"lap": "54"},
        {"rank": "2"},
    ],
)
def test_incomplete_fastest_lap_preserves_valid_winner(result, change):
    result["Results"][0]["FastestLap"].update(change)
    race = briefing_race(_race(2024), result, "monza")
    assert race["fastest_lap"] is None
    assert race["gap_ms"] == 2664


@pytest.mark.parametrize("date", ["2024-02-31", "2024-09", "2025-09-01", None])
def test_briefing_rejects_bad_calendar_date(result, date):
    result["date"] = date
    assert briefing_race({**_race(2024), "date": date}, result, "monza") is None


def test_ambiguous_results_do_not_generate_facts(result):
    third, winner, second = result["Results"]
    second["FastestLap"] = third["FastestLap"]
    assert briefing_race(_race(2024), result, "monza")["fastest_lap"] is None
    second["position"] = winner["position"]
    assert briefing_race(_race(2024), result, "monza") is None


@pytest.fixture
def history_sources(hass, monkeypatch, result):
    monkeypatch.setattr(dt_util, "utcnow", lambda: datetime(2025, 8, 28, tzinfo=UTC))
    target = _race(2025)

    def payload(races):
        return {"MRData": {"RaceTable": {"Races": races}}}

    schedule = SimpleNamespace(hass=hass, data=payload([target]))
    history = F1NextRaceHistoryCoordinator(
        hass, schedule, "Briefing", session=Mock(), auto_start=False
    )
    visits = [_race(year) for year in range(2019, 2025)]
    winners = [{**race, "Results": [result["Results"][1]]} for race in visits]

    async def fetch(url):
        if "/circuits/monza/races.json" in url:
            return payload([*visits, target])
        if "/circuits/monza/results/1.json" in url:
            return payload(winners)
        year = int(url.split("/")[-3])
        if url.endswith("/qualifying.json"):
            return payload([{**_race(year), "QualifyingResults": []}])
        assert url.endswith("/results.json")
        return payload([{**_race(year), "Results": result["Results"]}])

    history._fetch_url = AsyncMock(side_effect=fetch)
    return history, schedule, visits, winners


@pytest.mark.parametrize(
    "change",
    [
        "missing",
        "duplicate",
        "ambiguous",
        {"Driver": {"driverId": "other", "familyName": "Leclerc"}},
        {"Constructor": {"constructorId": "other", "name": "Ferrari"}},
        {"Constructor": None},
        {"Driver": None},
        {"position": "2"},
    ],
)
async def test_rankings_require_one_matching_winner_per_visit(history_sources, change):
    history, _, visits, winners = history_sources
    latest = winners[-1]
    result = latest["Results"][0]
    if change == "missing":
        winners.pop()
    elif change == "duplicate":
        winners.append(latest)
    elif change == "ambiguous":
        latest["Results"].append(result)
    else:
        latest["Results"] = [{**result, **change}]
    data = await history._async_update_data()
    briefing = data["race_briefing"]
    assert briefing["rankings_complete"] is False
    assert briefing["races"][0]["season"] == visits[-1]["season"]
    if change == "missing":
        # The legacy ranking still reflects the partial winners feed.
        assert data["top_5_driver_wins_here"][0]["wins"] == len(visits) - 1


@pytest.mark.parametrize(
    "change",
    [
        "missing",
        "duplicate",
        {"Circuit": {"circuitId": "imola"}},
        {"date": "2024-09-02"},
        {"round": "17"},
    ],
)
async def test_unreliable_calendar_hides_history_from_briefing(history_sources, change):
    history, _, visits, winners = history_sources
    if change == "missing":
        visits.pop()
    elif change == "duplicate":
        visits.append(visits[-1])
    else:
        winners[-1].update(change)
    data = await history._async_update_data()
    assert "race_briefing" not in data
    assert data["races_held_here"] == len(visits)


async def test_briefing_only_reaches_matching_direct_card(hass, history_sources):
    history, schedule, _, _ = history_sources
    target = _race(2025)
    history.data = await history._async_update_data()
    assert history._fetch_url.await_count == 12
    entry_id = "briefing"
    hass.data.setdefault(DOMAIN, {})[entry_id] = {
        "next_race_history_coordinator": history
    }
    model = NextRaceModel(schedule, None, entry_id, None)
    card = model.snapshot().attributes
    briefing = card["race_briefing"]
    assert briefing["rankings_complete"] is True
    assert briefing["circuit_id"] == "monza"
    assert briefing["season"] == "2025"
    assert briefing["round"] == "16"
    assert briefing["race_date"] == "2025-09-01"
    assert [row["season"] for row in briefing["races"]] == [
        "2024",
        "2023",
        "2022",
        "2021",
        "2020",
    ]
    assert briefing["races"][0] == {
        "season": "2024",
        "round": "16",
        "date": "2024-09-01",
        "race_name": "Italian Grand Prix",
        "winner": {
            "driver_name": "Charles Leclerc",
            "constructor_name": "Ferrari",
            "grid": 4,
            "laps": 53,
        },
        "runner_up": {"driver_name": "Oscar Piastri", "constructor_name": "McLaren"},
        "gap_ms": 2664,
        "fastest_lap": {
            "driver_name": "Lando Norris",
            "constructor_name": "McLaren",
            "lap": 53,
            "time": "1:21.432",
        },
    }
    # The sensor remains independent of card-only details and its Recorder footprint.
    sensor = F1NextRaceSensor(schedule, entry_id + "_next_race", entry_id, "F1")
    sensor.hass = hass
    sensor._history_coordinator = history
    sensor._refresh_cached_state()
    assert sensor.extra_state_attributes == {
        k: v for k, v in card.items() if k != "race_briefing"
    }
    briefing["races"].clear()
    assert len(model.snapshot().attributes["race_briefing"]["races"]) == 5

    schedule.last_update_success = False
    assert "race_briefing" not in model.snapshot().attributes
    schedule.last_update_success = True
    history.last_update_success = False
    assert "race_briefing" not in model.snapshot().attributes
    history.last_update_success = True
    races = schedule.data["MRData"]["RaceTable"]["Races"]
    for changes in (
        {"round": "17"},
        {"date": "2025-09-02"},
        {"Circuit": {"circuitId": "imola"}},
    ):
        races[0] = {**target, **changes}
        assert "race_briefing" not in model.snapshot().attributes
    races[0] = target
    assert len(model.snapshot().attributes["race_briefing"]["races"]) == 5
    assert history._fetch_url.await_count == 12
