"""Season identity checks for restored standings charts."""

from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import State
import pytest
from yarl import URL

from custom_components.f1_sensor.const import DOMAIN, SUPPORTED_SENSOR_KEYS
from custom_components.f1_sensor.jolpica import JolpicaClient
from custom_components.f1_sensor.tests.ha_helpers import (
    MockConfigEntry,
    mock_restore_cache,
)

_KEYS = {"driver_points_progression", "constructor_points_progression"}


@pytest.mark.parametrize(
    ("calendar_year", "results_year", "saved_year", "restore"),
    [
        ("2027", "2027", "2026", False),
        ("2027", None, "2026", False),
        (None, "2027", "2026", False),
        ("2027", "2026", "2026", False),
        ("2027", "2026", "2027", False),
        ("2027", "2027", None, False),
        (None, None, "2026", False),
        ("2026", "2026", 2026, True),
        (None, "2026", "2026", True),
        ("2026", None, "2026", True),
        (None, None, None, True),
    ],
)
async def test_points_restore_respects_season(
    hass,
    freezer,
    enable_custom_integrations,
    monkeypatch,
    calendar_year,
    results_year,
    saved_year,
    restore,
):
    """Keep compatible restores without republishing old rounds on startup or reload."""
    freezer.move_to("2026-12-31T12:00:00Z" if restore else "2027-01-02T00:00:00Z")
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=4,
        data={"sensor_name": "F1", "data_choice_version": 1},
        options={"disabled_sensors": sorted(SUPPORTED_SENSOR_KEYS - _KEYS)},
    )
    entry.add_to_hass(hass)
    saved = {"rounds": [{"round": 23}], "series": {"labels": ["R23"]}}
    if saved_year is not None:
        saved["season"] = saved_year
    entity_ids = [f"sensor.f1_{key}" for key in _KEYS]
    mock_restore_cache(
        hass, [State(entity_id, "23", saved) for entity_id in entity_ids]
    )

    async def get_json(_client, url, **kwargs):
        request = URL(url)
        metadata = {"total": "0", "limit": request.query["limit"], "offset": "0"}
        year = calendar_year if request.name == "current.json" else results_year
        season = {"season": year} if year is not None else {}
        if request.name.endswith("standings.json"):
            metadata["StandingsTable"] = {**season, "StandingsLists": []}
        else:
            metadata["RaceTable"] = {**season, "Races": []}
        return {"MRData": metadata}

    monkeypatch.setattr(JolpicaClient, "async_get_json", get_json)
    assert await hass.config_entries.async_setup(entry.entry_id)
    try:
        await hass.async_block_till_done(wait_background_tasks=True)
        if restore:
            for entity_id in entity_ids:
                state = hass.states.get(entity_id)
                assert state.state == "23"
                assert state.attributes["series"] == saved["series"]
            # Reload with an expired HTTP cache and the old entity states still saved.
            calendar_year = results_year = "2027"
            freezer.move_to("2027-01-02T00:00:00Z")
            assert await hass.config_entries.async_reload(entry.entry_id)
            await hass.async_block_till_done(wait_background_tasks=True)

        for entity_id in entity_ids:
            state = hass.states.get(entity_id)
            if calendar_year and results_year and calendar_year != results_year:
                assert state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE)
            else:
                assert state.state == STATE_UNKNOWN
            assert not state.attributes.get("rounds")
            assert not state.attributes.get("series", {}).get("labels")
    finally:
        assert await hass.config_entries.async_unload(entry.entry_id)
