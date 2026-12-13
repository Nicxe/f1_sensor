"""Card subscriptions stay aligned with the selected replay position."""

from __future__ import annotations

import asyncio
from datetime import timedelta
import json
from pathlib import Path
import re
from unittest.mock import AsyncMock, Mock, patch

from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
import pytest

from custom_components.f1_sensor.card_data_websocket import _ws_subscribe_card_data
from custom_components.f1_sensor.const import DOMAIN, SUPPORTED_SENSOR_KEYS
from custom_components.f1_sensor.replay_mode import ReplayIndex, ReplayState
from custom_components.f1_sensor.tests.ha_helpers import (
    MockConfigEntry,
    async_fire_time_changed,
)

REPLAY_OBSERVATIONS = (
    "track_weather",
    "session_rain_risk",
    "session_time_elapsed",
    "session_time_remaining",
    "race_time_to_three_hour_limit",
    "championship_prediction_drivers",
    "championship_prediction_teams",
)


@pytest.fixture
async def replay_entry(
    hass, enable_custom_integrations, aioclient_mock, monkeypatch, tmp_path, request
):
    # Exercise the actual LiveBus with only the local replay transport connected.
    monkeypatch.setattr(
        "custom_components.f1_sensor.signalr.SignalRCoreClient.ensure_connection",
        AsyncMock(side_effect=asyncio.Event().wait),
    )
    keys = {
        "track_limits",
        "investigations",
        "race_lap_count",
        "track_status",
        "race_control",
        "driver_list",
        "pitstops",
    }
    fixture_name = getattr(request, "param", "abu_dhabi_2026_replay_card_seek.json")
    if fixture_name == "replay_qualifying_clock.json":
        keys.update(("session_time_elapsed", "session_time_remaining"))
    if fixture_name == "replay_sparse_observations.json":
        keys.update(REPLAY_OBSERVATIONS)
        keys.add("championship_prediction")
    aioclient_mock.get(
        re.compile(r"https://.*"),
        json={"Meetings": [], "MRData": {"RaceTable": {"Races": []}}},
    )
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=4,
        data={"sensor_name": "F1", "data_choice_version": 1},
        options={
            "operation_mode": "live",
            "enable_race_control": True,
            "disabled_sensors": sorted(SUPPORTED_SENSOR_KEYS - keys),
            "card_data_features": sorted(keys),
        },
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    controller = hass.data[DOMAIN][entry.entry_id]["replay_controller"]
    fixture = Path(__file__).parent / "fixtures" / fixture_name
    frames = json.loads(fixture.read_text())["frames"]
    frames_file = tmp_path / "frames.jsonl"
    frames_file.write_text("".join(json.dumps(frame) + "\n" for frame in frames))
    scan = await hass.async_add_executor_job(
        controller.session_manager._scan_merged_frames_sync, frames_file, None
    )
    controller.session_manager._loaded_index = ReplayIndex(
        session_id="2026_1302_11436",
        total_frames=len(frames),
        duration_ms=max(750_000, scan["duration_ms"]),
        session_started_at_ms=0,
        frames_file=frames_file,
        index_file=tmp_path / "index.json",
        formation_started_at_ms=None,
        initial_state=scan["initial_state"],
        seek_checkpoints=scan["seek_checkpoints"],
        formation_initial_state=None,
    )
    controller.session_manager._state = ReplayState.READY
    try:
        await controller.async_play()
        await controller.async_pause()
        yield entry, controller
    finally:
        await controller.async_stop()
        await hass.config_entries.async_unload(entry.entry_id)


def subscribe(hass, entry, keys):
    messages = []
    connection = Mock(subscriptions={})
    connection.send_message.side_effect = lambda wire: messages.append(wire["event"])
    _ws_subscribe_card_data(
        hass,
        connection,
        {
            "id": 1,
            "type": "f1_sensor/data/subscribe",
            "entry_id": entry.entry_id,
            "protocol_version": 1,
            "data_keys": keys,
        },
    )
    connection.send_result.assert_called_once_with(1)
    return messages, connection.subscriptions[1]


def sensor_state(hass, entry, key):
    entity_id = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_{key}"
    )
    state = hass.states.get(entity_id)
    assert state is not None, key
    return state


@pytest.mark.parametrize("resume", [False, True])
async def test_rewind_before_first_stop_publishes_zero_in_home_assistant(
    hass, replay_entry, resume
):
    """A seek reset may be the only pit update before the next stop."""
    entry, controller = replay_entry
    await controller.async_seek_to_position(120)
    bus = hass.data[DOMAIN][entry.entry_id]["live_bus"]
    bus.inject_message("TimingData", {"Lines": {"6": {"NumberOfPitStops": 2}}})
    assert sensor_state(hass, entry, "pitstops").state == "2"
    if resume:
        await controller.async_resume()
    await controller.async_seek_to_position(2)
    await asyncio.sleep(0)
    messages, stop = subscribe(hass, entry, ["pitstops"])
    try:
        assert messages[-1]["payload"]["state"] == 0
        state = sensor_state(hass, entry, "pitstops")
        assert state.state == "0"
        assert state.attributes["cars"] == {}
        reported = state.last_reported
        await controller.async_pause()
        await controller.async_resume()
        assert sensor_state(hass, entry, "pitstops").last_reported == reported
    finally:
        stop()


@pytest.mark.parametrize("replay_entry", ["replay_driver_identity.json"], indirect=True)
async def test_driver_list_identity_follows_replay_position(hass, replay_entry):
    """Late team data must be visible after seek and disappear on rewind."""
    entry, controller = replay_entry
    for target, team in ((120, None), (748, "Haas F1 Team"), (120, None)):
        await controller.async_seek_to_position(target)
        await asyncio.sleep(0)
        state = sensor_state(hass, entry, "driver_list")
        assert state.state == "1"
        messages, stop = subscribe(hass, entry, ["driver_list"])
        try:
            for attrs in (messages[-1]["payload"]["attributes"], state.attributes):
                (driver,) = attrs["drivers"]
                assert driver["racing_number"] == "50"
                assert driver["tla"] == "HIR"
                assert driver["team"] == team
                assert driver["reference"] == ("RYOHIR01" if team else None)
        finally:
            stop()


@pytest.mark.parametrize("replay_entry", ["replay_driver_identity.json"], indirect=True)
async def test_replay_claims_an_identical_pending_driver_update(hass, replay_entry):
    """The live publication delay must not leak into or out of a replay."""
    entry, controller = replay_entry
    index = controller.session_manager.get_loaded_index()
    await controller.async_stop()
    bus = hass.data[DOMAIN][entry.entry_id]["live_bus"]
    bus.inject_message("DriverList", {"50": {"RacingNumber": "50", "Tla": "OLD"}})
    bus.inject_message("DriverList", {"50": {"Tla": "HIR", "FullName": "Ryo HIRAKAWA"}})
    state = sensor_state(hass, entry, "driver_list")
    assert state.attributes["drivers"][0]["tla"] == "OLD"

    controller.session_manager._loaded_index = index
    controller.session_manager._state = ReplayState.READY
    await controller.async_play()
    await controller.async_pause()
    await asyncio.sleep(0)
    assert (
        sensor_state(hass, entry, "driver_list").attributes["drivers"][0]["tla"]
        == "HIR"
    )
    entity = hass.data["sensor"].get_entity(state.entity_id)
    assert entity._cancel_write is None

    await controller.async_stop()
    bus.inject_message("DriverList", {"50": {"RacingNumber": "50", "Tla": "NEW"}})
    assert (
        sensor_state(hass, entry, "driver_list").attributes["drivers"][0]["tla"]
        == "NEW"
    )


@pytest.mark.parametrize("remove", [False, True])
async def test_driver_list_coalesces_identity_changes_only_while_attached(
    hass, replay_entry, remove
):
    """A delayed identity update must not write after entity removal."""
    entry, controller = replay_entry
    await controller.async_stop()
    bus = hass.data[DOMAIN][entry.entry_id]["live_bus"]
    bus.inject_message("DriverList", {"50": {"RacingNumber": "50", "Tla": "HIR"}})
    state = sensor_state(hass, entry, "driver_list")
    assert state.state == "1"
    entity = hass.data["sensor"].get_entity(state.entity_id)
    bus.inject_message("DriverList", {"50": {"TeamName": "Haas"}})
    bus.inject_message("DriverList", {"50": {"TeamName": "Haas F1 Team"}})
    assert (
        sensor_state(hass, entry, "driver_list").attributes["drivers"][0]["team"]
        is None
    )
    if remove:
        await entity.async_remove()
    with patch.object(
        entity, "_safe_write_ha_state", wraps=entity._safe_write_ha_state
    ) as write:
        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=61))
        await hass.async_block_till_done()
        if remove:
            write.assert_not_called()
        else:
            write.assert_called_once()
            latest = sensor_state(hass, entry, "driver_list")
            assert latest.attributes["drivers"][0]["team"] == "Haas F1 Team"


@pytest.mark.parametrize("key", ["track_limits", "investigations"])
async def test_history_from_burst_matches_sensors_over_websocket_and_rewind(
    hass, replay_entry, key
):
    entry, controller = replay_entry
    messages, stop = subscribe(hass, entry, [key])
    try:
        for target, expected_deletions in ((748, 3), (601, 1), (748, 3)):
            count_before_seek = len(messages)
            # Several race minutes arrive within the same publication interval.
            with patch(
                "custom_components.f1_sensor.card_data.monotonic", return_value=100
            ):
                await controller.async_seek_to_position(target)
                async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=2))
                await asyncio.sleep(0)
            # Catch-up can publish at seek boundaries and after the throttle.
            # Intermediate messages are accumulated without a WebSocket send per item.
            assert len(messages) - count_before_seek <= 4
            latest = messages[-1]
            assert latest["status"] == "ready"
            attrs = latest["payload"]["attributes"]
            if key == "track_limits":
                assert attrs["total_deletions"] == expected_deletions
                assert len(attrs["by_driver"]) == expected_deletions
            else:
                penalised = [item["driver"] for item in attrs["penalties"]]
                assert penalised == (["GAS"] if target == 748 else [])
                assert len(attrs["under_investigation"]) == (0 if target == 748 else 1)
            reference = sensor_state(hass, entry, key).attributes
            names = (
                ("by_driver",)
                if key == "track_limits"
                else ("noted", "under_investigation", "penalties")
            )
            for name in names:
                assert attrs[name] == reference[name]
    finally:
        stop()


async def test_race_control_log_follows_rewind_and_repeated_seek(
    hass, replay_entry, hass_ws_client
):
    """The module reads the full event log separately from the latest sensor."""
    entry, controller = replay_entry
    client = await hass_ws_client(hass)
    resets = []
    unsubscribe = hass.bus.async_listen(
        "f1_sensor_race_control_log_reset_event", resets.append
    )

    async def read_at(seconds, request_id):
        await controller.async_seek_to_position(seconds)
        await client.send_json(
            {
                "id": request_id,
                "type": "f1_sensor/race_control_log/get",
                "entry_id": entry.entry_id,
            }
        )
        response = await client.receive_json()
        assert response["success"]
        return [row["utc"] for row in response["result"]["items"]]

    try:
        history = await read_at(748, 1)
        assert len(history) == 8
        assert history[0] == "2026-12-06T13:15:57+00:00"
        resets.clear()
        assert await read_at(300, 2) == ["2026-12-06T13:07:55+00:00"]
        assert [event.data["entry_id"] for event in resets] == [entry.entry_id]
        current = sensor_state(hass, entry, "race_control")
        assert [row["utc"] for row in current.attributes["history"]] == [
            "2026-12-06T13:07:55+00:00"
        ]
        assert await read_at(60, 3) == []
        current = sensor_state(hass, entry, "race_control")
        assert current.state in {"unknown", "unavailable"}
        assert not current.attributes.get("history")
        assert await read_at(748, 4) == history
    finally:
        unsubscribe()
        await client.close()


async def test_first_subscription_after_seek_uses_only_current_generation(
    hass, replay_entry, hass_ws_client
):
    entry, controller = replay_entry
    keys = ("track_status", "race_lap_count")
    generations = []
    for target, expected_lap, expected_status in (
        (748, 9, "CLEAR"),
        (2, None, None),
        (120, 2, "VSC"),
    ):
        await controller.async_seek_to_position(target)
        client = await hass_ws_client(hass)
        try:
            await client.send_json(
                {
                    "id": 1,
                    "type": "f1_sensor/data/subscribe",
                    "entry_id": entry.entry_id,
                    "protocol_version": 1,
                    "data_keys": list(keys),
                }
            )
            assert (await client.receive_json())["success"]
            initial = {}
            for _ in keys:
                envelope = (await client.receive_json())["event"]
                initial[envelope["dataset"]] = envelope
            assert set(initial) == set(keys)
            generations.append(initial["track_status"]["generation"])
            if expected_lap is None:
                for key in keys:
                    assert sensor_state(hass, entry, key).state in {
                        "unknown",
                        "unavailable",
                    }, key
                assert all(
                    message["status"] == "loading" for message in initial.values()
                )
                assert all(message["payload"] is None for message in initial.values())
            else:
                assert all(message["status"] == "ready" for message in initial.values())
                assert initial["race_lap_count"]["payload"]["state"] == expected_lap
                assert initial["track_status"]["payload"]["state"] == expected_status
        finally:
            await client.close()
    assert generations[0] != generations[1]


async def test_seek_does_not_expose_protected_race_data(hass, replay_entry):
    entry, controller = replay_entry
    manager = hass.data[DOMAIN]["no_spoiler_manager"]
    await manager.async_set_active(True)
    keys = ("track_limits", "investigations", "track_status", "race_lap_count")
    messages, stop = subscribe(hass, entry, keys)
    try:
        await controller.async_seek_to_position(748)
        await asyncio.sleep(0)
        assert {message["dataset"] for message in messages} == set(keys)
        assert all(message["status"] == "blocked" for message in messages)
        assert all(message["payload"] is None for message in messages)
    finally:
        stop()
        await manager.async_set_active(False)


@pytest.mark.parametrize(
    "replay_entry", ["replay_sparse_observations.json"], indirect=True
)
async def test_late_subscriber_sees_current_observations_and_never_future_ones(
    hass, replay_entry
):
    entry, controller = replay_entry
    for target, air in ((120, 26.3), (60, 26.2), (2, None), (120, 26.3)):
        await controller.async_seek_to_position(target)
        messages, stop = subscribe(hass, entry, REPLAY_OBSERVATIONS)
        try:
            latest = {m["dataset"]: m for m in messages}
            assert latest.keys() == set(REPLAY_OBSERVATIONS)
            if air is None:
                for key in REPLAY_OBSERVATIONS:
                    assert latest[key]["payload"] is None, key
                    assert sensor_state(hass, entry, key).state in {
                        "unknown",
                        "unavailable",
                    }, key
                continue
            states = {
                key: sensor_state(hass, entry, key).state for key in REPLAY_OBSERVATIONS
            }
            assert states["track_weather"] == str(air)
            assert states["session_rain_risk"] == "0"
            assert states["championship_prediction_drivers"] == "HAD"
            assert states["championship_prediction_teams"] == "Team A"
            for kind in ("drivers", "teams"):
                key = f"championship_prediction_{kind}"
                rows = sensor_state(hass, entry, key).attributes[kind]
                assert len(rows) == 2
                assert latest[key]["payload"]["attributes"][kind] == rows
            assert not set(states.values()) & {"unknown", "unavailable"}, states
            assert {key: m["status"] for key, m in latest.items()} == dict.fromkeys(
                REPLAY_OBSERVATIONS, "ready"
            )
            assert {
                key: str(m["payload"]["state"]) for key, m in latest.items()
            } == states
        finally:
            stop()
    await hass.data[DOMAIN]["no_spoiler_manager"].async_set_active(True)
    messages, stop = subscribe(hass, entry, REPLAY_OBSERVATIONS)
    try:
        assert all(m["status"] == "blocked" and m["payload"] is None for m in messages)
    finally:
        stop()
        await hass.data[DOMAIN]["no_spoiler_manager"].async_set_active(False)


@pytest.mark.parametrize(
    "replay_entry", ["replay_qualifying_clock.json"], indirect=True
)
@pytest.mark.parametrize("checkpoints", [True, False])
async def test_qualifying_clock_follows_part_after_seek_and_rewind(
    hass, replay_entry, checkpoints
):
    """Restoring a checkpoint and playing its deltas must agree on each Q clock."""
    entry, controller = replay_entry
    if not checkpoints:
        controller.session_manager.get_loaded_index().seek_checkpoints = None
    keys = ("session_time_elapsed", "session_time_remaining")
    for target, part, total, start, elapsed in (
        (2160, 2, 900, "05:34", 120),
        (2940, 2, 900, "05:34", 900),
        # Q3's clock arrives before its part announcement and the next heartbeat.
        (3479, None, None, None, None),
        (3480, None, None, None, None),
        (3541, 3, 780, "05:59", 1),
        (3660, 3, 780, "05:59", 120),
        (3780, 3, 780, "05:59", 180),
        (4260, 3, 780, "05:59", 240),
        (2160, 2, 900, "05:34", 120),
    ):
        await controller.async_seek_to_position(target)
        await asyncio.sleep(0)
        messages, stop = subscribe(hass, entry, keys)
        try:
            latest = {msg["dataset"]: msg["payload"] for msg in messages}
            if elapsed is None:
                for key in keys:
                    assert sensor_state(hass, entry, key).state == "unavailable"
                    assert latest[key] is None
                continue
            for key, seconds in zip(keys, (elapsed, total - elapsed), strict=True):
                sensor = sensor_state(hass, entry, key)
                assert (
                    sensor.state
                    == latest[key]["state"]
                    == str(timedelta(seconds=seconds))
                )
                for attrs in (sensor.attributes, latest[key]["attributes"]):
                    assert attrs["session_part"] == part
                    assert attrs["clock_total_s"] == total
                    assert attrs["session_start_utc"] == f"2026-03-07T{start}:00+00:00"
        finally:
            stop()
