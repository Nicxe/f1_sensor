"""Grand Prix notification through normal Home Assistant config entry setup."""

import asyncio
from copy import deepcopy
from datetime import timedelta
import json
from pathlib import Path
import re

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import callback
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.f1_sensor import _NO_SPOILER_MANAGER_KEY
from custom_components.f1_sensor.const import (
    API_URL,
    DOMAIN,
    LAST_RACE_RESULTS_URL,
    SUPPORTED_SENSOR_KEYS,
)
from custom_components.f1_sensor.jolpica import JolpicaClient

SCHEDULE_URL = f"{API_URL}?limit=100"


@pytest.fixture
def jolpica_responses(monkeypatch, aioclient_mock):
    """Control result and calendar availability at the normal HTTP client boundary."""
    responses = {}
    requests = []
    aioclient_mock.get(re.compile(r"https://.*"), json={"Meetings": []})

    async def get_result(_client, url, **kwargs):
        if "/alpha/" in url:
            return {"metadata": {"total_pages": 1}, "data": []}
        assert url in {LAST_RACE_RESULTS_URL, SCHEDULE_URL}
        requests.append(url)
        if url not in responses:
            raise TimeoutError
        return responses[url]

    monkeypatch.setattr(JolpicaClient, "async_get_json", get_result)
    return responses, requests


@pytest.fixture
def australia_results():
    return json.loads(
        (
            Path(__file__).parent / "fixtures" / "jolpica_2026_australia_results.json"
        ).read_text()
    )


def result_entry(hass, sensors):
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=4,
        data={"sensor_name": "F1", "data_choice_version": 1},
        options={"disabled_sensors": sorted(SUPPORTED_SENSOR_KEYS - sensors)},
    )
    entry.add_to_hass(hass)
    return entry


@pytest.mark.parametrize(
    "first_response",
    [
        "empty",
        "previous-season",
        "archive",
        "missing-round",
        "timeout",
        "published",
        "cached",
        "empty-while-protected",
        "published-while-protected",
    ],
)
async def test_first_activation_during_the_season_opener(
    hass,
    enable_custom_integrations,
    freezer,
    australia_results,
    podium_races,
    jolpica_responses,
    first_response,
):
    """Only a current result read confirming an unpublished opener arms the event."""
    freezer.move_to("2026-03-08T04:30:00Z")
    entry = result_entry(hass, {"last_race_results"})
    responses, requests = jolpica_responses
    if first_response in {"empty-while-protected", "published-while-protected"}:
        await Store(hass, 1, "f1_sensor_no_spoiler_v1").async_save({"active": True})
    empty = {
        "MRData": {
            "series": "f1",
            "url": "https://api.jolpi.ca/ergast/f1/current/last/results/",
            "limit": "100",
            "offset": "0",
            "total": "0",
            "RaceTable": {"season": "2026", "round": "1", "Races": []},
        },
    }
    if first_response == "previous-season":
        empty["MRData"]["RaceTable"]["season"] = "2025"
    elif first_response == "archive":
        empty["MRData"]["url"] = australia_results["MRData"]["url"]
    elif first_response == "missing-round":
        del empty["MRData"]["RaceTable"]["round"]
    elif first_response == "cached":
        store = Store(hass, 1, f"{DOMAIN}_{entry.entry_id}_http_cache_v1")
        await store.async_save(
            {
                LAST_RACE_RESULTS_URL: {
                    "data": empty,
                    "saved_at": dt_util.utcnow().timestamp() - 300,
                    "ttl_seconds": 3600,
                }
            }
        )
    if first_response != "timeout":
        responses[LAST_RACE_RESULTS_URL] = (
            australia_results if first_response == "published" else empty
        )
    try:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
        assert requests == (
            [] if first_response == "cached" else [LAST_RACE_RESULTS_URL]
        )
        assert podium_races == []

        spoiler = hass.data[DOMAIN][_NO_SPOILER_MANAGER_KEY]
        if first_response == "empty-while-protected":
            await spoiler.async_set_active(False)
            await hass.async_block_till_done(wait_background_tasks=True)
        responses[LAST_RACE_RESULTS_URL] = australia_results
        freezer.move_to("2026-03-09T08:30:00Z")
        await entry.runtime_data.legacy["last_race_coordinator"].async_refresh()
        await hass.async_block_till_done(wait_background_tasks=True)
        if first_response == "published-while-protected":
            assert podium_races == []
            await spoiler.async_set_active(False)
            await hass.async_block_till_done(wait_background_tasks=True)
        assert hass.states.get("sensor.f1_last_race_results").state == "Russell"
        assert podium_races == (
            ["2026-1"] if first_response in {"empty", "empty-while-protected"} else []
        )
    finally:
        if entry.state is ConfigEntryState.LOADED:
            await hass.config_entries.async_unload(entry.entry_id)


@pytest.mark.parametrize(
    "with_timestamp", [True, False], ids=["before-opt-in", "unknown"]
)
async def test_cached_previous_race_cannot_establish_publication_at_opt_in(
    hass,
    enable_custom_integrations,
    freezer,
    australia_results,
    china_weekend,
    jolpica_responses,
    podium_races,
    with_timestamp,
):
    """China is already published at opt-in, while the entry cache still holds Australia."""
    freezer.move_to("2026-03-15T10:00:00Z")
    entry = result_entry(hass, {"last_race_results"})
    responses, requests = jolpica_responses
    _, responses[LAST_RACE_RESULTS_URL] = china_weekend
    cache = {"data": australia_results, "ttl_seconds": 3600}
    if with_timestamp:
        cache["saved_at"] = dt_util.utcnow().timestamp() - 1200
    await Store(hass, 1, f"{DOMAIN}_{entry.entry_id}_http_cache_v1").async_save(
        {LAST_RACE_RESULTS_URL: cache}
    )
    try:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
        assert requests == []
        sensor = "sensor.f1_last_race_results"
        assert hass.states.get(sensor).attributes["round"] == "1"

        freezer.move_to("2026-03-15T12:00:00Z")
        await entry.runtime_data.legacy["last_race_coordinator"].async_refresh()
        await hass.async_block_till_done(wait_background_tasks=True)
        assert requests == [LAST_RACE_RESULTS_URL]
        assert hass.states.get(sensor).attributes["round"] == "2"
        assert podium_races == []
    finally:
        if entry.state is ConfigEntryState.LOADED:
            await hass.config_entries.async_unload(entry.entry_id)


async def test_last_race_sensor_delivers_one_summary_across_reload(
    hass,
    enable_custom_integrations,
    aioclient_mock,
    monkeypatch,
    freezer,
    australia_results,
):
    """The result-only installation can recover and notify without a calendar fetch."""
    freezer.move_to("2026-03-06T12:00:00Z")
    entry = result_entry(hass, {"last_race_results"})
    aioclient_mock.get(re.compile(r"https://.*"), json={"Meetings": []})
    requests = []
    published = False
    events = []

    async def get_result(_client, url, **kwargs):
        requests.append(url)
        assert url == LAST_RACE_RESULTS_URL
        if not published:
            raise TimeoutError
        return australia_results

    @callback
    def receive_summary(event):
        events.append(event.data)

    monkeypatch.setattr(JolpicaClient, "async_get_json", get_result)
    unsubscribe = hass.bus.async_listen("f1_sensor_race_summary", receive_summary)
    try:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
        assert not events

        freezer.move_to("2026-03-08T08:30:00Z")
        published = True
        coordinator = entry.runtime_data.legacy["last_race_coordinator"]
        await coordinator.async_refresh()
        await hass.async_block_till_done(wait_background_tasks=True)
        assert hass.states.get("sensor.f1_last_race_results").state == "Russell"
        assert len(events) == 1
        assert events[0]["race_id"] == "2026-1"
        assert events[0]["winner"]["driver_id"] == "russell"
        assert [row["driver_id"] for row in events[0]["podium"]] == [
            "russell",
            "antonelli",
            "leclerc",
        ]

        await coordinator.async_refresh()
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
        assert len(events) == 1
        assert requests == [LAST_RACE_RESULTS_URL] * 2
    finally:
        unsubscribe()
        if entry.state is ConfigEntryState.LOADED:
            assert await hass.config_entries.async_unload(entry.entry_id)


async def test_card_result_read_keeps_podium_disabled(
    hass,
    enable_custom_integrations,
    aioclient_mock,
    monkeypatch,
    freezer,
    australia_results,
):
    """Opening the card can read results without enabling the automation event."""
    freezer.move_to("2026-03-06T12:00:00Z")
    entry = result_entry(hass, set())
    aioclient_mock.get(re.compile(r"https://.*"), json={"Meetings": []})
    requests = []
    events = []

    async def get_result(_client, url, **kwargs):
        requests.append(url)
        assert url == LAST_RACE_RESULTS_URL
        return australia_results

    monkeypatch.setattr(JolpicaClient, "async_get_json", get_result)
    unsubscribe = hass.bus.async_listen("f1_sensor_race_summary", events.append)
    try:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
        assert not requests
        freezer.move_to("2026-03-08T08:30:00Z")
        card = entry.runtime_data.card_data
        close_card = card.subscribe(["last_race_results"], lambda _data: None)
        try:
            await hass.async_block_till_done(wait_background_tasks=True)
            assert requests == [LAST_RACE_RESULTS_URL]
            assert card.snapshot("last_race_results")["status"] == "ready"
            assert not events
        finally:
            close_card()
    finally:
        unsubscribe()
        if entry.state is ConfigEntryState.LOADED:
            assert await hass.config_entries.async_unload(entry.entry_id)


async def test_reenabling_last_race_results_starts_with_a_silent_baseline(
    hass,
    enable_custom_integrations,
    aioclient_mock,
    monkeypatch,
    freezer,
    australia_results,
):
    """The result published while this entry was opted out does not notify."""
    freezer.move_to("2026-03-06T12:00:00Z")
    entry = result_entry(hass, {"last_race_results"})
    aioclient_mock.get(re.compile(r"https://.*"), json={"Meetings": []})
    published = False
    requests = []
    events = []

    async def get_result(_client, url, **kwargs):
        requests.append(url)
        assert url == LAST_RACE_RESULTS_URL
        if not published:
            raise TimeoutError
        return australia_results

    @callback
    def receive_summary(event):
        events.append(event.data)

    monkeypatch.setattr(JolpicaClient, "async_get_json", get_result)
    unsubscribe = hass.bus.async_listen("f1_sensor_race_summary", receive_summary)
    try:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
        assert len(requests) == 1

        hass.config_entries.async_update_entry(
            entry, options={"disabled_sensors": sorted(SUPPORTED_SENSOR_KEYS)}
        )
        await hass.async_block_till_done(wait_background_tasks=True)
        assert "race_summary_tracker" not in entry.runtime_data.legacy
        assert len(requests) == 1

        freezer.move_to("2026-03-08T12:00:00Z")
        published = True
        hass.config_entries.async_update_entry(
            entry,
            options={
                "disabled_sensors": sorted(
                    SUPPORTED_SENSOR_KEYS - {"last_race_results"}
                )
            },
        )
        await hass.async_block_till_done(wait_background_tasks=True)
        assert entry.state is ConfigEntryState.LOADED
        assert "race_summary_tracker" in entry.runtime_data.legacy
        assert hass.states.get("sensor.f1_last_race_results").state == "Russell"
        assert len(requests) == 2
        assert events == []
    finally:
        unsubscribe()
        if entry.state is ConfigEntryState.LOADED:
            await hass.config_entries.async_unload(entry.entry_id)


@pytest.fixture
def china_weekend(australia_results):
    """Two rounds in the calendar and a second classification derived from our fixture."""
    original = australia_results["MRData"]["RaceTable"]["Races"][0]
    australia = {
        key: original[key] for key in ("season", "round", "date", "time", "raceName")
    }
    china = {
        "season": "2026",
        "round": "2",
        "raceName": "Chinese Grand Prix",
        "date": "2026-03-15",
        "time": "07:00:00Z",
    }
    calendar = {
        "MRData": {
            "limit": "100",
            "offset": "0",
            "total": "2",
            "RaceTable": {"season": "2026", "Races": [australia, china]},
        }
    }
    # Reuse the classified drivers to exercise identical winners across two rounds.
    second = {
        "MRData": {
            **australia_results["MRData"],
            "RaceTable": {
                "season": "2026",
                "round": "2",
                "Races": [{**china, "Results": original["Results"]}],
            },
        }
    }
    return calendar, second


@pytest.fixture
def podium_races(hass):
    events = []

    @callback
    def receive_summary(event):
        events.append(event.data["race_id"])

    unsubscribe = hass.bus.async_listen("f1_sensor_race_summary", receive_summary)
    yield events
    unsubscribe()


@pytest.mark.freeze_time(real_asyncio=True)
@pytest.mark.parametrize(
    "first_result", [True, False], ids=["results-first", "calendar-first"]
)
async def test_cold_restart_matches_the_demanded_calendar_before_notifying(
    hass,
    enable_custom_integrations,
    aioclient_mock,
    monkeypatch,
    freezer,
    australia_results,
    china_weekend,
    podium_races,
    first_result,
):
    """A previous published result must stay silent after the next race has begun."""
    freezer.move_to("2026-03-06T12:00:00Z")
    entry = result_entry(hass, {"last_race_results", "current_season"})
    aioclient_mock.get(re.compile(r"https://.*"), json={"Meetings": []})
    calendar, _ = china_weekend
    restarting = False
    slow_request = asyncio.Event()
    release = asyncio.Event()
    requests = []
    schedule_url = f"{API_URL}?limit=100"

    async def get_result(_client, url, **kwargs):
        if not restarting:
            raise TimeoutError
        if "/alpha/" in url:
            return {"metadata": {"total_pages": 1}, "data": []}
        requests.append(url)
        assert url in {schedule_url, LAST_RACE_RESULTS_URL}
        if (url == schedule_url) == first_result:
            slow_request.set()
            await release.wait()
        return calendar if url == schedule_url else australia_results

    monkeypatch.setattr(JolpicaClient, "async_get_json", get_result)
    try:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
        assert await hass.config_entries.async_unload(entry.entry_id)

        freezer.move_to("2026-03-15T09:00:00Z")
        restarting = True
        assert await hass.config_entries.async_setup(entry.entry_id)
        async with asyncio.timeout(5):
            await slow_request.wait()
            first = entry.runtime_data.legacy[
                "last_race_coordinator" if first_result else "race_coordinator"
            ]
            if first.data is None:
                ready = asyncio.Event()
                cancel = first.async_add_listener(ready.set)
                try:
                    await ready.wait()
                finally:
                    cancel()
        assert first.last_update_success and first.data
        release.set()
        await hass.async_block_till_done(wait_background_tasks=True)
        assert sorted(requests) == sorted([schedule_url, LAST_RACE_RESULTS_URL])
        assert hass.states.get("sensor.f1_last_race_results").state == "Russell"
        assert not podium_races
    finally:
        release.set()
        if entry.state is ConfigEntryState.LOADED:
            await hass.config_entries.async_unload(entry.entry_id)


@pytest.mark.parametrize(
    "include_calendar", [True, False], ids=["with-calendar", "result-only"]
)
async def test_mid_race_activation_observing_australia_then_china_notifies_china(
    hass,
    enable_custom_integrations,
    aioclient_mock,
    monkeypatch,
    freezer,
    australia_results,
    china_weekend,
    podium_races,
    include_calendar,
):
    """The actual previous race is a baseline when China is first published later."""
    freezer.move_to("2026-03-15T07:30:00Z")
    selected = {"last_race_results"}
    if include_calendar:
        selected.add("current_season")
    entry = result_entry(hass, selected)
    aioclient_mock.get(re.compile(r"https://.*"), json={"Meetings": []})
    calendar, china = china_weekend
    published = australia_results

    async def get_result(_client, url, **kwargs):
        if "/alpha/" in url:
            return {"metadata": {"total_pages": 1}, "data": []}
        if url == f"{API_URL}?limit=100":
            assert include_calendar
            return calendar
        assert url == LAST_RACE_RESULTS_URL
        return published

    monkeypatch.setattr(JolpicaClient, "async_get_json", get_result)
    try:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
        assert hass.states.get("sensor.f1_last_race_results").state == "Russell"
        assert not podium_races

        freezer.move_to("2026-03-16T09:00:00Z")
        published = china
        await entry.runtime_data.legacy["last_race_coordinator"].async_refresh()
        await hass.async_block_till_done(wait_background_tasks=True)
        assert podium_races == ["2026-2"]
    finally:
        if entry.state is ConfigEntryState.LOADED:
            await hass.config_entries.async_unload(entry.entry_id)


@pytest.mark.parametrize(
    "old_round", [True, False], ids=["older-round", "same-round-withdrawal"]
)
async def test_calendar_recovery_matches_the_newest_observed_result(
    hass,
    enable_custom_integrations,
    aioclient_mock,
    monkeypatch,
    freezer,
    australia_results,
    china_weekend,
    podium_races,
    old_round,
):
    """Keep China's result through a stale Australian read, honoring a withdrawal."""
    freezer.move_to("2026-03-06T12:00:00Z")
    entry = result_entry(hass, {"last_race_results", "current_season"})
    aioclient_mock.get(re.compile(r"https://.*"), json={"Meetings": []})
    calendar, china = china_weekend
    available = False
    published = china
    requested = []
    schedule_url = f"{API_URL}?limit=100"

    async def get_result(_client, url, **kwargs):
        if not available:
            raise TimeoutError
        if "/alpha/" in url:
            return {"metadata": {"total_pages": 1}, "data": []}
        requested.append(url)
        if url == schedule_url:
            return calendar
        assert url == LAST_RACE_RESULTS_URL
        return published

    monkeypatch.setattr(JolpicaClient, "async_get_json", get_result)
    try:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
        available = True
        freezer.move_to("2026-03-15T09:00:00Z")
        runtime = entry.runtime_data.legacy
        results = runtime["last_race_coordinator"]
        await results.async_refresh()
        assert results.last_update_success
        assert not podium_races

        freezer.move_to("2026-03-16T10:00:00Z")
        if old_round:
            published = australia_results
        else:
            published = deepcopy(china)
            published["MRData"]["total"] = "0"
            published["MRData"]["RaceTable"]["Races"][0]["Results"] = []
        await results.async_refresh()
        assert results.last_update_success
        assert not podium_races

        await runtime["race_coordinator"].async_refresh()
        await hass.async_block_till_done(wait_background_tasks=True)
        assert requested == [LAST_RACE_RESULTS_URL, LAST_RACE_RESULTS_URL, schedule_url]
        assert podium_races == (["2026-2"] if old_round else [])
    finally:
        if entry.state is ConfigEntryState.LOADED:
            await hass.config_entries.async_unload(entry.entry_id)


@pytest.mark.parametrize(
    "protected", [False, True], ids=["elapsed-delay", "no-spoiler"]
)
async def test_calendar_recovery_preserves_delay_and_spoiler_choices(
    hass,
    enable_custom_integrations,
    freezer,
    australia_results,
    china_weekend,
    podium_races,
    jolpica_responses,
    protected,
):
    """A later calendar read can confirm China after the original delay expired."""
    freezer.move_to("2026-03-08T10:00:00Z")
    entry = result_entry(hass, {"last_race_results", "current_season"})
    responses, _ = jolpica_responses
    responses[LAST_RACE_RESULTS_URL] = australia_results
    calendar, china = china_weekend
    try:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
        runtime = entry.runtime_data.legacy
        await runtime["race_summary_delay"].async_set_delay(60)

        freezer.move_to("2026-03-15T10:00:00Z")
        responses[LAST_RACE_RESULTS_URL] = china
        await runtime["last_race_coordinator"].async_refresh()
        await hass.async_block_till_done(wait_background_tasks=True)
        assert not podium_races
        if protected:
            spoiler = hass.data[DOMAIN][_NO_SPOILER_MANAGER_KEY]
            await spoiler.async_set_active(True)
            await hass.async_block_till_done(wait_background_tasks=True)
            await spoiler.async_set_active(False)
            await hass.async_block_till_done(wait_background_tasks=True)

        freezer.tick(timedelta(seconds=90))
        responses[SCHEDULE_URL] = calendar
        await runtime["race_coordinator"].async_refresh()
        await hass.async_block_till_done(wait_background_tasks=True)
        assert runtime["race_coordinator"].last_update_success
        expected = [] if protected else ["2026-2"]
        assert podium_races == expected

        freezer.tick(timedelta(seconds=61))
        async_fire_time_changed(hass, dt_util.utcnow())
        await hass.async_block_till_done(wait_background_tasks=True)
        assert podium_races == expected
    finally:
        if entry.state is ConfigEntryState.LOADED:
            await hass.config_entries.async_unload(entry.entry_id)


async def test_opt_out_retires_the_podium_already_waiting_for_live_delay(
    hass,
    enable_custom_integrations,
    freezer,
    australia_results,
    china_weekend,
    podium_races,
    jolpica_responses,
):
    """A stale result after opting back in cannot re-arm a previously seen podium."""
    freezer.move_to("2026-03-08T10:00:00Z")
    entry = result_entry(hass, {"last_race_results"})
    responses, _ = jolpica_responses
    responses[LAST_RACE_RESULTS_URL] = australia_results
    _, china = china_weekend
    try:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
        runtime = entry.runtime_data.legacy
        await runtime["race_summary_delay"].async_set_delay(60)
        freezer.move_to("2026-03-15T10:00:00Z")
        responses[LAST_RACE_RESULTS_URL] = china
        await runtime["last_race_coordinator"].async_refresh()
        await hass.async_block_till_done(wait_background_tasks=True)
        assert not podium_races

        enabled = dict(entry.options)
        hass.config_entries.async_update_entry(
            entry, options={"disabled_sensors": sorted(SUPPORTED_SENSOR_KEYS)}
        )
        await hass.async_block_till_done(wait_background_tasks=True)
        assert "race_summary_tracker" not in entry.runtime_data.legacy
        freezer.move_to("2026-03-16T11:00:00Z")
        responses[LAST_RACE_RESULTS_URL] = australia_results
        hass.config_entries.async_update_entry(entry, options=enabled)
        await hass.async_block_till_done(wait_background_tasks=True)
        runtime = entry.runtime_data.legacy
        results = runtime["last_race_coordinator"]
        assert results.data["MRData"]["RaceTable"]["round"] == "1"
        await runtime["race_summary_delay"].async_set_delay(0)

        freezer.move_to("2026-03-17T12:00:00Z")
        responses[LAST_RACE_RESULTS_URL] = china
        await results.async_refresh()
        await hass.async_block_till_done(wait_background_tasks=True)
        assert results.data["MRData"]["RaceTable"]["round"] == "2"
        assert not podium_races
    finally:
        if entry.state is ConfigEntryState.LOADED:
            await hass.config_entries.async_unload(entry.entry_id)


@pytest.mark.freeze_time(real_asyncio=True)
@pytest.mark.parametrize(
    ("close_early", "round_number", "previous_read", "current_round"),
    [
        pytest.param(True, 2, False, 1, id="card-closed"),
        pytest.param(False, 1, False, 2, id="card-open-newer-gp"),
        pytest.param(False, 2, False, 2, id="card-open-same-gp"),
        pytest.param(False, 1, True, 2, id="reopened-newer-gp"),
        pytest.param(False, 1, True, 1, id="reopened-same-gp"),
    ],
)
async def test_calendar_card_demand_at_the_podium_deadline(
    hass,
    enable_custom_integrations,
    monkeypatch,
    freezer,
    australia_results,
    china_weekend,
    podium_races,
    jolpica_responses,
    close_early,
    round_number,
    previous_read,
    current_round,
):
    """Only a currently requested calendar can hold or confirm a delayed event."""
    freezer.move_to("2026-03-06T12:00:00Z")
    entry = result_entry(hass, {"last_race_results"})
    responses, requests = jolpica_responses
    calendar, china = china_weekend
    previous_calendar = deepcopy(calendar)
    previous_calendar["MRData"]["total"] = "1"
    previous_calendar["MRData"]["RaceTable"]["Races"].pop()
    started, release = asyncio.Event(), asyncio.Event()
    get_response = JolpicaClient.async_get_json

    async def hold_calendar(client, url, **kwargs):
        if url == SCHEDULE_URL:
            started.set()
            await release.wait()
        return await get_response(client, url, **kwargs)

    try:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
        runtime = entry.runtime_data.legacy
        if previous_read:
            responses[SCHEDULE_URL] = previous_calendar
            previous_card = entry.runtime_data.card_data.subscribe(
                ["current_season"], lambda _data: None
            )
            try:
                await hass.async_block_till_done(wait_background_tasks=True)
                assert runtime["race_coordinator"].data["MRData"]["total"] == "1"
            finally:
                previous_card()
        responses[SCHEDULE_URL] = calendar if current_round == 2 else previous_calendar
        monkeypatch.setattr(JolpicaClient, "async_get_json", hold_calendar)
        await runtime["race_summary_delay"].async_set_delay(60)
        freezer.move_to("2026-03-15T10:00:00Z")
        responses[LAST_RACE_RESULTS_URL] = (
            china if round_number == 2 else australia_results
        )
        await runtime["last_race_coordinator"].async_refresh()
        await hass.async_block_till_done(wait_background_tasks=True)
        assert not podium_races

        close_card = entry.runtime_data.card_data.subscribe(
            ["current_season"], lambda _data: None
        )
        try:
            async with asyncio.timeout(5):
                await started.wait()
            if close_early:
                close_card()
                freezer.tick(timedelta(seconds=30))
                release.set()
                await hass.async_block_till_done(wait_background_tasks=True)
            assert runtime["card_data_sources"].is_needed(
                runtime["race_coordinator"]
            ) == (not close_early)
            assert not podium_races

            freezer.move_to("2026-03-15T10:01:01Z")
            async_fire_time_changed(hass, dt_util.utcnow())
            await hass.async_block_till_done()
            if not close_early:
                assert not podium_races
                release.set()
            await hass.async_block_till_done(wait_background_tasks=True)
            assert runtime["race_coordinator"].data["MRData"]["total"] == str(
                current_round
            )
            assert requests.count(SCHEDULE_URL) == (2 if previous_read else 1)
            assert requests.count(LAST_RACE_RESULTS_URL) == 2
            expected = close_early or current_round == round_number
            assert podium_races == ([f"2026-{round_number}"] if expected else [])
        finally:
            release.set()
            close_card()
    finally:
        release.set()
        if entry.state is ConfigEntryState.LOADED:
            await hass.config_entries.async_unload(entry.entry_id)


@pytest.mark.parametrize("current_round", [1, 2], ids=["same-gp", "newer-gp"])
async def test_calendar_timeout_keeps_a_delayed_podium_pending_until_recovery(
    hass,
    enable_custom_integrations,
    freezer,
    australia_results,
    china_weekend,
    podium_races,
    jolpica_responses,
    current_round,
):
    """A failed refresh leaves an expired calendar visible but cannot confirm a GP."""
    freezer.move_to("2026-03-06T12:00:00Z")
    entry = result_entry(hass, {"last_race_results"})
    responses, requests = jolpica_responses
    calendar, _ = china_weekend
    previous = deepcopy(calendar)
    previous["MRData"]["total"] = "1"
    previous["MRData"]["RaceTable"]["Races"].pop()
    responses[SCHEDULE_URL] = previous
    try:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
        runtime = entry.runtime_data.legacy
        card = entry.runtime_data.card_data
        source = runtime["race_coordinator"]
        close_card = card.subscribe(["current_season"], lambda _data: None)
        try:
            await hass.async_block_till_done(wait_background_tasks=True)
            assert source.data["MRData"]["total"] == "1"
        finally:
            close_card()

        await runtime["race_summary_delay"].async_set_delay(60)
        freezer.move_to("2026-03-15T10:00:00Z")
        responses[LAST_RACE_RESULTS_URL] = australia_results
        await runtime["last_race_coordinator"].async_refresh()
        del responses[SCHEDULE_URL]
        close_card = card.subscribe(["current_season"], lambda _data: None)
        try:
            await hass.async_block_till_done(wait_background_tasks=True)
            assert not source.last_update_success
            assert source.data["MRData"]["total"] == "1"
            freezer.tick(timedelta(seconds=61))
            async_fire_time_changed(hass, dt_util.utcnow())
            await hass.async_block_till_done(wait_background_tasks=True)
            assert not podium_races

            responses[SCHEDULE_URL] = calendar if current_round == 2 else previous
            await source.async_refresh()
            await hass.async_block_till_done(wait_background_tasks=True)
            assert source.last_update_success
            assert source.data["MRData"]["total"] == str(current_round)
            assert requests.count(SCHEDULE_URL) == 3
            assert requests.count(LAST_RACE_RESULTS_URL) == 2
            assert podium_races == (["2026-1"] if current_round == 1 else [])
        finally:
            close_card()
    finally:
        if entry.state is ConfigEntryState.LOADED:
            await hass.config_entries.async_unload(entry.entry_id)


async def test_closed_calendar_card_does_not_block_the_next_seasons_podium(
    hass,
    enable_custom_integrations,
    freezer,
    australia_results,
    podium_races,
    jolpica_responses,
):
    """A result-only installation can leave last season's calendar unpolled."""
    freezer.move_to("2025-12-10T12:00:00Z")
    entry = result_entry(hass, {"last_race_results"})
    responses, requests = jolpica_responses
    finale = {
        "season": "2025",
        "round": "24",
        "raceName": "Abu Dhabi Grand Prix",
        "date": "2025-12-07",
        "time": "13:00:00Z",
    }
    previous = deepcopy(australia_results)
    table = previous["MRData"]["RaceTable"]
    table.update(season="2025", round="24")
    table["Races"][0].update(finale)
    responses[LAST_RACE_RESULTS_URL] = previous
    responses[SCHEDULE_URL] = {
        "MRData": {
            "limit": "100",
            "offset": "0",
            "total": "1",
            "RaceTable": {"season": "2025", "Races": [finale]},
        }
    }
    try:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
        runtime = entry.runtime_data.legacy
        calendar = runtime["race_coordinator"]
        close_card = entry.runtime_data.card_data.subscribe(
            ["current_season"], lambda _data: None
        )
        try:
            await hass.async_block_till_done(wait_background_tasks=True)
            assert calendar.data["MRData"]["RaceTable"]["season"] == "2025"
        finally:
            close_card()
        assert not runtime["card_data_sources"].is_needed(calendar)

        freezer.move_to("2026-03-08T09:00:00Z")
        responses[LAST_RACE_RESULTS_URL] = australia_results
        await runtime["last_race_coordinator"].async_refresh()
        await hass.async_block_till_done(wait_background_tasks=True)
        assert requests == [LAST_RACE_RESULTS_URL, SCHEDULE_URL, LAST_RACE_RESULTS_URL]
        assert hass.states.get("sensor.f1_last_race_results").state == "Russell"
        assert podium_races == ["2026-1"]
    finally:
        if entry.state is ConfigEntryState.LOADED:
            await hass.config_entries.async_unload(entry.entry_id)
