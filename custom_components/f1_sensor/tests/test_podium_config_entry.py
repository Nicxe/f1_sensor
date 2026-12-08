"""Grand Prix notification through normal Home Assistant config entry setup."""

import json
from pathlib import Path
import re

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import callback
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.f1_sensor.const import (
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
