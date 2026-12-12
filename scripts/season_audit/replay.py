"""Opt-in replay probes executed by the audit in a fresh HA pytest process."""

import asyncio
from datetime import datetime, timedelta
from heapq import merge
import json
import os
from pathlib import Path
import re
from unittest.mock import AsyncMock

from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.f1_sensor.const import DOMAIN, SUPPORTED_SENSOR_KEYS
from custom_components.f1_sensor.data_catalog import LIVE_PRODUCTS
from custom_components.f1_sensor.replay_mode import (
    REPLAY_STREAMS,
    ReplaySession,
    ReplayState,
)
from custom_components.f1_sensor.tests.test_replay_card_seek import subscribe
from scripts.season_audit.archive import records


def _frames(folder, stream, end):
    for ms, _, _, payload in records(folder, stream):
        if ms > end:
            break
        yield {"t": ms, "s": stream, "p": payload}


def _index(folder, manager, tmp_path):
    """Feed the production seek indexer from the archive, without downloading it."""
    info = next(records(folder, "SessionInfo"))[3]
    offset = info["GmtOffset"]
    if not offset.startswith(("+", "-")):
        offset = "+" + offset
    session = ReplaySession(
        year=int(folder.name[:4]),
        meeting_key=info["Meeting"]["Key"],
        meeting_name=info["Meeting"]["Name"],
        session_key=info["Key"],
        session_name=info["Name"],
        session_type=info["Type"],
        path=info["Path"],
        start_utc=datetime.fromisoformat(info["StartDate"] + offset).astimezone(
            dt_util.UTC
        ),
        end_utc=None,
    )
    start = next(
        ms
        for ms, _, _, obj in records(folder, "SessionStatus")
        if obj.get("Status") == "Started"
    )
    streams = [
        _frames(folder, stream, start + 780000)
        for stream in REPLAY_STREAMS
        if stream != "Position.z" and (folder / f"{stream}.txt").is_file()
    ]
    frames = tmp_path / "frames.jsonl"
    with frames.open("w", encoding="utf-8") as out:
        for frame in merge(*streams, key=lambda row: row["t"]):
            out.write(json.dumps(frame) + "\n")
    data = manager._scan_merged_frames_sync(frames, None, session)
    assert data["session_started_at_ms"] == start
    return manager._index_from_cache(session, data, frames, tmp_path / "index.json")


def _compare(hass, entry, messages):
    latest = {m["dataset"]: m for m in messages}
    rows = {}
    for key in LIVE_PRODUCTS:
        entity_id = er.async_get(hass).async_get_entity_id(
            "sensor", DOMAIN, f"{entry.entry_id}_{key}"
        )
        sensor = hass.states.get(entity_id) if entity_id else None
        frame = latest.get(key, {})
        payload = frame.get("payload") or {}
        rows[key] = {
            "status": frame.get("status", "no_event"),
            "card": str(payload.get("state")),
            "sensor": sensor.state if sensor else None,
        }
        if key == "track_weather" and sensor:
            for field in ("air_temperature", "track_temperature"):
                rows[key][field] = [
                    sensor.attributes.get(field),
                    payload.get("attributes", {}).get(field),
                ]
    return rows


@pytest.mark.parametrize("connected", [False, True])
async def test_archive_replay(
    hass, enable_custom_integrations, aioclient_mock, monkeypatch, tmp_path, connected
):
    """Use separate config entries so early subscribers cannot prime late probes."""
    folder = Path(os.environ["F1_AUDIT_RACE"])
    monkeypatch.setattr(
        "custom_components.f1_sensor.signalr.SignalRCoreClient.ensure_connection",
        AsyncMock(side_effect=asyncio.Event().wait),
    )
    aioclient_mock.get(
        re.compile(r"https://.*"),
        json={"Meetings": [], "MRData": {"RaceTable": {"Races": []}}},
    )
    keys = sorted(LIVE_PRODUCTS)
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=4,
        data={"sensor_name": "F1", "data_choice_version": 1},
        options={
            "operation_mode": "live",
            "enable_race_control": True,
            "disabled_sensors": sorted(
                SUPPORTED_SENSOR_KEYS - set(keys) - {"championship_prediction"}
            ),
            "card_data_features": keys,
        },
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    controller = hass.data[DOMAIN][entry.entry_id]["replay_controller"]
    manager = controller.session_manager
    manager._loaded_index = await hass.async_add_executor_job(
        _index, folder, manager, tmp_path
    )
    manager._state = ReplayState.READY
    result = {}
    stop = None
    try:
        await controller.async_play()
        await controller.async_pause()
        if connected:
            messages, stop = subscribe(hass, entry, keys)
        for seconds in (120, 748, 60):
            await controller.async_seek_to_position(seconds)
            if not connected:
                messages, stop = subscribe(hass, entry, keys)
            async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=3))
            await asyncio.sleep(0)
            result[seconds] = _compare(hass, entry, messages)
            if not connected:
                stop()
                stop = None
    finally:
        if stop:
            stop()
        await controller.async_stop()
        assert await hass.config_entries.async_unload(entry.entry_id)
    path = Path(os.environ["F1_AUDIT_OUTPUT"]) / (
        "connected.json" if connected else "late.json"
    )
    await hass.async_add_executor_job(path.write_text, json.dumps(result))
