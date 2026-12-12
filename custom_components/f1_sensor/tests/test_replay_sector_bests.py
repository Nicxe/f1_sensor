"""Personal sector bests must not depend on the replay path."""

from copy import deepcopy
from datetime import UTC, datetime
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

from homeassistant.config_entries import ConfigEntryState
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.f1_sensor import LiveDriversCoordinator
from custom_components.f1_sensor.const import DOMAIN
from custom_components.f1_sensor.replay_mode import (
    ARCHIVE_IDENTITY_VERSION,
    CACHE_VERSION,
    NORMALIZATION_VERSION,
    ReplayController,
    ReplayFrame,
    ReplaySession,
)
from custom_components.f1_sensor.signalr import LiveBus


def _sector(ms, value, *, index=0, **flags):
    split = {"Value": value, **flags}
    line = {"Sectors": {str(index): split}}
    return ReplayFrame(ms, "TimingData", {"Lines": {"1": line}})


def _lap_end(ms, lap, value):
    line = {"NumberOfLaps": lap, "LastLapTime": {"Value": value}}
    return ReplayFrame(ms, "TimingData", {"Lines": {"1": line}})


def _notice(text):
    return {"Messages": [{"Message": f"CAR 1 (VER) - TIME {text}"}]}


def _qualifying():
    """Earlier Q1 minimum, then the improved S1 under yellow in China Q2."""
    return [
        ReplayFrame(0, "SessionInfo", {"Key": 11241, "Type": "Qualifying"}),
        ReplayFrame(1, "TimingData", {"SessionPart": 1, "Lines": {}}),
        _sector(100, "24.000", PersonalFastest=True),
        ReplayFrame(30_000, "TimingData", {"SessionPart": 2, "Lines": {}}),
        _sector(32_000, "24.308", PersonalFastest=True),
        ReplayFrame(36_000, "TrackStatus", {"Status": "2"}),
        _sector(38_000, "24.209", PersonalFastest=True),
        ReplayFrame(42_000, "TrackStatus", {"Status": "1"}),
        _sector(60_000, "25.100", PersonalFastest=False),
    ]


@pytest.fixture
async def replay(hass):
    entry = MockConfigEntry(domain=DOMAIN, data={})
    entry.add_to_hass(hass)
    entry.mock_state(hass, ConfigEntryState.SETUP_IN_PROGRESS)
    bus = LiveBus(hass, AsyncMock())
    session = SimpleNamespace(data={}, async_add_listener=lambda _cb: lambda: None)
    coord = LiveDriversCoordinator(hass, session, bus=bus, config_entry=entry)
    await coord.async_config_entry_first_refresh()
    coord._handle_live_state(True, "replay")
    controller = ReplayController(hass, entry.entry_id, AsyncMock(), bus)
    yield SimpleNamespace(
        bus=bus, coord=coord, controller=controller, manager=controller.session_manager
    )
    await coord.async_close()
    await controller.async_close()


def _sectors(replay):
    return replay.coord.data["drivers"]["1"]["sectors"]


def _restore(replay, state):
    # The persistent index passes through JSON, including integer sector keys.
    replay.coord.reset_for_replay()
    replay.controller._inject_initial_state(json.loads(json.dumps(state)))
    return _sectors(replay)["personal_best"][0]


async def test_seek_restores_best_not_latest_or_previous_part(replay):
    frames = _qualifying()
    for frame in frames:
        replay.bus.inject_message(frame.stream, frame.payload)
    sequential = deepcopy(_sectors(replay)["personal_best"][0])
    assert sequential["time"] == 24.209
    assert sequential["session_part"] == 2

    early, late = replay.manager._build_seek_state_checkpoints(frames)
    initial = replay.manager._build_initial_state(frames, 60_000)
    for state in (late["state"], initial):
        assert _restore(replay, state) == sequential
        assert _restore(replay, early["state"])["time"] is None
        assert _sectors(replay)["current"][0]["time"] is None
        replay.bus.inject_message(
            "TimingData",
            {"Lines": {"1": {"Sectors": {"0": {"PersonalFastest": True}}}}},
        )
        assert _sectors(replay)["best"][0] is None


async def test_replay_session_change_cannot_inherit_old_candidate(replay):
    frames = [
        *_qualifying(),
        ReplayFrame(61_000, "SessionInfo", {"Key": 11242, "Type": "Race"}),
        _sector(90_000, "26.000", PersonalFastest=False),
    ]
    state = replay.manager._build_seek_state_checkpoints(frames)[-1]["state"]
    assert _restore(replay, state)["time"] is None
    replay.bus.inject_message(
        "TimingData", {"Lines": {"1": {"Sectors": {"0": {"PersonalFastest": True}}}}}
    )
    assert _sectors(replay)["best"][0] == 26.0


async def test_late_deletion_and_reinstatement_survive_seek(replay):
    frames = [
        ReplayFrame(0, "SessionInfo", {"Key": 11242, "Type": "Race"}),
        _sector(100, "24.308", PersonalFastest=True),
        _lap_end(200, 1, "1:30.201"),
        _sector(300, "24.209", PersonalFastest=True),
        _lap_end(400, 2, "1:30.109"),
        _sector(30_000, "25.100", PersonalFastest=False),
        ReplayFrame(
            60_000,
            "RaceControlMessages",
            _notice("1:30.109 DELETED - TRACK LIMITS"),
        ),
    ]
    early, late = replay.manager._build_seek_state_checkpoints(frames)
    assert _restore(replay, early["state"])["time"] == 24.209
    replay.bus.inject_message(frames[-1].stream, frames[-1].payload)
    assert _sectors(replay)["best"][0] == 24.308
    assert _restore(replay, late["state"])["time"] == 24.308
    replay.bus.inject_message(
        "RaceControlMessages",
        _notice("1:30.109 REINSTATED"),
    )
    assert _sectors(replay)["best"][0] == 24.209


@pytest.mark.parametrize("old_version", [21, 22, 23])
async def test_pre_sector_indexes_rebuild_from_local_frames(
    replay, tmp_path, old_version
):
    manager = replay.manager
    manager._cache_dir = tmp_path
    session = ReplaySession(
        year=2026,
        meeting_key=1280,
        meeting_name="China",
        session_key=11241,
        session_name="Qualifying",
        session_type="Qualifying",
        path="2026/China/Qualifying",
        start_utc=datetime(2026, 3, 14, tzinfo=UTC),
        end_utc=None,
    )
    directory = tmp_path / session.unique_id
    directory.mkdir()
    frames = _qualifying()
    (directory / "frames.jsonl").write_text(
        "".join(
            json.dumps({"t": f.timestamp_ms, "s": f.stream, "p": f.payload}) + "\n"
            for f in frames
        )
    )
    index_file = directory / "index.json"
    index_file.write_text(
        json.dumps(
            {
                "cache_version": old_version,
                "normalization_version": NORMALIZATION_VERSION,
                "session_id": session.unique_id,
                "identity_version": ARCHIVE_IDENTITY_VERSION,
                "archive_identity": {
                    "status": "missing",
                    "session_id": session.unique_id,
                },
                "total_frames": len(frames),
                "duration_ms": 60_000,
                "session_started_at_ms": 0,
            }
        )
    )
    index = await manager._download_and_index_session(session)
    assert not manager._http.mock_calls
    assert index.seek_checkpoints
    assert json.loads(index_file.read_text())["cache_version"] == CACHE_VERSION
    assert _restore(replay, index.seek_checkpoints[-1]["state"])["time"] == 24.209


async def test_replay_does_not_seed_future_sector_bests(replay):
    frames = [
        ReplayFrame(0, "SessionInfo", {"Key": 11335, "Type": "Practice"}),
        _sector(60_000, "28.104", PersonalFastest=True),
    ]
    state = replay.manager._build_initial_state(frames, 1000)
    assert "TimingData" not in state


async def test_seek_before_first_split_keeps_qualifying_part(replay):
    frames = [
        ReplayFrame(0, "SessionInfo", {"Key": 11241, "Type": "Qualifying"}),
        ReplayFrame(30_000, "TimingData", {"SessionPart": 2}),
    ]
    state = replay.manager._build_seek_state_checkpoints(frames)[0]["state"]
    replay.controller._inject_initial_state(state)
    replay.bus.inject_message(
        "TimingData", _sector(32_000, "24.308", PersonalFastest=True).payload
    )
    assert _sectors(replay)["personal_best"][0]["session_part"] == 2


@pytest.mark.parametrize("seek_before_s3", [False, True])
async def test_seek_retains_lap_for_delayed_s3_and_later_deletion(
    replay, seek_before_s3
):
    frames = [
        ReplayFrame(0, "SessionInfo", {"Key": 11242, "Type": "Race"}),
        _lap_end(100, 29, "1:41.783"),
        _sector(30_000, "25.501"),
        _sector(60_000, "41.458", index=2, PersonalFastest=True),
    ]
    for frame in frames:
        replay.bus.inject_message(frame.stream, frame.payload)
    sequential = deepcopy(_sectors(replay)["personal_best"][2])
    assert sequential["lap"] == 29

    early, late = replay.manager._build_seek_state_checkpoints(frames)
    _restore(replay, (early if seek_before_s3 else late)["state"])
    if seek_before_s3:
        replay.bus.inject_message(frames[-1].stream, frames[-1].payload)
    assert _sectors(replay)["personal_best"][2] == sequential
    replay.bus.inject_message(
        "RaceControlMessages",
        _notice("1:41.783 DELETED - TRACK LIMITS"),
    )
    assert _sectors(replay)["best"][2] is None


async def test_seek_after_yellow_restores_best_without_showing_interrupted_lap(replay):
    frames = [
        ReplayFrame(0, "SessionInfo", {"Key": 11242, "Type": "Race"}),
        _sector(100, "24.308", PersonalFastest=True),
        ReplayFrame(200, "TrackStatus", {"Status": "2"}),
        _sector(300, "24.209", PersonalFastest=True),
        _sector(400, "19.001", PersonalFastest=True, Status=2048, index=1),
        ReplayFrame(30_000, "TrackStatus", {"Status": "1"}),
    ]
    for frame in frames:
        replay.bus.inject_message(frame.stream, frame.payload)
    current = deepcopy(_sectors(replay)["current"])
    assert current[0]["time"] is None
    state = replay.manager._build_seek_state_checkpoints(frames)[0]["state"]
    assert _restore(replay, state)["time"] == 24.209
    assert _sectors(replay)["best"][1] is None
    assert _sectors(replay)["current"] == current


async def test_seek_keeps_duplicate_lap_times_ambiguous_for_deletion(replay):
    frames = [
        ReplayFrame(0, "SessionInfo", {"Key": 11242, "Type": "Race"}),
        _sector(100, "24.308", PersonalFastest=True),
        _lap_end(200, 1, "1:30.201"),
        _lap_end(300, 2, "1:30.201"),
        _lap_end(30_000, 3, "1:30.126"),
    ]
    notice = _notice("1:30.201 DELETED - TRACK LIMITS")
    for frame in frames:
        replay.bus.inject_message(frame.stream, frame.payload)
    replay.bus.inject_message("RaceControlMessages", notice)
    assert _sectors(replay)["best"][0] == 24.308

    # Dropping lap 2 from the checkpoint would incorrectly identify lap 1.
    state = replay.manager._build_seek_state_checkpoints(frames)[0]["state"]
    _restore(replay, state)
    replay.bus.inject_message("RaceControlMessages", notice)
    assert _sectors(replay)["best"][0] == 24.308
