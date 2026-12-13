"""Straight mode must follow the actual replay even without an open dashboard."""

import asyncio
import json
import re
from unittest.mock import AsyncMock

import pytest

from custom_components.f1_sensor.const import DOMAIN, SUPPORTED_SENSOR_KEYS
from custom_components.f1_sensor.replay_mode import ReplayIndex, ReplayState
from custom_components.f1_sensor.tests.ha_helpers import MockConfigEntry
from custom_components.f1_sensor.tests.test_replay_card_seek import (
    sensor_state,
    subscribe,
)

KEY = "straight_mode"


def _grip(mode):
    return {"Messages": [{"Category": "Other", "Message": f"{mode} GRIP CONDITIONS"}]}


async def _play_first_report(controller, monkeypatch):
    """Deliver the next real transport frame without waiting on the race clock."""
    transport = controller.transport
    ready = asyncio.Event()

    def observe(state):
        if not state["paused"] and state["position_ms"] == 9000:
            transport.pause()
            ready.set()

    monkeypatch.setattr(transport, "_get_elapsed_playback_time", lambda: 9)
    remove = transport.add_listener(observe)
    try:
        await controller.async_resume()
        await asyncio.wait_for(ready.wait(), timeout=5)
        await controller.async_pause()
    finally:
        remove()


@pytest.mark.parametrize("at_start", [True, False])
async def test_straight_mode_on_first_subscription_and_rewind(
    hass, enable_custom_integrations, aioclient_mock, monkeypatch, tmp_path, at_start
):
    """Cover both a pre-start report and a first reading well after race start."""
    monkeypatch.setattr(
        "custom_components.f1_sensor.signalr.SignalRCoreClient.ensure_connection",
        AsyncMock(side_effect=asyncio.Event().wait),
    )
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
            "disabled_sensors": sorted(SUPPORTED_SENSOR_KEYS - {KEY}),
            "card_data_features": [KEY],
        },
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    controller = hass.data[DOMAIN][entry.entry_id]["replay_controller"]
    info = {
        "Key": 11412,
        "Name": "Race",
        "Type": "Race",
        "StartDate": "2026-11-08T14:00:00",
        "GmtOffset": "-03:00:00",
        "Meeting": {"Key": 1299, "Circuit": {"Key": 14}},
    }
    frames = [
        {"t": 0, "s": "SessionInfo", "p": info},
        {"t": 1000, "s": "SessionStatus", "p": {"Status": "Started"}},
        {"t": 9000, "s": "RaceControlMessages", "p": _grip("NORMAL")},
        {"t": 70000, "s": "RaceControlMessages", "p": _grip("LOW")},
        {"t": 150000, "s": "Heartbeat", "p": {}},
    ]
    if at_start:
        frames.insert(1, {"t": 500, "s": "RaceControlMessages", "p": _grip("LOW")})
    path = tmp_path / "frames.jsonl"
    path.write_text("".join(json.dumps(frame) + "\n" for frame in frames))
    manager = controller.session_manager
    scan = await hass.async_add_executor_job(
        manager._scan_merged_frames_sync, path, None
    )
    manager._loaded_index = ReplayIndex(
        session_id="2026_1299_11412",
        total_frames=len(frames),
        duration_ms=150000,
        session_started_at_ms=scan["session_started_at_ms"],
        frames_file=path,
        index_file=tmp_path / "index.json",
        formation_started_at_ms=None,
        initial_state=scan["initial_state"],
        seek_checkpoints=scan["seek_checkpoints"],
        formation_initial_state=None,
    )
    manager._state = ReplayState.READY
    spoiler = hass.data[DOMAIN]["no_spoiler_manager"]
    try:
        await controller.async_play()
        await controller.async_pause()
        for target, expected in (
            (None, "low_grip" if at_start else None),
            (60, "normal_grip"),
            (120, "low_grip"),
            (2, "low_grip" if at_start else None),
        ):
            if target is not None:
                await controller.async_seek_to_position(target)
            messages, stop = subscribe(hass, entry, [KEY])
            try:
                sensor = sensor_state(hass, entry, KEY)
                if expected is None:
                    assert sensor.state in {"unknown", "unavailable"}
                    assert messages[-1]["payload"] is None
                else:
                    assert sensor.state == expected
                    assert messages[-1]["status"] == "ready", (target, messages[-1])
                    assert messages[-1]["payload"]["state"] == expected
                if target is None:
                    await _play_first_report(controller, monkeypatch)
                    assert sensor_state(hass, entry, KEY).state == "normal_grip"
                    assert messages[-1]["payload"]["state"] == "normal_grip"
            finally:
                stop()
        await spoiler.async_set_active(True)
        await controller.async_seek_to_position(120)
        messages, stop = subscribe(hass, entry, [KEY])
        stop()
        assert messages[-1]["status"] == "blocked"
        assert messages[-1]["payload"] is None
    finally:
        await spoiler.async_set_active(False)
        await controller.async_stop()
        await hass.config_entries.async_unload(entry.entry_id)
