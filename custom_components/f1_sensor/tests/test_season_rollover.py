"""Follow season changes through scheduled updates on a running HA entry."""

import asyncio
from contextlib import asynccontextmanager
from types import SimpleNamespace

from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.util import dt as dt_util
import pytest
from yarl import URL

from custom_components.f1_sensor.const import DOMAIN, SUPPORTED_SENSOR_KEYS
from custom_components.f1_sensor.jolpica import JolpicaClient, JolpicaRouteNotFoundError
from custom_components.f1_sensor.tests.ha_helpers import (
    MockConfigEntry,
    async_fire_time_changed,
)

_POINTS = {
    "driver_points_progression": ("drivers", "TST"),
    "constructor_points_progression": ("constructors", "test_team"),
}
_EMPTY = {STATE_UNKNOWN, STATE_UNAVAILABLE, "0"}


@pytest.fixture
def jolpica(monkeypatch, freezer, enable_custom_integrations):
    """The schedule can advance before the other current endpoints."""
    freezer.move_to("2026-12-31T12:00:00Z")
    source = SimpleNamespace(
        calendar="2026", current="2026", calls=[], fallback=False, overrides={}
    )

    async def get_json(_client, url, **kwargs):
        request = URL(url)
        source.calls.append(request.path)
        if request.path == "/f1/alpha/core/sessions/":
            return {"metadata": {"total_pages": 1}, "data": []}
        route = request.name
        season = request.parts[3]
        if route == "current.json":
            if source.calendar is None:
                raise TimeoutError
            season = source.calendar
        elif season == "current":
            season = source.overrides.get(route, source.current)
        elif source.fallback:
            raise JolpicaRouteNotFoundError("Season route not yet available")
        race = {
            "season": season,
            "round": "1",
            "raceName": f"GP {season}",
            "date": f"{season}-03-14",
            "time": "15:00:00Z",
        }
        result = {
            "position": "1",
            "positionText": "1",
            "points": "25",
            "Driver": {
                "driverId": "test_driver",
                "code": "TST",
                "familyName": f"Winner {season}",
            },
            "Constructor": {"constructorId": "test_team", "name": "Test Team"},
        }
        # The same driver and team score 33 in 2026 and 25 in 2027.
        ready = race["date"] < dt_util.utcnow().date().isoformat()
        if route.endswith("standings.json"):
            key = (
                "DriverStandings"
                if route == "driverstandings.json"
                else "ConstructorStandings"
            )
            row = {**result, "points": "33" if season == "2026" else "25"}
            lists = [{"season": season, "round": "1", key: [row]}] if ready else []
            table = {"StandingsTable": {"season": season, "StandingsLists": lists}}
            total = len(lists)
        else:
            if route == "results.json":
                races = [{**race, "Results": [result]}] if ready else []
            elif route == "sprint.json":
                races = (
                    [{**race, "SprintResults": [{**result, "points": "8"}]}]
                    if season == "2026"
                    else []
                )
            else:
                assert route == "current.json"
                races = [race]
            table = {"RaceTable": {"season": season, "Races": races}}
            total = len(races)
        return {
            "MRData": {
                **table,
                "total": str(total),
                "limit": request.query.get("limit", "100"),
                "offset": request.query.get("offset", "0"),
            }
        }

    monkeypatch.setattr(JolpicaClient, "async_get_json", get_json)
    return source


@asynccontextmanager
async def _entry(hass, *enabled):
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=4,
        data={"sensor_name": "F1", "data_choice_version": 1},
        options={"disabled_sensors": sorted(SUPPORTED_SENSOR_KEYS - set(enabled))},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    try:
        await hass.async_block_till_done(wait_background_tasks=True)
        yield entry
    finally:
        assert await hass.config_entries.async_unload(entry.entry_id)


async def _advance(hass, freezer, when):
    freezer.move_to(when)
    async_fire_time_changed(hass, dt_util.utcnow())
    await hass.async_block_till_done(wait_background_tasks=True)


@pytest.mark.parametrize(
    ("key", "control"),
    [
        ("season_results", None),
        ("sprint_results", None),
        ("driver_points_progression", None),
        ("constructor_points_progression", None),
        ("season_results", "calendar"),
        ("season_results", "current_season"),
    ],
)
async def test_results_follow_schedule_without_an_open_dashboard(
    hass, freezer, jolpica, key, control
):
    """The active sensor must follow the schedule even as its only consumer."""
    schedule = "/ergast/f1/current.json"
    entity_id = f"sensor.f1_{key}"
    async with _entry(hass, key, control):
        assert hass.states.get(entity_id).state == "1"
        assert jolpica.calls.count(schedule) == 1
        jolpica.current = jolpica.calendar = "2027"
        await _advance(hass, freezer, "2027-01-01T01:00:00Z")
        assert jolpica.calls.count(schedule) == 1
        await _advance(hass, freezer, "2027-01-01T13:00:00Z")
        assert jolpica.calls.count(schedule) == 2
        endpoint = "sprint" if key == "sprint_results" else "results"
        assert f"/ergast/f1/2027/{endpoint}.json" in jolpica.calls
        state = hass.states.get(entity_id)
        assert state.state == (STATE_UNKNOWN if key in _POINTS else "0")
        assert not state.attributes.get("races")
        assert not state.attributes.get("rounds")


@pytest.mark.parametrize("key", ["season_results", "sprint_results"])
async def test_result_card_keeps_schedule_until_last_consumer_leaves(
    hass, freezer, jolpica, key
):
    """Closing a separate calendar card must not freeze the result card's year."""
    async with _entry(hass) as entry:
        assert not jolpica.calls
        store = entry.runtime_data.card_data
        close_calendar = store.subscribe(["current_season"], lambda _message: None)
        close_results = store.subscribe([key], lambda _message: None)
        try:
            await hass.async_block_till_done(wait_background_tasks=True)
            assert jolpica.calls.count("/ergast/f1/current.json") == 1
            assert store.snapshot(key)["payload"]["state"] == 1
            close_calendar()
            jolpica.current = jolpica.calendar = "2027"
            await _advance(hass, freezer, "2027-01-01T13:00:00Z")
            assert store.snapshot(key)["payload"]["state"] == 0
            assert jolpica.calls.count("/ergast/f1/current.json") == 2
        finally:
            close_calendar()
            close_results()
        await hass.async_block_till_done(wait_background_tasks=True)
        jolpica.calls.clear()
        await _advance(hass, freezer, "2027-01-02T14:00:00Z")
        assert not jolpica.calls


async def test_last_result_cannot_reappear_after_waiting_for_summary_storage(
    hass, freezer, jolpica, monkeypatch
):
    """The calendar may change after validation while the summary is being saved."""
    async with _entry(hass, "current_season", "last_race_results") as entry:
        registry = hass.data[DOMAIN][entry.entry_id]
        last = registry["last_race_coordinator"]
        started = asyncio.Event()
        release = asyncio.Event()

        async def hold_summary(_payload):
            started.set()
            await release.wait()

        monkeypatch.setattr(last, "observe_race_summary", hold_summary)
        assert hass.states.get("sensor.f1_last_race_results").state == "Winner 2026"
        jolpica.calendar = "2027"
        freezer.move_to("2027-01-02T12:00:00Z")
        pending = hass.async_create_task(last.async_refresh())
        try:
            await asyncio.wait_for(started.wait(), timeout=5)
            await registry["race_coordinator"].async_refresh()
        finally:
            release.set()
            await pending
        await hass.async_block_till_done(wait_background_tasks=True)
        assert last.data is None
        assert hass.states.get("sensor.f1_last_race_results").state in _EMPTY


async def test_first_calendar_after_timeout_reconciles_already_loaded_results(
    hass, freezer, jolpica
):
    """Without a previous calendar, compare the first good one with live data."""
    jolpica.calendar = None
    async with _entry(hass, "current_season", "driver_standings", "season_results"):
        assert hass.states.get("sensor.f1_driver_standings").state == "1"
        assert hass.states.get("sensor.f1_season_results").state == "1"
        jolpica.current = jolpica.calendar = "2027"
        await _advance(hass, freezer, "2027-01-01T01:00:00Z")
        assert (
            hass.states.get("sensor.f1_current_season").attributes["season"] == "2027"
        )
        assert hass.states.get("sensor.f1_driver_standings").state == "0"
        assert hass.states.get("sensor.f1_season_results").state == "0"


@pytest.mark.parametrize("key", ["season_results", "sprint_results"])
async def test_calendar_rejects_last_season_from_fallback(hass, freezer, jolpica, key):
    """A missing year-specific route must not poison the shared /current cache."""
    jolpica.calendar = "2027"
    jolpica.fallback = True
    freezer.move_to("2027-01-02T00:00:00Z")
    async with _entry(hass, key):
        assert hass.states.get(f"sensor.f1_{key}").state == STATE_UNAVAILABLE
        jolpica.current = "2027"
        await _advance(hass, freezer, "2027-01-02T01:01:00Z")
        assert hass.states.get(f"sensor.f1_{key}").state == "0"


@pytest.mark.parametrize("late_card", [False, True])
async def test_points_never_mix_seasons_while_waiting_for_the_first_calendar(
    hass, freezer, jolpica, late_card
):
    """A missing calendar or a late subscription must not turn 25 points into 33."""
    freezer.move_to("2027-03-15T12:00:00Z")
    jolpica.calendar = "2027" if late_card else None
    jolpica.overrides = {"results.json": "2027", "sprint.json": "2027"}
    standings = {"driver_standings", "constructor_standings"}
    sensors = standings if late_card else standings | _POINTS.keys()
    async with _entry(hass, *sensors) as entry:
        store = entry.runtime_data.card_data
        unsubscribe = store.subscribe(list(_POINTS), lambda _message: None)
        try:
            await hass.async_block_till_done(wait_background_tasks=True)
            for key, (group, identity) in _POINTS.items():
                attrs = store.snapshot(key)["payload"]["attributes"]
                assert attrs["season"] == "2027"
                assert attrs[group][identity]["points_per_round"] == [25]
                if not late_card:
                    sensor = hass.states.get(f"sensor.f1_{key}")
                    assert sensor.attributes[group][identity]["points_per_round"] == [
                        25
                    ]
            jolpica.current = jolpica.calendar = "2027"
            await _advance(hass, freezer, "2027-03-15T13:03:00Z")
            for key in standings:
                assert (
                    hass.states.get(f"sensor.f1_{key}").attributes["season"] == "2027"
                )
        finally:
            unsubscribe()


async def test_lagging_current_data_is_not_published_or_cached_for_another_day(
    hass, freezer, jolpica
):
    """Do not apply last year's standings totals to this year's first race."""
    standings = ("driver_standings", "constructor_standings")
    async with _entry(
        hass, "current_season", "last_race_results", *standings, *_POINTS
    ):
        for key in standings:
            assert hass.states.get(f"sensor.f1_{key}").attributes["season"] == "2026"
        assert hass.states.get("sensor.f1_last_race_results").state == "Winner 2026"
        for key, (group, identity) in _POINTS.items():
            state = hass.states.get(f"sensor.f1_{key}")
            assert state.attributes[group][identity]["points_per_round"] == [33]

        jolpica.calendar = "2027"
        await _advance(hass, freezer, "2027-03-15T12:00:00Z")
        assert (
            hass.states.get("sensor.f1_current_season").attributes["season"] == "2027"
        )
        for key in (*standings, "last_race_results"):
            state = hass.states.get(f"sensor.f1_{key}")
            assert state.state in _EMPTY
            assert state.attributes.get("season") != "2026"
            assert not state.attributes.get(key)
            assert not state.attributes.get("results")
        for key, (group, identity) in _POINTS.items():
            state = hass.states.get(f"sensor.f1_{key}")
            assert state.attributes.get("season") != "2026"
            if state.state not in _EMPTY or state.attributes.get(group):
                assert state.attributes[group][identity]["points_per_round"] == [25]

        jolpica.current = "2027"
        await _advance(hass, freezer, "2027-03-15T13:01:00Z")
        for key in standings:
            assert hass.states.get(f"sensor.f1_{key}").attributes["season"] == "2027"
        assert hass.states.get("sensor.f1_last_race_results").state == "Winner 2027"
        for key, (group, identity) in _POINTS.items():
            state = hass.states.get(f"sensor.f1_{key}")
            assert state.attributes["season"] == "2027"
            assert state.attributes[group][identity]["points_per_round"] == [25]
