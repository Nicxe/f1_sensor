"""HA-visible states for optional timing observations and scheduled breaks."""

import logging
from unittest.mock import AsyncMock, Mock

from homeassistant.core import State
from homeassistant.helpers.entity_component import EntityComponent
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from custom_components.f1_sensor import TrackStatusCoordinator
from custom_components.f1_sensor.const import DOMAIN
from custom_components.f1_sensor.live_window import LiveAvailabilityTracker
from custom_components.f1_sensor.sensor import (
    F1RaceTimeToThreeHourLimitSensor,
    F1SessionRainRiskSensor,
    F1TrackLimitsSensor,
    F1TrackStatusSensor,
    F1TrackWeatherSensor,
)


async def test_live_weather_tracks_the_source_and_optional_reading(
    hass, cleanup_test_entity_components
):
    """An active source can have no weather, lose connectivity and recover."""
    tracker = LiveAvailabilityTracker()
    tracker.set_state(True, "live-Practice 1")
    bus = Mock()
    bus.last_stream_activity_age.return_value = 1.0
    hass.data[DOMAIN] = {"entry": {"live_state": tracker, "live_bus": bus}}
    coordinator = DataUpdateCoordinator(
        hass, logging.getLogger(__name__), name="weather"
    )
    coordinator.available = True
    sensor = F1TrackWeatherSensor(coordinator, "weather", "entry", "F1")
    component = EntityComponent(logging.getLogger(__name__), "sensor", hass)
    hass.data.setdefault("_f1_sensor_test_entity_components", []).append(component)
    await component.async_add_entities([sensor])
    await hass.async_block_till_done()

    def state():
        return hass.states.get(sensor.entity_id).state

    assert state() == "unknown"
    bus.last_stream_activity_age.return_value = 95.0
    coordinator.async_set_updated_data({"AirTemp": "22.5"})
    await hass.async_block_till_done()
    assert state() == "unavailable"
    bus.last_stream_activity_age.return_value = 0.5
    coordinator.async_set_updated_data({"AirTemp": "23.5"})
    await hass.async_block_till_done()
    assert state() == "23.5"
    tracker.set_state(False, "waiting-Qualifying", scheduled_idle=True)
    await hass.async_block_till_done()
    assert state() == "unknown"
    assert "air_temperature" not in hass.states.get(sensor.entity_id).attributes


async def test_idle_counters_rain_and_race_only_clock(hass):
    """Retained observations and initialized counts must not escape to HA at idle."""
    tracker = LiveAvailabilityTracker()
    tracker.set_state(False, "waiting-Practice 1", scheduled_idle=True)
    hass.data[DOMAIN] = {"entry": {"live_state": tracker}}
    coordinator = DataUpdateCoordinator(
        hass, logging.getLogger(__name__), name="last session"
    )
    coordinator.available = False
    coordinator.data_list = []
    coordinator.data = {
        "percentage": 75,
        "source_quality": "official",
        "session_type": "Race",
        "race_three_hour_remaining_s": 145,
    }
    for sensor_class in (
        F1SessionRainRiskSensor,
        F1TrackLimitsSensor,
        F1RaceTimeToThreeHourLimitSensor,
    ):
        sensor = sensor_class(coordinator, "observation", "entry", "F1")
        sensor.hass = hass
        assert sensor.available
        assert sensor.native_value is None
        assert sensor.extra_state_attributes == {}

    tracker.set_state(True, "live-Sprint")
    hass.data[DOMAIN]["entry"]["live_bus"] = Mock(last_stream_activity_age=lambda: 0.0)
    coordinator.available = True
    coordinator.data = {
        "source_quality": "official",
        "session_type": "Sprint",
        "race_three_hour_remaining_s": 145,
    }
    race_cap = F1RaceTimeToThreeHourLimitSensor(
        coordinator, "three_hour_limit", "entry", "F1"
    )
    race_cap.hass = hass
    race_cap._attr_native_value = "0:02:25"
    assert race_cap.available
    assert race_cap.native_value is None


async def test_live_race_control_counts_require_current_messages(
    hass, cleanup_test_entity_components
):
    tracker = LiveAvailabilityTracker()
    tracker.set_state(True, "live-Practice 1")
    hass.data[DOMAIN] = {
        "entry": {
            "live_state": tracker,
            "live_bus": Mock(last_stream_activity_age=lambda: 0.0),
        }
    }
    coordinator = DataUpdateCoordinator(
        hass, logging.getLogger(__name__), name="Race Control"
    )
    coordinator.available = True
    coordinator.data_list = []
    sensor = F1TrackLimitsSensor(coordinator, "limits", "entry", "F1")
    component = EntityComponent(logging.getLogger(__name__), "sensor", hass)
    hass.data.setdefault("_f1_sensor_test_entity_components", []).append(component)
    await component.async_add_entities([sensor])
    await hass.async_block_till_done()
    assert hass.states.get(sensor.entity_id).state == "unknown"
    coordinator.data_list = [{"Message": "PIT EXIT OPEN"}]
    coordinator.async_set_updated_data(coordinator.data_list[0])
    await hass.async_block_till_done()
    assert hass.states.get(sensor.entity_id).state == "0"


async def test_track_status_rejects_another_session_on_restart_and_rollover(
    hass, cleanup_test_entity_components
):
    tracker = LiveAvailabilityTracker()
    tracker.set_state(True, "live-Practice 1")
    info = DataUpdateCoordinator(hass, logging.getLogger(__name__), name="session info")
    info.data = {"Key": 20}
    hass.data[DOMAIN] = {
        "entry": {
            "live_state": tracker,
            "live_bus": Mock(last_stream_activity_age=lambda: 0.0),
            "session_info_coordinator": info,
        }
    }
    coordinator = TrackStatusCoordinator(hass, Mock(), live_state=tracker)
    sensor = F1TrackStatusSensor(coordinator, "track_status", "entry", "F1")
    sensor.async_get_last_state = AsyncMock(
        return_value=State("sensor.old_track_status", "YELLOW", {"session_key": 19})
    )
    component = EntityComponent(logging.getLogger(__name__), "sensor", hass)
    hass.data.setdefault("_f1_sensor_test_entity_components", []).append(component)
    try:
        await component.async_add_entities([sensor])
        await hass.async_block_till_done()
        assert hass.states.get(sensor.entity_id).state == "unknown"
        coordinator._on_sessioninfo(info.data)
        coordinator._deliver({"Status": "5", "Message": "Red"})
        await hass.async_block_till_done()
        assert hass.states.get(sensor.entity_id).state == "RED"
        info.async_set_updated_data({"Key": 21})
        coordinator._on_sessioninfo(info.data)
        await hass.async_block_till_done()
        assert hass.states.get(sensor.entity_id).state == "unknown"
        coordinator._deliver({"Status": "1", "Message": "AllClear"})
        await hass.async_block_till_done()
        assert hass.states.get(sensor.entity_id).state == "CLEAR"
    finally:
        await coordinator.async_close()
