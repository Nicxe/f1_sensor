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
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.f1_sensor.card_data_websocket import _ws_subscribe_card_data
from custom_components.f1_sensor.const import DOMAIN, SUPPORTED_SENSOR_KEYS
from custom_components.f1_sensor.replay_mode import ReplayIndex, ReplayState


@pytest.fixture
async def replay_entry(
    hass, enable_custom_integrations, aioclient_mock, monkeypatch, tmp_path
):
    # Exercise the actual LiveBus with only the local replay transport connected.
    monkeypatch.setattr(
        "custom_components.f1_sensor.signalr.SignalRCoreClient.ensure_connection",
        AsyncMock(side_effect=asyncio.Event().wait),
    )
    keys = {"track_limits", "investigations", "race_lap_count", "track_status"}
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
    fixture = Path(__file__).parent / "fixtures/abu_dhabi_2026_replay_card_seek.json"
    frames = json.loads(fixture.read_text())["frames"]
    frames_file = tmp_path / "frames.jsonl"
    frames_file.write_text("".join(json.dumps(frame) + "\n" for frame in frames))
    controller.session_manager._loaded_index = ReplayIndex(
        session_id="2026_1302_11436",
        total_frames=len(frames),
        duration_ms=750_000,
        session_started_at_ms=0,
        frames_file=frames_file,
        index_file=tmp_path / "index.json",
        formation_started_at_ms=None,
        initial_state={frame["s"]: frame["p"] for frame in frames if frame["t"] == 0},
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
