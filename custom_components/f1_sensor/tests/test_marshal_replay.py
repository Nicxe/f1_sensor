"""Marshal flags must follow the replay playhead without leaking later snapshots."""

import asyncio
from collections import Counter
from datetime import timedelta
import json
import re
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
import pytest

from custom_components.f1_sensor.const import DOMAIN, SUPPORTED_SENSOR_KEYS
from custom_components.f1_sensor.data_catalog import LIVE_PRODUCTS
from custom_components.f1_sensor.marshal_replay import build_marshal_timeline
from custom_components.f1_sensor.marshal_replay_checksums import REVIEWED_RACE_CONTROL
from custom_components.f1_sensor.replay_mode import (
    ReplayIndex,
    ReplaySession,
    ReplayState,
    ReplayTransport,
)
from custom_components.f1_sensor.tests.ha_helpers import (
    MockConfigEntry,
    async_fire_time_changed,
)
from custom_components.f1_sensor.track_map import TrackMapReplayAdapter, TrackMapStore

_INFO = {
    "Key": 11405,
    "Meeting": {"Key": 1299, "Circuit": {"Key": 14}},
    "StartDate": "2026-11-06T12:30:00",
    "GmtOffset": "-03:00:00",
    "Path": "2026/2026-11-08_São_Paulo_Grand_Prix/2026-11-06_Practice_1/",
}


@pytest.fixture(autouse=True)
def reviewed_test_excerpt(monkeypatch):
    """Pin only the five-message test excerpt, independently of the parser."""
    monkeypatch.setitem(
        REVIEWED_RACE_CONTROL,
        "2026_1299_11405",
        (5, "03ac1cc1b380fd017347b6a60c5ba17930512dc0efb8efec0352c97953355366"),
    )


def _index(
    tmp_path, *, omit=None, start="2026-11-06T15:30:00.165Z", info=None, sector=13
):
    info = info or _INFO
    reports = [
        (3280754, sector, "YELLOW", "16:09:40"),
        (3280785, 12, "YELLOW", "16:09:41"),
        (3286493, 13, "DOUBLE YELLOW", "16:09:46"),
        (3305936, 13, "CLEAR", "16:10:06"),
        (3306062, 12, "CLEAR", "16:10:06"),
    ]
    rows = [
        (0, "SessionInfo", info),
        (
            900147,
            "SessionData",
            {"StatusSeries": {"1": {"SessionStatus": "Started", "Utc": start}}},
        ),
        # Equal-time frames can arrive in physical cache order before Started.
        (900147, "TrackStatus", {"Status": "1"}),
        (900147, "SessionStatus", {"Status": "Started"}),
        (900148, "TimingData", {"Lines": {}}),
        *[
            (
                ms,
                "RaceControlMessages",
                {
                    "Messages": {
                        str(n): {
                            "Scope": "Sector",
                            "Sector": sector,
                            "Flag": flag,
                            "Utc": "2026-11-06T" + utc,
                        }
                    }
                },
            )
            for n, (ms, sector, flag, utc) in enumerate(reports)
        ],
        (
            3888000,
            "SessionData",
            {"StatusSeries": {"2": {"SessionStatus": "Finished"}}},
        ),
        (3888000, "SessionStatus", {"Status": "Finished"}),
    ]
    rows = [r for r in rows if r[1] != omit]
    path = tmp_path / "frames.jsonl"
    path.write_text(
        "".join(
            json.dumps({"t": ms, "s": stream, "p": payload}, separators=(",", ":"))
            + "\n"
            for ms, stream, payload in rows
        )
    )
    counts = {
        name: {"accepted": n, "invalid": 0}
        for name, n in Counter(row[1] for row in rows).items()
    }
    return ReplayIndex(
        session_id="2026_1299_11405",
        total_frames=len(rows),
        duration_ms=3888000,
        session_started_at_ms=900147,
        frames_file=path,
        index_file=tmp_path / "index.json",
        initial_state={"SessionInfo": info},
        archive_identity={"status": "matched"},
    ), counts


@pytest.mark.parametrize(
    "damage",
    [
        "missing_scope",
        "missing_first",
        "gap_at_start",
        "conflict",
        "empty",
        "snapshot",
        "future",
        "invalid_clear_sector",
    ],
)
def test_untrusted_race_control_cannot_report_clear_or_partial_flags(tmp_path, damage):
    index, counts = _index(tmp_path)
    rows = [json.loads(line) for line in index.frames_file.read_text().splitlines()]
    reports = [r for r in rows if r["s"] == "RaceControlMessages"]
    if damage == "invalid_clear_sector":
        # A clear outside the circuit would leave the previous double yellow active.
        reports[3]["p"]["Messages"]["3"]["Sector"] = 17
    elif damage == "future":
        reports[0]["p"]["Messages"]["0"]["Utc"] = "2027-11-06T16:09:40"
    elif damage == "empty":
        reports[0]["p"]["Messages"]["0"].clear()
    elif damage == "snapshot":
        reports[0]["p"]["_f1_snapshot"] = True
    elif damage == "missing_scope":
        del reports[0]["p"]["Messages"]["0"]["Scope"]
    elif damage == "conflict":
        reports[1]["p"]["Messages"]["0"] = dict(
            reports[0]["p"]["Messages"]["0"], Sector=11
        )
    else:
        if damage == "gap_at_start":
            # A pre-start bulletin precedes the missing first in-session flag.
            rows.remove(reports[0])
            rows.insert(
                1,
                dict(
                    reports[0],
                    t=20,
                    p={
                        "Messages": {
                            "0": {"Category": "Other", "Utc": "2026-11-06T15:15:00"}
                        }
                    },
                ),
            )
            rows.remove(reports[1])
        else:
            rows.remove(reports[0])
        counts["RaceControlMessages"]["accepted"] -= 1
        index.total_frames -= 1
    index.frames_file.write_text("".join(json.dumps(r) + "\n" for r in rows))
    assert build_marshal_timeline(index, counts) is None


def test_sector_beyond_reviewed_panel_count_withdraws_history(tmp_path):
    index, counts = _index(tmp_path, sector=17)
    assert build_marshal_timeline(index, counts) is None


@pytest.mark.parametrize(
    "damage",
    [
        "missing_finish",
        "missing_series",
        "wrong_phase",
        "missing_clear",
        "late_clear",
        "missing_both_clears",
        "truncated_status_streams",
        "empty_status",
        "ambiguous_status",
    ],
)
def test_status_loss_before_indexing_withdraws_flags(tmp_path, damage):
    """Even matching parse counts cannot prove a status row reached the cache."""
    index, counts = _index(tmp_path)
    rows = [json.loads(line) for line in index.frames_file.read_text().splitlines()]
    finish = rows[-1]
    series = rows[-2]
    series["p"]["StatusSeries"] = {"3": series["p"]["StatusSeries"]["2"]}
    clear = {"t": 3290000, "s": "TrackStatus", "p": {"Status": "1"}}
    clear_series = {
        "t": clear["t"],
        "s": "SessionData",
        "p": {"StatusSeries": {"2": {"TrackStatus": "AllClear"}}},
    }
    rows.extend([clear_series, clear])

    def write_cache():
        index.total_frames = len(rows)
        for name, count in counts.items():
            count["accepted"] = sum(row["s"] == name for row in rows)
        rows.sort(key=lambda row: row["t"])
        index.frames_file.write_text("".join(json.dumps(r) + "\n" for r in rows))

    write_cache()
    timeline = build_marshal_timeline(index, counts)
    assert timeline.at(clear["t"] - 1).status == "active"
    assert timeline.at(clear["t"]).status == "clear"
    if damage == "missing_finish":
        rows.remove(finish)
    elif damage == "missing_series":
        rows.remove(series)
    elif damage == "wrong_phase":
        finish["p"]["Status"] = "Started"
    elif damage == "missing_clear":
        rows.remove(clear)
    elif damage == "missing_both_clears":
        rows.remove(clear)
        rows.remove(clear_series)
    elif damage == "truncated_status_streams":
        rows.remove(clear)
        rows.remove(clear_series)
        rows.remove(finish)
        rows.remove(series)
    elif damage == "empty_status":
        rows.remove(clear)
        clear_series["p"]["StatusSeries"]["2"] = {"Utc": "2026-11-06T16:09:50Z"}
    elif damage == "ambiguous_status":
        clear_series["p"]["StatusSeries"]["2"]["SessionStatus"] = "Aborted"
        rows.append({"t": clear["t"], "s": "SessionStatus", "p": {"Status": "Aborted"}})
    else:
        clear["t"] += 1
    write_cache()
    assert build_marshal_timeline(index, counts) is None


def test_start_snapshot_can_include_previous_day_statuses(tmp_path):
    """Mexico City carries older statuses inside the first StatusSeries snapshot."""
    index, counts = _index(tmp_path)
    rows = [json.loads(line) for line in index.frames_file.read_text().splitlines()]
    start = rows[1]["p"]["StatusSeries"]
    rows[1]["p"]["StatusSeries"] = [
        {"SessionStatus": "Started", "Utc": "2026-11-05T15:30:00Z"},
        {"TrackStatus": "Yellow"},
        {"SessionStatus": "Inactive"},
        start["1"],
    ]
    # The next delta follows the last entry in the start snapshot.
    finish = rows[-2]["p"]["StatusSeries"]
    rows[-2]["p"]["StatusSeries"] = {"4": finish["2"]}
    index.frames_file.write_text("".join(json.dumps(r) + "\n" for r in rows))
    assert build_marshal_timeline(index, counts).at(3280754).flags == ((13, "YELLOW"),)


@pytest.mark.parametrize("damage", ["truncated", "flag", "time"])
def test_changed_source_before_indexing_withdraws_history(tmp_path, damage):
    """Source corruption can pass both index counts and bulletin continuity."""
    index, counts = _index(tmp_path)
    original = index.frames_file.read_text()
    rows = [json.loads(line) for line in original.splitlines()]
    reports = [r for r in rows if r["s"] == "RaceControlMessages"]
    if damage == "truncated":
        rows.remove(reports[-1])
        index.total_frames -= 1
        counts["RaceControlMessages"]["accepted"] -= 1
    elif damage == "flag":
        reports[2]["p"]["Messages"]["2"]["Flag"] = "YELLOW"
    else:
        reports[2]["t"] += 1
    index.frames_file.write_text("".join(json.dumps(r) + "\n" for r in rows))
    assert build_marshal_timeline(index, counts) is None
    index, counts = _index(tmp_path)
    assert build_marshal_timeline(index, counts).at(3286493).flags == (
        (12, "YELLOW"),
        (13, "DOUBLE YELLOW"),
    )


@pytest.mark.parametrize(
    "damage", ["absent", "invalid", "empty", "wrong_count", "session"]
)
def test_reject_bad_metadata_before_file_read(tmp_path, monkeypatch, damage):
    index, counts = _index(tmp_path)
    if damage == "absent":
        del counts["SessionData"]
    elif damage == "invalid":
        counts["TrackStatus"]["invalid"] = 1
    elif damage == "empty":
        counts["SessionStatus"]["accepted"] = 0
    elif damage == "wrong_count":
        counts["RaceControlMessages"]["accepted"] -= 1
    else:
        index.session_id = "2026_1299_99999"
        index.initial_state["SessionInfo"] = {**_INFO, "Key": 99999}
    file = Mock()
    monkeypatch.setattr(index, "frames_file", file)
    assert build_marshal_timeline(index, counts) is None
    file.open.assert_not_called()


def test_replay_step_changes_and_reverse_lookup(tmp_path):
    index, counts = _index(tmp_path)
    timeline = build_marshal_timeline(index, counts)
    assert timeline.at(900146).status == "unknown"
    assert timeline.at(900147).status == "clear"
    assert timeline.at(3280753).flags == ()
    assert timeline.at(3280754).flags == ((13, "YELLOW"),)
    assert timeline.at(3286493).flags == ((12, "YELLOW"), (13, "DOUBLE YELLOW"))
    assert timeline.at(3305936).flags == ((12, "YELLOW"),)
    assert timeline.at(3306062).status == "clear"
    assert timeline.at(3888000).status == "unknown"
    assert timeline.at(3280785).flags == ((12, "YELLOW"), (13, "YELLOW"))


@pytest.mark.parametrize(
    "stream",
    [
        "SessionInfo",
        "SessionData",
        "SessionStatus",
        "TrackStatus",
        "RaceControlMessages",
    ],
)
def test_missing_stream_cannot_authorize_flags(tmp_path, stream):
    index, counts = _index(tmp_path, omit=stream)
    assert build_marshal_timeline(index, counts) is None


@pytest.mark.parametrize(
    "start", ["2026-11-05T15:30:00Z", "2026-11-06T15:30:00", "bad"]
)
def test_unproven_start_is_unavailable(tmp_path, start):
    index, counts = _index(tmp_path, start=start)
    assert build_marshal_timeline(index, counts) is None


@pytest.mark.parametrize(
    "directory",
    [
        "Testing",
        "2026-10-11_Singapore_Grand_Prix",
        "2026-11-08_São_Paulo_Grand_Prix_extra",
    ],
)
def test_matched_session_keys_cannot_override_conflicting_gp(tmp_path, directory):
    """All SessionInfo rows can agree with each other but name the wrong GP."""
    path = _INFO["Path"].replace("2026-11-08_São_Paulo_Grand_Prix", directory)
    index, counts = _index(tmp_path, info={**_INFO, "Path": path})
    assert build_marshal_timeline(index, counts) is None


def test_reject_incomplete_or_unbound_history(tmp_path):
    index, counts = _index(tmp_path)
    counts["TrackStatus"]["invalid"] = 1
    assert build_marshal_timeline(index, counts) is None
    counts["TrackStatus"]["invalid"] = 0
    index.total_frames += 1
    assert build_marshal_timeline(index, counts) is None
    index.total_frames -= 1
    index.session_id = "2026_1299_11406"
    assert build_marshal_timeline(index, counts) is None
    index.session_id = "2026_1299_11405"
    index.frames_file.unlink()
    assert build_marshal_timeline(index, counts) is None


@pytest.mark.asyncio
async def test_enable_in_registry_then_replay_seek_and_stop(
    hass, enable_custom_integrations, aioclient_mock, monkeypatch, tmp_path
):
    """Enable before playback and verify that a real entry reload starts clean."""
    monkeypatch.setattr(
        "custom_components.f1_sensor.signalr.SignalRCoreClient.ensure_connection",
        AsyncMock(side_effect=asyncio.Event().wait),
    )
    aioclient_mock.get(
        re.compile(r"https?://.*"),
        json={"Meetings": [], "MRData": {"RaceTable": {"Races": []}}},
    )
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=4,
        data={"sensor_name": "F1", "data_choice_version": 1},
        options={
            "operation_mode": "live",
            "enable_race_control": True,
            "disabled_sensors": sorted(
                SUPPORTED_SENSOR_KEYS - set(LIVE_PRODUCTS) - {"championship_prediction"}
            ),
            "card_data_features": sorted(LIVE_PRODUCTS),
        },
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    registry = er.async_get(hass)
    entity_id = registry.async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_marshal_flags"
    )
    assert (
        registry.async_get(entity_id).disabled_by
        == er.RegistryEntryDisabler.INTEGRATION
    )
    initial = hass.data[DOMAIN][entry.entry_id]["replay_controller"]
    registry.async_update_entity(entity_id, disabled_by=None)
    await hass.async_block_till_done()
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=31))
    await hass.async_block_till_done()
    controller = hass.data[DOMAIN][entry.entry_id]["replay_controller"]
    try:
        assert controller is not initial and controller.state == ReplayState.IDLE
        assert hass.states.get(entity_id).state == "unknown"
        manager = controller.session_manager
        index, counts = await hass.async_add_executor_job(_index, tmp_path)
        session = ReplaySession(
            2026,
            1299,
            "São Paulo",
            11405,
            "Practice 1",
            "Practice",
            _INFO["Path"],
            dt_util.parse_datetime(_INFO["StartDate"] + "-03:00:00"),
            None,
        )
        manager._available_sessions = [session]
        manager._stream_parse_counts = counts
        monkeypatch.setattr(
            manager, "_download_and_index_session", AsyncMock(return_value=index)
        )
        await manager.async_select_session(session.unique_id)
        await controller.async_prepare_and_load_session()
        await controller.async_seek_to_position((3286493 - 900147) / 1000)
        await controller.async_play()
        await controller.async_pause()
        await asyncio.sleep(0)
        state = hass.states.get(entity_id)
        assert state.state == "active"
        assert state.attributes["sectors"] == {"12": "YELLOW", "13": "DOUBLE YELLOW"}
        await controller.async_seek_to_position(0)
        assert hass.states.get(entity_id).state == "clear"
        await controller.async_stop()
        assert hass.states.get(entity_id).state == "unknown"
        assert hass.states.get(entity_id).attributes["binding"] is None
    finally:
        await controller.async_stop()
        assert await hass.config_entries.async_unload(entry.entry_id)


@pytest.mark.asyncio
@pytest.mark.parametrize("playback", ["playing", "paused"])
async def test_marshal_demand_follows_playhead(hass, tmp_path, monkeypatch, playback):
    """No eager scan. Late consumers share the current position, even on pause."""
    index, counts = _index(tmp_path)
    state = {
        "state": playback,
        "selected_session_key": 11405,
        "selected_session_year": 2026,
        "stream_parse_counts": counts,
    }
    store = TrackMapStore("test")
    store.update_session_info(_INFO)
    player = ReplayTransport(hass, index, start_from_ms=3286493)
    adapter = TrackMapReplayAdapter(
        store, None, hass=hass, replay_controller=SimpleNamespace(transport=player)
    )
    build = Mock(wraps=build_marshal_timeline)
    monkeypatch.setattr(
        "custom_components.f1_sensor.track_map.build_marshal_timeline", build
    )
    adapter._on_replay_state({**state, "state": "seeking"})
    await adapter.async_prepare_replay_index(index)
    adapter._on_replay_state(state)
    build.assert_not_called()
    assert not player._listeners
    ready = asyncio.Event()
    first = store.add_marshal_listener(ready.set)
    second = store.add_marshal_listener(lambda: None)
    await asyncio.wait_for(ready.wait(), timeout=3)
    assert store.marshal_snapshot.flags == ((12, "YELLOW"), (13, "DOUBLE YELLOW"))
    assert len(player._listeners) == 1
    first()
    first()
    assert store.marshal_snapshot.status == "active"
    second()
    assert store.marshal_snapshot is None
    assert not player._listeners
    player._current_position_ms = 3280753
    stop = store.add_marshal_listener(lambda: None)
    await hass.async_block_till_done()
    assert store.marshal_snapshot.status == "clear"
    build.assert_called_once()
    stop()
    await adapter.async_close()
    await player.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("reconnect", [True, False])
async def test_paused_in_flight_frame_cannot_reach_late_listener(
    hass, tmp_path, monkeypatch, reconnect
):
    """A first or returning listener must see the last delivered flag until resume."""
    index, counts = _index(tmp_path)
    state = {
        "state": "playing",
        "selected_session_key": 11405,
        "selected_session_year": 2026,
        "stream_parse_counts": counts,
    }
    store = TrackMapStore("test")
    store.update_session_info(_INFO)
    player = ReplayTransport(hass, index, start_from_ms=3286183)
    adapter = TrackMapReplayAdapter(
        store, None, hass=hass, replay_controller=SimpleNamespace(transport=player)
    )
    adapter._on_replay_state({**state, "state": "seeking"})
    close = store.add_marshal_listener(lambda: None) if reconnect else None
    await adapter.async_prepare_replay_index(index)
    adapter._on_replay_state(state)
    paused = asyncio.Event()

    async def pause_during_delay(delay):
        assert delay == pytest.approx(0.31)
        player.pause()
        adapter._on_replay_state({**state, "state": "paused"})
        paused.set()

    transport_loop = SimpleNamespace(**vars(asyncio))
    transport_loop.sleep = pause_during_delay
    monkeypatch.setattr(
        "custom_components.f1_sensor.replay_mode.asyncio", transport_loop
    )
    monkeypatch.setattr(
        player, "_get_elapsed_playback_time", lambda: 0.31 if paused.is_set() else 0
    )
    messages = player.messages()
    pending = asyncio.create_task(anext(messages))
    try:
        await asyncio.wait_for(paused.wait(), timeout=3)
        if close:
            close()
        ready = asyncio.Event()
        close = store.add_marshal_listener(ready.set)
        await asyncio.wait_for(ready.wait(), timeout=3)
        assert dict(store.marshal_snapshot.flags)[13] == "YELLOW"
        assert player.get_playback_position_ms() == 3286183
        assert not pending.done()
        # A waiter can wake after the user has already paused again.
        player.resume()
        player.pause()
        await asyncio.sleep(0)
        assert not pending.done()
        assert player.get_playback_position_ms() == 3286183
        player.resume()
        adapter._on_replay_state(state)
        await asyncio.wait_for(pending, timeout=3)
        assert player.get_playback_position_ms() == 3286493
        assert dict(store.marshal_snapshot.flags)[13] == "DOUBLE YELLOW"
    finally:
        if close:
            close()
        await player.close()
        await asyncio.gather(pending, return_exceptions=True)
        await messages.aclose()
        await adapter.async_close()


@pytest.mark.asyncio
@pytest.mark.parametrize("interrupt", ["stop", "replace", "unsubscribe", "close"])
async def test_retired_flag_read_cannot_publish(hass, tmp_path, monkeypatch, interrupt):
    """A read already running in the executor may outlive its consumer."""
    index, counts = _index(tmp_path)
    timeline = build_marshal_timeline(index, counts)
    assert timeline is not None
    store = TrackMapStore("test")
    store.update_session_info(_INFO)
    player = ReplayTransport(hass, index, start_from_ms=3286493)
    adapter = TrackMapReplayAdapter(
        store, None, hass=hass, replay_controller=SimpleNamespace(transport=player)
    )
    state = {
        "selected_session_key": 11405,
        "selected_session_year": 2026,
        "stream_parse_counts": counts,
    }
    adapter._on_replay_state({**state, "state": "seeking"})
    await adapter.async_prepare_replay_index(index)
    adapter._on_replay_state({**state, "state": "playing"})
    pending = hass.loop.create_future()
    executor = hass.async_add_executor_job

    def defer_flags(target, *args):
        if target is build_marshal_timeline:
            return pending
        return executor(target, *args)

    monkeypatch.setattr(hass, "async_add_executor_job", defer_flags)
    stop = store.add_marshal_listener(lambda: None)
    assert store.marshal_snapshot is None
    if interrupt == "stop":
        adapter._on_replay_state({"state": "idle"})
    elif interrupt == "replace":
        adapter._on_session_info({**_INFO, "Key": 11406})
    elif interrupt == "unsubscribe":
        stop()
    else:
        await adapter.async_close()
    pending.set_result(timeline)
    await asyncio.sleep(0)
    assert store.marshal_snapshot is None
    assert not player._listeners
    stop()
    await adapter.async_close()
    await player.close()


@pytest.mark.asyncio
async def test_playhead_pause_seek_and_transport_replacement(hass, tmp_path):
    index, counts = _index(tmp_path)
    state = {
        "selected_session_key": 11405,
        "selected_session_year": 2026,
        "stream_parse_counts": counts,
    }
    store = TrackMapStore("test")
    store.update_session_info(_INFO)
    stop_flags = store.add_marshal_listener(lambda: None)
    controller = SimpleNamespace(transport=None)
    adapter = TrackMapReplayAdapter(
        store, None, hass=hass, replay_controller=controller
    )
    adapter._on_replay_state({**state, "state": "seeking"})
    await adapter.async_prepare_replay_index(index)
    assert store.marshal_snapshot is None
    first = controller.transport = ReplayTransport(hass, index, start_from_ms=3286493)
    adapter._on_replay_state({**state, "state": "playing"})
    assert store.marshal_snapshot.flags == ((12, "YELLOW"), (13, "DOUBLE YELLOW"))
    assert "marshal_snapshot" not in store.snapshot()
    updates = []
    unsubscribe = store.add_listener(lambda: updates.append(store.marshal_snapshot))
    adapter._on_replay_state({**state, "state": "paused"})
    adapter._on_replay_state({**state, "state": "paused"})
    for _ in range(10):
        first._notify_listeners()
    unsubscribe()
    assert updates == [store.marshal_snapshot]
    assert len(first._listeners) == 1
    adapter._on_replay_state({**state, "state": "seeking"})
    assert store.marshal_snapshot is None
    assert not first._listeners
    second = controller.transport = ReplayTransport(hass, index, start_from_ms=3280753)
    second.pause()
    adapter._on_replay_state({**state, "state": "paused"})
    assert store.marshal_snapshot.status == "clear"
    # A frame already in flight at pause cannot change the displayed flags.
    second._current_position_ms = 3280754
    second._notify_listeners()
    assert store.marshal_snapshot.status == "clear"
    second.resume()
    adapter._on_replay_state({**state, "state": "playing"})
    assert store.marshal_snapshot.flags == ((13, "YELLOW"),)
    store.update_session_info({**_INFO, "Key": 11406})
    second._notify_listeners()
    assert store.marshal_snapshot is None
    adapter._on_replay_state({"state": "idle"})
    assert not second._listeners
    stop_flags()
    await adapter.async_close()


@pytest.mark.asyncio
async def test_conflicting_circuit_with_same_session_key_withdraws_flags(
    hass, tmp_path
):
    index, counts = _index(tmp_path)
    state = {
        "selected_session_key": 11405,
        "selected_session_year": 2026,
        "stream_parse_counts": counts,
    }
    store = TrackMapStore("test")
    store.update_session_info(_INFO)
    stop_flags = store.add_marshal_listener(lambda: None)
    controller = SimpleNamespace(
        transport=ReplayTransport(hass, index, start_from_ms=3286493)
    )
    adapter = TrackMapReplayAdapter(
        store, None, hass=hass, replay_controller=controller
    )
    adapter._on_replay_state({**state, "state": "seeking"})
    await adapter.async_prepare_replay_index(index)
    adapter._on_replay_state({**state, "state": "paused"})
    assert store.marshal_snapshot.status == "active"
    adapter._on_session_info(
        {**_INFO, "Meeting": {"Key": 1299, "Circuit": {"Key": 61}}}
    )
    assert store.marshal_snapshot is None
    assert not controller.transport._listeners
    stop_flags()
    await adapter.async_close()
