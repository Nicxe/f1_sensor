"""Replay sector flags for automations without a map client or driver positions."""

import logging
from unittest.mock import Mock, patch

from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_component import EntityComponent
import pytest

from custom_components.f1_sensor import sensor as sensor_platform
from custom_components.f1_sensor.const import DOMAIN, SUPPORTED_SENSOR_KEYS
from custom_components.f1_sensor.marshal_flags import MarshalSnapshot
from custom_components.f1_sensor.tests.ha_helpers import MockConfigEntry
from custom_components.f1_sensor.track_map import TrackMapStore

_ENTITY = "sensor.f1_marshal_flags"
_INFO = {
    "Key": 11363,
    "Meeting": {"Key": 1294, "Circuit": {"Key": 153}},
    "Path": "2026/2026-09-13_Spanish_Grand_Prix/2026-09-11_Practice_2/",
    "StartDate": "2026-09-11T17:00:00",
}
_ACTIVE = MarshalSnapshot("11363", "active", ((12, "YELLOW"), (13, "DOUBLE YELLOW")))


async def _platform(hass, *, enabled):
    entry = MockConfigEntry(
        domain=DOMAIN, data={"disabled_sensors": sorted(SUPPORTED_SENSOR_KEYS)}
    )
    entry.add_to_hass(hass)
    store = TrackMapStore(entry.entry_id)
    store.update_session_info(_INFO)
    store.update_replay_state("paused", session_key="11363", session_year=2026)
    store.update_marshal_snapshot(_ACTIVE)
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {
        "constructor_coordinator": Mock(),
        "driver_coordinator": Mock(),
        "last_race_coordinator": Mock(),
        "race_coordinator": Mock(),
        "replay_controller": Mock(),
        "season_results_coordinator": Mock(),
        "sprint_results_coordinator": Mock(),
        "track_map_store": store,
    }
    add = Mock()
    await sensor_platform.async_setup_entry(hass, entry, add)
    _, sensor = add.call_args.args[0]
    assert sensor.unique_id == f"{entry.entry_id}_marshal_flags"
    assert sensor.entity_id == _ENTITY
    assert not sensor.should_poll and not sensor.entity_registry_enabled_default
    component = EntityComponent(logging.getLogger(__name__), "sensor", hass)
    component.register_shutdown()
    registry = er.async_get(hass)
    if enabled:
        registry.async_get_or_create(
            "sensor", "sensor", sensor.unique_id, suggested_object_id="f1_marshal_flags"
        )
    await component.async_add_entities([sensor])
    await hass.async_block_till_done()
    return sensor, store


@pytest.mark.asyncio
async def test_default_setup_registers_without_subscription(hass):
    _, store = await _platform(hass, enabled=False)
    assert (
        er.async_get(hass).async_get(_ENTITY).disabled_by
        == er.RegistryEntryDisabler.INTEGRATION
    )
    assert hass.states.get(_ENTITY) is None
    assert not store._listeners


@pytest.mark.asyncio
async def test_late_attach_sector_changes_seek_and_removal(hass):
    sensor, store = await _platform(hass, enabled=True)
    state = hass.states.get(_ENTITY)
    assert state.state == "active"
    assert state.attributes["binding"] == "2026/153/11363"
    assert state.attributes["season"] == 2026
    assert state.attributes["session_key"] == "11363"
    assert state.attributes["circuit_key"] == "153"
    assert state.attributes["source"] == "replay"
    assert state.attributes["sectors"] == {"12": "YELLOW", "13": "DOUBLE YELLOW"}
    with patch.object(
        sensor, "async_write_ha_state", wraps=sensor.async_write_ha_state
    ) as write:
        store.update_replay_state("playing", session_key="11363", session_year=2026)
        store.mark_positions_unavailable()
        store.update_marshal_snapshot(_ACTIVE)
        write.assert_not_called()
        store.update_marshal_snapshot(
            MarshalSnapshot("11363", "active", ((13, "DOUBLE YELLOW"),))
        )
        write.assert_called_once()
        assert hass.states.get(_ENTITY).attributes["sectors"] == {"13": "DOUBLE YELLOW"}
    store.update_marshal_snapshot(MarshalSnapshot("11363", "clear"))
    assert hass.states.get(_ENTITY).state == "clear"
    assert hass.states.get(_ENTITY).attributes["sectors"] == {}
    store.update_marshal_snapshot(MarshalSnapshot("11363", "unknown"))
    assert hass.states.get(_ENTITY).state == "unknown"
    store.update_marshal_snapshot(_ACTIVE)
    store.reset_for_replay()
    state = hass.states.get(_ENTITY)
    assert state.state == "unknown"
    assert state.attributes["sectors"] == {}
    for key in ("season", "binding", "session_key", "circuit_key"):
        assert state.attributes[key] is None
    await sensor.async_remove()
    assert not store._listeners


@pytest.mark.asyncio
async def test_conflicting_gp_removes_sensor_binding_until_fresh_flags(hass):
    sensor, store = await _platform(hass, enabled=True)
    store.update_session_info({**_INFO, "Path": "2026/Testing/"})
    store.update_marshal_snapshot(_ACTIVE)
    state = hass.states.get(_ENTITY)
    assert state.state == "unknown"
    assert state.attributes["binding"] is None
    assert state.attributes["sectors"] == {}
    store.update_session_info(_INFO)
    assert hass.states.get(_ENTITY).state == "unknown"
    store.update_marshal_snapshot(_ACTIVE)
    state = hass.states.get(_ENTITY)
    assert state.state == "active"
    assert state.attributes["binding"] == "2026/153/11363"
    assert state.attributes["sectors"] == {"12": "YELLOW", "13": "DOUBLE YELLOW"}
    await sensor.async_remove()


@pytest.mark.asyncio
@pytest.mark.parametrize("reason", ["meeting", "season", "session", "idle", "close"])
async def test_withdraw_old_flags_without_false_clear(hass, reason):
    _, store = await _platform(hass, enabled=True)
    if reason == "meeting":
        store.update_session_info(
            {**_INFO, "Meeting": {**_INFO["Meeting"], "Key": 1295}}
        )
    elif reason == "season":
        store.update_replay_state("playing", session_key="11363", session_year=2027)
    elif reason == "session":
        store.update_session_info({**_INFO, "Key": 11364})
    elif reason == "idle":
        store.update_replay_state("idle")
    else:
        await store.async_close()
    store.update_marshal_snapshot(_ACTIVE)
    state = hass.states.get(_ENTITY)
    assert state.state == "unknown"
    assert state.attributes["sectors"] == {}
    assert state.attributes["binding"] is None
