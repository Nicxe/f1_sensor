from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
import json
import logging
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

from homeassistant import config_entries
from homeassistant.helpers.entity_component import EntityComponent
import pytest

from custom_components.f1_sensor import (
    ChampionshipPredictionCoordinator,
    LapCountCoordinator,
    LiveModeCoordinator,
    RaceControlCoordinator,
    SessionClockCoordinator,
    SessionInfoCoordinator,
    SessionStatusCoordinator,
    TeamRadioCoordinator,
    TrackStatusCoordinator,
    WeatherDataCoordinator,
    _build_replay_reset_callbacks,
)
from custom_components.f1_sensor.const import (
    DOMAIN,
    RCM_OVERTAKE_ENABLED,
    REPLAY_START_REFERENCE_SESSION,
)
from custom_components.f1_sensor.incident_detection import (
    DATA_QUALITY_BOOTSTRAP,
    DATA_QUALITY_REPLAY,
    PHASE_CONFIRMED,
    IncidentDetector,
)
from custom_components.f1_sensor.live_window import LiveAvailabilityTracker
from custom_components.f1_sensor.replay_mode import (
    ARCHIVE_IDENTITY_VERSION,
    CACHE_VERSION,
    NORMALIZATION_VERSION,
    ReplayController,
    ReplayFrame,
    ReplayIndex,
    ReplaySession,
    ReplaySessionManager,
    ReplayState,
    ReplayTransport,
)
from custom_components.f1_sensor.sensor import F1TeamRadioSensor
from custom_components.f1_sensor.team_radio_common import team_radio_clip_id
from custom_components.f1_sensor.team_radio_media import _find_capture
from custom_components.f1_sensor.tests.ha_helpers import MockConfigEntry
from custom_components.f1_sensor.track_map import (
    TRACK_MAP_POSITION_STREAM,
    TrackMapPosition,
    TrackMapReplayAdapter,
    TrackMapStore,
    track_map_positions_to_payload,
)

ENTRY_ID = "entry-test"


def _make_config_entry(hass) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, entry_id=ENTRY_ID)
    entry.add_to_hass(hass)
    object.__setattr__(
        entry, "state", config_entries.ConfigEntryState.SETUP_IN_PROGRESS
    )
    return entry


class FakeLiveBus:
    def __init__(self) -> None:
        self._subs: dict[str, list] = {}
        self._transport_factory = None
        self._running = False
        self.injected: list[tuple[str, dict]] = []

    def set_heartbeat_expectation(self, enabled: bool) -> None:
        self._expect_heartbeat = enabled

    def last_stream_activity_age(self) -> float | None:
        return 0.0 if self.injected else None

    def subscribe(self, stream: str, callback):
        self._subs.setdefault(stream, []).append(callback)

        def _unsub() -> None:
            callbacks = self._subs.get(stream, [])
            if callback in callbacks:
                callbacks.remove(callback)

        return _unsub

    async def swap_transport(self, transport_factory) -> None:
        self._transport_factory = transport_factory
        self._running = transport_factory is not None

    async def async_close(self) -> None:
        self._running = False

    def inject_message(self, stream: str, payload: dict) -> None:
        self.injected.append((stream, payload))
        for callback in list(self._subs.get(stream, [])):
            callback(payload)


class CloseOrderLiveBus(FakeLiveBus):
    def __init__(self) -> None:
        super().__init__()
        self.controller: ReplayController | None = None
        self.transport_closed_on_async_close: list[bool] = []

    async def async_close(self) -> None:
        transport = self.controller.transport if self.controller else None
        self.transport_closed_on_async_close.append(
            transport is None or transport._closed
        )
        await super().async_close()


def _write_frames(tmp_path: Path, frames: list[tuple[int, str, dict]]) -> Path:
    frames_file = tmp_path / "frames.jsonl"
    lines = [
        json.dumps({"t": ts_ms, "s": stream, "p": payload}, separators=(",", ":"))
        for ts_ms, stream, payload in frames
    ]
    frames_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return frames_file


def _position_payload(racing_number: str, z: int) -> dict:
    return track_map_positions_to_payload(
        [
            TrackMapPosition(
                racing_number=racing_number,
                timestamp=datetime(2025, 12, 7, 13, 0, z, tzinfo=UTC),
                x=100 + z,
                y=200 + z,
                z=z,
                status="OnTrack",
            )
        ]
    )


def _build_index(
    tmp_path: Path,
    *,
    initial_state: dict[str, dict],
    frames: list[tuple[int, str, dict]],
) -> ReplayIndex:
    frames_file = _write_frames(tmp_path, frames)
    duration_ms = max(ts_ms for ts_ms, _stream, _payload in frames)
    return ReplayIndex(
        session_id="test_session",
        total_frames=len(frames),
        duration_ms=duration_ms,
        session_started_at_ms=0,
        frames_file=frames_file,
        index_file=tmp_path / "index.json",
        formation_started_at_ms=None,
        initial_state=initial_state,
        formation_initial_state=None,
    )


async def _setup_controller(
    hass,
    tmp_path: Path,
    *,
    initial_state: dict[str, dict],
    frames: list[tuple[int, str, dict]],
    coordinators: tuple,
) -> tuple[ReplayController, ReplayIndex, FakeLiveBus, LiveAvailabilityTracker]:
    bus = FakeLiveBus()
    live_state = LiveAvailabilityTracker()
    controller = ReplayController(
        hass,
        ENTRY_ID,
        AsyncMock(),
        bus,
        live_state=live_state,
        start_reference_controller=SimpleNamespace(
            current=REPLAY_START_REFERENCE_SESSION
        ),
    )
    index = _build_index(tmp_path, initial_state=initial_state, frames=frames)
    controller.session_manager._loaded_index = index
    controller.session_manager._state = ReplayState.READY
    hass.data.setdefault(DOMAIN, {})[ENTRY_ID] = {
        "replay_controller": controller,
        "replay_reset_callbacks": _build_replay_reset_callbacks(*coordinators),
    }
    return controller, index, bus, live_state


async def _setup_stateful_replay_harness(hass, tmp_path: Path):
    initial_state = {
        "SessionInfo": {"Type": "Race", "Name": "Race"},
        "SessionStatus": {"Status": "Started", "Started": True},
        "TrackStatus": {"Status": "1", "Message": "All clear"},
    }
    frames = [
        (0, "SessionInfo", initial_state["SessionInfo"]),
        (0, "SessionStatus", initial_state["SessionStatus"]),
        (0, "TrackStatus", initial_state["TrackStatus"]),
        (
            15_000,
            "RaceControlMessages",
            {
                "Messages": {
                    "1": {
                        "Utc": "2025-12-07T13:00:15Z",
                        "Category": "Other",
                        "Message": RCM_OVERTAKE_ENABLED,
                    }
                }
            },
        ),
        (
            20_000,
            "TrackStatus",
            {"Status": "5", "Message": "Red flag"},
        ),
    ]

    bus = FakeLiveBus()
    live_state = LiveAvailabilityTracker()
    entry = _make_config_entry(hass)
    track = TrackStatusCoordinator(
        hass,
        session_coord=object(),
        bus=bus,
        config_entry=entry,
        live_state=live_state,
    )
    session_status = SessionStatusCoordinator(
        hass,
        session_coord=object(),
        bus=bus,
        config_entry=entry,
        live_state=live_state,
    )
    session_info = SessionInfoCoordinator(
        hass,
        session_coord=object(),
        bus=bus,
        config_entry=entry,
        live_state=live_state,
    )
    race_control = RaceControlCoordinator(
        hass,
        session_coord=object(),
        bus=bus,
        config_entry=entry,
        live_state=live_state,
    )
    live_mode = LiveModeCoordinator(
        hass,
        bus,
        session_status_coordinator=session_status,
        config_entry=entry,
        live_state=live_state,
    )

    for coordinator in (track, session_status, session_info, race_control, live_mode):
        await coordinator.async_config_entry_first_refresh()

    controller = ReplayController(
        hass,
        ENTRY_ID,
        AsyncMock(),
        bus,
        live_state=live_state,
        start_reference_controller=SimpleNamespace(
            current=REPLAY_START_REFERENCE_SESSION
        ),
    )
    index = _build_index(tmp_path, initial_state=initial_state, frames=frames)
    controller.session_manager._loaded_index = index
    controller.session_manager._state = ReplayState.READY
    hass.data.setdefault(DOMAIN, {})[ENTRY_ID] = {
        "replay_controller": controller,
        "replay_reset_callbacks": _build_replay_reset_callbacks(
            track,
            session_status,
            session_info,
            race_control,
            live_mode,
        ),
    }
    return controller, track, race_control, live_mode


async def _setup_session_clock_harness(
    hass,
    tmp_path: Path,
    *,
    initial_state: dict[str, dict],
    frames: list[tuple[int, str, dict]],
) -> tuple[ReplayController, SessionClockCoordinator]:
    bus = FakeLiveBus()
    live_state = LiveAvailabilityTracker()
    entry = _make_config_entry(hass)
    controller = ReplayController(
        hass,
        ENTRY_ID,
        AsyncMock(),
        bus,
        live_state=live_state,
        start_reference_controller=SimpleNamespace(
            current=REPLAY_START_REFERENCE_SESSION
        ),
    )
    session_clock = SessionClockCoordinator(
        hass,
        session_coord=object(),
        bus=bus,
        config_entry=entry,
        live_state=live_state,
        replay_controller=controller,
    )
    await session_clock.async_config_entry_first_refresh()
    index = _build_index(tmp_path, initial_state=initial_state, frames=frames)
    controller.session_manager._loaded_index = index
    controller.session_manager._state = ReplayState.READY
    hass.data.setdefault(DOMAIN, {})[ENTRY_ID] = {
        "replay_controller": controller,
        "replay_reset_callbacks": _build_replay_reset_callbacks(session_clock),
    }
    return controller, session_clock


async def _setup_close_order_harness(
    hass, tmp_path: Path
) -> tuple[ReplayController, CloseOrderLiveBus]:
    bus = CloseOrderLiveBus()
    live_state = LiveAvailabilityTracker()
    controller = ReplayController(
        hass,
        ENTRY_ID,
        AsyncMock(),
        bus,
        live_state=live_state,
        start_reference_controller=SimpleNamespace(
            current=REPLAY_START_REFERENCE_SESSION
        ),
    )
    bus.controller = controller
    index = _build_index(
        tmp_path,
        initial_state={"SessionInfo": {"Type": "Race", "Name": "Race"}},
        frames=[
            (0, "SessionInfo", {"Type": "Race", "Name": "Race"}),
            (0, "TrackStatus", {"Status": "1", "Message": "All clear"}),
            (30_000, "TrackStatus", {"Status": "1", "Message": "All clear"}),
        ],
    )
    controller.session_manager._loaded_index = index
    controller.session_manager._state = ReplayState.READY
    hass.data.setdefault(DOMAIN, {})[ENTRY_ID] = {
        "replay_controller": controller,
        "replay_reset_callbacks": [],
    }
    return controller, bus


def test_build_initial_state_merges_timingapp_stints_without_tyre_stints(hass) -> None:
    manager = ReplaySessionManager(hass, ENTRY_ID, AsyncMock())  # type: ignore[arg-type]
    frames = [
        ReplayFrame(
            timestamp_ms=0,
            stream="TimingAppData",
            payload={
                "Lines": {
                    "16": {
                        "GridRow": 1,
                        "Stints": {"0": {"Compound": "MEDIUM", "TotalLaps": 12}},
                    }
                }
            },
        ),
        ReplayFrame(
            timestamp_ms=500,
            stream="TimingAppData",
            payload={
                "Lines": {
                    "16": {
                        "CurrentLapIsValid": True,
                        "Stints": {
                            "0": {"LapTime": "1:23.000", "LapNumber": 5},
                            "1": {"Compound": "SOFT", "New": "false", "TotalLaps": 3},
                        },
                    },
                    "81": {
                        "Stints": [{"Compound": "HARD", "New": "true", "TotalLaps": 8}]
                    },
                }
            },
        ),
        ReplayFrame(
            timestamp_ms=1_000,
            stream="SessionStatus",
            payload={"Status": "Started", "Started": True},
        ),
    ]

    initial_state = manager._build_initial_state(frames, 1_000)

    assert "TyreStintSeries" not in initial_state
    timingapp = initial_state["TimingAppData"]
    assert timingapp["Lines"]["16"]["GridRow"] == 1
    assert timingapp["Lines"]["16"]["CurrentLapIsValid"] is True
    assert timingapp["Lines"]["16"]["Stints"]["0"]["Compound"] == "MEDIUM"
    assert timingapp["Lines"]["16"]["Stints"]["0"]["LapTime"] == "1:23.000"
    assert timingapp["Lines"]["16"]["Stints"]["1"]["Compound"] == "SOFT"
    assert timingapp["Lines"]["81"]["Stints"]["0"]["Compound"] == "HARD"


def test_build_initial_state_merges_timingdata_for_incident_baseline(hass) -> None:
    manager = ReplaySessionManager(hass, ENTRY_ID, AsyncMock())  # type: ignore[arg-type]
    frames = [
        ReplayFrame(
            timestamp_ms=0,
            stream="TimingData",
            payload={
                "Lines": {
                    "6": {
                        "Stopped": False,
                        "InPit": False,
                        "Status": 64,
                        "Sectors": [
                            {"Stopped": False},
                            {"Stopped": False},
                            {"Stopped": False},
                        ],
                    },
                    "10": {"Stopped": False, "InPit": False, "Status": 64},
                }
            },
        ),
        ReplayFrame(
            timestamp_ms=500,
            stream="TimingData",
            payload={
                "Lines": {
                    "5": {"Sectors": {"2": {"Segments": {"6": {"Status": 2048}}}}}
                }
            },
        ),
        ReplayFrame(
            timestamp_ms=1_000,
            stream="TrackStatus",
            payload={"Status": "4", "Message": "SCDeployed"},
        ),
    ]

    initial_state = manager._build_initial_state(frames, 1_000)

    timing_data = initial_state["TimingData"]
    assert timing_data["Lines"]["6"]["Stopped"] is False
    assert timing_data["Lines"]["6"]["InPit"] is False
    assert timing_data["Lines"]["10"]["Stopped"] is False
    assert timing_data["Lines"]["5"]["Sectors"]["2"]["Segments"]["6"]["Status"] == 2048

    detector = IncidentDetector()
    detector.process_stream(
        "TimingData",
        timing_data,
        data_quality=DATA_QUALITY_BOOTSTRAP,
    )
    detector.process_stream(
        "TrackStatus",
        {"Status": "4", "Message": "SCDeployed"},
        data_quality=DATA_QUALITY_REPLAY,
    )

    changes = detector.process_stream(
        "TimingData",
        {"Lines": {"6": {"Stopped": True, "Status": 68}}},
        data_quality=DATA_QUALITY_REPLAY,
    )

    assert [change.phase for change in changes] == [PHASE_CONFIRMED]
    assert changes[0].driver.racing_number == "6"


def test_build_seek_state_checkpoints_merge_stateful_streams(hass) -> None:
    manager = ReplaySessionManager(hass, ENTRY_ID, AsyncMock())
    frames = [
        ReplayFrame(0, "SessionInfo", {"Type": "Race", "Name": "Race"}),
        ReplayFrame(
            5_000,
            "RaceControlMessages",
            {"Messages": {"1": {"Message": "First", "Category": "Flag"}}},
        ),
        ReplayFrame(
            10_000,
            "PitStopSeries",
            {
                "PitTimes": {
                    "1": {
                        "1": {
                            "Timestamp": "2025-12-07T13:00:10Z",
                            "PitStop": {"RacingNumber": "1", "Lap": 1},
                        }
                    }
                }
            },
        ),
        ReplayFrame(15_000, TRACK_MAP_POSITION_STREAM, _position_payload("1", 1)),
        ReplayFrame(
            30_000,
            "RaceControlMessages",
            {"Messages": {"2": {"Message": "Second", "Category": "Drs"}}},
        ),
        ReplayFrame(30_000, TRACK_MAP_POSITION_STREAM, _position_payload("1", 2)),
    ]

    checkpoints = manager._build_seek_state_checkpoints(frames)

    assert len(checkpoints) == 1
    state = checkpoints[0]["state"]
    assert state["RaceControlMessages"]["Messages"] == {
        "1": {"Message": "First", "Category": "Flag", "id": 1},
        "2": {"Message": "Second", "Category": "Drs", "id": 2},
    }
    assert state["PitStopSeries"]["PitTimes"]["1"]["1"]["PitStop"]["Lap"] == 1
    assert state[TRACK_MAP_POSITION_STREAM] == _position_payload("1", 2)


@pytest.mark.asyncio
async def test_replay_seek_ready_updates_planned_position(hass, tmp_path: Path) -> None:
    controller, index, _bus, _live_state = await _setup_controller(
        hass,
        tmp_path,
        initial_state={"SessionInfo": {"Type": "Race", "Name": "Race"}},
        frames=[
            (0, "SessionInfo", {"Type": "Race", "Name": "Race"}),
            (45_000, "TrackStatus", {"Status": "1"}),
        ],
        coordinators=(),
    )

    await controller.async_seek_by(30)
    status = controller.get_playback_status()
    assert status["position_ms"] == 30_000

    await controller.async_seek_by(-60)
    status = controller.get_playback_status()
    assert status["position_ms"] == 0

    await controller.async_seek_to_ms(index.duration_ms + 120_000)
    status = controller.get_playback_status()
    assert status["position_ms"] == index.duration_ms


@pytest.mark.asyncio
async def test_replay_seek_forward_replays_intermediate_state_changes(
    hass, tmp_path: Path
) -> None:
    controller, track, race_control, live_mode = await _setup_stateful_replay_harness(
        hass, tmp_path
    )

    await controller.async_play()
    await asyncio.sleep(0)
    assert track.data["Status"] == "1"

    await controller.async_seek_by(30)
    await asyncio.sleep(0)

    assert controller.state == ReplayState.PLAYING
    assert track.data["Status"] == "5"
    assert race_control.data["Message"] == RCM_OVERTAKE_ENABLED
    assert race_control.available is True
    assert live_mode.data["overtake_enabled"] is True

    await controller.async_stop()


@pytest.mark.asyncio
async def test_radio_history_follows_forward_and_backward_seek_checkpoints(
    hass, tmp_path: Path, cleanup_test_entity_components
) -> None:
    entry = _make_config_entry(hass)
    radio = TeamRadioCoordinator(hass, object(), config_entry=entry)
    radio.available = True
    captures = [
        {
            "Utc": f"2026-10-04T07:00:{second:02d}Z",
            "RacingNumber": "16",
            "Path": f"TeamRadio/LEC_16_{second}.mp3",
        }
        for second in (0, 20, 30)
    ]
    payloads = [{"Captures": [capture]} for capture in captures]
    controller, index, bus, live_state = await _setup_controller(
        hass,
        tmp_path,
        initial_state={"TeamRadio": payloads[0]},
        frames=[
            (0, "TeamRadio", payloads[0]),
            (20_000, "TeamRadio", payloads[1]),
            (90_000, "TeamRadio", payloads[2]),
            (180_000, "TrackStatus", {"Status": "1"}),
        ],
        coordinators=(radio,),
    )
    index.seek_checkpoints = [
        {"t": 0, "state": {"TeamRadio": payloads[0]}},
        {"t": 90_000, "state": {"TeamRadio": payloads[2]}},
    ]
    hass.data[DOMAIN][ENTRY_ID]["live_state"] = live_state
    hass.data[DOMAIN][ENTRY_ID]["live_bus"] = bus
    bus.subscribe("TeamRadio", radio._on_bus_message)
    sensor = F1TeamRadioSensor(radio, "radio-seek", ENTRY_ID, "F1")
    component = EntityComponent(logging.getLogger(__name__), "sensor", hass)
    hass.data.setdefault("_f1_sensor_test_entity_components", []).append(component)
    await component.async_add_entities([sensor])
    try:
        await controller.async_play()
        await controller.async_seek_to_position(25)
        await asyncio.sleep(0)
        assert len(sensor.extra_state_attributes["history"]) == 2

        for target, capture in ((120, captures[2]), (10, captures[0])):
            await controller.async_seek_to_position(target)
            await asyncio.sleep(0)
            state = hass.states.get(sensor.entity_id)
            assert state is not None
            assert [item["path"] for item in state.attributes["history"]] == [
                capture["Path"]
            ]
            assert _find_capture(radio, team_radio_clip_id(capture)) is not None
    finally:
        await controller.async_stop()
        await radio.async_close()


@pytest.mark.asyncio
async def test_replay_absolute_forward_seek_uses_state_checkpoint(
    hass, tmp_path: Path
) -> None:
    controller, index, bus, _live_state = await _setup_controller(
        hass,
        tmp_path,
        initial_state={"SessionInfo": {"Type": "Race", "Name": "Race"}},
        frames=[
            (0, "SessionInfo", {"Type": "Race", "Name": "Race"}),
            (10_000, "TrackStatus", {"Status": "2"}),
            (60_000, "TrackStatus", {"Status": "3"}),
            (90_000, "TrackStatus", {"Status": "4"}),
            (120_000, "TrackStatus", {"Status": "5"}),
        ],
        coordinators=(),
    )
    index.seek_checkpoints = [{"t": 90_000, "state": {"TrackStatus": {"Status": "4"}}}]

    await controller.async_play()
    await asyncio.sleep(0)
    bus.injected.clear()

    await controller.async_seek_to_position(120)
    await asyncio.sleep(0)

    assert ("TrackStatus", {"Status": "4", "_f1_snapshot": True}) in bus.injected
    assert (
        "TrackStatus",
        {
            "Status": "5",
            "_f1_source_time": 120.0,
            "_f1_source_domain": "replay_offset",
        },
    ) in bus.injected
    assert [
        payload["Status"] for stream, payload in bus.injected if stream == "TrackStatus"
    ] == ["4", "5"]

    await controller.async_stop()


@pytest.mark.parametrize("kind", ["Race", "Sprint"])
async def test_replay_excludes_old_race_control_items_before_restoring_or_seeking(
    hass, tmp_path, monkeypatch, kind
):
    """Mexico had previous-day deletions inside fresh Race Control batches."""
    old = {
        "Utc": "2026-10-31T17:36:46",
        "Message": "CAR 10 (GAS) LAP DELETED - TRACK LIMITS AT TURN 12 LAP 2",
    }
    boundary = {"Utc": "2026-11-01T13:00:00-06:00", "Message": "PIT EXIT OPEN"}
    fresh = {
        "Utc": "2026-11-01T20:10:59Z",
        "Message": "CAR 81 (PIA) TIME 1:22.907 DELETED - TRACK LIMITS AT TURN 12 LAP 5",
    }
    unknown = {"Message": "TIMESTAMP NOT SUPPLIED"}
    malformed = {"Message": "INVALID TIME", "Utc": "invalid"}
    stream = "RaceControlMessages"
    frames = [
        (0, "SessionInfo", {"Type": kind, "Name": kind}),
        (1, stream, {"Messages": {"0": old, "7": boundary}}),
        (2, "SessionStatus", {"Status": "Started"}),
        (3, stream, {"Messages": [old, fresh, unknown, malformed]}),
        (4, stream, {"Messages": {"7": old, "8": fresh}}),
        (30_000, "SessionStatus", {"Status": "Aborted"}),
        (31_000, "SessionStatus", {"Status": "Started"}),
    ]
    controller, original, bus, _ = await _setup_controller(
        hass, tmp_path, initial_state={}, frames=frames, coordinators=()
    )
    manager = controller.session_manager
    session = ReplaySession(
        year=2026,
        meeting_key=1,
        meeting_name="Mexico",
        session_key=11404,
        session_name=kind,
        session_type=kind,
        path="2026/Mexico/Race/",
        start_utc=datetime(2026, 11, 1, 20, tzinfo=UTC),
        end_utc=datetime(2026, 11, 1, 22, tzinfo=UTC),
    )
    scan = await hass.async_add_executor_job(
        manager._scan_merged_frames_sync, original.frames_file, None, session
    )
    index = manager._index_from_cache(
        session, scan, original.frames_file, original.index_file
    )
    manager._loaded_index = index
    assert index.initial_state[stream]["Messages"] == {"7": {**boundary, "id": 7}}
    checkpoint = index.seek_checkpoints[-1]["state"][stream]["Messages"]
    assert checkpoint["7"]["Message"] == boundary["Message"]
    assert all(row["Message"] != old["Message"] for row in checkpoint.values())
    await controller._replay_frames_range(
        index, start_exclusive_ms=2, end_inclusive_ms=4
    )
    assert [row["Messages"] for name, row in bus.injected if name == stream] == [
        [fresh, unknown, malformed],
        {"8": fresh},
    ]
    transport = ReplayTransport(hass, index, start_from_ms=2)
    monkeypatch.setattr(transport, "_get_elapsed_playback_time", lambda: 60.0)
    streamed = [msg["M"][0]["A"] async for msg in transport.messages()]
    assert [row["Messages"] for name, row in streamed if name == stream] == [
        [fresh, unknown, malformed],
        {"8": fresh},
    ]


def test_replay_preserves_dated_pre_race_notice_from_barcelona(tmp_path):
    """The three-hour bulletin belongs to this race even if sent before coverage."""
    notice = {
        "Utc": "2026-06-14T10:06:19",
        "Message": "AIR TEMPERATURE 3 HOURS BEFORE THE F1 RACE = 30.9 DEGREES",
    }
    events = {
        "0": {**notice, "Utc": "2026-06-13T10:06:19"},
        "1": notice,
        "2": {"Utc": notice["Utc"], "Message": "YELLOW IN TRACK SECTOR 2"},
    }
    frames = tmp_path / "frames.jsonl"
    frames.write_text(
        json.dumps({"s": "RaceControlMessages", "t": 1, "p": {"Messages": events}})
    )
    (frame,) = ReplayController._read_frames_range_sync(
        frames,
        start_exclusive_ms=0,
        end_inclusive_ms=1,
        race_start_utc=datetime(2026, 6, 14, 13, tzinfo=UTC),
    )
    assert frame.payload["Messages"] == {"1": notice}


@pytest.mark.parametrize("timestamp_key", ["utc", "processedAt", "timestamp"])
def test_replay_race_control_window_is_specific_to_race_sessions(
    tmp_path, timestamp_key
):
    """Handle individual notices and bare lists without filtering qualifying archives."""
    old = {timestamp_key: "2026-11-01T18:59:59Z", "Message": "EARLIER SESSION"}
    fresh = {"Utc": "2026-11-01T20:01:00Z", "Message": "CURRENT SESSION"}
    frames = tmp_path / "frames.jsonl"
    frames.write_text(
        "".join(
            json.dumps({"t": i, "s": "RaceControlMessages", "p": row}) + "\n"
            for i, row in enumerate([old, [old, fresh]], start=1)
        )
    )
    session = ReplaySession(
        2026,
        1,
        "Mexico",
        11404,
        "Qualifying",
        "Qualifying",
        "",
        datetime(2026, 11, 1, 20, tzinfo=UTC),
        datetime(2026, 11, 1, 22, tzinfo=UTC),
    )
    index = ReplaySessionManager._index_from_cache(
        session,
        {"total_frames": 2, "duration_ms": 2, "session_started_at_ms": 0},
        frames,
        tmp_path / "index.json",
    )

    def read(start):
        return [
            frame.payload
            for frame in ReplayController._read_frames_range_sync(
                frames, start_exclusive_ms=0, end_inclusive_ms=2, race_start_utc=start
            )
        ]

    assert read(index.race_start_utc) == [old, [old, fresh]]
    assert read(session.start_utc) == [{"Messages": []}, [fresh]]


@pytest.mark.asyncio
@pytest.mark.parametrize("cache_version", [11, 15, 16, 17, 19, 21, 24, 25, 29])
async def test_replay_cached_index_upgrades_seek_checkpoints(
    hass, tmp_path: Path, cache_version: int
) -> None:
    manager = ReplaySessionManager(hass, ENTRY_ID, AsyncMock())
    manager._cache_dir = tmp_path
    session = ReplaySession(
        year=2025,
        meeting_key=1,
        meeting_name="Test GP",
        session_key=2,
        session_name="Race",
        session_type="Race",
        path="2025/Test/Race",
        start_utc=datetime(2025, 12, 7, 13, 0, tzinfo=UTC),
        end_utc=datetime(2025, 12, 7, 15, 0, tzinfo=UTC),
    )
    session_dir = manager._safe_session_cache_dir(session.unique_id)
    assert session_dir is not None
    session_dir.mkdir(parents=True)
    _write_frames(
        session_dir,
        [
            (0, "SessionInfo", {"Type": "Race", "Name": "Race"}),
            (1000, "DriverList", {"4": {"Line": 8}}),
            (2000, "TimingAppData", {"Lines": {"4": {"GridPos": "4"}}}),
            (
                10_000,
                "TimingData",
                {
                    "Lines": {
                        "4": {"NumberOfLaps": 2, "LastLapTime": {"Value": "1:30.000"}}
                    }
                },
            ),
            (
                20_000,
                "TimingData",
                {
                    "Lines": {
                        "4": {"NumberOfLaps": 3, "LastLapTime": {"Value": "1:30.000"}}
                    }
                },
            ),
            (30_000, "TrackStatus", {"Status": "1"}),
        ],
    )
    index_file = session_dir / "index.json"
    index_file.write_text(
        json.dumps(
            {
                "cache_version": cache_version,
                "normalization_version": NORMALIZATION_VERSION,
                "session_id": session.unique_id,
                "identity_version": ARCHIVE_IDENTITY_VERSION,
                "archive_identity": {
                    "status": "missing",
                    "session_id": session.unique_id,
                },
                "total_frames": 6,
                "duration_ms": 30_000,
                "session_started_at_ms": 0,
                "initial_state": {"SessionInfo": {"Type": "Race", "Name": "Race"}},
                "seek_index": [{"t": 0, "offset": 0}],
                "streams": ["LapCount"],
            }
        ),
        encoding="utf-8",
    )

    index = await manager._download_and_index_session(session)
    upgraded = json.loads(index_file.read_text(encoding="utf-8"))

    assert index.seek_checkpoints
    assert upgraded["cache_version"] == CACHE_VERSION
    assert upgraded["seek_checkpoints"][0]["state"]["TrackStatus"] == {"Status": "1"}
    history = upgraded["seek_checkpoints"][0]["state"]["LapHistory"]["4"]
    assert history["grid_position"] == "4"
    assert history["laps"] == {"2": "1:30.000", "3": "1:30.000"}
    assert history["lap_metadata"] == {
        "2": {"association": "confirmed", "reason": None},
        "3": {"association": "confirmed", "reason": None},
    }
    assert not manager._http.mock_calls


@pytest.mark.asyncio
async def test_replay_seek_coalesces_position_z_frames(hass, tmp_path: Path) -> None:
    controller, _index, bus, _live_state = await _setup_controller(
        hass,
        tmp_path,
        initial_state={
            "SessionInfo": {"Type": "Race", "Name": "Race"},
            "DriverList": {"1": {"RacingNumber": "1", "Tla": "VER"}},
        },
        frames=[
            (0, "SessionInfo", {"Type": "Race", "Name": "Race"}),
            (0, "DriverList", {"1": {"RacingNumber": "1", "Tla": "VER"}}),
            (5_000, TRACK_MAP_POSITION_STREAM, _position_payload("1", 1)),
            (10_000, TRACK_MAP_POSITION_STREAM, _position_payload("1", 2)),
            (15_000, "TrackStatus", {"Status": "1"}),
            (20_000, TRACK_MAP_POSITION_STREAM, _position_payload("1", 3)),
            (30_000, TRACK_MAP_POSITION_STREAM, _position_payload("1", 4)),
        ],
        coordinators=(),
    )

    await controller.async_play()
    await controller.async_seek_by(30)

    position_frames = [
        payload
        for stream, payload in bus.injected
        if stream == TRACK_MAP_POSITION_STREAM
    ]

    assert position_frames == [_position_payload("1", 4)]
    assert (
        "TrackStatus",
        {
            "Status": "1",
            "_f1_source_time": 15.0,
            "_f1_source_domain": "replay_offset",
        },
    ) in bus.injected

    await controller.async_stop()


@pytest.mark.asyncio
async def test_replay_seek_backward_resets_then_coalesces_position_z(
    hass, tmp_path: Path
) -> None:
    reset_calls = 0

    def reset_callback() -> None:
        nonlocal reset_calls
        reset_calls += 1

    controller, _index, bus, _live_state = await _setup_controller(
        hass,
        tmp_path,
        initial_state={
            "SessionInfo": {"Type": "Race", "Name": "Race"},
            "DriverList": {"1": {"RacingNumber": "1", "Tla": "VER"}},
        },
        frames=[
            (0, "SessionInfo", {"Type": "Race", "Name": "Race"}),
            (0, "DriverList", {"1": {"RacingNumber": "1", "Tla": "VER"}}),
            (5_000, TRACK_MAP_POSITION_STREAM, _position_payload("1", 1)),
            (10_000, TRACK_MAP_POSITION_STREAM, _position_payload("1", 2)),
            (20_000, TRACK_MAP_POSITION_STREAM, _position_payload("1", 3)),
            (30_000, TRACK_MAP_POSITION_STREAM, _position_payload("1", 4)),
        ],
        coordinators=(),
    )
    hass.data[DOMAIN][ENTRY_ID]["replay_reset_callbacks"] = [reset_callback]

    await controller.async_play()
    await controller.async_seek_by(30)
    await controller.async_seek_by(-10)

    position_frames = [
        payload
        for stream, payload in bus.injected
        if stream == TRACK_MAP_POSITION_STREAM
    ]

    assert reset_calls == 2
    assert position_frames == [_position_payload("1", 4), _position_payload("1", 3)]

    await controller.async_stop()


@pytest.mark.asyncio
async def test_replay_seek_keeps_track_map_at_target_position(
    hass, tmp_path: Path
) -> None:
    controller, _index, bus, _live_state = await _setup_controller(
        hass,
        tmp_path,
        initial_state={
            "SessionInfo": {
                "Type": "Race",
                "Name": "Race",
                "Key": "101",
                "Meeting": {
                    "Key": "55",
                    "Name": "Test Grand Prix",
                    "Circuit": {"Key": "999", "ShortName": "Test"},
                },
            },
            "DriverList": {
                "1": {
                    "RacingNumber": "1",
                    "Tla": "VER",
                    "FullName": "Max Verstappen",
                    "TeamColour": "#3671C6",
                }
            },
        },
        frames=[
            (
                0,
                "SessionInfo",
                {
                    "Type": "Race",
                    "Name": "Race",
                    "Key": "101",
                    "Meeting": {
                        "Key": "55",
                        "Name": "Test Grand Prix",
                        "Circuit": {"Key": "999", "ShortName": "Test"},
                    },
                },
            ),
            (
                0,
                "DriverList",
                {
                    "1": {
                        "RacingNumber": "1",
                        "Tla": "VER",
                        "FullName": "Max Verstappen",
                        "TeamColour": "#3671C6",
                    }
                },
            ),
            (5_000, TRACK_MAP_POSITION_STREAM, _position_payload("1", 1)),
            (15_000, TRACK_MAP_POSITION_STREAM, _position_payload("1", 2)),
            (30_000, TRACK_MAP_POSITION_STREAM, _position_payload("1", 9)),
        ],
        coordinators=(),
    )
    store = TrackMapStore("entry-test", stale_after=timedelta(days=30))
    adapter = TrackMapReplayAdapter(store, bus, geometry_rebuild_frames=1)
    adapter.start()

    await controller.async_play()
    await controller.async_seek_by(30)

    snapshot = store.snapshot(now=datetime(2025, 12, 7, 13, 0, 31, tzinfo=UTC))

    assert snapshot["drivers"][0]["racing_number"] == "1"
    assert snapshot["drivers"][0]["name"] == "Max Verstappen"
    assert snapshot["drivers"][0]["z"] == 9

    await controller.async_stop()
    await adapter.async_close()


def test_replay_read_frames_range_uses_seek_index_checkpoint(tmp_path: Path) -> None:
    prefix = b"\xff\xff\n"
    line_10 = json.dumps(
        {"t": 10_000, "s": "TrackStatus", "p": {"Status": "1"}},
        separators=(",", ":"),
    ).encode()
    line_20 = json.dumps(
        {"t": 20_000, "s": "TrackStatus", "p": {"Status": "5"}},
        separators=(",", ":"),
    ).encode()
    frames_file = tmp_path / "frames.jsonl"
    frames_file.write_bytes(prefix + line_10 + b"\n" + line_20 + b"\n")

    frames = ReplayController._read_frames_range_sync(
        frames_file,
        start_exclusive_ms=15_000,
        end_inclusive_ms=25_000,
        seek_index=[{"t": 0, "offset": 0}, {"t": 10_000, "offset": len(prefix)}],
    )

    assert frames == [
        ReplayFrame(
            timestamp_ms=20_000,
            stream="TrackStatus",
            payload={"Status": "5"},
        )
    ]


@pytest.mark.asyncio
async def test_replay_weather_and_lap_count_coordinators_stay_available_in_replay(
    hass,
) -> None:
    bus = FakeLiveBus()
    live_state = LiveAvailabilityTracker()
    entry = _make_config_entry(hass)

    weather = WeatherDataCoordinator(
        hass,
        session_coord=object(),
        bus=bus,
        config_entry=entry,
        live_state=live_state,
    )
    lap_count = LapCountCoordinator(
        hass,
        session_coord=object(),
        bus=bus,
        config_entry=entry,
        live_state=live_state,
    )

    await weather.async_config_entry_first_refresh()
    await lap_count.async_config_entry_first_refresh()
    live_state.set_state(True, "replay")

    bus.inject_message("WeatherData", {"AirTemp": "19.4", "TrackTemp": "37.0"})
    bus.inject_message("LapCount", {"CurrentLap": 1, "TotalLaps": 53})
    await asyncio.sleep(0)
    await asyncio.sleep(0)

    assert weather.available is True
    assert weather.data["AirTemp"] == "19.4"
    assert lap_count.available is True
    assert lap_count.data["CurrentLap"] == 1

    await weather.async_close()
    await lap_count.async_close()


@pytest.mark.asyncio
async def test_championship_prediction_preserves_driver_identity_on_sparse_updates(
    hass,
) -> None:
    bus = FakeLiveBus()
    live_state = LiveAvailabilityTracker()
    entry = _make_config_entry(hass)

    coordinator = ChampionshipPredictionCoordinator(
        hass,
        session_coord=object(),
        bus=bus,
        config_entry=entry,
        live_state=live_state,
    )

    await coordinator.async_config_entry_first_refresh()
    live_state.set_state(True, "replay")
    bus.inject_message("SessionInfo", {"Key": 1, "Type": "Race", "Name": "Race"})

    bus.inject_message(
        "DriverList",
        {
            "12": {
                "RacingNumber": "12",
                "Tla": "ANT",
                "FullName": "Kimi ANTONELLI",
                "TeamName": "Mercedes",
            }
        },
    )
    bus.inject_message(
        "ChampionshipPrediction",
        {
            "Drivers": {
                "12": {
                    "RacingNumber": "12",
                    "PredictedPosition": 1,
                    "PredictedPoints": 72.0,
                }
            },
            "Teams": {},
        },
    )
    await asyncio.sleep(0)
    await asyncio.sleep(0)

    assert coordinator.data["predicted_driver_p1"]["tla"] == "ANT"

    bus.inject_message("DriverList", {"12": {"Line": 2}})
    await asyncio.sleep(0)
    await asyncio.sleep(0)

    assert coordinator.data["predicted_driver_p1"]["tla"] == "ANT"

    await coordinator.async_close()


@pytest.mark.asyncio
async def test_replay_seek_backward_replays_same_race_control_message_again(
    hass, tmp_path: Path
) -> None:
    controller, track, race_control, _live_mode = await _setup_stateful_replay_harness(
        hass, tmp_path
    )
    deliveries: list[dict | None] = []
    unsub = race_control.async_add_listener(
        lambda: deliveries.append(race_control.data)
    )

    try:
        await controller.async_play()
        await controller.async_seek_by(30)
        await asyncio.sleep(0)
        assert track.data["Status"] == "5"
        first_delivery_count = len(
            [item for item in deliveries if isinstance(item, dict)]
        )

        await controller.async_seek_by(-30)
        await asyncio.sleep(0)
        assert track.data["Status"] == "1"
        assert race_control.data is None

        await controller.async_seek_by(30)
        await asyncio.sleep(0)
        second_delivery_count = len(
            [item for item in deliveries if isinstance(item, dict)]
        )

        assert race_control.data["Message"] == RCM_OVERTAKE_ENABLED
        assert track.data["Status"] == "5"
        assert second_delivery_count == first_delivery_count + 1
    finally:
        unsub()
        await controller.async_stop()


@pytest.mark.asyncio
async def test_replay_seek_preserves_paused_state(hass, tmp_path: Path) -> None:
    (
        controller,
        _track,
        _race_control,
        _live_mode,
    ) = await _setup_stateful_replay_harness(hass, tmp_path)

    await controller.async_play()
    await controller.async_pause()
    await controller.async_seek_by(30)
    await asyncio.sleep(0)

    status = controller.get_playback_status()
    assert controller.state == ReplayState.PAUSED
    assert controller.transport is not None
    assert controller.transport.is_paused() is True
    assert status["position_ms"] == 20_000
    assert status["playback_start_ms"] == 0

    await controller.async_stop()


@pytest.mark.asyncio
@pytest.mark.parametrize("action", ["rewind", "resume", "stop"])
async def test_paused_seek_to_end_keeps_replay_loaded(
    hass, tmp_path: Path, monkeypatch, action: str
) -> None:
    """The last frame belongs to the paused snapshot until playback resumes."""
    controller, track, *_ = await _setup_stateful_replay_harness(hass, tmp_path)
    await controller.async_play()
    await controller.async_pause()
    await controller.async_seek_to_ms(20_000)
    transport = controller.transport
    assert transport is not None

    # The fake bus does not consume the transport. Drive it to the pause
    # or to premature completion without depending on the supervisor timer.
    reached = asyncio.Event()
    wait = transport._pause_event.wait

    async def observe_pause() -> None:
        reached.set()
        await wait()

    monkeypatch.setattr(transport._pause_event, "wait", observe_pause)
    pending = asyncio.create_task(anext(transport.messages(), None))
    pending.add_done_callback(lambda _: reached.set())
    try:
        await asyncio.wait_for(reached.wait(), timeout=3)
        assert not pending.done()
        assert controller.state == ReplayState.PAUSED
        assert track.data["Status"] == "5"
        if action == "rewind":
            await controller.async_seek_by(-10)
            assert controller.state == ReplayState.PAUSED
            assert controller.get_playback_status()["position_ms"] == 10_000
            assert track.data["Status"] == "1"
        elif action == "resume":
            await controller.async_resume()
        else:
            await controller.async_stop()
            assert controller.state == ReplayState.IDLE
        assert await asyncio.wait_for(pending, timeout=3) is None
    finally:
        await controller.async_stop()
        await pending


@pytest.mark.asyncio
async def test_replay_seek_closes_transport_before_live_bus_shutdown(
    hass, tmp_path: Path
) -> None:
    controller, bus = await _setup_close_order_harness(hass, tmp_path)

    await controller.async_play()
    await controller.async_pause()
    await controller.async_seek_by(30)
    await asyncio.sleep(0)

    assert bus.transport_closed_on_async_close
    assert bus.transport_closed_on_async_close[-1] is True

    await controller.async_stop()


@pytest.mark.asyncio
async def test_replay_seek_race_session_clock_updates_after_seek(
    hass, tmp_path: Path
) -> None:
    initial_state = {
        "SessionInfo": {"Type": "Race", "Name": "Race"},
        "SessionStatus": {"Status": "Started", "Started": True},
        "SessionData": {
            "StatusSeries": {
                "0": {"Utc": "2025-12-07T13:00:00Z", "SessionStatus": "Started"}
            }
        },
        "ExtrapolatedClock": {
            "Utc": "2025-12-07T13:00:00Z",
            "Remaining": "02:00:00",
            "Extrapolating": True,
        },
        "Heartbeat": {"Utc": "2025-12-07T13:00:00Z"},
    }
    frames = [
        (0, "SessionInfo", initial_state["SessionInfo"]),
        (0, "SessionStatus", initial_state["SessionStatus"]),
        (0, "SessionData", initial_state["SessionData"]),
        (0, "ExtrapolatedClock", initial_state["ExtrapolatedClock"]),
        (0, "Heartbeat", initial_state["Heartbeat"]),
        (
            30_000,
            "ExtrapolatedClock",
            {
                "Utc": "2025-12-07T13:00:30Z",
                "Remaining": "01:59:30",
                "Extrapolating": True,
            },
        ),
        (30_000, "Heartbeat", {"Utc": "2025-12-07T13:00:30Z"}),
    ]
    controller, session_clock = await _setup_session_clock_harness(
        hass,
        tmp_path,
        initial_state=initial_state,
        frames=frames,
    )

    await controller.async_play()
    await controller.async_seek_by(30)
    await asyncio.sleep(0)

    state = session_clock.data
    assert state["clock_elapsed_s"] == 30
    assert state["clock_remaining_s"] == 7170
    assert state["session_status"] == "Started"
    assert state["race_three_hour_remaining_s"] in {10_769, 10_770}

    await controller.async_stop()


@pytest.mark.asyncio
async def test_replay_seek_qualifying_session_clock_keeps_restart_state(
    hass, tmp_path: Path
) -> None:
    initial_state = {
        "SessionInfo": {"Type": "Qualifying", "Name": "Qualifying"},
        "SessionStatus": {"Status": "Started", "Started": True},
        "SessionData": {
            "Series": {"0": {"Utc": "2025-12-06T14:00:00Z", "QualifyingPart": 1}},
            "StatusSeries": {
                "0": {"Utc": "2025-12-06T14:00:00Z", "SessionStatus": "Started"}
            },
        },
        "ExtrapolatedClock": {
            "Utc": "2025-12-06T14:00:00Z",
            "Remaining": "00:18:00",
            "Extrapolating": True,
        },
        "Heartbeat": {"Utc": "2025-12-06T14:00:00Z"},
    }
    frames = [
        (0, "SessionInfo", initial_state["SessionInfo"]),
        (0, "SessionStatus", initial_state["SessionStatus"]),
        (0, "SessionData", initial_state["SessionData"]),
        (0, "ExtrapolatedClock", initial_state["ExtrapolatedClock"]),
        (0, "Heartbeat", initial_state["Heartbeat"]),
        (
            15_000,
            "SessionData",
            {
                "StatusSeries": {
                    "0": {
                        "Utc": "2025-12-06T14:00:15Z",
                        "SessionStatus": "Aborted",
                    }
                }
            },
        ),
        (
            15_000,
            "SessionStatus",
            {"Status": "Aborted", "Started": False},
        ),
        (
            15_000,
            "ExtrapolatedClock",
            {
                "Utc": "2025-12-06T14:00:15Z",
                "Remaining": "00:17:45",
                "Extrapolating": False,
            },
        ),
        (
            25_000,
            "SessionData",
            {
                "StatusSeries": {
                    "0": {
                        "Utc": "2025-12-06T14:00:25Z",
                        "SessionStatus": "Resumed",
                    }
                }
            },
        ),
        (
            25_000,
            "SessionStatus",
            {"Status": "Resumed", "Started": True},
        ),
        (
            30_000,
            "ExtrapolatedClock",
            {
                "Utc": "2025-12-06T14:00:30Z",
                "Remaining": "00:17:40",
                "Extrapolating": True,
            },
        ),
        (30_000, "Heartbeat", {"Utc": "2025-12-06T14:00:30Z"}),
    ]
    controller, session_clock = await _setup_session_clock_harness(
        hass,
        tmp_path,
        initial_state=initial_state,
        frames=frames,
    )

    await controller.async_play()
    await controller.async_seek_by(30)
    await asyncio.sleep(0)

    state = session_clock.data
    assert state["session_part"] == 1
    assert state["clock_total_s"] == 1080
    assert state["clock_elapsed_s"] == 20
    assert state["clock_remaining_s"] == 1060
    assert state["session_status"] == "Resumed"
    assert state["clock_phase"] == "running"

    await controller.async_stop()


@pytest.mark.asyncio
async def test_replay_seek_practice_session_clock_updates_after_seek(
    hass, tmp_path: Path
) -> None:
    initial_state = {
        "SessionInfo": {
            "Type": "Practice",
            "Name": "Practice 1",
            "StartDate": "2025-12-06T10:00:00Z",
            "EndDate": "2025-12-06T11:00:00Z",
        },
        "SessionStatus": {"Status": "Started", "Started": True},
        "SessionData": {
            "StatusSeries": {
                "0": {"Utc": "2025-12-06T10:00:00Z", "SessionStatus": "Started"}
            }
        },
        "ExtrapolatedClock": {
            "Utc": "2025-12-06T10:00:00Z",
            "Remaining": "01:00:00",
            "Extrapolating": True,
        },
        "Heartbeat": {"Utc": "2025-12-06T10:00:00Z"},
    }
    frames = [
        (0, "SessionInfo", initial_state["SessionInfo"]),
        (0, "SessionStatus", initial_state["SessionStatus"]),
        (0, "SessionData", initial_state["SessionData"]),
        (0, "ExtrapolatedClock", initial_state["ExtrapolatedClock"]),
        (0, "Heartbeat", initial_state["Heartbeat"]),
        (
            30_000,
            "ExtrapolatedClock",
            {
                "Utc": "2025-12-06T10:00:30Z",
                "Remaining": "00:59:30",
                "Extrapolating": True,
            },
        ),
        (30_000, "Heartbeat", {"Utc": "2025-12-06T10:00:30Z"}),
    ]
    controller, session_clock = await _setup_session_clock_harness(
        hass,
        tmp_path,
        initial_state=initial_state,
        frames=frames,
    )

    await controller.async_play()
    await controller.async_seek_by(30)
    await asyncio.sleep(0)

    state = session_clock.data
    assert state["session_type"] == "Practice"
    assert state["clock_total_s"] == 3600
    assert state["clock_elapsed_s"] == 30
    assert state["clock_remaining_s"] == 3570

    await controller.async_stop()


@pytest.mark.asyncio
async def test_replay_pause_freezes_session_clock(hass, tmp_path: Path) -> None:
    initial_state = {
        "SessionInfo": {"Type": "Race", "Name": "Race"},
        "SessionStatus": {"Status": "Started", "Started": True},
        "SessionData": {
            "StatusSeries": {
                "0": {"Utc": "2025-12-07T13:00:00Z", "SessionStatus": "Started"}
            }
        },
        "ExtrapolatedClock": {
            "Utc": "2025-12-07T13:00:00Z",
            "Remaining": "02:00:00",
            "Extrapolating": True,
        },
        "Heartbeat": {"Utc": "2025-12-07T13:00:00Z"},
    }
    frames = [
        (0, "SessionInfo", initial_state["SessionInfo"]),
        (0, "SessionStatus", initial_state["SessionStatus"]),
        (0, "SessionData", initial_state["SessionData"]),
        (0, "ExtrapolatedClock", initial_state["ExtrapolatedClock"]),
        (0, "Heartbeat", initial_state["Heartbeat"]),
        (
            10_000,
            "ExtrapolatedClock",
            {
                "Utc": "2025-12-07T13:00:10Z",
                "Remaining": "01:59:50",
                "Extrapolating": True,
            },
        ),
        (10_000, "Heartbeat", {"Utc": "2025-12-07T13:00:10Z"}),
    ]
    controller, session_clock = await _setup_session_clock_harness(
        hass,
        tmp_path,
        initial_state=initial_state,
        frames=frames,
    )

    await controller.async_play()
    await controller.async_seek_by(10)
    await controller.async_pause()
    paused_remaining = session_clock.data["clock_remaining_s"]

    await asyncio.sleep(1.2)

    assert controller.state == ReplayState.PAUSED
    assert session_clock.data["clock_remaining_s"] == paused_remaining

    await controller.async_stop()


@pytest.mark.asyncio
async def test_replay_pause_freezes_session_clock_without_replay_mode_flag(
    hass, tmp_path: Path
) -> None:
    initial_state = {
        "SessionInfo": {"Type": "Race", "Name": "Race"},
        "SessionStatus": {"Status": "Started", "Started": True},
        "SessionData": {
            "StatusSeries": {
                "0": {"Utc": "2025-12-07T13:00:00Z", "SessionStatus": "Started"}
            }
        },
        "ExtrapolatedClock": {
            "Utc": "2025-12-07T13:00:00Z",
            "Remaining": "02:00:00",
            "Extrapolating": True,
        },
        "Heartbeat": {"Utc": "2025-12-07T13:00:00Z"},
    }
    frames = [
        (0, "SessionInfo", initial_state["SessionInfo"]),
        (0, "SessionStatus", initial_state["SessionStatus"]),
        (0, "SessionData", initial_state["SessionData"]),
        (0, "ExtrapolatedClock", initial_state["ExtrapolatedClock"]),
        (0, "Heartbeat", initial_state["Heartbeat"]),
        (
            10_000,
            "ExtrapolatedClock",
            {
                "Utc": "2025-12-07T13:00:10Z",
                "Remaining": "01:59:50",
                "Extrapolating": True,
            },
        ),
        (10_000, "Heartbeat", {"Utc": "2025-12-07T13:00:10Z"}),
    ]
    controller, session_clock = await _setup_session_clock_harness(
        hass,
        tmp_path,
        initial_state=initial_state,
        frames=frames,
    )

    await controller.async_play()
    await controller.async_seek_by(10)

    # Reproduce the runtime path where session clock did not carry the replay flag
    # even though the replay controller had entered a paused state.
    session_clock._replay_mode = False

    await controller.async_pause()
    paused_remaining = session_clock.data["clock_remaining_s"]

    await asyncio.sleep(1.2)

    assert controller.state == ReplayState.PAUSED
    assert session_clock.data["clock_running"] is False
    assert session_clock.data["clock_phase"] == "paused"
    assert session_clock.data["clock_remaining_s"] == paused_remaining

    await controller.async_stop()
