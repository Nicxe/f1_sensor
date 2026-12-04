"""Verify HA-visible observations when the public schedule is between sessions."""

from datetime import timedelta
import re
from unittest.mock import AsyncMock

from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.f1_sensor.const import DOMAIN
from custom_components.f1_sensor.live_window import LiveSessionSupervisor


async def test_public_schedule_idle_at_cold_start_and_after_reload(
    hass, enable_custom_integrations, aioclient_mock, monkeypatch
):
    start = dt_util.utcnow() + timedelta(days=2)
    aioclient_mock.get(
        "https://api.formula1.com/v1/event-tracker",
        json={
            "race": {"meetingName": "Grand Prix", "meetingKey": 1284},
            "event": {
                "timetables": [
                    {
                        "meetingSessionKey": 11280,
                        "description": "Practice 1",
                        "startTime": start.isoformat(),
                        "endTime": (start + timedelta(hours=1)).isoformat(),
                    }
                ]
            },
        },
    )
    aioclient_mock.get(
        re.compile(r"https://(?!api\.formula1\.com/v1/event-tracker).*"),
        json={"Meetings": [], "MRData": {"RaceTable": {"Races": []}}},
    )
    # There is no live transport during this scheduled gap.
    monkeypatch.setattr(
        LiveSessionSupervisor, "_discover_live_window", AsyncMock(return_value=None)
    )
    direct = {
        "track_weather",
        "session_rain_risk",
        "race_lap_count",
        "current_tyres",
        "track_status",
        "session_status",
        "current_session",
        "session_time_remaining",
        "session_time_elapsed",
        "race_time_to_three_hour_limit",
        "safety_car",
        "formation_start",
        "race_control",
        "on_track_incident",
        "possible_on_track_incident",
        "team_radio",
        "pitstops",
        "tyre_statistics",
        "driver_positions",
        "track_limits",
        "investigations",
        "straight_mode",
        "overtake_mode",
    }
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=4,
        minor_version=4,
        data={"sensor_name": "F1"},
        options={
            "operation_mode": "live",
            "enable_race_control": True,
            "exposed_sensor_keys": sorted(
                direct | {"top_three", "championship_prediction"}
            ),
            "install_dashboard_cards": False,
        },
    )
    entry.add_to_hass(hass)
    expected = direct | {
        "top_three_p1",
        "top_three_p2",
        "top_three_p3",
        "championship_prediction_drivers",
        "championship_prediction_teams",
    }

    def observe():
        runtime = entry.runtime_data
        assert runtime.live.supervisor.schedule_source == "event_tracker"
        assert runtime.live.supervisor.availability.is_scheduled_idle
        entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
        ids = {
            item.unique_id.removeprefix(f"{entry.entry_id}_"): item.entity_id
            for item in entities
        }
        states = {name: hass.states.get(ids[name]).state for name in expected}
        assert states == dict.fromkeys(expected, "unknown")
        # A visible HA entity can be unknown while the direct card data source is inactive.
        packets = []
        unsubscribe = runtime.card_data.subscribe(["session_rain_risk"], packets.append)
        try:
            assert packets[-1]["status"] == "unavailable"
            assert packets[-1]["reason"] == "source_inactive"
            assert packets[-1]["payload"] is None
        finally:
            unsubscribe()
        return {name: ids[name] for name in expected}

    assert await hass.config_entries.async_setup(entry.entry_id)
    try:
        await hass.async_block_till_done()
        first_ids = observe()
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        assert observe() == first_ids
    finally:
        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()
