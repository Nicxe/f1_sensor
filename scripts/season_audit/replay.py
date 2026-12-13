"""Opt-in replay probes executed by the audit in a fresh HA pytest process."""

import asyncio
from collections import Counter
from datetime import datetime, timedelta
from heapq import merge
import json
import os
from pathlib import Path
import re
from unittest.mock import AsyncMock, Mock

from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.f1_sensor.card_data_websocket import _ws_subscribe_card_data
from custom_components.f1_sensor.const import DOMAIN, SUPPORTED_SENSOR_KEYS
from custom_components.f1_sensor.data_catalog import LIVE_PRODUCTS
from custom_components.f1_sensor.replay_mode import (
    REPLAY_STREAMS,
    ReplaySession,
    ReplayState,
)
from scripts.season_audit import OBSERVED_ATTRIBUTES, REPLAY_MODES
from scripts.season_audit.archive import race_start_ms, records
from scripts.season_audit.boundaries import measure, targets as ordered_targets
from scripts.season_audit.reference import CHANNELS, CHECKPOINTS, details

SEEK_SECONDS = CHECKPOINTS


def subscribe(hass, entry, keys):
    """Exercise the same subscription protocol on versions predating the seek tests."""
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


def _frames(folder, stream, end):
    for ms, _, _, payload in records(folder, stream):
        if ms > end:
            break
        yield {"t": ms, "s": stream, "p": payload}


def _index(folder, manager, tmp_path, until_ms):
    """Feed the production seek indexer from the archive, without downloading it."""
    info = next(records(folder, "SessionInfo"))[3]
    offset = info["GmtOffset"]
    if not offset.startswith(("+", "-")):
        offset = "+" + offset
    scheduled = datetime.fromisoformat(info["StartDate"] + offset)
    session = ReplaySession(
        year=int(folder.name[:4]),
        meeting_key=info["Meeting"]["Key"],
        meeting_name=info["Meeting"]["Name"],
        session_key=info["Key"],
        session_name=info["Name"],
        session_type=info["Type"],
        path=info["Path"],
        start_utc=scheduled.astimezone(dt_util.UTC),
        end_utc=None,
    )
    start = race_start_ms(folder, scheduled)
    streams = [
        _frames(folder, stream, start + until_ms + 32000)
        for stream in REPLAY_STREAMS
        if stream != "Position.z" and (folder / f"{stream}.txt").is_file()
    ]
    frames = tmp_path / "frames.jsonl"
    stamps = Counter()
    with frames.open("w", encoding="utf-8") as out:
        for frame in merge(*streams, key=lambda row: row["t"]):
            out.write(json.dumps(frame) + "\n")
            stamps[frame["t"]] += 1
    data = manager._scan_merged_frames_sync(frames, None, session)
    assert data["session_started_at_ms"] == start
    index = manager._index_from_cache(session, data, frames, tmp_path / "index.json")
    assert index.duration_ms > start + until_ms, "Replay ends too early"
    return index, stamps


async def _play_until(controller, stamps, target_ms):
    """Pause the real transport after all frames at the last eligible timestamp."""
    transport = controller.transport
    last = max(stamp for stamp in stamps if stamp <= target_ms)
    if transport.get_playback_position_ms() == last:
        return
    remaining = stamps[last]
    reached = asyncio.Event()

    def observe(state):
        nonlocal remaining
        if not state["paused"] and state["position_ms"] == last:
            remaining -= 1
            if not remaining:
                # The transport still delivers this frame before waiting again.
                transport.pause()
                reached.set()

    remove = transport.add_listener(observe)
    try:
        await controller.async_resume()
        await asyncio.wait_for(reached.wait(), timeout=120)
        await controller.async_pause()
        assert transport.get_playback_position_ms() == last
    finally:
        remove()


def _compare(hass, entry, messages, product=None):
    latest = {m["dataset"]: m for m in messages}
    rows = {}
    for key in (product,) if product else LIVE_PRODUCTS:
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
        attributes = (
            sensor.attributes if sensor else {},
            payload.get("attributes") or {},
        )
        if product:
            rows[key]["raw"] = attributes
            continue
        rows[key]["details"] = [
            details(key, attrs, channel)
            for attrs, channel in zip(attributes, CHANNELS, strict=True)
        ]
        for field in OBSERVED_ATTRIBUTES.get(key, ()):
            rows[key][field] = [attrs.get(field) for attrs in attributes]
        if key == "driver_positions":
            grids, sectors = [], []
            for attrs in attributes:
                drivers = attrs.get("drivers") or []
                grids.append(
                    {str(d["racing_number"]): d.get("grid_position") for d in drivers}
                )
                sectors.append(
                    {
                        str(d["racing_number"]): [
                            d.get(f"best_sector_{n}") for n in (1, 2, 3)
                        ]
                        for d in drivers
                    }
                )
            rows[key].update(grid_position=grids, best_sectors=sectors)
    return rows


@pytest.mark.parametrize("mode", REPLAY_MODES)
async def test_archive_replay(
    hass, enable_custom_integrations, aioclient_mock, monkeypatch, tmp_path, mode
):
    """Use separate config entries so early subscribers cannot prime late probes."""
    from custom_components import f1_sensor

    assert Path(f1_sensor.__file__).resolve().parent == (
        Path(__file__).resolve().parents[2] / "custom_components/f1_sensor"
    )
    folder = Path(os.environ["F1_AUDIT_RACE"])
    monkeypatch.setattr(
        "custom_components.f1_sensor.signalr.SignalRCoreClient.ensure_connection",
        AsyncMock(side_effect=asyncio.Event().wait),
    )
    aioclient_mock.get(
        re.compile(r"https://.*"),
        json={"Meetings": [], "MRData": {"RaceTable": {"Races": []}}},
    )
    probes = json.loads(os.environ.get("F1_AUDIT_PROBES", "[]"))
    keys = sorted({p["product"] for p in probes} if probes else LIVE_PRODUCTS)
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
    # A busy test host must not advance the replay clock between a recorded
    # heartbeat and the pause. Keep the actual start, reset and freeze logic.
    clock = hass.data[DOMAIN][entry.entry_id]["session_clock_coordinator"]
    read_time = clock._replay_now_utc
    monkeypatch.setattr(
        clock, "_replay_now_utc", lambda: clock._last_heartbeat_utc or read_time()
    )
    manager = controller.session_manager
    result = [] if probes else {}
    stop = None
    try:
        index, stamps = await hass.async_add_executor_job(
            _index,
            folder,
            manager,
            tmp_path,
            max(p["offset_ms"] for p in probes) if probes else max(SEEK_SECONDS) * 1000,
        )
        manager._loaded_index = index
        manager._state = ReplayState.READY
        await controller.async_play()
        await controller.async_pause()
        assert (
            controller.transport.get_playback_start_offset_ms()
            == index.session_started_at_ms
        )
        if mode != "late":
            messages, stop = subscribe(hass, entry, keys)
        targets = probes or [{"offset_ms": s * 1000} for s in SEEK_SECONDS]
        if mode == "continuous":
            # Skip wall-clock delays only. Keep the replay reader, bus and listeners.
            monkeypatch.setattr(
                controller.transport,
                "_get_elapsed_playback_time",
                lambda: index.duration_ms / 1000,
            )
            # Repeated points exercise rewind only in the two seek modes.
            targets = ordered_targets(targets, mode)
        for point in targets:
            ms = point["offset_ms"]
            if mode == "continuous":
                await _play_until(controller, stamps, index.session_started_at_ms + ms)
            else:
                await controller.async_seek_to_position(ms / 1000)
            if mode == "late":
                messages, stop = subscribe(hass, entry, keys)
            # Drain coordinator call_soon deliveries before advancing HA publication timers.
            await asyncio.sleep(0)
            async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=3))
            await asyncio.sleep(0)
            if probes:
                key = point["product"]
                result.append(
                    {
                        **point,
                        **measure(_compare(hass, entry, messages, key)[key], point),
                    }
                )
                if mode == "late":
                    stop()
                    stop = None
                continue
            seconds = ms // 1000
            result[seconds] = _compare(hass, entry, messages)
            # Public times are truncated to seconds. Retain the full timestamps
            # to distinguish an incorrect race start from a rounding boundary.
            limit = result[seconds]["race_time_to_three_hour_limit"]
            for field, stamp in (
                ("heartbeat", clock._last_heartbeat_utc),
                ("start_anchor", clock._race_start_utc),
            ):
                limit[field] = stamp.isoformat() if stamp else None
            if mode == "late":
                stop()
                stop = None
    finally:
        if stop:
            stop()
        await controller.async_stop()
        assert await hass.config_entries.async_unload(entry.entry_id)
    path = Path(os.environ["F1_AUDIT_OUTPUT"]) / f"{mode}.json"
    await hass.async_add_executor_job(path.write_text, json.dumps(result))
