"""Replay normalization revisions and archive identity are load boundaries."""

import asyncio
from datetime import UTC, datetime
import json
import logging
from pathlib import Path
import threading
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers.entity_component import EntityComponent
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components import f1_sensor as f1
from custom_components.f1_sensor import replay_mode
from custom_components.f1_sensor.const import DOMAIN
from custom_components.f1_sensor.live_window import LiveAvailabilityTracker
from custom_components.f1_sensor.replay_mode import (
    ReplaySession,
    ReplaySessionManager,
    ReplayState,
)
from custom_components.f1_sensor.sensor import F1TrackStatusSensor
from custom_components.f1_sensor.signalr import LiveBus


def _session():
    return ReplaySession(
        year=2026,
        meeting_key=1,
        meeting_name="Test",
        session_key=2,
        session_name="Practice",
        session_type="Practice",
        path="2026/test/practice",
        start_utc=datetime(2026, 1, 1, tzinfo=UTC),
        end_utc=None,
    )


def _manager(hass, tmp_path):
    manager = ReplaySessionManager(hass, "entry", AsyncMock())
    manager._cache_dir = tmp_path
    manager._download_streams = ("SessionInfo", "SessionStatus")
    return manager


def _cache(tmp_path, session, *, normalization_version=None):
    directory = tmp_path / session.unique_id
    directory.mkdir(exist_ok=True)
    frames = directory / "frames.jsonl"
    frames.write_text('{"t":123456,"s":"SessionStatus","p":{"Status":"Started"}}\n')
    metadata = {
        "cache_version": replay_mode.CACHE_VERSION,
        "session_id": session.unique_id,
        "total_frames": 1,
        "duration_ms": 123456,
        "session_started_at_ms": 123456,
        "streams": ["LapCount"],
    }
    if normalization_version is not None:
        metadata["normalization_version"] = normalization_version
    index = directory / "index.json"
    index.write_text(json.dumps(metadata))
    return frames, index


def _mock_download(hass, manager, monkeypatch, payloads):
    async def download(_url, stream, destination):
        rows = payloads.get(stream, [])
        content = "".join(
            json.dumps({"t": t, "s": stream, "p": p}) + "\n" for t, p in rows
        )
        if rows:
            await hass.async_add_executor_job(destination.write_text, content)
        return len(rows)

    mocked = AsyncMock(side_effect=download)
    monkeypatch.setattr(manager, "_download_stream_to_file", mocked)
    return mocked


@pytest.mark.parametrize("old_version", [None, 2])
async def test_old_parser_cache_is_downloaded_again_and_then_reused(
    hass, tmp_path, monkeypatch, old_version
):
    manager = _manager(hass, tmp_path)
    session = _session()
    _cache(tmp_path, session, normalization_version=old_version)
    download = _mock_download(
        hass,
        manager,
        monkeypatch,
        {
            "SessionInfo": [(0, {"Key": 2, "Meeting": {"Key": 1}})],
            "SessionStatus": [(123, {"Status": "Started"})],
        },
    )
    index = await manager._download_and_index_session(session)
    assert download.await_count == 2
    assert index.duration_ms == 123
    assert index.session_started_at_ms == 123
    assert (
        json.loads(index.index_file.read_text())["normalization_version"]
        == replay_mode.NORMALIZATION_VERSION
    )
    download.reset_mock()
    again = await manager._download_and_index_session(session)
    assert again.duration_ms == 123
    download.assert_not_awaited()


@pytest.mark.parametrize("first_completed", ["SessionInfo", "SessionStatus"])
async def test_equal_timestamp_order_is_independent_of_download_completion(
    hass, tmp_path, monkeypatch, first_completed
):
    manager = _manager(hass, tmp_path)
    first_done = asyncio.Event()
    payloads = {
        "SessionInfo": [{"Key": 2}, {"Meeting": {"Key": 1}}],
        "SessionStatus": [{"Status": "Started"}],
    }

    async def download(_url, stream, destination):
        if stream != first_completed:
            await first_done.wait()
        content = "".join(
            json.dumps({"t": 123, "s": stream, "p": payload}) + "\n"
            for payload in payloads[stream]
        )
        await hass.async_add_executor_job(destination.write_text, content)
        if stream == first_completed:
            first_done.set()
        return len(payloads[stream])

    monkeypatch.setattr(manager, "_download_stream_to_file", download)
    index = await manager._download_and_index_session(_session())
    rows = [json.loads(line) for line in index.frames_file.read_text().splitlines()]
    assert [(row["s"], row["p"]) for row in rows] == [
        ("SessionInfo", {"Key": 2}),
        ("SessionInfo", {"Meeting": {"Key": 1}}),
        ("SessionStatus", {"Status": "Started"}),
    ]
    assert index.archive_identity["status"] == "matched"


async def test_cached_start_cannot_seed_observations_from_the_future(hass, tmp_path):
    """Rebuild the old index locally while keeping data known at session start."""
    manager = _manager(hass, tmp_path)
    session = _session()
    frames, index_file = _cache(
        tmp_path, session, normalization_version=replay_mode.NORMALIZATION_VERSION
    )
    early = {"TrackStatus": {"Status": "1"}, "SessionStatus": {"Status": "Started"}}
    later = {
        "SessionData": {
            "StatusSeries": {
                "1": {"SessionStatus": "Started", "Utc": "2026-01-01T00:02:03.456Z"}
            }
        },
        "RaceControlMessages": {"Messages": [{"Message": "LAP DELETED"}]},
        "WeatherData": {"AirTemp": "22.7"},
        "TeamRadio": {"Captures": [{"RacingNumber": "14", "Path": "ALO.mp3"}]},
    }
    metadata = json.loads(index_file.read_text())
    metadata.update(
        cache_version=20,
        identity_version=replay_mode.ARCHIVE_IDENTITY_VERSION,
        archive_identity={"session_id": session.unique_id, "status": "missing"},
        initial_state={**early, **later},
    )
    index_file.write_text(json.dumps(metadata))
    rows = [
        replay_mode.ReplayFrame(offset, name, payload)
        for offset, group in ((123456, early), (164710, later))
        for name, payload in group.items()
    ]
    contents = "".join(
        json.dumps({"t": row.timestamp_ms, "s": row.stream, "p": row.payload}) + "\n"
        for row in rows
    )
    frames.write_text(contents)
    index = await manager._download_and_index_session(session)
    assert index.initial_state == early
    assert manager._build_initial_state(rows, 123456) == early
    assert later.keys() <= index.seek_checkpoints[-1]["state"].keys()
    assert frames.read_text() == contents
    assert not manager._http.mock_calls


@pytest.mark.parametrize("version", [21, 24])
async def test_seek_across_dutch_red_flag_preserves_race_clock(
    hass, tmp_path, version, monkeypatch
):
    """A later lap, track status and restart must not replace the first start."""
    manager = _manager(hass, tmp_path)
    session = ReplaySession(
        2026,
        1,
        "Dutch GP",
        2,
        "Race",
        "Race",
        "2026/dutch/race",
        datetime(2026, 8, 23, 13, tzinfo=UTC),
        None,
    )
    info = {"Type": "Race", "Name": "Race", "StartDate": "2026-08-23T13:00:00Z"}
    start = {"SessionStatus": "Started", "Utc": "2026-08-23T13:03:28.567Z"}
    aborted = {"SessionStatus": "Aborted", "Utc": "2026-08-23T13:05:27.956Z"}
    yellow = {"TrackStatus": "Yellow", "Utc": "2026-08-23T13:08:00.704Z"}
    restart = {"SessionStatus": "Started", "Utc": "2026-08-23T13:33:00Z"}
    rows = [
        (0, "SessionInfo", info),
        (15_000, "SessionStatus", {"Status": "Started"}),
        (15_000, "SessionData", {"StatusSeries": {"4": start}}),
        (120_000, "SessionData", {"Series": {"1": {"Lap": 2}}}),
        (135_000, "SessionData", {"StatusSeries": {"6": aborted}}),
        (
            136_000,
            "ExtrapolatedClock",
            {
                "Utc": "2026-08-23T13:05:28.003Z",
                "Remaining": "01:58:01",
                "Extrapolating": False,
            },
        ),
        (750_000, "SessionData", {"StatusSeries": {"9": yellow}}),
        (1_800_000, "SessionData", {"StatusSeries": {"11": restart}}),
    ]
    frames, index_file = _cache(
        tmp_path, session, normalization_version=replay_mode.NORMALIZATION_VERSION
    )
    content = "".join(json.dumps({"t": t, "s": s, "p": p}) + "\n" for t, s, p in rows)
    frames.write_text(content)
    metadata = json.loads(index_file.read_text())
    metadata.update(
        cache_version=version,
        identity_version=replay_mode.ARCHIVE_IDENTITY_VERSION,
        archive_identity={"session_id": session.unique_id, "status": "missing"},
        seek_checkpoints=[
            {"t": t, "state": {"SessionInfo": info, "SessionData": payload}}
            for t, stream, payload in rows
            if stream == "SessionData"
        ],
    )
    index_file.write_text(json.dumps(metadata))
    index = await manager._download_and_index_session(session)
    for point in (120_000, 750_000, 1_800_000):
        state = next(cp["state"] for cp in index.seek_checkpoints if cp["t"] == point)
        clock = f1.SessionClockCoordinator(hass, session_coord=object())
        try:
            clock._on_session_info(state["SessionInfo"])
            clock._on_session_data(state["SessionData"])
            if "ExtrapolatedClock" in state:
                clock._on_extrapolated_clock(state["ExtrapolatedClock"])
            assert (
                clock._build_state()["race_three_hour_cap_utc"]
                == "2026-08-23T16:03:28+00:00"
            )
            if point == 750_000:
                # The cap must use the dated milliseconds, even though its
                # published timestamp has second precision.
                monkeypatch.setattr(
                    clock,
                    "_server_now_utc",
                    lambda: datetime(2026, 8, 23, 13, 15, 46, 300000, tzinfo=UTC),
                )
                assert clock._build_state()["race_three_hour_remaining_s"] == 10_062
                assert (
                    clock._status_from_events(datetime(2026, 8, 23, 14, tzinfo=UTC))
                    == "Aborted"
                )
        finally:
            await clock.async_close()
    manager._scan_merged_frames_sync = Mock(
        side_effect=AssertionError("Already upgraded")
    )
    assert (
        await manager._download_and_index_session(session)
    ).seek_checkpoints == index.seek_checkpoints
    assert frames.read_text() == content
    assert not manager._http.mock_calls


@pytest.mark.parametrize("info_first", [True, False])
async def test_mexico_race_clock_rejects_yesterdays_start(hass, info_first):
    """The full race-day snapshot repeats the previous day's Started."""
    case = json.loads(
        (
            Path(__file__).parent / "fixtures/issue_1033_session_restarts.json"
        ).read_text()
    )["before_race"]
    clock = f1.SessionClockCoordinator(hass, session_coord=object())
    try:
        if info_first:
            clock._on_session_info(case["info"])
        clock._on_extrapolated_clock(
            {
                "Utc": "2026-10-31T17:32:53Z",
                "Remaining": "01:59:59",
                "Extrapolating": True,
            }
        )
        for _, stream, payload in case["frames"]:
            if stream == "SessionData":
                clock._on_session_data(payload)
        if not info_first:
            clock._on_session_info(case["info"])
        assert clock._build_state()["race_start_utc"] == "2026-11-01T20:03:25+00:00"
        clock._on_session_info({"SessionStatus": "Started"})
        clock._on_heartbeat({"Utc": "2026-11-01T20:04:18.11Z"})
        state = clock._build_state()
        assert state["reference_utc"] is None
        assert state["race_three_hour_cap_utc"] == "2026-11-01T23:03:25+00:00"
        assert state["session_start_utc"] == "2026-11-01T20:03:25+00:00"
    finally:
        await clock.async_close()


@pytest.mark.parametrize(
    ("state", "heartbeat", "expected_at_120"),
    [
        (ReplayState.PAUSED, "2026-11-03T05:04:36.3096756Z", 10680),
        (ReplayState.PLAYING, "2026-10-31T17:33:04.254Z", 10680),
        (ReplayState.PAUSED, None, 10680),
        (ReplayState.PAUSED, "2026-11-01T20:05:20.110Z", 10685),
        (ReplayState.IDLE, "2026-11-03T05:04:36.3096756Z", 0),
    ],
)
async def test_replay_clock_rejects_another_days_heartbeat(
    hass, monkeypatch, state, heartbeat, expected_at_120
):
    """Mexico's downloaded heartbeat belongs to a different day than its race."""
    playback = {
        "position_ms": 922499,
        "session_start_ms": 802499,
        "playback_start_ms": 0,
    }
    controller = SimpleNamespace(state=state, get_playback_status=lambda: playback)
    clock = f1.SessionClockCoordinator(
        hass, session_coord=object(), replay_controller=controller
    )
    monkeypatch.setattr(clock, "_replay_controller_state", lambda: controller.state)
    try:
        clock._on_session_info({"Name": "Race", "Type": "Race"})
        start = {"SessionStatus": "Started", "Utc": "2026-11-01T20:03:25.510Z"}
        clock._on_session_data({"StatusSeries": [start]})
        clock._on_extrapolated_clock(
            {
                "Utc": "2026-11-01T20:03:26.011Z",
                "Remaining": "01:59:59",
                "Extrapolating": True,
            }
        )
        if heartbeat:
            clock._on_heartbeat({"Utc": heartbeat})
        if state == ReplayState.PAUSED:
            clock._on_replay_state_change({"state": state.value})
        result = clock._build_state()
        assert result["race_three_hour_remaining_s"] == expected_at_120
        if expected_at_120 == 10680:
            assert result["clock_remaining_s"] == 7080
            assert result["last_server_utc"] == "2026-11-01T20:05:25+00:00"
            playback["position_ms"] = 862499
            assert clock._build_state()["race_three_hour_remaining_s"] == 10740
    finally:
        await clock.async_close()


def test_dated_start_before_session_type_survives_lap_delta(hass, tmp_path):
    """Late SessionInfo should not make a seek lose an observed start."""
    manager = _manager(hass, tmp_path)
    start = {"SessionStatus": "Started", "Utc": "2026-03-15T07:03:00Z"}
    frames = [
        replay_mode.ReplayFrame(0, "SessionData", {"StatusSeries": [start]}),
        replay_mode.ReplayFrame(1, "SessionData", {"Series": {"1": {"Lap": 2}}}),
        replay_mode.ReplayFrame(2, "SessionInfo", {"Type": "Race"}),
    ]
    state = manager._build_initial_state(frames, 2)
    assert state["SessionData"]["StatusSeries"] == {"0": start}


@pytest.mark.parametrize("field", ["Key", "SessionKey", "Path"])
async def test_clock_resets_only_at_confirmed_session_change(hass, field):
    """Preserve sparse dates, ignore malformed ones and clear a previous race."""
    clock = f1.SessionClockCoordinator(hass, session_coord=object())
    try:
        clock._on_session_info(
            {
                field: "1",
                "Type": "Race",
                "Name": "Race",
                "StartDate": "2026-02-31T12:00:00",
            }
        )
        clock._on_session_info({"StartDate": "2026-03-15T15:00:00"})
        clock._on_session_data(
            {
                "StatusSeries": [
                    {"Utc": "2026-03-15T09:55:00Z", "SessionStatus": "Started"}
                ]
            }
        )
        clock._on_session_info({"GmtOffset": "05:00:00"})
        assert clock._build_state()["race_start_utc"] == "2026-03-15T09:55:00+00:00"
        clock._on_session_info({field: "2", "Type": "Practice", "Name": "Practice 1"})
        assert clock._segment_start(0) is None
        assert clock._scheduled_race_start_utc is None
    finally:
        await clock.async_close()


async def test_cached_mexico_race_starts_on_race_day(hass, tmp_path):
    case = json.loads(
        (
            Path(__file__).parent / "fixtures/issue_1033_session_restarts.json"
        ).read_text()
    )["before_race"]
    manager = _manager(hass, tmp_path)
    session = ReplaySession(
        2026,
        1298,
        "Mexico City Grand Prix",
        11404,
        "Race",
        "Race",
        case["source"],
        datetime(2026, 11, 1, 20, tzinfo=UTC),
        datetime(2026, 11, 1, 22, tzinfo=UTC),
    )
    frames, index_file = _cache(
        tmp_path, session, normalization_version=replay_mode.NORMALIZATION_VERSION
    )
    metadata = json.loads(index_file.read_text())
    metadata.update(
        cache_version=18,
        identity_version=replay_mode.ARCHIVE_IDENTITY_VERSION,
        archive_identity={
            "status": "matched",
            "session_id": session.unique_id,
            "meeting_key": 1298,
            "session_key": 11404,
        },
        session_started_at_ms=618756,
    )
    index_file.write_text(json.dumps(metadata))
    rows = [{"t": 0, "s": "SessionInfo", "p": case["info"]}]
    for offset, stream, payload in case["frames"]:
        rows.append(
            {
                "t": replay_mode.parse_replay_timestamp_ms(offset),
                "s": stream,
                "p": payload,
            }
        )
    # Previous cache versions wrote the status before its context at the same offset.
    rows.sort(key=lambda row: (row["t"], row["s"] != "SessionStatus"))
    contents = "".join(json.dumps(row) + "\n" for row in rows)
    frames.write_text(contents)
    index = await manager._download_and_index_session(session)
    assert index.session_started_at_ms == 96_051_858
    assert index.lap_start_ms[1] == index.session_started_at_ms
    assert index.initial_state["SessionStatus"]["Status"] == "Started"
    assert (
        index.initial_state["SessionData"]["StatusSeries"][-1]["Utc"]
        == "2026-11-01T20:03:25.51Z"
    )
    assert frames.read_text() == contents
    assert not manager._http.mock_calls


async def test_playback_seek_and_snapshot_bind_context_before_status(hass, tmp_path):
    order = ["TrackStatus", "SessionStatus", "TimingData", "SessionInfo", "SessionData"]
    frames = tmp_path / "frames.jsonl"
    frames.write_text(
        "".join(json.dumps({"t": 10, "s": stream, "p": {}}) + "\n" for stream in order)
    )
    index = replay_mode.ReplayIndex("id", 5, 10, 10, frames, tmp_path / "index.json")
    transport = replay_mode.ReplayTransport(hass, index)
    delivered = [message["M"][0]["A"][0] async for message in transport.messages()]
    expected = [
        "SessionInfo",
        "SessionData",
        "TrackStatus",
        "SessionStatus",
        "TimingData",
    ]
    assert delivered == expected
    sought = replay_mode.ReplayController._read_frames_range_sync(
        frames, start_exclusive_ms=0, end_inclusive_ms=10
    )
    assert [frame.stream for frame in sought] == expected
    bus = Mock()
    snapshot = dict.fromkeys([*order, "LapHistory"], {})
    replay_mode.ReplayController._inject_initial_state(
        SimpleNamespace(_live_bus=bus), snapshot
    )
    restored = [call.args[0] for call in bus.inject_message.call_args_list]
    assert restored.index("SessionInfo") == 0
    assert restored.index("SessionData") < restored.index("SessionStatus")
    assert restored.index("LapHistory") < restored.index("TimingData")


@pytest.mark.parametrize("failure", ["offline", "scan", "index_write"])
async def test_failed_rebuild_preserves_prior_cache_and_other_sessions(
    hass, tmp_path, monkeypatch, failure
):
    manager = _manager(hass, tmp_path)
    session = _session()
    frames, index = _cache(tmp_path, session)
    before = (frames.read_bytes(), index.read_bytes())
    other = tmp_path / "2026_3_4"
    other.mkdir()
    (other / "keep").write_text("other session")
    _mock_download(
        hass,
        manager,
        monkeypatch,
        {}
        if failure == "offline"
        else {
            "SessionInfo": [(0, {"Key": 2, "Meeting": {"Key": 1}})],
            "SessionStatus": [(123, {"Status": "Started"})],
        },
    )
    if failure == "scan":
        monkeypatch.setattr(
            manager,
            "_scan_merged_frames_sync",
            lambda *_: (_ for _ in ()).throw(RuntimeError("scan failed")),
        )
    if failure == "index_write":
        monkeypatch.setattr(
            manager,
            "_write_json_file",
            lambda *_: (_ for _ in ()).throw(OSError("disk full")),
        )
    manager._selected_session = session
    await manager.async_load_session()
    assert manager.state == ReplayState.SELECTED
    assert manager.get_loaded_index() is None
    assert manager.download_error
    assert (frames.read_bytes(), index.read_bytes()) == before
    assert (other / "keep").read_text() == "other session"
    assert sorted(p.name for p in frames.parent.iterdir()) == [
        "frames.jsonl",
        "index.json",
    ]


@pytest.mark.parametrize(
    ("payloads", "status"),
    [
        ([(0, {"Key": 2, "Meeting": {"Key": 1}})], "matched"),
        ([(0, {"Key": "2"}), (1, {"Meeting": {"Key": "1"}})], "matched"),
        ([(0, {"ArchiveStatus": {"Status": "Complete"}})], "missing"),
        ([], "missing"),
        (
            [(0, {"Key": 2, "Meeting": {"Key": 1}}), (1, {"Name": "Practice"})],
            "matched",
        ),
        ([(0, {"Key": 99})], "conflict"),
        ([(0, {"Key": 2, "Meeting": {"Key": 9}})], "conflict"),
        ([(0, {"Key": 2}), (1, {"Key": 3})], "conflict"),
    ],
)
async def test_archive_identity_checked_before_ready(
    hass, tmp_path, monkeypatch, payloads, status
):
    manager = _manager(hass, tmp_path)
    session = _session()
    _mock_download(
        hass,
        manager,
        monkeypatch,
        {
            "SessionInfo": payloads,
            "SessionStatus": [(2, {"Status": "Started"})],
        },
    )
    manager._selected_session = session
    await manager.async_load_session()
    if status == "conflict":
        assert manager.state == ReplayState.SELECTED
        assert manager.get_loaded_index() is None
        assert (
            manager._get_snapshot()["download_error_code"]
            == "archive_identity_conflict"
        )
        assert not (tmp_path / session.unique_id / "index.json").exists()
    else:
        assert manager.state == ReplayState.READY
        assert manager._get_snapshot()["archive_identity"]["status"] == status


async def test_mislabeled_cache_is_replaced_and_old_identity_revision_is_scanned(
    hass, tmp_path, monkeypatch
):
    manager = _manager(hass, tmp_path)
    session = _session()
    frames, index = _cache(
        tmp_path, session, normalization_version=replay_mode.NORMALIZATION_VERSION
    )
    data = json.loads(index.read_text())
    data["session_id"] = "2026_1_99"
    index.write_text(json.dumps(data))
    download = _mock_download(
        hass,
        manager,
        monkeypatch,
        {
            "SessionInfo": [(0, {"Key": 2, "Meeting": {"Key": 1}})],
            "SessionStatus": [(123, {"Status": "Started"})],
        },
    )
    loaded = await manager._download_and_index_session(session)
    assert download.await_count == 2
    assert loaded.archive_identity["status"] == "matched"
    data = json.loads(index.read_text())
    data.pop("identity_version")
    index.write_text(json.dumps(data))
    loaded.frames_file.write_text('{"t":0,"s":"SessionInfo","p":{"Key":99}}\n')
    download.reset_mock()
    with pytest.raises(replay_mode.ReplayArchiveError, match="identity conflicts"):
        await manager._download_and_index_session(session)
    download.assert_not_awaited()


async def test_cancelled_archive_build_removes_pending_files(
    hass, tmp_path, monkeypatch
):
    manager = _manager(hass, tmp_path)
    session = _session()
    frames, index = _cache(tmp_path, session)
    before = (frames.read_bytes(), index.read_bytes())
    entered = asyncio.Event()

    async def blocked(*_):
        entered.set()
        await asyncio.Event().wait()

    monkeypatch.setattr(manager, "_download_stream_to_file", blocked)
    task = asyncio.create_task(manager._download_and_index_session(session))
    await entered.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert (frames.read_bytes(), index.read_bytes()) == before
    assert sorted(p.name for p in frames.parent.iterdir()) == [
        "frames.jsonl",
        "index.json",
    ]


async def test_index_publish_failure_never_pairs_old_index_with_new_frames(
    hass, tmp_path, monkeypatch
):
    manager = _manager(hass, tmp_path)
    session = _session()
    frames, index = _cache(tmp_path, session)
    before = frames.read_bytes(), index.read_bytes()
    _mock_download(
        hass, manager, monkeypatch, {"SessionStatus": [(123, {"Status": "Started"})]}
    )
    replace = Path.replace

    def fail_publication(path, target):
        if path.name == "index.json" and path.parent.name.startswith(".build-"):
            raise OSError("index publication failed")
        return replace(path, target)

    monkeypatch.setattr(Path, "replace", fail_publication)
    with pytest.raises(OSError, match="publication failed"):
        await manager._download_and_index_session(session)
    assert (frames.read_bytes(), index.read_bytes()) == before
    assert sorted(path.name for path in frames.parent.iterdir()) == [
        "frames.jsonl",
        "index.json",
    ]


@pytest.mark.parametrize("change_session", [False, True])
async def test_superseded_load_cannot_replace_newer_cache_or_ready_index(
    hass, tmp_path, monkeypatch, change_session
):
    manager = _manager(hass, tmp_path)
    session = _session()
    manager._selected_session = session
    entered = asyncio.Event()
    release = threading.Event()
    scanner = manager._scan_merged_frames_sync
    loop = asyncio.get_running_loop()
    calls = 0

    def scan(*args):
        nonlocal calls
        calls += 1
        if calls == 1:
            loop.call_soon_threadsafe(entered.set)
            assert release.wait(5)
        return scanner(*args)

    monkeypatch.setattr(manager, "_scan_merged_frames_sync", scan)
    payloads = {"SessionStatus": [(123, {"Status": "Started"})]}
    _mock_download(hass, manager, monkeypatch, payloads)
    old = asyncio.create_task(manager.async_load_session())
    await entered.wait()
    try:
        payloads["SessionStatus"] = [(456, {"Status": "Started"})]
        if change_session:
            next_session = _session()
            next_session.session_key = 3
            manager._available_sessions = [session, next_session]
            await manager.async_select_session(next_session.unique_id)
        await manager.async_load_session()
        published = manager.get_loaded_index()
        assert published.duration_ms == 456
        release.set()
        await old
        assert manager.get_loaded_index() is published
        assert json.loads(published.index_file.read_text())["duration_ms"] == 456
        assert (
            json.loads(published.index_file.read_text())["frames_file"]
            == published.frames_file.name
        )
    finally:
        release.set()
        await old


@pytest.mark.parametrize("cancel_load", [False, True])
async def test_session_selection_waits_for_started_atomic_cache_switch(
    hass, tmp_path, monkeypatch, cancel_load
):
    manager = _manager(hass, tmp_path)
    selected = _session()
    next_session = _session()
    next_session.session_key = 3
    manager._available_sessions = [selected, next_session]
    manager._selected_session = selected
    _mock_download(
        hass, manager, monkeypatch, {"SessionStatus": [(123, {"Status": "Started"})]}
    )
    entered = asyncio.Event()
    release = threading.Event()
    loop = asyncio.get_running_loop()
    commit = manager._commit_replay_cache_sync

    def blocked_commit(*args):
        loop.call_soon_threadsafe(entered.set)
        assert release.wait(5)
        commit(*args)

    monkeypatch.setattr(manager, "_commit_replay_cache_sync", blocked_commit)
    loading = asyncio.create_task(manager.async_load_session())
    await entered.wait()
    selecting = asyncio.create_task(
        manager.async_select_session(next_session.unique_id)
    )
    try:
        await asyncio.sleep(0)
        assert not selecting.done()
        if cancel_load:
            loading.cancel()
        release.set()
        await selecting
        await asyncio.gather(loading, return_exceptions=True)
        assert manager.selected_session is next_session
        assert manager.get_loaded_index() is None
        assert manager.state == ReplayState.SELECTED
        index = json.loads((tmp_path / selected.unique_id / "index.json").read_text())
        assert index["duration_ms"] == 123
        assert (tmp_path / selected.unique_id / index["frames_file"]).exists()
        assert not list((tmp_path / selected.unique_id).glob(".build-*"))
    finally:
        release.set()
        await asyncio.gather(loading, selecting, return_exceptions=True)


@pytest.mark.parametrize(
    ("payload", "status"),
    [
        ({"Key": 2}, "missing"),
        ({"Meeting": {"Key": 1}}, "missing"),
        ({"Key": True, "Meeting": {"Key": True}}, "missing"),
        ({"Key": "", "SessionKey": "  ", "MeetingKey": False}, "missing"),
        ({"Key": "02", "SessionKey": 2, "Meeting": {"Key": "01"}}, "matched"),
        ({"Key": 2, "SessionKey": 3, "MeetingKey": 1}, "conflict"),
        ({"Key": 2, "MeetingKey": 1, "Meeting": {"Key": 3}}, "conflict"),
    ],
)
def test_identity_partial_boolean_and_alias_contract(hass, tmp_path, payload, status):
    manager = _manager(hass, tmp_path)
    frames = tmp_path / "identity.jsonl"
    frames.write_text(json.dumps({"t": 0, "s": "SessionInfo", "p": payload}) + "\n")
    if status == "conflict":
        with pytest.raises(replay_mode.ReplayArchiveError):
            manager._scan_merged_frames_sync(frames, None, _session())
    else:
        assert (
            manager._scan_merged_frames_sync(frames, None, _session())[
                "archive_identity"
            ]["status"]
            == status
        )


def test_identity_does_not_require_a_meeting_key_absent_from_expected_catalog(
    hass, tmp_path
):
    manager = _manager(hass, tmp_path)
    frames = tmp_path / "identity.jsonl"
    frames.write_text('{"t":0,"s":"SessionInfo","p":{"Key":2}}\n')
    expected = SimpleNamespace(
        unique_id="session-only",
        session_key=2,
        meeting_key=None,
        start_utc=_session().start_utc,
    )
    assert (
        manager._scan_merged_frames_sync(frames, None, expected)["archive_identity"][
            "status"
        ]
        == "matched"
    )


async def test_archive_time_difference_is_diagnostic_not_identity_failure(
    hass, tmp_path, monkeypatch
):
    manager = _manager(hass, tmp_path)
    _mock_download(
        hass,
        manager,
        monkeypatch,
        {
            "SessionInfo": [
                (
                    0,
                    {
                        "Key": 2,
                        "Meeting": {"Key": 1},
                        "StartDate": "2026-01-01T02:00:00Z",
                    },
                )
            ],
        },
    )
    index = await manager._download_and_index_session(_session())
    assert index.archive_identity["status"] == "matched"
    assert index.archive_identity["start_time_offset_seconds"] == 7200


async def test_conflicting_archive_never_reaches_bus_sensor_or_events_and_recovers(
    hass, tmp_path, monkeypatch
):
    entry = MockConfigEntry(domain=DOMAIN, entry_id="entry")
    entry.add_to_hass(hass)
    object.__setattr__(entry, "state", ConfigEntryState.SETUP_IN_PROGRESS)
    availability = LiveAvailabilityTracker()
    bus = LiveBus(hass, AsyncMock(), requested_streams={"TrackStatus", "SessionInfo"})
    controller = replay_mode.ReplayController(
        hass, "entry", AsyncMock(), bus, live_state=availability
    )
    manager = controller.session_manager
    manager._cache_dir = tmp_path
    manager._download_streams = (
        "TrackStatus",
        "RaceControlMessages",
        "SessionInfo",
        "SessionStatus",
    )
    track = f1.TrackStatusCoordinator(
        hass,
        session_coord=object(),
        bus=bus,
        config_entry=entry,
        live_state=availability,
    )
    race_control = f1.RaceControlCoordinator(
        hass,
        session_coord=object(),
        bus=bus,
        config_entry=entry,
        live_state=availability,
    )
    await track.async_config_entry_first_refresh()
    await race_control.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})["entry"] = {
        "replay_controller": controller,
        "live_state": availability,
        "live_bus": bus,
        "replay_reset_callbacks": f1._build_replay_reset_callbacks(
            bus, track, race_control
        ),
    }
    sensor = F1TrackStatusSensor(track, "track-test", "entry", "F1")
    component = EntityComponent(logging.getLogger(__name__), "sensor", hass)
    await component.async_add_entities([sensor])
    events = []
    unsubscribe = hass.bus.async_listen(f1._RC_LOG_EVENT, events.append)
    session = _session()
    manager._available_sessions = [session]
    payloads = {
        "TrackStatus": [(0, {"Status": "5"}), (60_000, {"Status": "1"})],
        "RaceControlMessages": [
            (
                0,
                {
                    "Messages": {
                        "0": {"Message": "WRONG SESSION", "Utc": "2026-01-01T00:00:00Z"}
                    }
                },
            )
        ],
        # A conflict discovered late must still prevent all earlier frames.
        "SessionInfo": [(100, {"Key": 99, "Meeting": {"Key": 1}})],
        "SessionStatus": [(0, {"Status": "Started"})],
    }
    _mock_download(hass, manager, monkeypatch, payloads)
    try:
        await manager.async_select_session(session.unique_id)
        await controller.async_prepare_and_load_session()
        with pytest.raises(RuntimeError, match="not ready"):
            await controller.async_play()
        assert bus.get_last_payload("TrackStatus") is None
        assert track.data is None
        assert sensor.native_value is None
        assert events == []

        payloads["SessionInfo"] = [(0, {"Key": 2, "Meeting": {"Key": 1}})]
        payloads["RaceControlMessages"] = []
        await controller.async_prepare_and_load_session()
        assert manager.state == ReplayState.READY
        assert manager._get_snapshot()["download_error_code"] is None
        await controller.async_play()
        assert track.data["Status"] == "5"
        assert sensor.native_value == "RED"
        await controller.async_stop()
        availability.set_state(True, "live-Practice")
        bus.inject_message("TrackStatus", {"Status": "1"})
        await asyncio.sleep(0)
        assert track.data["Status"] == "1"
        assert sensor.native_value == "CLEAR"
        assert events == []
    finally:
        unsubscribe()
        await controller.async_close()
        await component.async_remove_entity(sensor.entity_id)
        await track.async_close()
        await race_control.async_close()
        await bus.async_close()
