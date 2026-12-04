"""Published live binary states through an ordinary break and a feed outage."""

from datetime import UTC, datetime
import logging
from unittest.mock import Mock

from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import callback
from homeassistant.helpers.entity_component import EntityComponent
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.f1_sensor import IncidentCoordinator, binary_sensor
from custom_components.f1_sensor.const import DOMAIN, SUPPORTED_SENSOR_KEYS
from custom_components.f1_sensor.formation_start import FormationStartTracker
from custom_components.f1_sensor.live_window import LiveAvailabilityTracker

_LOGGER = logging.getLogger(__name__)


@pytest.mark.parametrize("initially_live", [False, True])
async def test_live_binary_observations_in_health(
    hass, cleanup_test_entity_components, initially_live
):
    keys = {
        "safety_car",
        "formation_start",
        "overtake_mode",
        "on_track_incident",
        "possible_on_track_incident",
    }
    entry = MockConfigEntry(
        domain=DOMAIN, data={"disabled_sensors": sorted(SUPPORTED_SENSOR_KEYS - keys)}
    )
    entry.add_to_hass(hass)
    live_state = LiveAvailabilityTracker()
    if initially_live:
        live_state.set_state(True, "live-Race")
    else:
        live_state.set_state(False, "waiting-Race", scheduled_idle=True)
    track = DataUpdateCoordinator(hass, _LOGGER, name="track", update_method=None)
    modes = DataUpdateCoordinator(hass, _LOGGER, name="modes", update_method=None)
    modes.is_restored = lambda _key: False
    for coordinator in (track, modes):
        coordinator.available = initially_live
    bus = Mock()
    bus.last_stream_activity_age.return_value = 1 if initially_live else None
    incidents = IncidentCoordinator(hass, None, bus=bus, live_state=live_state)
    await incidents.async_refresh()
    tracker = FormationStartTracker(
        hass, bus=bus, http_session=Mock(), live_state=live_state
    )
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {
        "live_state": live_state,
        "live_bus": bus,
        "track_status_coordinator": track,
        "live_mode_coordinator": modes,
        "incident_coordinator": incidents,
        "formation_start_tracker": tracker,
        "signalr_stream_capabilities": {
            "auth_enabled": True,
            "auth_gated_live_streams": {"CarData.z"},
        },
    }
    entities = []
    await binary_sensor.async_setup_entry(
        hass, entry, lambda items, _update: entities.extend(items)
    )
    component = EntityComponent(_LOGGER, "binary_sensor", hass)
    hass.data.setdefault("_f1_sensor_test_entity_components", []).append(component)
    await component.async_add_entities(entities)
    await hass.async_block_till_done()

    def states():
        return {key: hass.states.get(f"binary_sensor.f1_{key}").state for key in keys}

    assert set(states().values()) == {STATE_UNKNOWN}
    for coordinator in (track, modes):
        coordinator.available = True
    bus.last_stream_activity_age.return_value = 1
    live_state.set_state(True, "live-Race")
    await hass.async_block_till_done()
    assert set(states().values()) == {STATE_UNKNOWN}

    def update_incident_timing(stopped):
        incidents._queue_stream_payload(
            "TimingData", {"Lines": {"10": {"Stopped": stopped}}}, is_bootstrap=False
        )

    update_incident_timing(False)
    await hass.async_block_till_done()
    assert states()["on_track_incident"] == STATE_OFF
    assert states()["possible_on_track_incident"] == STATE_OFF

    track.async_set_updated_data({"Status": "4"})
    modes.async_set_updated_data({"overtake_enabled": True})
    update_incident_timing(True)
    tracker._set_formation_ready(datetime.now(UTC), 0.0, source="cardata")
    await hass.async_block_till_done()
    assert set(states().values()) == {STATE_ON}

    for age, expected in ((95, STATE_UNAVAILABLE), (0, STATE_ON)):
        bus.last_stream_activity_age.return_value = age
        live_state.update_feed_health(age <= 90)
        await hass.async_block_till_done()
        assert set(states().values()) == {expected}

    changes = []

    @callback
    def record_change(event):
        changes.append(event.data["new_state"].state)

    unsubscribe = async_track_state_change_event(
        hass, [entity.entity_id for entity in entities], record_change
    )
    try:
        live_state.set_state(False, "waiting-Practice 1", scheduled_idle=True)
        await hass.async_block_till_done()
    finally:
        unsubscribe()
    assert changes == [STATE_UNKNOWN] * len(keys)
    assert set(states().values()) == {STATE_UNKNOWN}
    assert (
        "latest_incident_id"
        not in hass.states.get("binary_sensor.f1_on_track_incident").attributes
    )
    # A late frame from the last window must not seed the next one.
    update_incident_timing(True)
    tracker._handle_session_status({"Status": "Started"})
    await hass.async_block_till_done()
    live_state.set_state(True, "live-Practice 1")
    snapshots = []
    remove_listener = tracker.add_listener(snapshots.append)
    assert snapshots[0]["status"] == "idle"
    assert snapshots[0]["formation_start"] is None
    remove_listener()
    await hass.async_block_till_done()
    assert set(states().values()) == {STATE_UNKNOWN}
    await incidents.async_close()
    await tracker.async_close()
