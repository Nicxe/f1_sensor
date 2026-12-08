"""Grand Prix notification through normal Home Assistant config entry setup."""

import asyncio
from copy import deepcopy
import json
from pathlib import Path
import re

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import callback
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.f1_sensor.const import (
    API_URL,
    DOMAIN,
    LAST_RACE_RESULTS_URL,
    SUPPORTED_SENSOR_KEYS,
)
from custom_components.f1_sensor.jolpica import JolpicaClient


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
