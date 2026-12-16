"""Replay mode for playing back historical F1 sessions."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator, Awaitable, Callable, Iterable, Iterator
from concurrent.futures import TimeoutError as FutureTimeoutError
from contextlib import suppress
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import Enum
from functools import partial
import heapq
from inspect import isawaitable
import json
import logging
from pathlib import Path
import shutil
import tempfile
import time
from typing import Any

from aiohttp import ClientSession
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .archive import ARCHIVE_AUTH_REQUIRED_MESSAGE, F1ArchiveClient
from .const import (
    DEFAULT_REPLAY_START_REFERENCE,
    DOMAIN,
    REPLAY_CACHE_DIR,
    REPLAY_CACHE_MAX_BYTES,
    REPLAY_CACHE_MAX_SESSIONS,
    REPLAY_CACHE_RETENTION_DAYS,
    REPLAY_START_REFERENCE_FORMATION,
)
from .formation_start import FormationStartTracker
from .helpers import CARDATA_MAX_LINE_BYTES, parse_cardata_lines
from .history import merge_analysis_session_info
from .lap_history import MAX_TYRE_STINTS_PER_DRIVER, record_lap_time
from .live_window import race_start_is_stale
from .replay_start import ReplayStartReferenceController
from .replay_timestamp import parse_replay_timestamp_ms
from .sector_bests import SectorBests, pit_finish_correction
from .signalr import timing_source_payload
from .starting_grid import (
    GridStream,
    parse_grid_position,
    resolve_grid_positions,
)
from .track_map import (
    TRACK_MAP_POSITION_STREAM,
    parse_position_z_line,
    track_map_positions_to_payload,
)
from .tyre_history import accumulate_tyre_boundaries, export_tyre_boundaries

_LOGGER = logging.getLogger(__name__)

# Streams to download for replay archives. This list is intentionally broader than
# the public live SignalR contract; live subscriptions stay defined in signalr.py.
REPLAY_STREAMS = [
    "SessionInfo",
    "SessionData",
    "RaceControlMessages",
    "TrackStatus",
    "SessionStatus",
    "WeatherData",
    "LapCount",
    "Heartbeat",
    "ExtrapolatedClock",
    "TimingData",
    "DriverList",
    "TimingAppData",
    "TopThree",
    "TeamRadio",
    "PitStopSeries",
    "ChampionshipPrediction",
    "DriverRaceInfo",
    TRACK_MAP_POSITION_STREAM,
]
REPLAY_CORE_STREAMS = frozenset(
    {
        "DriverList",
        "ExtrapolatedClock",
        "Heartbeat",
        "LapCount",
        "SessionData",
        "SessionInfo",
        "SessionStatus",
    }
)

# Never backfill time-sensitive observations from a later frame. They arrive
# through normal playback or a checkpoint once the replay reaches them.
_NO_FUTURE_INITIAL_DATA = frozenset(
    {
        "ChampionshipPrediction",
        "ExtrapolatedClock",
        "Heartbeat",
        "LapCount",
        "PitStopSeries",
        "RaceControlMessages",
        "SessionData",
        "TeamRadio",
        "TimingData",
        "TrackStatus",
        "WeatherData",
    }
)

_SECTOR_STREAMS = frozenset({"TimingData", "TrackStatus", "RaceControlMessages"})

STATIC_BASE = "https://livetiming.formula1.com/static"
MAX_SESSIONS_TO_SHOW = 150  # ~24 race weekends * 5 sessions + testing
# The official archive is useful from 2018 onward. Years are discovered only
# after the user selects one; merely exposing the range performs no network I/O.
REPLAY_EARLIEST_YEAR = 2018
# Index fetch status for UI feedback.
INDEX_STATUS_OK = "ok"
INDEX_STATUS_NO_DATA = "no_data"
INDEX_STATUS_ERROR = "error"
# Index upgrades may rescan compatible frames. A normalization change must
# instead download the original streams; rescanning cannot recover lost precision.
CACHE_VERSION = 30
NORMALIZATION_VERSION = 3
_DAY_MS = 86_400_000
_RADIO_CLOCK_WINDOW = timedelta(hours=12)
ARCHIVE_IDENTITY_VERSION = 1
FORMATION_SEARCH_WINDOW = timedelta(seconds=90)
FORMATION_HTTP_TIMEOUT = 20
SEEK_INDEX_INTERVAL_MS = 5_000
SEEK_STATE_CHECKPOINT_INTERVAL_MS = 30_000
SEEK_CHECKPOINT_MIN_FORWARD_DELTA_MS = 60_000
# Keep executor work small enough that concurrent replay streams cannot monopolize
# the interpreter while still amortizing file writes and executor scheduling.
REPLAY_STREAM_BATCH_LINES = 50
REPLAY_STREAM_BATCH_BYTES = 256 * 1024
# Catch-up runs callbacks on the event loop; bound both cheap and costly batches.
REPLAY_CATCHUP_BATCH_FRAMES = 50
REPLAY_CATCHUP_YIELD_INTERVAL_S = 0.01


class ReplayArchiveError(RuntimeError):
    """An archive cannot safely be published for the selected session."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _parse_replay_int(value: Any) -> int | None:
    """Return a non-negative replay identifier integer."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        parsed = value
    elif isinstance(value, str) and value.strip().isdecimal():
        parsed = int(value.strip())
    else:
        return None
    return parsed if parsed >= 0 else None


def _parse_replay_marker_map(value: Any) -> dict[int, int]:
    """Return validated replay marker timestamps from cached JSON data."""
    if not isinstance(value, dict):
        return {}
    parsed: dict[int, int] = {}
    for marker, timestamp_ms in value.items():
        marker_value = _parse_replay_int(marker)
        timestamp_value = _parse_replay_int(timestamp_ms)
        if marker_value is None or marker_value <= 0 or timestamp_value is None:
            continue
        parsed[marker_value] = timestamp_value
    return dict(sorted(parsed.items()))


class ReplayState(Enum):
    """State machine for replay mode."""

    IDLE = "idle"
    SELECTED = "selected"
    LOADING = "loading"
    READY = "ready"
    SEEKING = "seeking"
    PLAYING = "playing"
    PAUSED = "paused"


@dataclass
class ReplaySession:
    """Metadata for a downloadable/playable session."""

    year: int
    meeting_key: int
    meeting_name: str
    session_key: int
    session_name: str
    session_type: str  # Practice, Qualifying, Sprint, Race
    path: str
    start_utc: datetime
    end_utc: datetime
    available: bool = False  # Set after HEAD check

    def __post_init__(self) -> None:
        year = _parse_replay_int(self.year)
        meeting_key = _parse_replay_int(self.meeting_key)
        session_key = _parse_replay_int(self.session_key)
        if year is None or year <= 0 or meeting_key is None or session_key is None:
            raise ValueError("Replay session identifiers must be non-negative integers")
        self.year = year
        self.meeting_key = meeting_key
        self.session_key = session_key

    @property
    def label(self) -> str:
        """Human-readable label for UI."""
        return f"{self.meeting_name} - {self.session_name}"

    @property
    def unique_id(self) -> str:
        """Unique identifier for this session."""
        return f"{self.year}_{self.meeting_key}_{self.session_key}"


def _parse_optional_utc(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        return dt
    except ValueError:
        return None


@dataclass
class ReplayFrame:
    """A single frame of replay data."""

    timestamp_ms: int  # Milliseconds from file start
    stream: str
    payload: dict


def _correct_pit_finishes(frame: ReplayFrame) -> ReplayFrame:
    """Apply raw corrections before both bests and snapshots inherit a lap count."""
    lines = frame.payload.get("Lines")
    if frame.stream != "TimingData" or not isinstance(lines, dict):
        return frame
    corrections = {
        rn: corrected
        for rn, row in lines.items()
        if isinstance(row, dict)
        and (corrected := pit_finish_correction(row)) is not None
    }
    if not corrections:
        return frame
    payload = {**frame.payload, "Lines": {**lines, **corrections}}
    return ReplayFrame(frame.timestamp_ms, frame.stream, payload)


def _without_future_grid(payload: dict) -> dict:
    """Retain the first tyre data but never reveal a future grid correction."""
    snapshot = deepcopy(payload)
    rows = snapshot.get("Lines") if isinstance(snapshot, dict) else None
    if isinstance(rows, dict):
        for row in rows.values():
            if isinstance(row, dict):
                row.pop("GridPos", None)
                row.pop("Line", None)
    return snapshot


@dataclass
class _ReplayGrid(GridStream):
    """Preserve pre-start evidence while building replay checkpoints."""

    positions: dict[str, tuple[int, int | None]] = field(default_factory=dict)

    def observe_timing(self, payload: dict, history: dict) -> None:
        rows = payload.get("Lines") if isinstance(payload, dict) else None
        if isinstance(rows, dict):
            self.merge(
                self.positions,
                rows,
                has_laps=lambda rn: bool(history.get(rn, {}).get("completed_laps")),
            )

    def export(self, timingapp: dict, history: dict) -> None:
        """Save the pre-start lines even when the latest Line is running order."""
        rows = timingapp.get("Lines")
        if not isinstance(rows, dict):
            return
        timingapp["_f1_pre_start_lines"] = self.lines.copy()
        timingapp["_f1_grid_started"] = self.started
        for rn, (slot, _) in self.positions.items():
            if parse_grid_position(rows[rn].get("GridPos")) != slot:
                rows[rn]["GridPos"] = str(slot)
        resolved = resolve_grid_positions(self.positions)
        resolved.update(dict.fromkeys(self.cleared))
        for rn, position in resolved.items():
            driver = history.setdefault(
                rn, {"laps": {}, "last_recorded_lap": 0, "completed_laps": 0}
            )
            driver["grid_position"] = str(position) if position is not None else None


# Equal-time archive snapshots and deltas must bind identity and context before
# dependent streams. Python's stable sort keeps the source order of other rows.
_REPLAY_CONTEXT_ORDER = {"SessionInfo": 0, "LapHistory": 1, "SessionData": 2}


def _replay_frame_order(frame: ReplayFrame) -> int:
    return _REPLAY_CONTEXT_ORDER.get(frame.stream, 3)


def _scheduled_race_start(session: ReplaySession | None) -> datetime | None:
    if getattr(session, "session_type", None) not in ("Race", "Sprint"):
        return None
    return session.start_utc


def _race_control_in_window(payload: Any, start: datetime) -> Any:
    """Previous sessions can appear alongside valid notices in one archive update."""

    def keep(item: Any) -> bool:
        if not isinstance(item, dict):
            return True
        stamp = (
            item.get("Utc")
            or item.get("utc")
            or item.get("processedAt")
            or item.get("timestamp")
        )
        when = _parse_optional_utc(stamp) if isinstance(stamp, str) else None
        if when is None or not race_start_is_stale(when, start):
            return True
        # Race Control also publishes a three-hour pre-race bulletin. It can
        # arrive alongside flags long after the time of the observation.
        return (
            when >= start - timedelta(hours=3)
            and "BEFORE THE F1 RACE" in str(item.get("Message", "")).upper()
        )

    if isinstance(payload, list):
        return [item for item in payload if keep(item)]
    if not isinstance(payload, dict):
        return payload
    messages = payload.get("Messages")
    if isinstance(messages, dict):
        return {**payload, "Messages": {k: v for k, v in messages.items() if keep(v)}}
    if isinstance(messages, list):
        return {**payload, "Messages": [item for item in messages if keep(item)]}
    return payload if keep(payload) else {"Messages": []}


def _decode_replay_frame(line: bytes, race_start_utc: datetime | None) -> ReplayFrame:
    """Apply the same session boundary during indexing, seeking and playback."""
    data = json.loads(line)
    stream = str(data["s"])
    payload = data["p"]
    if stream == "RaceControlMessages" and race_start_utc is not None:
        payload = _race_control_in_window(payload, race_start_utc)
    return ReplayFrame(int(data["t"]), stream, payload)


def _ordered_replay_frames(
    lines: Iterable[bytes], race_start_utc: datetime | None = None
) -> Iterator[ReplayFrame]:
    """Read one timestamp group at a time, including older physical cache orders."""
    group: list[ReplayFrame] = []
    for line in lines:
        try:
            frame = _decode_replay_frame(line, race_start_utc)
        except (UnicodeDecodeError, ValueError, KeyError, TypeError):
            continue
        if group and frame.timestamp_ms != group[0].timestamp_ms:
            yield from sorted(group, key=_replay_frame_order)
            group.clear()
        group.append(frame)
    yield from sorted(group, key=_replay_frame_order)


@dataclass
class ReplayIndex:
    """Index metadata for quick seeking."""

    session_id: str
    total_frames: int
    duration_ms: int
    session_started_at_ms: int  # When SessionStatus:Started occurs
    frames_file: Path
    index_file: Path
    formation_started_at_ms: int | None = None
    formation_start_utc: datetime | None = None
    # Snapshot of all streams at session_started_at_ms for initial state
    initial_state: dict[str, Any] | None = None
    formation_initial_state: dict[str, Any] | None = None
    seek_index: list[dict[str, int]] | None = None
    seek_checkpoints: list[dict[str, Any]] | None = None
    lap_start_ms: dict[int, int] | None = None
    qualifying_part_start_ms: dict[int, int] | None = None
    archive_identity: dict[str, Any] | None = None
    race_start_utc: datetime | None = None


def _seek_offset_for_ms(
    seek_index: list[dict[str, int]] | None,
    target_ms: int,
) -> int:
    """Return the nearest cached byte offset at or before target_ms."""
    if not seek_index:
        return 0

    selected_offset = 0
    for checkpoint in seek_index:
        try:
            checkpoint_ms = int(checkpoint.get("t", 0))
            checkpoint_offset = int(checkpoint.get("offset", 0))
        except (TypeError, ValueError):
            continue
        if checkpoint_ms > target_ms:
            break
        selected_offset = max(0, checkpoint_offset)
    return selected_offset


def _seek_state_checkpoint_for_ms(
    seek_checkpoints: list[dict[str, Any]] | None,
    *,
    after_ms: int,
    target_ms: int,
) -> dict[str, Any] | None:
    """Return the nearest state checkpoint after after_ms and at/before target_ms."""
    if not seek_checkpoints:
        return None

    selected: dict[str, Any] | None = None
    for checkpoint in seek_checkpoints:
        try:
            checkpoint_ms = int(checkpoint.get("t", 0))
        except (TypeError, ValueError):
            continue
        if checkpoint_ms <= after_ms:
            continue
        if checkpoint_ms > target_ms:
            break
        if isinstance(checkpoint.get("state"), dict):
            selected = checkpoint
    return selected


class ReplaySessionManager:
    """Manages discovery, download, caching and indexing of replay sessions."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
        http_session: ClientSession,
        *,
        archive_client: F1ArchiveClient | None = None,
        requested_streams: set[str] | frozenset[str] | None = None,
        cache_max_bytes: int = REPLAY_CACHE_MAX_BYTES,
        cache_max_sessions: int = REPLAY_CACHE_MAX_SESSIONS,
    ) -> None:
        self._hass = hass
        self._entry_id = entry_id
        self._archive_client = archive_client
        self._http = archive_client or http_session
        self._cache_dir = Path(hass.config.path(REPLAY_CACHE_DIR))
        self._state = ReplayState.IDLE
        self._selected_session: ReplaySession | None = None
        self._loaded_index: ReplayIndex | None = None
        self._available_sessions: list[ReplaySession] = []
        self._selected_year = dt_util.utcnow().year
        self._index_year: int | None = None
        self._index_status: str | None = None
        self._index_error: str | None = None
        self._listeners: list[Callable[[dict], None]] = []
        self._download_progress: float = 0.0
        self._download_error: str | None = None
        self._download_error_code: str | None = None
        self._stream_parse_counts: dict[str, dict[str, int]] = {}
        self._fetch_task: asyncio.Task | None = None
        self._load_generation = 0
        self._cache_publication: asyncio.Future | None = None
        planned_streams = (
            set(REPLAY_STREAMS)
            if requested_streams is None
            else set(requested_streams) | set(REPLAY_CORE_STREAMS)
        )
        self._download_streams = tuple(
            stream for stream in REPLAY_STREAMS if stream in planned_streams
        )
        self._cache_max_bytes = max(1, int(cache_max_bytes))
        self._cache_max_sessions = max(1, int(cache_max_sessions))
        self._cache_diagnostics: dict[str, int | bool] = {
            "sessions": 0,
            "bytes": 0,
            "max_sessions": self._cache_max_sessions,
            "max_bytes": self._cache_max_bytes,
            "pruned_sessions": 0,
            "over_budget": False,
        }

    @property
    def state(self) -> ReplayState:
        """Current state of the replay manager."""
        return self._state

    @property
    def selected_session(self) -> ReplaySession | None:
        """Currently selected session."""
        return self._selected_session

    @property
    def available_sessions(self) -> list[ReplaySession]:
        """List of available sessions for replay."""
        return self._available_sessions

    @property
    def selected_year(self) -> int:
        """Selected replay year."""
        return self._selected_year

    @property
    def year_options(self) -> list[int]:
        """Return the year options for the replay selector."""
        current_year = dt_util.utcnow().year
        options = list(range(current_year, REPLAY_EARLIEST_YEAR - 1, -1))
        if self._selected_year not in options:
            options.append(self._selected_year)
        return options

    @property
    def download_streams(self) -> tuple[str, ...]:
        """Streams selected by the entry's active feature plan."""
        return self._download_streams

    @property
    def cache_diagnostics(self) -> dict[str, int | bool]:
        """Return bounded Replay v2 cache metrics."""
        return dict(self._cache_diagnostics)

    @property
    def index_status(self) -> str | None:
        """Last index fetch status."""
        return self._index_status

    @property
    def index_year(self) -> int | None:
        """Year used for the last index fetch."""
        return self._index_year

    @property
    def index_error(self) -> str | None:
        """Last index fetch error."""
        return self._index_error

    @property
    def download_progress(self) -> float:
        """Download progress 0.0 to 1.0."""
        return self._download_progress

    @property
    def download_error(self) -> str | None:
        """Last download error message."""
        return self._download_error

    async def async_initialize(self) -> None:
        """Initialize local cache only; session discovery stays user-driven."""
        await self._hass.async_add_executor_job(self._ensure_cache_dir)
        await self._prune_cache()

    def _ensure_cache_dir(self) -> None:
        """Create cache directory if it doesn't exist (called via executor)."""
        self._cache_dir.mkdir(parents=True, exist_ok=True)

    async def _fetch_sessions_background(self) -> None:
        """Fetch sessions in background at startup."""
        try:
            await asyncio.sleep(2)  # Small delay to let integration finish loading
            await self.async_fetch_sessions()
            _LOGGER.info(
                "Loaded %d replay sessions at startup", len(self._available_sessions)
            )
        except Exception as err:
            _LOGGER.warning("Failed to fetch replay sessions at startup: %s", err)

    async def async_fetch_sessions(
        self, year: int | None = None
    ) -> list[ReplaySession]:
        """Fetch available sessions from F1 Live Timing Index."""
        if year is None:
            year = self._selected_year
        else:
            self._selected_year = year

        sessions: list[ReplaySession] = []
        previous_index_year = self._index_year
        year_changed = previous_index_year != year
        self._index_year = year
        self._index_status = None
        self._index_error = None

        if self._archive_client is not None and not self._archive_client.authenticated:
            self._index_status = INDEX_STATUS_ERROR
            self._index_error = ARCHIVE_AUTH_REQUIRED_MESSAGE
            if year_changed:
                self._available_sessions = []
                self._selected_session = None
                self._loaded_index = None
                self._state = ReplayState.IDLE
            self._notify_listeners()
            return sessions

        url = f"{STATIC_BASE}/{year}/Index.json"
        try:
            async with asyncio.timeout(15):
                async with self._http.get(url) as resp:
                    if resp.status in (403, 404):
                        self._index_status = INDEX_STATUS_NO_DATA
                        self._available_sessions = []
                        self._selected_session = None
                        self._loaded_index = None
                        self._state = ReplayState.IDLE
                        self._notify_listeners()
                        _LOGGER.info(
                            "Replay index not available for year %s (HTTP %s)",
                            year,
                            resp.status,
                        )
                        return sessions
                    if resp.status != 200:
                        self._index_status = INDEX_STATUS_ERROR
                        self._index_error = f"HTTP {resp.status}"
                        if year_changed:
                            self._available_sessions = []
                            self._selected_session = None
                            self._loaded_index = None
                            self._state = ReplayState.IDLE
                        self._notify_listeners()
                        _LOGGER.warning(
                            "Failed to fetch index for %s: HTTP %s", year, resp.status
                        )
                        return sessions
                    text = await resp.text()
                    data = json.loads(text.lstrip("\ufeff"))
        except TimeoutError:
            self._index_status = INDEX_STATUS_ERROR
            self._index_error = "timeout"
            if year_changed:
                self._available_sessions = []
                self._selected_session = None
                self._loaded_index = None
                self._state = ReplayState.IDLE
            self._notify_listeners()
            _LOGGER.warning("Timeout fetching session index for year %s", year)
            return sessions
        except Exception as err:
            self._index_status = INDEX_STATUS_ERROR
            self._index_error = str(err)
            if year_changed:
                self._available_sessions = []
                self._selected_session = None
                self._loaded_index = None
                self._state = ReplayState.IDLE
            self._notify_listeners()
            _LOGGER.warning("Error fetching session index for %s: %s", year, err)
            return sessions

        _LOGGER.info("Fetching replay sessions from year %s", year)

        # Parse meetings and sessions
        meetings = data.get("Meetings", [])
        if isinstance(meetings, dict):
            meetings = list(meetings.values())

        for meeting in meetings:
            if not isinstance(meeting, dict):
                continue
            meeting_key = meeting.get("Key")
            meeting_name = meeting.get("Name") or meeting.get("OfficialName", "Unknown")

            meeting_sessions = meeting.get("Sessions", [])
            if isinstance(meeting_sessions, dict):
                meeting_sessions = list(meeting_sessions.values())

            for sess in meeting_sessions:
                if not isinstance(sess, dict):
                    continue
                session_key = sess.get("Key")
                session_name = sess.get("Name", "Session")
                session_type = sess.get("Type", "Unknown")
                path = sess.get("Path", "").strip("/")

                start_str = sess.get("StartDate")
                end_str = sess.get("EndDate")
                gmt_offset = sess.get("GmtOffset")

                start_utc = self._parse_datetime(start_str, gmt_offset)
                end_utc = self._parse_datetime(end_str, gmt_offset)

                if start_utc and path:
                    try:
                        session = ReplaySession(
                            year=year,
                            meeting_key=meeting_key,
                            meeting_name=meeting_name,
                            session_key=session_key,
                            session_name=session_name,
                            session_type=session_type,
                            path=path,
                            start_utc=start_utc,
                            end_utc=end_utc or start_utc,
                        )
                    except ValueError:
                        _LOGGER.debug(
                            "Skipping replay session with invalid identifiers"
                        )
                        continue
                    sessions.append(session)

        # Filter to only past sessions (skip availability validation at fetch time
        # to avoid slow HEAD requests blocking the list - validate on demand when loading)
        now = dt_util.utcnow()
        past_sessions = [s for s in sessions if s.end_utc < now]
        past_sessions.sort(key=lambda s: s.start_utc, reverse=True)

        # Mark all as available initially - will be validated when loading
        for s in past_sessions:
            s.available = True

        self._available_sessions = past_sessions[:MAX_SESSIONS_TO_SHOW]
        self._index_status = INDEX_STATUS_OK
        self._notify_listeners()
        _LOGGER.info(
            "Fetched %d available replay sessions for %s",
            len(self._available_sessions),
            year,
        )
        return self._available_sessions

    async def async_set_year(self, year: int) -> None:
        """Set the selected year and refresh the session list."""
        await self._await_cache_publication()
        if year == self._selected_year:
            await self.async_fetch_sessions(year)
            return

        self._selected_year = year
        self._selected_session = None
        self._loaded_index = None
        self._state = ReplayState.IDLE
        self._download_progress = 0.0
        self._download_error = None
        self._download_error_code = None
        self._index_status = None
        self._index_error = None
        self._notify_listeners()
        await self.async_fetch_sessions(year)

    async def async_select_session(self, session_id: str) -> None:
        """Select a session for loading."""
        await self._await_cache_publication()
        session = next(
            (s for s in self._available_sessions if s.unique_id == session_id), None
        )
        if not session:
            raise ValueError(f"Session {session_id} not found")

        self._selected_session = session
        self._state = ReplayState.SELECTED
        self._loaded_index = None
        self._download_error = None
        self._download_error_code = None
        self._notify_listeners()
        _LOGGER.info("Selected replay session: %s", session.label)

    async def async_load_session(self) -> None:
        """Download and index the selected session."""
        await self._await_cache_publication()
        if not self._selected_session:
            raise RuntimeError("No session selected")

        session = self._selected_session
        self._load_generation += 1
        generation = self._load_generation

        def load_is_current() -> bool:
            return (
                generation == self._load_generation
                and session is self._selected_session
                and self._state == ReplayState.LOADING
            )

        self._state = ReplayState.LOADING
        self._loaded_index = None
        self._download_progress = 0.0
        self._download_error = None
        self._download_error_code = None
        self._notify_listeners()

        try:
            index = await self._download_and_index_session(session)
            if not load_is_current():
                return
            self._loaded_index = index
            self._state = ReplayState.READY
            _LOGGER.info(
                "Session loaded: %d frames, starts at %dms",
                index.total_frames,
                index.session_started_at_ms,
            )
        except asyncio.CancelledError:
            if load_is_current():
                self._state = ReplayState.SELECTED
            raise
        except Exception as err:
            if not load_is_current():
                return
            _LOGGER.error("Failed to load session: %s", err)
            self._download_error = str(err)
            self._download_error_code = getattr(err, "code", None)
            self._state = ReplayState.SELECTED
        finally:
            self._notify_listeners()

    async def async_unload(self) -> None:
        """Return to idle while retaining the bounded persistent LRU cache."""
        await self._await_cache_publication()
        if self._fetch_task and not self._fetch_task.done():
            self._fetch_task.cancel()
            with suppress(asyncio.CancelledError):
                await self._fetch_task
        self._fetch_task = None
        self._state = ReplayState.IDLE
        self._selected_session = None
        self._loaded_index = None
        self._download_progress = 0.0
        self._download_error = None
        self._download_error_code = None
        await self._prune_cache()
        self._notify_listeners()

    async def _delete_session_cache(self, session_id: str) -> None:
        """Delete cached data for a specific session."""
        session_dir = self._safe_session_cache_dir(session_id)
        if session_dir is None:
            _LOGGER.warning("Refusing to delete replay cache outside cache directory")
            return
        if session_dir.exists():
            try:
                await self._hass.async_add_executor_job(shutil.rmtree, session_dir)
                _LOGGER.info("Deleted replay cache for session %s", session_id)
            except Exception as err:
                _LOGGER.warning(
                    "Failed to delete replay cache for %s: %s", session_id, err
                )

    def get_loaded_index(self) -> ReplayIndex | None:
        """Return the loaded replay index for the transport."""
        return self._loaded_index

    def add_listener(self, callback: Callable[[dict], None]) -> Callable[[], None]:
        """Subscribe to state changes. Returns unsubscribe function."""
        self._listeners.append(callback)
        # Immediately notify with current state
        with suppress(Exception):
            callback(self._get_snapshot())

        def _unsub():
            if callback in self._listeners:
                self._listeners.remove(callback)

        return _unsub

    def _notify_listeners(self) -> None:
        """Notify all listeners of state change."""
        snapshot = self._get_snapshot()
        for listener in list(self._listeners):
            with suppress(Exception):
                listener(snapshot)

    def _get_snapshot(self) -> dict:
        """Get current state snapshot."""
        selected = self._selected_session
        return {
            "state": self._state.value,
            "selected_session": selected.label if selected else None,
            "selected_session_id": selected.unique_id if selected else None,
            "selected_session_year": selected.year if selected else None,
            "selected_meeting_key": selected.meeting_key if selected else None,
            "selected_session_key": selected.session_key if selected else None,
            "download_progress": self._download_progress,
            "download_error": self._download_error,
            "download_error_code": getattr(self, "_download_error_code", None),
            "archive_identity": (
                deepcopy(self._loaded_index.archive_identity)
                if getattr(self, "_loaded_index", None) is not None
                else None
            ),
            "stream_parse_counts": deepcopy(getattr(self, "_stream_parse_counts", {})),
            "sessions_count": len(self._available_sessions),
            "selected_year": self._selected_year,
            "index_year": self._index_year,
            "index_status": self._index_status,
            "index_error": self._index_error,
        }

    @staticmethod
    def _index_from_cache(
        session: ReplaySession, data: dict, frames_file: Path, index_file: Path
    ) -> ReplayIndex:
        """Read the same validated index contract after download or local upgrade."""
        return ReplayIndex(
            session_id=session.unique_id,
            total_frames=data["total_frames"],
            duration_ms=data["duration_ms"],
            session_started_at_ms=data["session_started_at_ms"],
            formation_started_at_ms=data.get("formation_started_at_ms"),
            formation_start_utc=_parse_optional_utc(data.get("formation_start_utc")),
            frames_file=frames_file,
            index_file=index_file,
            initial_state=data.get("initial_state"),
            formation_initial_state=data.get("formation_initial_state"),
            seek_index=data.get("seek_index"),
            seek_checkpoints=data.get("seek_checkpoints"),
            lap_start_ms=_parse_replay_marker_map(data.get("lap_start_ms")),
            qualifying_part_start_ms=_parse_replay_marker_map(
                data.get("qualifying_part_start_ms")
            ),
            archive_identity=data.get("archive_identity"),
            race_start_utc=_scheduled_race_start(session),
        )

    def _write_replay_index_atomic(self, index_file: Path, data: dict) -> None:
        """Publish metadata only after a complete write on the same filesystem."""
        with tempfile.TemporaryDirectory(
            prefix=".index-", dir=index_file.parent
        ) as tmp:
            pending = Path(tmp) / "index.json"
            self._write_json_file(pending, data)
            pending.replace(index_file)

    async def _await_cache_publication(self) -> None:
        """A selection change waits for an already-started atomic index switch."""
        if self._cache_publication is not None:
            with suppress(Exception):
                await asyncio.shield(self._cache_publication)

    async def _publish_cache(
        self, is_current: Callable[[], bool], callback: Callable, *args: Any
    ) -> None:
        """Serialize publication with selection changes without blocking the loop."""
        await self._await_cache_publication()
        if not is_current():
            raise ReplayArchiveError(
                "load_superseded", "Replay session load was superseded"
            )
        publication = self._hass.async_add_executor_job(callback, *args)
        self._cache_publication = publication
        try:
            await asyncio.shield(publication)
        except asyncio.CancelledError:
            # An executor cannot be cancelled mid-rename. Join before the caller
            # removes its staging directory; later selections await the same job.
            with suppress(Exception):
                await asyncio.shield(publication)
            raise
        finally:
            if self._cache_publication is publication:
                self._cache_publication = None

    @staticmethod
    def _commit_replay_cache_sync(
        pending_dir: Path, frames_file: Path, index_file: Path, old_frames: Path
    ) -> None:
        """The atomic index switch selects an already complete generation of frames."""
        (pending_dir / "frames.jsonl").replace(frames_file)
        try:
            (pending_dir / "index.json").replace(index_file)
        except BaseException:
            frames_file.unlink(missing_ok=True)
            raise
        if old_frames != frames_file:
            with suppress(OSError):
                old_frames.unlink(missing_ok=True)

    async def _download_and_index_session(self, session: ReplaySession) -> ReplayIndex:
        """Validate or stage an archive, then publish its complete index atomically."""
        generation = self._load_generation
        managed_load = (
            self._selected_session is session and self._state == ReplayState.LOADING
        )

        def is_current() -> bool:
            return not managed_load or (
                self._load_generation == generation
                and self._selected_session is session
                and self._state == ReplayState.LOADING
            )

        def check_current() -> None:
            if not is_current():
                raise ReplayArchiveError(
                    "load_superseded", "Replay session load was superseded"
                )

        session_dir = self._safe_session_cache_dir(session.unique_id)
        if session_dir is None:
            raise RuntimeError("Invalid replay session cache identifier")
        await self._hass.async_add_executor_job(
            partial(session_dir.mkdir, parents=True, exist_ok=True)
        )
        frames_file = session_dir / "frames.jsonl"
        index_file = session_dir / "index.json"
        normalization_incompatible = False
        if await self._hass.async_add_executor_job(index_file.exists):
            try:
                data = await self._hass.async_add_executor_job(
                    self._read_json_file, index_file
                )
                filename = data.get("frames_file", "frames.jsonl")
                if (
                    not isinstance(filename, str)
                    or Path(filename).name != filename
                    or not filename.startswith("frames")
                    or not filename.endswith(".jsonl")
                ):
                    raise ValueError("Invalid cached replay frames filename")
                frames_file = session_dir / filename
                if await self._hass.async_add_executor_job(frames_file.is_symlink):
                    raise ValueError("Invalid cached replay frames symlink")
                normalization_incompatible = (
                    data.get("normalization_version") != NORMALIZATION_VERSION
                )
                if (
                    not normalization_incompatible
                    and data.get("session_id") == session.unique_id
                    and await self._hass.async_add_executor_job(frames_file.exists)
                ):
                    cached_version = data.get("cache_version", 1)
                    identity = data.get("archive_identity")
                    identity_current = (
                        data.get("identity_version") == ARCHIVE_IDENTITY_VERSION
                        and isinstance(identity, dict)
                        and identity.get("status") in {"matched", "missing"}
                        and identity.get("session_id") == session.unique_id
                        and all(
                            identity.get(key) is None
                            or _parse_replay_int(identity[key]) == getattr(session, key)
                            for key in ("session_key", "meeting_key")
                        )
                        and (
                            identity.get("status") == "missing"
                            or all(
                                identity.get(key) is not None
                                for key in ("session_key", "meeting_key")
                            )
                        )
                    )
                    # Older indexes retained only the last SessionData delta.
                    # Compatible frames already contain the missing clock evidence.
                    missing_clock_history = not data.get("session_clock_history") and (
                        bool(data.get("seek_checkpoints"))
                        or "SessionData" in (data.get("streams") or ())
                        or "SessionData" in (data.get("initial_state") or {})
                    )
                    if (
                        cached_version != CACHE_VERSION
                        or not identity_current
                        or missing_clock_history
                    ):
                        scan = await self._hass.async_add_executor_job(
                            self._scan_merged_frames_sync,
                            frames_file,
                            _parse_optional_utc(data.get("formation_start_utc")),
                            session,
                        )
                        data.update(scan)
                        data.update(
                            cache_version=CACHE_VERSION,
                            identity_version=ARCHIVE_IDENTITY_VERSION,
                        )
                        await self._publish_cache(
                            is_current,
                            self._write_replay_index_atomic,
                            index_file,
                            data,
                        )
                    check_current()
                    index = self._index_from_cache(
                        session, data, frames_file, index_file
                    )
                    self._stream_parse_counts = deepcopy(
                        data.get("stream_parse_counts", {})
                    )
                    await self._hass.async_add_executor_job(index_file.touch)
                    await self._prune_cache(session.unique_id)
                    return index
            except ReplayArchiveError:
                raise
            except (OSError, ValueError, KeyError, TypeError) as err:
                _LOGGER.warning("Failed to load cached index, re-downloading: %s", err)

        pending_dir = Path(
            await self._hass.async_add_executor_job(
                partial(tempfile.mkdtemp, prefix=".build-", dir=session_dir)
            )
        )
        self._stream_parse_counts = {}
        semaphore = asyncio.Semaphore(3)

        async def download_stream(stream: str) -> tuple[str, Path, int]:
            async with semaphore:
                destination = pending_dir / f"{stream.replace('.', '_')}.jsonl"
                count = await self._download_stream_to_file(
                    f"{STATIC_BASE}/{session.path}/{stream}.jsonStream",
                    stream,
                    destination,
                )
                return stream, destination, count

        tasks = [
            asyncio.create_task(download_stream(stream))
            for stream in self._download_streams
        ]
        downloaded: dict[str, Path] = {}
        try:
            try:
                for completed, task in enumerate(asyncio.as_completed(tasks), start=1):
                    stream, destination, count = await task
                    check_current()
                    if count:
                        downloaded[stream] = destination
                    self._download_progress = completed / max(1, len(tasks)) * 0.85
                    self._notify_listeners()
            finally:
                for task in tasks:
                    if not task.done():
                        task.cancel()
                if tasks:
                    await asyncio.gather(*tasks, return_exceptions=True)
            if not downloaded:
                if normalization_incompatible:
                    raise ReplayArchiveError(
                        "cache_normalization_incompatible",
                        "Cached replay uses an incompatible timestamp parser and cannot be played; retry downloading the session when archive data is available",
                    )
                raise RuntimeError(
                    "No frames downloaded - session data may not be available yet"
                )
            formation_start_utc = None
            if "TeamRadio" in downloaded:
                rejected, accepted = await self._hass.async_add_executor_job(
                    self._align_team_radio_stream_sync, downloaded, session
                )
                counts = self._stream_parse_counts.get("TeamRadio")
                if counts is not None:
                    counts["accepted"] -= rejected
                    counts["invalid"] += rejected
                if not accepted:
                    downloaded.pop("TeamRadio")
                if rejected:
                    _LOGGER.debug(
                        "Skipped %d radio rows without a reliable replay timestamp",
                        rejected,
                    )
            if self._is_race_or_sprint_session(session):
                formation_start_utc = await self._find_formation_start_utc(session)
            staged_frames = pending_dir / "frames.jsonl"
            # Completion order is nondeterministic; equal timestamps use the fixed
            # subscription order, preserving each stream's original line order.
            await self._hass.async_add_executor_job(
                self._merge_stream_files_sync,
                [
                    downloaded[stream]
                    for stream in self._download_streams
                    if stream in downloaded
                ],
                staged_frames,
            )
            scan = await self._hass.async_add_executor_job(
                self._scan_merged_frames_sync,
                staged_frames,
                formation_start_utc,
                session,
            )
            check_current()
            self._download_progress = 0.95
            self._notify_listeners()
            published_frames = session_dir / f"frames{pending_dir.name}.jsonl"
            data = {
                **scan,
                "cache_version": CACHE_VERSION,
                "normalization_version": NORMALIZATION_VERSION,
                "identity_version": ARCHIVE_IDENTITY_VERSION,
                "session_id": session.unique_id,
                "frames_file": published_frames.name,
                "formation_start_utc": formation_start_utc.isoformat()
                if formation_start_utc
                else None,
                "streams": list(downloaded),
                "stream_parse_counts": deepcopy(self._stream_parse_counts),
                "created_at": dt_util.utcnow().isoformat(),
            }
            await self._hass.async_add_executor_job(
                self._write_json_file, pending_dir / "index.json", data
            )
            await self._publish_cache(
                is_current,
                self._commit_replay_cache_sync,
                pending_dir,
                published_frames,
                index_file,
                frames_file,
            )
        finally:
            await self._hass.async_add_executor_job(shutil.rmtree, pending_dir, True)
        self._download_progress = 1.0
        self._notify_listeners()
        await self._prune_cache(session.unique_id)
        return self._index_from_cache(session, data, published_frames, index_file)

    async def _download_stream_to_file(
        self,
        url: str,
        stream_name: str,
        destination: Path,
    ) -> int:
        """Incrementally parse one response into a bounded per-stream file."""
        partial = destination.with_suffix(destination.suffix + ".part")
        await self._hass.async_add_executor_job(self._unlink_if_exists, partial)
        count = 0
        attempted = 0
        batch: list[bytes] = []
        batch_bytes = 0

        async def _flush_batch() -> None:
            nonlocal batch, batch_bytes, count, attempted
            if not batch:
                return
            pending = batch
            attempted += sum(bool(line.strip()) for line in pending)
            batch = []
            batch_bytes = 0
            count += await self._hass.async_add_executor_job(
                self._normalize_and_append_replay_stream_batch,
                partial,
                pending,
                stream_name,
                url,
            )

        try:
            async with asyncio.timeout(300):
                async with self._http.get(url) as resp:
                    if resp.status == 404:
                        return 0
                    if resp.status != 200:
                        _LOGGER.debug("Stream %s returned %s", stream_name, resp.status)
                        return 0

                    content = getattr(resp, "content", None)
                    readline = getattr(content, "readline", None)
                    if callable(readline):
                        while raw_line := await readline():
                            batch.append(raw_line)
                            batch_bytes += len(raw_line)
                            if (
                                len(batch) >= REPLAY_STREAM_BATCH_LINES
                                or batch_bytes >= REPLAY_STREAM_BATCH_BYTES
                            ):
                                await _flush_batch()
                    else:
                        # Compatibility for small mocked responses. Production
                        # aiohttp responses always take the streaming branch.
                        text = await resp.text()
                        for line in text.splitlines():
                            raw_line = line.encode()
                            batch.append(raw_line)
                            batch_bytes += len(raw_line)
                            if (
                                len(batch) >= REPLAY_STREAM_BATCH_LINES
                                or batch_bytes >= REPLAY_STREAM_BATCH_BYTES
                            ):
                                await _flush_batch()
            await _flush_batch()
            self._stream_parse_counts[stream_name] = {
                "accepted": count,
                "invalid": attempted - count,
            }
            if attempted > count:
                _LOGGER.debug(
                    "Skipped %d invalid replay lines from %s (timestamp or payload format)",
                    attempted - count,
                    stream_name,
                )
            if count:
                await self._hass.async_add_executor_job(partial.replace, destination)
            else:
                await self._hass.async_add_executor_job(self._unlink_if_exists, partial)
        except TimeoutError:
            _LOGGER.debug("Timeout downloading %s", stream_name)
            await self._hass.async_add_executor_job(self._unlink_if_exists, partial)
            return 0
        except Exception as err:
            _LOGGER.debug("Error downloading %s: %s", stream_name, err)
            await self._hass.async_add_executor_job(self._unlink_if_exists, partial)
            return 0
        return count

    def _normalize_replay_stream_line(
        self,
        raw_line: bytes,
        stream_name: str,
        url: str,
    ) -> str | None:
        if len(raw_line) > 16 * 1024 * 1024:
            return None
        try:
            line = raw_line.decode("utf-8-sig").strip()
        except UnicodeDecodeError:
            return None
        if not line:
            return None
        try:
            if stream_name == TRACK_MAP_POSITION_STREAM:
                timestamp_str, payload_line = self._split_position_z_line(line)
                timestamp_ms = self._parse_timestamp_to_ms(timestamp_str)
                if timestamp_ms is None:
                    return None
                positions = parse_position_z_line(payload_line)
                if not positions:
                    return None
                payload: Any = track_map_positions_to_payload(positions)
            else:
                json_start = line.find("{")
                if json_start == -1:
                    return None
                timestamp_ms = self._parse_timestamp_to_ms(line[:json_start].strip())
                if timestamp_ms is None:
                    return None
                payload = json.loads(line[json_start:])
                if stream_name == "TeamRadio" and isinstance(payload, dict):
                    payload = dict(payload)
                    payload["_static_root"] = url.rstrip("/").rsplit("/", 1)[0]
        except (json.JSONDecodeError, TypeError, ValueError):
            return None
        return json.dumps(
            {"t": timestamp_ms, "s": stream_name, "p": payload},
            separators=(",", ":"),
        )

    def _normalize_and_append_replay_stream_batch(
        self,
        path: Path,
        raw_lines: list[bytes],
        stream_name: str,
        url: str,
    ) -> int:
        normalized_lines = [
            normalized
            for raw_line in raw_lines
            if (
                normalized := self._normalize_replay_stream_line(
                    raw_line,
                    stream_name,
                    url,
                )
            )
            is not None
        ]
        if normalized_lines:
            self._append_lines_file(path, normalized_lines)
        return len(normalized_lines)

    @staticmethod
    def _unlink_if_exists(path: Path) -> None:
        with suppress(FileNotFoundError):
            path.unlink()

    def _radio_clock_sync(
        self, downloaded: dict[str, Path], session: ReplaySession
    ) -> tuple[datetime | None, int]:
        """Return the agreed clock origin and last safe radio timestamp."""
        origins: list[datetime] = []
        dated_starts: dict[int, datetime] = {}
        clocks: list[datetime] = []
        for stream in ("SessionData", "ExtrapolatedClock"):
            if (path := downloaded.get(stream)) is None:
                continue
            samples = 0
            with path.open(encoding="utf-8") as handle:
                for line in handle:
                    frame = json.loads(line)
                    if frame["t"] <= 0:
                        continue  # Initial snapshots can contain older events.
                    payload = frame["p"]
                    if not isinstance(payload, dict):
                        continue
                    entries = (
                        payload.get("StatusSeries", {})
                        if stream == "SessionData"
                        else [payload]
                    )
                    if isinstance(entries, dict):
                        entries = entries.values()
                    elif not isinstance(entries, list):
                        continue
                    candidates = set()
                    inherited = set()
                    for entry in entries:
                        value = entry.get("Utc") if isinstance(entry, dict) else None
                        utc = self._parse_utc(value) if isinstance(value, str) else None
                        if utc is None:
                            continue
                        utc = utc.replace(microsecond=utc.microsecond // 1000 * 1000)
                        try:
                            candidate = utc - timedelta(milliseconds=frame["t"])
                        except OverflowError:
                            continue
                        if abs(candidate - session.start_utc) <= _RADIO_CLOCK_WINDOW:
                            candidates.add(candidate)
                        elif (
                            frame["t"] >= _DAY_MS
                            and abs(utc - session.start_utc) <= _RADIO_CLOCK_WINDOW
                            and not race_start_is_stale(utc, session.start_utc)
                            and (
                                stream == "ExtrapolatedClock"
                                or entry.get("SessionStatus") == "Started"
                            )
                        ):
                            inherited.add(candidate)
                    if len(candidates) == 1:
                        # A snapshot contributes at most one vote, never its size.
                        origins.append(candidates.pop())
                        samples += 1
                        if samples >= 128:
                            break
                    elif not candidates and len(inherited) == 1:
                        if stream == "SessionData":
                            if len(dated_starts) < 128:
                                dated_starts[frame["t"]] = inherited.pop()
                        elif len(clocks) < 128:
                            clocks.append(inherited.pop())
        # An inherited clock must never displace ordinary clock evidence.
        if not origins and dated_starts and clocks:
            origins = [*dated_starts.values(), *clocks]
        # Millisecond truncation can put otherwise matching clocks 1 ms apart.
        origins.sort()
        first = 0
        best: list[datetime] = []
        for last, origin in enumerate(origins):
            while origin - origins[first] > timedelta(milliseconds=2):
                first += 1
            if last - first + 1 > len(best):
                best = origins[first : last + 1]
        if len(best) < 2 or len(best) * 2 <= len(origins):
            return None, _DAY_MS - 1
        origin = best[len(best) // 2]
        if abs(origin - session.start_utc) <= _RADIO_CLOCK_WINDOW:
            return origin, _DAY_MS - 1

        # A previous day's origin is valid only when both clocks agree and
        # SessionStatus confirms the dated start at that exact elapsed time.
        status = downloaded.get("SessionStatus")
        if status is not None and set(clocks).intersection(best):
            confirmed = False
            last_ms = 0
            with status.open(encoding="utf-8") as handle:
                for line in handle:
                    frame = json.loads(line)
                    if not isinstance(frame["p"], dict):
                        continue
                    if (
                        frame["p"].get("Status") == "Started"
                        and dated_starts.get(frame["t"]) in best
                    ):
                        confirmed = True
                    last_ms = max(last_ms, frame["t"])
            if confirmed:
                return origin, last_ms
        return None, _DAY_MS - 1

    def _align_team_radio_stream_sync(
        self, downloaded: dict[str, Path], session: ReplaySession
    ) -> tuple[int, int]:
        """Align each capture UTC before merge/indexing; keep sorting bounded."""
        path = downloaded["TeamRadio"]
        origin, last_ms = self._radio_clock_sync(downloaded, session)
        rejected = 0
        accepted = 0

        def rows() -> Iterable[dict[str, Any]]:
            nonlocal rejected, accepted
            with path.open(encoding="utf-8") as handle:
                for line in handle:
                    frame = json.loads(line)
                    payload = frame["p"]
                    if not isinstance(payload, dict):
                        rejected += 1
                        continue
                    captures = payload.get(
                        "Captures",
                        payload
                        if any(
                            key in payload for key in ("Utc", "Path", "RacingNumber")
                        )
                        else [],
                    )
                    if isinstance(captures, dict):
                        captures = (
                            [captures]
                            if any(
                                key in captures
                                for key in ("Utc", "Path", "RacingNumber")
                            )
                            else captures.values()
                        )
                    elif not isinstance(captures, list):
                        rejected += 1
                        continue
                    kept = False
                    for capture in captures:
                        if not isinstance(capture, dict):
                            continue
                        value = capture.get("Utc")
                        utc = self._parse_utc(value) if isinstance(value, str) else None
                        if last_ms >= _DAY_MS and (
                            utc is None
                            or race_start_is_stale(utc, session.start_utc)
                            or abs(utc - session.start_utc) > _RADIO_CLOCK_WINDOW
                        ):
                            continue
                        if origin is not None and utc is not None:
                            timestamp = (utc - origin) // timedelta(milliseconds=1)
                        else:
                            timestamp = frame["t"]
                        if not 0 <= timestamp <= last_ms:
                            continue
                        kept = True
                        yield {
                            "t": timestamp,
                            "s": "TeamRadio",
                            "p": {**payload, "Captures": [capture]},
                        }
                    if not kept:
                        rejected += 1
                    else:
                        accepted += 1

        self._sort_replay_stream_sync(rows(), path)
        return rejected, accepted

    def _sort_replay_stream_sync(
        self, rows: Iterable[dict[str, Any]], output: Path
    ) -> None:
        """Sort bounded chunks with at most logarithmically many merge runs."""
        with tempfile.TemporaryDirectory(dir=output.parent) as directory:
            runs: dict[int, Path] = {}
            batch: list[tuple[int, str]] = []
            batch_bytes = 0
            sequence = 0

            def flush() -> None:
                nonlocal sequence, batch_bytes
                if not batch:
                    return
                run = Path(directory) / str(sequence)
                sequence += 1
                batch.sort(key=lambda item: item[0])
                self._append_lines_file(run, [line for _, line in batch])
                batch.clear()
                batch_bytes = 0
                level = 0
                while level in runs:
                    previous = runs.pop(level)
                    merged = Path(directory) / str(sequence)
                    sequence += 1
                    self._merge_stream_files_sync([previous, run], merged)
                    previous.unlink()
                    run.unlink()
                    run = merged
                    level += 1
                runs[level] = run

            for row in rows:
                line = json.dumps(row, separators=(",", ":"))
                batch.append((row["t"], line))
                batch_bytes += len(line)
                if (
                    len(batch) >= REPLAY_STREAM_BATCH_LINES
                    or batch_bytes >= REPLAY_STREAM_BATCH_BYTES
                ):
                    flush()
            flush()
            self._merge_stream_files_sync(
                [runs[level] for level in sorted(runs, reverse=True)], output
            )

    @staticmethod
    def _append_lines_file(path: Path, lines: list[str]) -> None:
        with open(path, "a", encoding="utf-8") as file_handle:
            for line in lines:
                file_handle.write(line)
                file_handle.write("\n")

    @staticmethod
    def _merge_stream_files_sync(stream_files: list[Path], output: Path) -> int:
        """Heap-merge already sorted per-stream files without loading them."""
        handles: list[Any] = []
        heap: list[tuple[int, int, str]] = []
        merged = 0
        partial = output.with_suffix(output.suffix + ".part")
        with suppress(FileNotFoundError):
            partial.unlink()
        try:
            for path in stream_files:
                handle = open(path, encoding="utf-8")
                handles.append(handle)
                line = handle.readline()
                if not line:
                    continue
                try:
                    timestamp_ms = int(json.loads(line)["t"])
                except (json.JSONDecodeError, KeyError, TypeError, ValueError):
                    continue
                heapq.heappush(heap, (timestamp_ms, len(handles) - 1, line))

            with open(partial, "w", encoding="utf-8") as target:
                while heap:
                    _timestamp, handle_index, line = heapq.heappop(heap)
                    target.write(line.rstrip("\n"))
                    target.write("\n")
                    merged += 1
                    next_line = handles[handle_index].readline()
                    if not next_line:
                        continue
                    try:
                        next_timestamp = int(json.loads(next_line)["t"])
                    except (json.JSONDecodeError, KeyError, TypeError, ValueError):
                        continue
                    heapq.heappush(
                        heap,
                        (next_timestamp, handle_index, next_line),
                    )
            partial.replace(output)
        finally:
            for handle in handles:
                handle.close()
            with suppress(FileNotFoundError):
                partial.unlink()
        return merged

    def _latest_dated_start(self, session_data: dict) -> datetime | None:
        """Get start evidence from the status delta or full snapshot at this offset."""
        rows = session_data.get("StatusSeries")
        if isinstance(rows, dict):
            rows = rows.values()
        elif not isinstance(rows, list):
            return None
        starts = []
        for row in rows:
            if isinstance(row, dict) and row.get("SessionStatus") == "Started":
                value = row.get("Utc")
                utc = self._parse_utc(value) if isinstance(value, str) else None
                if utc is not None:
                    starts.append(utc)
        return max(starts, default=None)

    def _scan_merged_frames_sync(
        self,
        frames_file: Path,
        formation_start_utc: datetime | None,
        expected_session: ReplaySession | None = None,
    ) -> dict[str, Any]:
        """Build indices and snapshots in one bounded sequential file pass."""
        seek_index: list[dict[str, int]] = [{"t": 0, "offset": 0}]
        next_seek_ms = SEEK_INDEX_INTERVAL_MS
        next_state_ms = SEEK_STATE_CHECKPOINT_INTERVAL_MS
        checkpoints: list[dict[str, Any]] = []
        accumulator = self._new_seek_checkpoint_accumulator()
        initial_state: dict[str, Any] | None = None
        formation_initial_state: dict[str, Any] | None = None
        first_payloads: dict[str, Any] = {}
        session_started_at_ms = 0
        formation_started_at_ms: int | None = None
        formation_best_delta: float | None = None
        total_frames = 0
        duration_ms = 0
        offset = 0
        current_group_ms: int | None = None
        group: list[ReplayFrame] = []
        lap_start_ms: dict[int, int] = {}
        qualifying_part_start_ms: dict[int, int] = {}
        current_qualifying_part: int | None = None
        race_start_utc = _scheduled_race_start(expected_session)
        identity: dict[str, Any] = {
            "status": "missing",
            "session_id": expected_session.unique_id if expected_session else None,
            "session_key": None,
            "meeting_key": None,
            "start_time_offset_seconds": None,
        }
        session_dates: dict[str, Any] = {}

        def observe_identity(frame: ReplayFrame) -> None:
            if frame.stream != "SessionInfo" or not isinstance(frame.payload, dict):
                return
            payload = frame.payload
            for key in ("StartDate", "GmtOffset"):
                if key in payload:
                    session_dates[key] = payload[key]
            if expected_session is not None and isinstance(
                session_dates.get("StartDate"), str
            ):
                observed_start = self._parse_datetime(
                    session_dates["StartDate"], session_dates.get("GmtOffset")
                )
                if observed_start is not None:
                    identity["start_time_offset_seconds"] = (
                        observed_start - expected_session.start_utc
                    ).total_seconds()
            meeting = payload.get("Meeting")
            candidates = (
                ("session_key", payload.get("Key")),
                ("session_key", payload.get("SessionKey")),
                ("meeting_key", payload.get("MeetingKey")),
                (
                    "meeting_key",
                    meeting.get("Key") if isinstance(meeting, dict) else None,
                ),
            )
            for key, raw_value in candidates:
                value = _parse_replay_int(raw_value)
                if value is None:
                    continue
                expected = getattr(expected_session, key) if expected_session else None
                if (expected is not None and value != expected) or (
                    identity[key] is not None and value != identity[key]
                ):
                    raise ReplayArchiveError(
                        "archive_identity_conflict",
                        "Replay archive session identity conflicts with the selected session; choose another session or retry after the archive is corrected",
                    )
                identity[key] = value
            if (
                expected_session is not None
                and identity["session_key"] is not None
                and (
                    expected_session.meeting_key is None
                    or identity["meeting_key"] is not None
                )
            ):
                identity["status"] = "matched"

        def _flush_group() -> None:
            nonlocal initial_state
            nonlocal session_started_at_ms
            nonlocal formation_initial_state
            nonlocal formation_started_at_ms
            nonlocal formation_best_delta
            nonlocal next_state_ms
            nonlocal current_qualifying_part
            if not group:
                return
            group_ms = group[0].timestamp_ms
            started_here = False
            group.sort(key=_replay_frame_order)
            latest_started_utc = None

            # SessionData can announce a qualifying segment in the same timestamp
            # group as SessionStatus. Read it first so the start marker is exact.
            for frame in group:
                if frame.stream != "SessionData" or not isinstance(frame.payload, dict):
                    continue
                if race_start_utc is not None and initial_state is None:
                    dated = self._latest_dated_start(frame.payload)
                    if dated is not None and (
                        latest_started_utc is None or dated > latest_started_utc
                    ):
                        latest_started_utc = dated
                series = frame.payload.get("Series")
                if isinstance(series, dict):
                    entries = series.values()
                elif isinstance(series, list):
                    entries = series
                else:
                    entries = ()
                for entry in entries:
                    if not isinstance(entry, dict):
                        continue
                    part = _parse_replay_int(entry.get("QualifyingPart"))
                    if part is not None and 1 <= part <= 3:
                        current_qualifying_part = part

            for frame in group:
                if (
                    frame.stream not in _NO_FUTURE_INITIAL_DATA
                    and frame.stream not in first_payloads
                ):
                    first_payloads[frame.stream] = (
                        _without_future_grid(frame.payload)
                        if frame.stream == "TimingAppData"
                        else deepcopy(frame.payload)
                    )
                self._accumulate_seek_checkpoint_frame(accumulator, frame)
                if (
                    frame.stream == "SessionStatus"
                    and isinstance(frame.payload, dict)
                    and frame.payload.get("Status") == "Started"
                ):
                    if initial_state is None and not (
                        race_start_utc is not None
                        and latest_started_utc is not None
                        and race_start_is_stale(latest_started_utc, race_start_utc)
                    ):
                        started_here = True
                    if current_qualifying_part is not None:
                        qualifying_part_start_ms.setdefault(
                            current_qualifying_part, group_ms
                        )
                if formation_start_utc is not None:
                    frame_utc = self._extract_frame_utc(frame.payload)
                    if frame_utc is not None:
                        delta = abs((frame_utc - formation_start_utc).total_seconds())
                        if formation_best_delta is None or delta < formation_best_delta:
                            formation_best_delta = delta
                            formation_started_at_ms = frame.timestamp_ms
                            formation_initial_state = self._seek_checkpoint_state(
                                accumulator
                            )
            if started_here and initial_state is None:
                session_started_at_ms = group_ms
                initial_state = self._seek_checkpoint_state(accumulator)
                lap_start_ms[1] = group_ms

            if initial_state is not None or started_here:
                for frame in group:
                    if frame.stream != "LapCount" or not isinstance(
                        frame.payload, dict
                    ):
                        continue
                    current_lap = _parse_replay_int(frame.payload.get("CurrentLap"))
                    if current_lap is not None and current_lap > 1:
                        lap_start_ms.setdefault(current_lap, group_ms)
            if group_ms >= next_state_ms:
                checkpoints.append(
                    {"t": group_ms, "state": self._seek_checkpoint_state(accumulator)}
                )
                while next_state_ms <= group_ms:
                    next_state_ms += SEEK_STATE_CHECKPOINT_INTERVAL_MS

        with open(frames_file, "rb") as file_handle:
            for raw_line in file_handle:
                line_offset = offset
                offset += len(raw_line)
                try:
                    frame = _decode_replay_frame(raw_line, race_start_utc)
                except (
                    UnicodeDecodeError,
                    json.JSONDecodeError,
                    KeyError,
                    TypeError,
                    ValueError,
                ):
                    continue
                observe_identity(frame)
                if frame.timestamp_ms >= next_seek_ms:
                    seek_index.append({"t": frame.timestamp_ms, "offset": line_offset})
                    while next_seek_ms <= frame.timestamp_ms:
                        next_seek_ms += SEEK_INDEX_INTERVAL_MS
                if (
                    current_group_ms is not None
                    and frame.timestamp_ms != current_group_ms
                ):
                    _flush_group()
                    group = []
                current_group_ms = frame.timestamp_ms
                group.append(frame)
                total_frames += 1
                duration_ms = max(duration_ms, frame.timestamp_ms)
            _flush_group()

        if initial_state is None:
            initial_state = {}
        for stream, payload in first_payloads.items():
            initial_state.setdefault(stream, payload)
        if (
            formation_best_delta is not None
            and formation_best_delta > FORMATION_SEARCH_WINDOW.total_seconds()
        ):
            formation_started_at_ms = None
            formation_initial_state = None
        return {
            "total_frames": total_frames,
            "session_clock_history": True,
            "duration_ms": duration_ms,
            "session_started_at_ms": session_started_at_ms,
            "formation_started_at_ms": formation_started_at_ms,
            "initial_state": initial_state,
            "formation_initial_state": formation_initial_state,
            "seek_index": seek_index,
            "seek_checkpoints": checkpoints,
            "lap_start_ms": lap_start_ms,
            "qualifying_part_start_ms": qualifying_part_start_ms,
            "archive_identity": identity,
        }

    async def _download_stream(self, url: str, stream_name: str) -> list[ReplayFrame]:
        """Download a single .jsonStream file and parse into frames."""
        frames: list[ReplayFrame] = []

        try:
            async with asyncio.timeout(60):
                async with self._http.get(url) as resp:
                    if resp.status == 404:
                        _LOGGER.debug("Stream %s not found (404)", stream_name)
                        return frames
                    if resp.status != 200:
                        _LOGGER.debug("Stream %s returned %s", stream_name, resp.status)
                        return frames
                    text = await resp.text()
        except TimeoutError:
            _LOGGER.debug("Timeout downloading %s", stream_name)
            return frames
        except Exception as err:
            _LOGGER.debug("Error downloading %s: %s", stream_name, err)
            return frames

        if stream_name == TRACK_MAP_POSITION_STREAM:
            frames = await self._hass.async_add_executor_job(
                self._parse_position_z_stream_text,
                text,
                stream_name,
            )
            _LOGGER.debug("Downloaded %d frames from %s", len(frames), stream_name)
            return frames

        # Parse jsonStream format: each line is timestamp + JSON
        static_root = url.rstrip("/").rsplit("/", 1)[0]
        invalid_timestamps = 0
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue

            # Find the JSON start
            json_start = line.find("{")
            if json_start == -1:
                continue

            timestamp_str = line[:json_start].strip()
            json_str = line[json_start:]

            skip = False
            try:
                timestamp_ms = self._parse_timestamp_to_ms(timestamp_str)
                if timestamp_ms is None:
                    invalid_timestamps += 1
                    continue
                payload = json.loads(json_str)
                if stream_name == "TeamRadio" and isinstance(payload, dict):
                    payload = dict(payload)
                    payload["_static_root"] = static_root

                frames.append(
                    ReplayFrame(
                        timestamp_ms=timestamp_ms,
                        stream=stream_name,
                        payload=payload,
                    )
                )
            except (json.JSONDecodeError, ValueError):
                skip = True
            if skip:
                continue

        if invalid_timestamps:
            _LOGGER.debug(
                "Skipped %d invalid timestamps from %s", invalid_timestamps, stream_name
            )
        _LOGGER.debug("Downloaded %d frames from %s", len(frames), stream_name)
        return frames

    def _parse_position_z_stream_text(
        self,
        text: str,
        stream_name: str,
    ) -> list[ReplayFrame]:
        """Parse Position.z jsonStream text using the track map decoder."""
        frames: list[ReplayFrame] = []
        invalid_timestamps = 0
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            timestamp_str, payload_line = self._split_position_z_line(line)
            try:
                timestamp_ms = self._parse_timestamp_to_ms(timestamp_str)
                if timestamp_ms is None:
                    invalid_timestamps += 1
                    continue
                positions = parse_position_z_line(payload_line)
            except Exception:  # noqa: BLE001
                continue
            if not positions:
                continue
            frames.append(
                ReplayFrame(
                    timestamp_ms=timestamp_ms,
                    stream=stream_name,
                    payload=track_map_positions_to_payload(positions),
                )
            )
        if invalid_timestamps:
            _LOGGER.debug(
                "Skipped %d invalid timestamps from %s", invalid_timestamps, stream_name
            )
        return frames

    @staticmethod
    def _split_position_z_line(line: str) -> tuple[str, str]:
        quote_idx = line.find('"')
        if quote_idx == -1:
            return "", line
        return line[:quote_idx].strip(), line[quote_idx:]

    def _merge_topthree_state(self, state: dict[str, Any], payload: dict) -> None:
        """Merge a TopThree payload into accumulated state.

        TopThree sends an initial full snapshot with Lines as a list,
        followed by delta updates with Lines as a dict {"0": {...}, "1": {...}}.
        This method handles both formats to build up the complete state.
        """
        if not isinstance(payload, dict):
            return

        # Handle Withheld flag
        if "Withheld" in payload:
            state["withheld"] = bool(payload.get("Withheld"))

        lines = payload.get("Lines")
        cur_lines = state.get("lines") or [None, None, None]

        # Full snapshot: Lines as list [P1, P2, P3]
        if isinstance(lines, list):
            new_lines = [None, None, None]
            for idx in range(min(3, len(lines))):
                item = lines[idx]
                new_lines[idx] = item if isinstance(item, dict) else None
            state["lines"] = new_lines
        # Delta: Lines as dict {"0": {...}, "1": {...}, "2": {...}}
        elif isinstance(lines, dict):
            for key, delta in lines.items():
                idx = None
                try:
                    idx = int(key)
                except (ValueError, TypeError):
                    idx = None
                if idx is None:
                    continue
                if idx < 0 or idx > 2:
                    continue
                if not isinstance(delta, dict):
                    continue
                base = cur_lines[idx]
                if not isinstance(base, dict):
                    base = {}
                base.update(delta)
                cur_lines[idx] = base
            state["lines"] = cur_lines

    def _merge_timingapp_state(self, state: dict[str, Any], payload: dict) -> None:
        """Accumulate TimingAppData frames while deep-merging nested stint state."""
        if not isinstance(payload, dict):
            return

        for key, value in payload.items():
            if key != "Lines":
                state[key] = value

        lines = payload.get("Lines")
        if not isinstance(lines, dict):
            return

        cur_lines = state.setdefault("Lines", {})
        for rn, line_data in lines.items():
            if not isinstance(line_data, dict):
                continue
            rn_key = str(rn)
            entry = cur_lines.setdefault(rn_key, {})
            for key, value in line_data.items():
                if key != "Stints":
                    entry[key] = value
                    continue
                if not isinstance(value, (dict, list)):
                    continue
                cur_stints = entry.setdefault("Stints", {})
                if isinstance(value, list):
                    for idx, stint in enumerate(value):
                        if not isinstance(stint, dict):
                            continue
                        stint_key = str(idx)
                        base = cur_stints.get(stint_key)
                        if not isinstance(base, dict):
                            base = {}
                        base.update(stint)
                        cur_stints[stint_key] = base
                else:
                    for idx, stint in value.items():
                        if not isinstance(stint, dict):
                            continue
                        stint_key = str(idx)
                        base = cur_stints.get(stint_key)
                        if not isinstance(base, dict):
                            base = {}
                        base.update(stint)
                        cur_stints[stint_key] = base

    @staticmethod
    def _has_timingapp_state(state: dict[str, Any]) -> bool:
        return isinstance(state, dict) and bool(state)

    @staticmethod
    def _observe_replay_sectors(
        bests: SectorBests, timing: dict[str, Any], frame: ReplayFrame
    ) -> None:
        """Accumulate confirmed splits before the replay merges raw deltas."""
        previous_part = bests.part
        interrupted = bests.interrupted
        bests.observe(frame.stream, frame.payload)
        new_part = previous_part is not None and bests.part != previous_part
        if new_part or (interrupted and not bests.interrupted):
            # Neither a previous qualifying part nor an interrupted lap can
            # seed the current splits. Confirmed bests are restored separately.
            for line in timing.get("Lines", {}).values():
                line.pop("Sectors", None)

        if frame.stream != "TimingData" or not isinstance(
            frame.payload.get("Lines"), dict
        ):
            return
        for rn, row in frame.payload["Lines"].items():
            if not isinstance(row, dict) or not isinstance(
                delta := row.get("Sectors"), dict
            ):
                continue
            line = timing.get("Lines", {}).get(rn, {})
            old = line.get("Sectors")
            if not isinstance(old, (dict, list)):
                continue
            # Preserve flags and mini-sectors. Only clear times that would
            # otherwise reappear when a checkpoint merges separate deltas.
            if (
                row.get("InPit", line.get("InPit"))
                and isinstance(delta.get("2"), dict)
                and delta["2"].get("Value") == ""
                and isinstance(row.get("LastLapTime"), dict)
            ):
                # A pit stop may clear the finish before clearing S1/S2.
                clear = (0, 1)
            elif (
                isinstance(delta.get("0"), dict)
                and delta["0"].get("Value")
                and bests.raw.get(rn, {}).get(0, {}).get("candidate")
            ):
                # Match live progress even when S1 omits the usual resets.
                clear = (1, 2)
            elif isinstance(delta.get("1"), dict) and delta["1"].get("Value"):
                # S2 can start an out-lap without a preceding S1 reset.
                slots = bests.raw.get(rn, {})
                second = slots.get(1, {}).get("candidate")
                finish = slots.get(2, {}).get("candidate")
                if (
                    not second
                    or not finish
                    or (second["lap"] or 0) <= (finish["lap"] or 0)
                ):
                    continue
                clear = (2,)
            else:
                continue
            for i in clear:
                if isinstance(old, list):
                    split = old[i] if i < len(old) else None
                else:
                    split = old.get(str(i))
                if isinstance(split, dict):
                    split.pop("Value", None)

    def _merge_timingdata_state(self, state: dict[str, Any], payload: dict) -> None:
        """Accumulate TimingData frames into a replay bootstrap snapshot."""
        if not isinstance(payload, dict):
            return

        for key, value in payload.items():
            if key != "Lines":
                state[key] = deepcopy(value)

        lines = payload.get("Lines")
        if not isinstance(lines, dict):
            return

        cur_lines = state.setdefault("Lines", {})
        for rn, line_data in lines.items():
            if not isinstance(line_data, dict):
                continue
            rn_key = str(rn)
            entry = cur_lines.setdefault(rn_key, {})
            self._deep_merge_replay_state(entry, line_data)

    def _deep_merge_replay_state(self, target: Any, delta: Any) -> Any:
        if isinstance(target, dict) and isinstance(delta, dict):
            for key, value in delta.items():
                current = target.get(key)
                if isinstance(current, dict) and isinstance(value, dict):
                    self._deep_merge_replay_state(current, value)
                elif isinstance(current, list) and isinstance(value, dict):
                    self._merge_replay_list_state(current, value)
                else:
                    target[key] = deepcopy(value)
            return target
        if isinstance(target, list) and isinstance(delta, dict):
            return self._merge_replay_list_state(target, delta)
        return deepcopy(delta)

    def _merge_replay_list_state(
        self, target: list[Any], delta: dict[str, Any]
    ) -> list[Any]:
        for key, value in delta.items():
            try:
                idx = int(key)
            except (TypeError, ValueError):
                continue
            if idx < 0:
                continue
            while len(target) <= idx:
                target.append(None)
            current = target[idx]
            if isinstance(current, dict) and isinstance(value, dict):
                self._deep_merge_replay_state(current, value)
            else:
                target[idx] = deepcopy(value)
        return target

    @staticmethod
    def _has_timingdata_state(state: dict[str, Any]) -> bool:
        return isinstance(state, dict) and (
            bool(state.get("Lines")) or state.get("SessionPart") is not None
        )

    def _merge_lap_history_state(
        self,
        state: dict[str, Any],
        last_lap_times: dict[str, str],
        payload: dict,
    ) -> None:
        """Accumulate each numbered time, including equal consecutive lap times."""
        lines = payload.get("Lines")
        if not isinstance(lines, dict):
            return

        for rn, td in lines.items():
            if not isinstance(td, dict):
                continue

            rn_key = str(rn)

            # Get or create driver entry
            driver_entry = state.setdefault(
                rn_key,
                {
                    "laps": {},
                    "last_recorded_lap": 0,
                    "grid_position": None,
                    "completed_laps": 0,
                    "_last_lap_time": None,
                },
            )

            # Track completed laps when provided
            number_of_laps: int | None = None
            if "NumberOfLaps" in td:
                try:
                    num_raw = td.get("NumberOfLaps")
                    number_of_laps = int(num_raw) if num_raw is not None else None
                except (TypeError, ValueError):
                    number_of_laps = None
                if number_of_laps is not None:
                    completed = driver_entry.get("completed_laps")
                    if not isinstance(completed, int) or number_of_laps > completed:
                        driver_entry["completed_laps"] = number_of_laps

            # Track position updates
            if "Position" in td:
                pos_raw = td.get("Position")
                pos_str = str(pos_raw).strip() if pos_raw is not None else None
                driver_entry["_current_position"] = pos_str or None
                if (
                    driver_entry.get("grid_position") is None
                    and (driver_entry.get("completed_laps") or 0) == 0
                ):
                    driver_entry["grid_position"] = driver_entry.get(
                        "_current_position"
                    )

            # Check for LastLapTime change (new lap completed)
            last_lap_value = None
            last_lap_data = td.get("LastLapTime")
            if isinstance(last_lap_data, dict):
                last_lap_value = last_lap_data.get("Value")
            elif isinstance(last_lap_data, str):
                last_lap_value = last_lap_data

            if isinstance(last_lap_value, str) and last_lap_value:
                last_lap_times[rn_key] = last_lap_value
                lap_number = number_of_laps
                if lap_number is None:
                    completed = driver_entry.get("completed_laps")
                    lap_number = completed if isinstance(completed, int) else None
                use_lap_num, _changed = record_lap_time(
                    driver_entry,
                    last_lap_value,
                    lap_number,
                    explicit_number=td.get("NumberOfLaps"),
                    snapshot=payload.get("_f1_snapshot") is True,
                )
                if use_lap_num == 1 and driver_entry.get("grid_position") is None:
                    driver_entry["grid_position"] = driver_entry.get(
                        "_current_position"
                    )

    def _merge_timingapp_lap_history_state(
        self, state: dict[str, Any], payload: dict
    ) -> None:
        """Apply raw stint lap pairs to the same history used by TimingData."""
        lines = payload.get("Lines")
        if not isinstance(lines, dict):
            return
        for rn, row in lines.items():
            if not isinstance(row, dict):
                continue
            stints = row.get("Stints")
            if isinstance(stints, list):
                items = enumerate(stints)
            elif isinstance(stints, dict):
                items = stints.items()
            else:
                continue
            ordered = sorted(
                (
                    (index, stint)
                    for raw_index, stint in items
                    if (index := _parse_replay_int(raw_index)) is not None
                    and index < MAX_TYRE_STINTS_PER_DRIVER
                    and isinstance(stint, dict)
                ),
                key=lambda item: item[0],
            )
            if not ordered:
                continue
            latest = ordered[-1][1]
            lap_time = latest.get("LapTime")
            if not isinstance(lap_time, str) or not lap_time:
                continue
            history = state.setdefault(
                str(rn),
                {
                    "laps": {},
                    "last_recorded_lap": 0,
                    "completed_laps": 0,
                    "grid_position": None,
                },
            )
            record_lap_time(
                history,
                lap_time,
                latest.get("LapNumber"),
                explicit_number=latest.get("LapNumber"),
                snapshot=payload.get("_f1_snapshot") is True,
            )

    @staticmethod
    def _has_lap_history_state(state: dict[str, Any]) -> bool:
        return isinstance(state, dict) and bool(state)

    def _merge_replay_session_info(
        self, previous: dict, payload: dict
    ) -> tuple[dict, bool]:
        """Preserve full sparse session metadata with the shared identity rules."""
        _analysis_info, changed = merge_analysis_session_info(previous, payload)
        merged = {} if changed else deepcopy(previous)
        self._deep_merge_replay_state(merged, payload)
        return merged, changed

    def _extract_grid_from_driver_race_info(
        self,
        state: dict[str, Any],
        payload: dict,
    ) -> None:
        """Extract grid positions from DriverRaceInfo Position field."""
        if not isinstance(payload, dict):
            return
        for rn, info in payload.items():
            if not isinstance(info, dict):
                continue
            pos_raw = info.get("Position")
            if pos_raw is None:
                continue
            grid_pos = None
            try:
                grid_pos = str(pos_raw).strip()
            except (TypeError, ValueError):
                grid_pos = None
            if not grid_pos:
                continue
            rn_key = str(rn)
            driver_entry = state.setdefault(
                rn_key,
                {
                    "laps": {},
                    "last_recorded_lap": 0,
                    "grid_position": None,
                    "completed_laps": 0,
                    "_last_lap_time": None,
                },
            )
            if (
                driver_entry.get("grid_position") is None
                and (driver_entry.get("completed_laps") or 0) == 0
            ):
                driver_entry["grid_position"] = grid_pos

    def _extract_grid_from_driverlist(
        self,
        state: dict[str, Any],
        payload: dict,
    ) -> None:
        """Extract grid positions from DriverList Line field (backup)."""
        if not isinstance(payload, dict):
            return
        for rn, info in payload.items():
            if not isinstance(info, dict):
                continue
            line_raw = info.get("Line")
            if line_raw is None:
                continue
            line_pos = None
            try:
                line_pos = str(int(line_raw))
            except (TypeError, ValueError):
                line_pos = None
            if line_pos is None:
                continue
            rn_key = str(rn)
            driver_entry = state.setdefault(
                rn_key,
                {
                    "laps": {},
                    "last_recorded_lap": 0,
                    "grid_position": None,
                    "completed_laps": 0,
                    "_last_lap_time": None,
                },
            )
            if (
                driver_entry.get("grid_position") is None
                and (driver_entry.get("completed_laps") or 0) == 0
            ):
                driver_entry["grid_position"] = line_pos

    def _build_initial_state(
        self, frames: list[ReplayFrame], start_ms: int
    ) -> dict[str, Any]:
        """Return the latest stream payloads at the provided timestamp."""
        skip_initial = {"PitStopSeries"}
        initial_state: dict[str, Any] = {}
        topthree_state: dict[str, Any] = {
            "lines": [None, None, None],
            "withheld": False,
        }
        timingapp_state: dict[str, Any] = {}
        timingdata_state: dict[str, Any] = {}
        sector_bests = SectorBests()
        lap_history_state: dict[str, Any] = {}
        last_lap_times: dict[str, str] = {}
        tyre_boundary_state: dict[str, Any] = {}
        grid = _ReplayGrid()
        session_start_index = 0

        for frame_index, frame in enumerate(frames):
            if frame.timestamp_ms > start_ms:
                break
            if frame.stream in skip_initial:
                continue
            if frame.stream in _SECTOR_STREAMS and isinstance(frame.payload, dict):
                frame = _correct_pit_finishes(frame)
                self._observe_replay_sectors(sector_bests, timingdata_state, frame)
            if frame.stream == "SessionInfo" and isinstance(frame.payload, dict):
                info, changed = self._merge_replay_session_info(
                    initial_state.get("SessionInfo", {}), frame.payload
                )
                if changed:
                    initial_state.clear()
                    topthree_state = {"lines": [None, None, None], "withheld": False}
                    timingapp_state.clear()
                    timingdata_state.clear()
                    sector_bests = SectorBests()
                    lap_history_state.clear()
                    last_lap_times.clear()
                    tyre_boundary_state.clear()
                    grid = _ReplayGrid()
                    session_start_index = frame_index
                initial_state["SessionInfo"] = info
            elif frame.stream == "SessionData" and isinstance(frame.payload, dict):
                self._merge_session_data(initial_state, frame.payload)
            elif frame.stream == "TopThree" and isinstance(frame.payload, dict):
                self._merge_topthree_state(topthree_state, frame.payload)
            elif frame.stream == "TimingAppData" and isinstance(frame.payload, dict):
                grid.observe_timing(frame.payload, lap_history_state)
                self._merge_timingapp_state(timingapp_state, frame.payload)
                self._merge_timingapp_lap_history_state(
                    lap_history_state, frame.payload
                )
            elif frame.stream == "TimingData" and isinstance(frame.payload, dict):
                self._merge_lap_history_state(
                    lap_history_state, last_lap_times, frame.payload
                )
                self._merge_timingdata_state(timingdata_state, frame.payload)
            elif frame.stream == "ChampionshipPrediction" and isinstance(
                frame.payload, dict
            ):
                self._deep_merge_replay_state(
                    initial_state.setdefault(frame.stream, {}), frame.payload
                )
            elif frame.stream == "DriverRaceInfo" and isinstance(frame.payload, dict):
                self._extract_grid_from_driver_race_info(
                    lap_history_state, frame.payload
                )
                initial_state[frame.stream] = frame.payload
            elif frame.stream == "DriverList" and isinstance(frame.payload, dict):
                self._extract_grid_from_driverlist(lap_history_state, frame.payload)
                initial_state[frame.stream] = frame.payload
            else:
                if frame.stream == "LapCount":
                    initial_state.setdefault("LapCount", {}).update(frame.payload)
                else:
                    initial_state[frame.stream] = frame.payload
            if frame.stream in ("SessionInfo", "SessionStatus"):
                grid.observe_status(frame.payload)
            accumulate_tyre_boundaries(
                tyre_boundary_state,
                frame.stream,
                frame.payload,
                session_lap=initial_state.get("LapCount", {}).get("CurrentLap"),
            )

        if topthree_state["lines"] != [None, None, None]:
            initial_state["TopThree"] = {
                "Withheld": topthree_state.get("withheld", False),
                "Lines": topthree_state["lines"],
            }
        if self._has_timingapp_state(timingapp_state):
            initial_state["TimingAppData"] = timingapp_state
        if self._has_timingdata_state(timingdata_state):
            timingdata_state["_f1_sector_bests"] = sector_bests.snapshot()
            initial_state["TimingData"] = timingdata_state
        grid.export(timingapp_state, lap_history_state)
        export_tyre_boundaries(tyre_boundary_state, lap_history_state)
        if self._has_lap_history_state(lap_history_state):
            initial_state["LapHistory"] = lap_history_state

        streams_needing_first = (
            set(REPLAY_STREAMS) - set(initial_state) - _NO_FUTURE_INITIAL_DATA
        )
        if streams_needing_first:
            for frame in frames[session_start_index:]:
                if frame.stream in streams_needing_first:
                    if frame.stream == "TopThree" and isinstance(frame.payload, dict):
                        self._merge_topthree_state(topthree_state, frame.payload)
                        lines = topthree_state.get("lines", [None, None, None])
                        all_filled = all(isinstance(line, dict) for line in lines)
                        if all_filled:
                            initial_state["TopThree"] = {
                                "Withheld": topthree_state.get("withheld", False),
                                "Lines": lines,
                            }
                            streams_needing_first.discard("TopThree")
                    elif frame.stream == "TimingAppData" and isinstance(
                        frame.payload, dict
                    ):
                        self._merge_timingapp_state(
                            timingapp_state, _without_future_grid(frame.payload)
                        )
                        if self._has_timingapp_state(timingapp_state):
                            initial_state["TimingAppData"] = timingapp_state
                            streams_needing_first.discard("TimingAppData")
                    else:
                        initial_state[frame.stream] = frame.payload
                        streams_needing_first.discard(frame.stream)
                if not streams_needing_first:
                    break
            if "TopThree" not in initial_state and topthree_state["lines"] != [
                None,
                None,
                None,
            ]:
                initial_state["TopThree"] = {
                    "Withheld": topthree_state.get("withheld", False),
                    "Lines": topthree_state["lines"],
                }
            if "TimingAppData" not in initial_state and self._has_timingapp_state(
                timingapp_state
            ):
                initial_state["TimingAppData"] = timingapp_state

        return initial_state

    def _new_seek_checkpoint_accumulator(self) -> dict[str, Any]:
        """Return mutable replay state used while building seek checkpoints."""
        return {
            "state": {},
            "topthree_state": {
                "lines": [None, None, None],
                "withheld": False,
            },
            "timingapp_state": {},
            "timingdata_state": {},
            "sector_bests": SectorBests(),
            "lap_history_state": {},
            "last_lap_times": {},
            "tyre_boundary_state": {},
            "grid": _ReplayGrid(),
        }

    @staticmethod
    def _checkpoint_message_key(item: dict[str, Any], fallback: int) -> str:
        for key in ("id", "Id", "Utc", "utc", "processedAt", "timestamp"):
            value = item.get(key)
            if value is not None:
                text = str(value).strip()
                if text:
                    return text
        return str(fallback)

    def _merge_race_control_checkpoint_state(
        self,
        state: dict[str, Any],
        payload: dict[str, Any],
    ) -> None:
        target = state.setdefault("RaceControlMessages", {"Messages": {}})
        messages_target = target.setdefault("Messages", {})
        if not isinstance(messages_target, dict):
            messages_target = {}
            target["Messages"] = messages_target

        messages = payload.get("Messages")
        items: list[tuple[str | None, dict[str, Any]]] = []
        if isinstance(messages, dict):
            items.extend(
                (str(key), value)
                for key, value in messages.items()
                if isinstance(value, dict)
            )
        elif isinstance(messages, list):
            items.extend((None, value) for value in messages if isinstance(value, dict))
        elif payload:
            items.append((None, payload))

        for key, item in items:
            message_key = key or self._checkpoint_message_key(
                item,
                len(messages_target) + 1,
            )
            stored = deepcopy(item)
            if str(message_key).isdecimal():
                stored.setdefault("id", int(message_key))
            messages_target[str(message_key)] = stored

    @staticmethod
    def _pitstop_checkpoint_key(item: dict[str, Any], fallback: int) -> str:
        timestamp = item.get("Timestamp")
        if timestamp is not None:
            text = str(timestamp).strip()
            if text:
                return text
        pitstop = item.get("PitStop")
        if isinstance(pitstop, dict):
            lap = pitstop.get("Lap")
            if lap is not None:
                text = str(lap).strip()
                if text:
                    return text
        return str(fallback)

    def _merge_pitstop_checkpoint_state(
        self,
        state: dict[str, Any],
        payload: dict[str, Any],
    ) -> None:
        pit_times = payload.get("PitTimes")
        if not isinstance(pit_times, dict):
            return

        target = state.setdefault("PitStopSeries", {"PitTimes": {}})
        target_pit_times = target.setdefault("PitTimes", {})
        if not isinstance(target_pit_times, dict):
            target_pit_times = {}
            target["PitTimes"] = target_pit_times

        for rn, entries in pit_times.items():
            rn_key = str(rn)
            current_entries = target_pit_times.setdefault(rn_key, {})
            if not isinstance(current_entries, dict):
                current_entries = {}
                target_pit_times[rn_key] = current_entries

            if isinstance(entries, dict):
                for key, item in entries.items():
                    if isinstance(item, dict):
                        current_entries[str(key)] = deepcopy(item)
            elif isinstance(entries, list):
                for item in entries:
                    if not isinstance(item, dict):
                        continue
                    item_key = self._pitstop_checkpoint_key(
                        item,
                        len(current_entries) + 1,
                    )
                    current_entries[str(item_key)] = deepcopy(item)

    @staticmethod
    def _merge_session_data(state: dict[str, Any], payload: dict) -> None:
        """Keep dated part and status events together without retaining every lap."""
        old = state.get("SessionData")
        current = state["SessionData"] = deepcopy(payload)
        if not isinstance(old, dict):
            return
        for series, event_key in (
            ("Series", "QualifyingPart"),
            ("StatusSeries", "SessionStatus"),
        ):
            previous = old.get(series)
            delta = current.get(series, {})
            if not isinstance(previous, (dict, list)) or not isinstance(delta, dict):
                continue
            rows = (
                previous.items() if isinstance(previous, dict) else enumerate(previous)
            )
            events = {
                str(key): row
                for key, row in rows
                if isinstance(row, dict) and row.get(event_key)
            }
            if events:
                current[series] = {**events, **delta}

    def _accumulate_seek_checkpoint_frame(
        self,
        accumulator: dict[str, Any],
        frame: ReplayFrame,
    ) -> None:
        if not isinstance(frame.payload, dict):
            return

        if frame.stream in _SECTOR_STREAMS:
            frame = _correct_pit_finishes(frame)
            self._observe_replay_sectors(
                accumulator["sector_bests"], accumulator["timingdata_state"], frame
            )

        state: dict[str, Any] = accumulator["state"]
        if frame.stream == "SessionInfo":
            info, changed = self._merge_replay_session_info(
                state.get("SessionInfo", {}), frame.payload
            )
            if changed:
                accumulator.clear()
                accumulator.update(self._new_seek_checkpoint_accumulator())
                state = accumulator["state"]
            state["SessionInfo"] = info
        elif frame.stream == "SessionData":
            self._merge_session_data(state, frame.payload)
        elif frame.stream == "TopThree":
            self._merge_topthree_state(accumulator["topthree_state"], frame.payload)
        elif frame.stream == "TimingAppData":
            accumulator["grid"].observe_timing(
                frame.payload, accumulator["lap_history_state"]
            )
            self._merge_timingapp_state(accumulator["timingapp_state"], frame.payload)
            self._merge_timingapp_lap_history_state(
                accumulator["lap_history_state"], frame.payload
            )
        elif frame.stream == "TimingData":
            self._merge_lap_history_state(
                accumulator["lap_history_state"],
                accumulator["last_lap_times"],
                frame.payload,
            )
            self._merge_timingdata_state(accumulator["timingdata_state"], frame.payload)
        elif frame.stream == "RaceControlMessages":
            self._merge_race_control_checkpoint_state(state, frame.payload)
        elif frame.stream == "PitStopSeries":
            self._merge_pitstop_checkpoint_state(state, frame.payload)
        elif frame.stream in {"DriverList", "DriverRaceInfo", "ChampionshipPrediction"}:
            if frame.stream == "DriverList":
                self._extract_grid_from_driverlist(
                    accumulator["lap_history_state"], frame.payload
                )
            elif frame.stream == "DriverRaceInfo":
                self._extract_grid_from_driver_race_info(
                    accumulator["lap_history_state"], frame.payload
                )
            current = state.setdefault(frame.stream, {})
            if isinstance(current, dict):
                self._deep_merge_replay_state(current, frame.payload)
            else:
                state[frame.stream] = deepcopy(frame.payload)
        elif frame.stream == "LapCount":
            state.setdefault("LapCount", {}).update(frame.payload)
        else:
            state[frame.stream] = deepcopy(frame.payload)
        if frame.stream in ("SessionInfo", "SessionStatus"):
            accumulator["grid"].observe_status(frame.payload)
        accumulate_tyre_boundaries(
            accumulator["tyre_boundary_state"],
            frame.stream,
            frame.payload,
            session_lap=state.get("LapCount", {}).get("CurrentLap"),
        )

    def _seek_checkpoint_state(
        self,
        accumulator: dict[str, Any],
    ) -> dict[str, Any]:
        state = deepcopy(accumulator["state"])
        topthree_state = accumulator["topthree_state"]
        if topthree_state["lines"] != [None, None, None]:
            state["TopThree"] = {
                "Withheld": topthree_state.get("withheld", False),
                "Lines": deepcopy(topthree_state["lines"]),
            }

        timingapp_state = accumulator["timingapp_state"]
        if self._has_timingapp_state(timingapp_state):
            state["TimingAppData"] = deepcopy(timingapp_state)

        timingdata_state = accumulator["timingdata_state"]
        if self._has_timingdata_state(timingdata_state):
            snapshot = deepcopy(timingdata_state)
            snapshot["_f1_sector_bests"] = accumulator["sector_bests"].snapshot()
            state["TimingData"] = snapshot

        lap_history_state = deepcopy(accumulator["lap_history_state"])
        accumulator["grid"].export(state.get("TimingAppData", {}), lap_history_state)
        export_tyre_boundaries(accumulator["tyre_boundary_state"], lap_history_state)
        if self._has_lap_history_state(lap_history_state):
            state["LapHistory"] = deepcopy(lap_history_state)

        return state

    def _build_seek_state_checkpoints(
        self,
        frames: list[ReplayFrame],
    ) -> list[dict[str, Any]]:
        """Build state snapshots that make large absolute seeks fast."""
        checkpoints: list[dict[str, Any]] = []
        accumulator = self._new_seek_checkpoint_accumulator()
        next_checkpoint_ms = SEEK_STATE_CHECKPOINT_INTERVAL_MS

        for idx, frame in enumerate(frames):
            self._accumulate_seek_checkpoint_frame(accumulator, frame)
            next_frame_ms = (
                frames[idx + 1].timestamp_ms if idx + 1 < len(frames) else None
            )
            if (
                frame.timestamp_ms < next_checkpoint_ms
                or next_frame_ms == frame.timestamp_ms
            ):
                continue

            checkpoints.append(
                {
                    "t": frame.timestamp_ms,
                    "state": self._seek_checkpoint_state(accumulator),
                }
            )
            while next_checkpoint_ms <= frame.timestamp_ms:
                next_checkpoint_ms += SEEK_STATE_CHECKPOINT_INTERVAL_MS

        return checkpoints

    @staticmethod
    def _is_race_or_sprint_session(session: ReplaySession) -> bool:
        joined = f"{session.session_type} {session.session_name}".lower()
        if "sprint" in joined and "qualifying" not in joined:
            return True
        return "race" in joined

    @staticmethod
    def _parse_utc(value: str | None) -> datetime | None:
        if not value:
            return None
        try:
            if value.endswith("Z"):
                dt_val = datetime.fromisoformat(value.replace("Z", "+00:00"))
            else:
                dt_val = datetime.fromisoformat(value)
        except ValueError:
            return None
        if dt_val.tzinfo is None:
            dt_val = dt_val.replace(tzinfo=UTC)
        return dt_val.astimezone(UTC)

    def _extract_frame_utc(self, payload: dict | None) -> datetime | None:
        if not isinstance(payload, dict):
            return None
        for key in ("Utc", "utc", "processedAt", "timestamp"):
            dt_val = self._parse_utc(payload.get(key))
            if dt_val is not None:
                return dt_val
        entries = payload.get("Entries")
        if isinstance(entries, list):
            for entry in entries:
                if isinstance(entry, dict):
                    dt_val = self._parse_utc(entry.get("Utc"))
                    if dt_val is not None:
                        return dt_val
        return None

    def _find_closest_frame_ms(
        self, frames: list[ReplayFrame], target_utc: datetime
    ) -> int | None:
        best_ms: int | None = None
        best_delta: float | None = None
        for frame in frames:
            utc_val = self._extract_frame_utc(frame.payload)
            if utc_val is None:
                continue
            delta = abs((utc_val - target_utc).total_seconds())
            if best_delta is None or delta < best_delta:
                best_delta = delta
                best_ms = frame.timestamp_ms
                if best_delta <= 0.5:
                    break
        if best_ms is None or best_delta is None:
            return None
        if best_delta > FORMATION_SEARCH_WINDOW.total_seconds():
            return None
        return best_ms

    async def _find_formation_start_utc(
        self, session: ReplaySession
    ) -> datetime | None:
        if not session.path or session.start_utc is None:
            return None
        url = f"{STATIC_BASE}/{session.path}/CarData.z.jsonStream"
        target = session.start_utc
        best_utc: datetime | None = None
        best_delta: float | None = None
        max_seen: datetime | None = None
        stop_scan = False
        batch: list[str] = []
        try:
            async with asyncio.timeout(FORMATION_HTTP_TIMEOUT):
                async with self._http.get(url) as resp:
                    if resp.status == 404:
                        return None
                    if resp.status != 200:
                        return None

                    def _process_utcs(utcs: list[datetime]) -> None:
                        nonlocal best_delta, best_utc, max_seen, stop_scan
                        for utc_val in utcs:
                            if max_seen is None or utc_val > max_seen:
                                max_seen = utc_val
                            delta = abs((utc_val - target).total_seconds())
                            if best_delta is None or delta < best_delta:
                                best_delta = delta
                                best_utc = utc_val
                            if utc_val > target + FORMATION_SEARCH_WINDOW:
                                stop_scan = True
                                break

                    while not stop_scan:
                        raw = await resp.content.readline()
                        if not raw:
                            break
                        if len(raw) > CARDATA_MAX_LINE_BYTES:
                            _LOGGER.debug("Skipping oversized replay CarData line")
                            continue
                        line = raw.decode("utf-8", errors="ignore").strip()
                        if not line:
                            continue
                        batch.append(line)
                        if len(batch) >= 50:
                            utcs = await self._hass.async_add_executor_job(
                                parse_cardata_lines,
                                list(batch),
                                ReplaySessionManager._parse_utc,
                            )
                            batch.clear()
                            _process_utcs(utcs)
                        if stop_scan:
                            break
                    if batch and not stop_scan:
                        utcs = await self._hass.async_add_executor_job(
                            parse_cardata_lines,
                            list(batch),
                            ReplaySessionManager._parse_utc,
                        )
                        _process_utcs(utcs)
        except TimeoutError:
            return None
        except Exception:  # noqa: BLE001
            return None

        if max_seen is None:
            return None
        if max_seen < (target - timedelta(seconds=1)):
            return None
        if best_utc is None or best_delta is None:
            return None
        if best_delta > FORMATION_SEARCH_WINDOW.total_seconds():
            return None
        return best_utc

    @staticmethod
    def _parse_timestamp_to_ms(ts: str) -> int | None:
        """Parse an elapsed archive duration, preserving a valid zero point."""
        return parse_replay_timestamp_ms(ts)

    async def _validate_session_availability(
        self, sessions: list[ReplaySession]
    ) -> None:
        """Check which sessions have data available via HEAD requests."""
        # Batch validation - check SessionStatus.jsonStream existence
        tasks = []
        for session in sessions:
            url = f"{STATIC_BASE}/{session.path}/SessionStatus.jsonStream"
            tasks.append(self._check_url_exists(url, session))

        await asyncio.gather(*tasks, return_exceptions=True)

    async def _check_url_exists(self, url: str, session: ReplaySession) -> None:
        """HEAD request to check if URL exists."""
        try:
            async with asyncio.timeout(5):
                async with self._http.head(url) as resp:
                    session.available = resp.status == 200
        except Exception:
            session.available = False

    async def _cleanup_old_cache(self) -> None:
        """Compatibility wrapper for the bounded Replay v2 cache pruner."""
        await self._prune_cache()

    def _cleanup_old_cache_sync(self) -> int:
        """Compatibility wrapper returning the number of pruned sessions."""
        cleaned, _diagnostics = self._prune_cache_sync(None)
        return cleaned

    async def _prune_cache(self, active_session_id: str | None = None) -> int:
        """Enforce retention, session count, and byte limits outside the loop."""
        cleaned, diagnostics = await self._hass.async_add_executor_job(
            self._prune_cache_sync,
            active_session_id,
        )
        previous_pruned = int(self._cache_diagnostics.get("pruned_sessions", 0))
        diagnostics["pruned_sessions"] = previous_pruned + cleaned
        self._cache_diagnostics = diagnostics
        if cleaned:
            _LOGGER.info("Pruned %d replay cache sessions", cleaned)
        return cleaned

    def _prune_cache_sync(
        self,
        active_session_id: str | None,
    ) -> tuple[int, dict[str, int | bool]]:
        """Prune replay session directories by age and least-recent access."""
        if not self._cache_dir.exists():
            return 0, {
                "sessions": 0,
                "bytes": 0,
                "max_sessions": self._cache_max_sessions,
                "max_bytes": self._cache_max_bytes,
                "pruned_sessions": 0,
                "over_budget": False,
            }

        cutoff = time.time() - (REPLAY_CACHE_RETENTION_DAYS * 24 * 3600)
        cleaned = 0
        cache_root = self._cache_dir.resolve()
        entries: list[tuple[float, int, Path]] = []
        for session_dir in tuple(self._cache_dir.iterdir()):
            if not session_dir.is_dir() or session_dir.is_symlink():
                continue
            try:
                session_dir.resolve().relative_to(cache_root)
            except ValueError:
                _LOGGER.warning("Skipping replay cache entry outside cache directory")
                continue

            index_file = session_dir / "index.json"
            if not index_file.exists():
                if session_dir.name != active_session_id:
                    with suppress(OSError):
                        shutil.rmtree(session_dir)
                        cleaned += 1
                continue
            try:
                last_access = index_file.stat().st_mtime
                size = sum(
                    path.stat().st_size
                    for path in session_dir.rglob("*")
                    if path.is_file() and not path.is_symlink()
                )
            except OSError:
                continue
            if session_dir.name != active_session_id and last_access < cutoff:
                with suppress(OSError):
                    shutil.rmtree(session_dir)
                    cleaned += 1
                continue
            entries.append((last_access, size, session_dir))

        total_bytes = sum(size for _, size, _ in entries)
        entries.sort(key=lambda item: item[0])
        while (
            len(entries) > self._cache_max_sessions
            or total_bytes > self._cache_max_bytes
        ):
            removable_index = next(
                (
                    index
                    for index, (_, _, path) in enumerate(entries)
                    if path.name != active_session_id
                ),
                None,
            )
            if removable_index is None:
                break
            _, size, session_dir = entries.pop(removable_index)
            try:
                shutil.rmtree(session_dir)
            except OSError:
                entries.insert(removable_index, (time.time(), size, session_dir))
                break
            total_bytes -= size
            cleaned += 1

        diagnostics: dict[str, int | bool] = {
            "sessions": len(entries),
            "bytes": max(0, total_bytes),
            "max_sessions": self._cache_max_sessions,
            "max_bytes": self._cache_max_bytes,
            "pruned_sessions": cleaned,
            "over_budget": (
                len(entries) > self._cache_max_sessions
                or total_bytes > self._cache_max_bytes
            ),
        }
        return cleaned, diagnostics

    def _safe_session_cache_dir(self, session_id: str) -> Path | None:
        """Return a cache directory path only when it stays inside replay cache."""
        session_name = str(session_id or "").strip()
        if not session_name or Path(session_name).name != session_name:
            return None
        cache_root = self._cache_dir.resolve()
        candidate = (self._cache_dir / session_name).resolve()
        try:
            candidate.relative_to(cache_root)
        except ValueError:
            return None
        return candidate

    @staticmethod
    def _read_json_file(file_path: Path) -> dict:
        """Read and parse a JSON file (called via executor)."""
        with open(file_path, encoding="utf-8") as f:
            return json.load(f)

    @staticmethod
    def _write_json_file(file_path: Path, data: dict) -> None:
        """Write data to a JSON file (called via executor)."""
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    @staticmethod
    def _write_lines_file(file_path: Path, lines: list[str]) -> None:
        """Write lines to a file (called via executor)."""
        with open(file_path, "w", encoding="utf-8") as f:
            for line in lines:
                f.write(line + "\n")

    @staticmethod
    def _read_frames_file_sync(file_path: Path) -> list[ReplayFrame]:
        """Read a cached frames file into replay frames (called via executor)."""
        frames: list[ReplayFrame] = []
        with open(file_path, "rb") as handle:
            for raw_line in handle:
                try:
                    line = raw_line.decode("utf-8").strip()
                    if not line:
                        continue
                    frame = json.loads(line)
                    frames.append(
                        ReplayFrame(
                            timestamp_ms=int(frame["t"]),
                            stream=str(frame["s"]),
                            payload=frame["p"],
                        )
                    )
                except (TypeError, ValueError, KeyError, json.JSONDecodeError):
                    continue
        return frames

    @staticmethod
    def _build_seek_index(lines: list[str]) -> list[dict[str, int]]:
        """Build compact byte-offset checkpoints for replay frame files."""
        seek_index: list[dict[str, int]] = [{"t": 0, "offset": 0}]
        next_checkpoint_ms = SEEK_INDEX_INTERVAL_MS
        offset = 0

        for line in lines:
            try:
                frame = json.loads(line)
                frame_ms = int(frame["t"])
            except (TypeError, ValueError, KeyError, json.JSONDecodeError):
                frame_ms = None

            if frame_ms is not None and frame_ms >= next_checkpoint_ms:
                seek_index.append({"t": frame_ms, "offset": offset})
                while next_checkpoint_ms <= frame_ms:
                    next_checkpoint_ms += SEEK_INDEX_INTERVAL_MS

            offset += len((line + "\n").encode("utf-8"))

        return seek_index

    def _parse_datetime(
        self, date_str: str | None, gmt_offset: str | None
    ) -> datetime | None:
        """Parse datetime with GMT offset."""
        if not date_str:
            return None
        try:
            # Handle various formats
            if date_str.endswith("Z"):
                dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            elif "+" in date_str or (date_str.count("-") > 2):
                dt = datetime.fromisoformat(date_str)
            else:
                dt = datetime.fromisoformat(date_str)

            # Apply GMT offset if no timezone and offset provided
            if dt.tzinfo is None and gmt_offset:
                try:
                    # Parse offset like "04:00:00" -> +4 hours
                    offset_parts = gmt_offset.split(":")
                    offset_hours = int(offset_parts[0])
                    offset_mins = int(offset_parts[1]) if len(offset_parts) > 1 else 0
                    from datetime import timedelta

                    offset = timedelta(hours=offset_hours, minutes=offset_mins)
                    dt = dt.replace(tzinfo=UTC) - offset
                except Exception:
                    dt = dt.replace(tzinfo=UTC)
            elif dt.tzinfo is None:
                dt = dt.replace(tzinfo=UTC)

            return dt.astimezone(UTC)
        except ValueError:
            return None


class ReplayTransport:
    """Transport that plays back cached replay data, implementing LiveTransport protocol."""

    def __init__(
        self,
        hass: HomeAssistant,
        replay_index: ReplayIndex,
        *,
        start_from_session_start: bool = True,
        start_from_ms: int | None = None,
        speed_multiplier: float = 1.0,
        include_start_frame: bool = True,
    ) -> None:
        self._hass = hass
        self._index = replay_index
        self._start_from_session_start = start_from_session_start
        self._start_from_ms = start_from_ms
        self._include_start_frame = include_start_frame
        self._speed = max(0.1, min(10.0, speed_multiplier))
        self._closed = False
        self._paused = False
        self._pause_event = asyncio.Event()
        self._pause_event.set()  # Not paused initially
        self._current_position_ms = self._resolve_start_ms()
        self._playback_start_ms = self._current_position_ms
        self._playback_started_at: float | None = None
        self._pause_started_at: float | None = None
        self._total_paused_duration: float = 0.0
        self._listeners: list[Callable[[dict], None]] = []
        self._reader_task: asyncio.Future[None] | None = None

    def _resolve_start_ms(self) -> int:
        if self._start_from_ms is not None:
            return self._start_from_ms
        return (
            self._index.session_started_at_ms if self._start_from_session_start else 0
        )

    async def ensure_connection(self) -> None:
        """No-op for replay transport - data is already local."""
        pass

    async def update_streams(self, streams: Iterable[str]) -> None:
        """Keep replay running when dashboard stream demand changes.

        Replay delivers every stream in the cached archive. Live subscription
        changes therefore require no transport update or playback reset.
        """

    async def messages(self) -> AsyncGenerator[dict]:
        """Yield replay frames as SignalR-compatible messages."""
        start_ms = self._resolve_start_ms()
        self._current_position_ms = start_ms
        self._playback_start_ms = start_ms
        self._playback_started_at = time.monotonic()
        self._total_paused_duration = 0.0

        _LOGGER.info(
            "Starting replay from %dms (session start: %dms)",
            start_ms,
            self._index.session_started_at_ms,
        )

        try:
            queue: asyncio.Queue[ReplayFrame | None] = asyncio.Queue(maxsize=500)
            loop = self._hass.loop

            def _read_frames_stream() -> None:
                try:
                    start_offset = _seek_offset_for_ms(
                        self._index.seek_index,
                        start_ms,
                    )
                    with open(self._index.frames_file, "rb") as f:
                        if start_offset > 0:
                            f.seek(start_offset)
                        for frame in _ordered_replay_frames(
                            f, self._index.race_start_utc
                        ):
                            if self._closed:
                                break
                            try:
                                fut = asyncio.run_coroutine_threadsafe(
                                    queue.put(frame), loop
                                )
                                while not self._closed:
                                    try:
                                        fut.result(timeout=0.5)
                                        break
                                    except FutureTimeoutError:
                                        continue
                                else:
                                    fut.cancel()
                                    break
                            except Exception:
                                break
                finally:
                    with suppress(Exception):
                        fut = asyncio.run_coroutine_threadsafe(queue.put(None), loop)
                        while not self._closed:
                            try:
                                fut.result(timeout=0.5)
                                break
                            except FutureTimeoutError:
                                continue
                        else:
                            fut.cancel()

            self._reader_task = self._hass.async_add_executor_job(_read_frames_stream)
            _LOGGER.debug("Replay: streaming cache file from disk")

            yielded_count = 0
            while True:
                frame = await queue.get()
                if frame is None:
                    # A paused seek can include the last frame in its snapshot.
                    # Keep that snapshot loaded until resume, seek or stop.
                    while self._paused and not self._closed:
                        await self._pause_event.wait()
                    break
                if self._closed:
                    continue

                frame_ms = frame.timestamp_ms
                stream = frame.stream
                payload = frame.payload

                # Skip frames before start point
                if frame_ms < start_ms or (
                    frame_ms == start_ms and not self._include_start_frame
                ):
                    continue

                # Recheck both the pause state and the replay clock after each
                # wait. A pause can start and end while a frame is in flight.
                target_elapsed_ms = (frame_ms - start_ms) / self._speed
                while not self._closed:
                    if self._paused:
                        await self._pause_event.wait()
                        continue
                    delay_ms = (
                        target_elapsed_ms - self._get_elapsed_playback_time() * 1000
                    )
                    if delay_ms <= 10:
                        break
                    await asyncio.sleep(delay_ms / 1000)
                if self._closed:
                    break

                self._current_position_ms = frame_ms
                self._notify_listeners()

                yielded_count += 1
                # Log progress every 1000 frames
                if yielded_count == 1:
                    _LOGGER.info("Replay: first frame yielded (stream=%s)", stream)
                elif yielded_count % 1000 == 0:
                    _LOGGER.debug(
                        "Replay progress: %d frames yielded, position=%dms",
                        yielded_count,
                        frame_ms,
                    )

                # Yield in SignalR format
                yield {
                    "M": [
                        {
                            "H": "Streaming",
                            "M": "feed",
                            "A": [
                                stream,
                                timing_source_payload(
                                    stream, payload, source_time=frame_ms / 1000
                                ),
                            ],
                        }
                    ]
                }
        except asyncio.CancelledError:
            _LOGGER.debug("Replay transport cancelled")
            raise
        finally:
            # Cancellation must unblock the producer before waiting for it. The
            # bus cannot call close() until this generator has finished unwinding.
            self._closed = True
            self._pause_event.set()
            await self._async_wait_for_reader()

        # All frames exhausted - mark as closed so playback stops (don't restart)
        _LOGGER.info("Replay playback completed - all frames played")
        self._closed = True

    async def close(self) -> None:
        """Close the transport."""
        self._closed = True
        self._pause_event.set()  # Unblock if paused
        await self._async_wait_for_reader()

    async def _async_wait_for_reader(self) -> None:
        """Join the disk worker without cancellation orphaning its queue put."""
        reader = self._reader_task
        if reader is None:
            return
        cancelled = False
        while not reader.done():
            try:
                await asyncio.shield(reader)
            except asyncio.CancelledError:
                # Repeated stop/unload cancellation must not cancel the executor
                # Future while its worker is still exiting the bounded queue.
                cancelled = True
            except Exception:  # noqa: BLE001
                break
        with suppress(Exception, asyncio.CancelledError):
            reader.result()
        if self._reader_task is reader:
            self._reader_task = None
        if cancelled:
            raise asyncio.CancelledError

    def pause(self) -> None:
        """Pause playback."""
        if not self._paused:
            self._paused = True
            self._pause_started_at = time.monotonic()
            self._pause_event.clear()
            self._notify_listeners()
            _LOGGER.debug("Replay paused at %dms", self._current_position_ms)

    def resume(self) -> None:
        """Resume playback."""
        if self._paused:
            if self._pause_started_at:
                self._total_paused_duration += time.monotonic() - self._pause_started_at
            self._paused = False
            self._pause_started_at = None
            self._pause_event.set()
            self._notify_listeners()
            _LOGGER.debug("Replay resumed at %dms", self._current_position_ms)

    def _get_elapsed_playback_time(self) -> float:
        """Get actual elapsed playback time in seconds, excluding pauses."""
        if self._playback_started_at is None:
            return 0.0

        total_elapsed = time.monotonic() - self._playback_started_at
        paused_now = 0.0
        if self._paused and self._pause_started_at:
            paused_now = time.monotonic() - self._pause_started_at

        return total_elapsed - self._total_paused_duration - paused_now

    def get_playback_position_ms(self) -> int:
        """Get current playback position in milliseconds."""
        return self._current_position_ms

    def get_session_start_offset_ms(self) -> int:
        """Get the offset where session actually starts."""
        return self._index.session_started_at_ms

    def get_playback_start_offset_ms(self) -> int:
        """Get the offset where replay playback starts."""
        return self._playback_start_ms

    def get_total_duration_ms(self) -> int:
        """Get total duration of the replay in milliseconds."""
        return self._index.duration_ms

    def is_paused(self) -> bool:
        """Check if playback is paused."""
        return self._paused

    def add_listener(self, callback: Callable[[dict], None]) -> Callable[[], None]:
        """Subscribe to playback state changes."""
        self._listeners.append(callback)

        def _unsub():
            if callback in self._listeners:
                self._listeners.remove(callback)

        return _unsub

    def _notify_listeners(self) -> None:
        """Notify listeners of playback state change."""
        snapshot = {
            "position_ms": self._current_position_ms,
            "duration_ms": self._index.duration_ms,
            "paused": self._paused,
            "elapsed_s": self._get_elapsed_playback_time(),
        }
        for listener in list(self._listeners):
            with suppress(Exception):
                listener(snapshot)


class ReplayController:
    """High-level controller coordinating session manager and playback."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
        http_session: ClientSession,
        live_bus: Any,
        live_state: Any = None,
        start_reference_controller: ReplayStartReferenceController | None = None,
        formation_tracker: FormationStartTracker | None = None,
        on_replay_ended: Callable[[], None] | None = None,
        archive_client: F1ArchiveClient | None = None,
        requested_streams: set[str] | frozenset[str] | None = None,
    ) -> None:
        self._hass = hass
        self._entry_id = entry_id
        self._http_session = http_session
        self._live_bus = live_bus
        self._live_state = live_state  # LiveAvailabilityTracker to signal coordinators
        self._session_manager = ReplaySessionManager(
            hass,
            entry_id,
            http_session,
            archive_client=archive_client,
            requested_streams=requested_streams,
        )
        self._start_reference_controller = start_reference_controller
        self._formation_tracker = formation_tracker
        self._on_replay_ended = on_replay_ended
        self._transport: ReplayTransport | None = None
        self._original_transport_factory: Callable | None = None
        self._replay_active = False  # Track if replay transport is active
        self._playback_task: asyncio.Task | None = None
        self._listeners: list[Callable[[dict], None]] = []
        self._pending_start_ms: int | None = None
        self._control_generation = 0
        self._control_task: asyncio.Task[None] | None = None

    @property
    def session_manager(self) -> ReplaySessionManager:
        """Get the session manager."""
        return self._session_manager

    @property
    def state(self) -> ReplayState:
        """Get current replay state."""
        return self._session_manager.state

    @property
    def transport(self) -> ReplayTransport | None:
        """Get the current transport (for playback status)."""
        return self._transport

    @property
    def replay_active(self) -> bool:
        """Whether replay currently owns input, including pre-transport catch-up."""
        return self._replay_active

    @property
    def active_session_id(self) -> str | None:
        """Identify actual consumed replay input, independently of selector changes."""
        if not self._replay_active:
            return None
        index = (
            getattr(self._transport, "_index", None)
            if self._transport is not None
            else self._session_manager.get_loaded_index()
        )
        session_id = getattr(index, "session_id", None)
        return session_id if isinstance(session_id, str) and session_id else None

    def _get_start_reference(self) -> str:
        if self._start_reference_controller is not None:
            return self._start_reference_controller.current
        return DEFAULT_REPLAY_START_REFERENCE

    def _resolve_playback_start(
        self, index: ReplayIndex, *, log: bool
    ) -> tuple[int, dict[str, Any] | None]:
        start_from_ms = index.session_started_at_ms
        initial_state = index.initial_state
        if self._get_start_reference() == REPLAY_START_REFERENCE_FORMATION:
            formation_start = index.formation_started_at_ms
            if (
                formation_start is not None
                and formation_start < index.session_started_at_ms
            ):
                start_from_ms = formation_start
                if index.formation_initial_state is not None:
                    initial_state = index.formation_initial_state
                if log:
                    _LOGGER.info(
                        "Replay will start from formation marker at %dms",
                        formation_start,
                    )
        return start_from_ms, initial_state

    def _resolve_requested_start_ms(self, index: ReplayIndex) -> int:
        baseline_ms, _initial_state = self._resolve_playback_start(index, log=False)
        if self._pending_start_ms is None:
            return baseline_ms
        return max(baseline_ms, min(self._pending_start_ms, index.duration_ms))

    def _get_registry(self) -> dict[str, Any]:
        return (
            self._hass.data.get(DOMAIN, {}).get(self._entry_id, {})
            if self._hass is not None
            else {}
        ) or {}

    def _set_state(self, state: ReplayState) -> None:
        self._session_manager._state = state
        self._session_manager._notify_listeners()

    def _control_is_current(self, index: ReplayIndex, generation: int) -> bool:
        """Reject work superseded by stop, unload or another replay operation."""
        return (
            generation == self._control_generation
            and self._session_manager.get_loaded_index() is index
        )

    async def _cancel_control_operation(self) -> int:
        """Invalidate and join owned catch-up work before changing playback."""
        self._control_generation += 1
        generation = self._control_generation
        task = self._control_task
        if task is not None and task is not asyncio.current_task():
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
        if self._control_task is task:
            self._control_task = None
        return generation

    async def _run_control_operation(
        self, operation: Callable[[int], Awaitable[None]]
    ) -> None:
        """Own catch-up independently of the service caller so stop can cancel it."""
        generation = await self._cancel_control_operation()
        if generation != self._control_generation:
            return
        task = self._hass.async_create_task(operation(generation))
        self._control_task = task
        try:
            await task
        except asyncio.CancelledError:
            if generation == self._control_generation:
                await self.async_stop()
                raise
        finally:
            if self._control_task is task:
                self._control_task = None

    def _current_or_pending_position_ms(self, index: ReplayIndex) -> int:
        if self._transport is not None:
            return self._transport.get_playback_position_ms()
        return self._resolve_requested_start_ms(index)

    @staticmethod
    def _read_frames_range_sync(
        frames_file: Path,
        *,
        start_exclusive_ms: int,
        end_inclusive_ms: int,
        seek_index: list[dict[str, int]] | None = None,
        race_start_utc: datetime | None = None,
    ) -> list[ReplayFrame]:
        frames: list[ReplayFrame] = []
        start_offset = _seek_offset_for_ms(seek_index, start_exclusive_ms)
        with open(frames_file, "rb") as handle:
            if start_offset > 0:
                handle.seek(start_offset)
            for frame in _ordered_replay_frames(handle, race_start_utc):
                if frame.timestamp_ms > end_inclusive_ms:
                    break
                if frame.timestamp_ms > start_exclusive_ms:
                    frames.append(frame)
        return frames

    @staticmethod
    def _coalesce_seek_frames(frames: list[ReplayFrame]) -> list[ReplayFrame]:
        """Return seek frames with high-frequency position updates collapsed."""
        coalesced: list[ReplayFrame] = []
        latest_position_frame: ReplayFrame | None = None

        for frame in frames:
            if frame.stream == TRACK_MAP_POSITION_STREAM:
                latest_position_frame = frame
                continue
            coalesced.append(frame)

        if latest_position_frame is not None:
            coalesced.append(latest_position_frame)

        return coalesced

    async def _replay_frames_range(
        self,
        index: ReplayIndex,
        *,
        start_exclusive_ms: int,
        end_inclusive_ms: int,
        coalesce_position_z: bool = False,
    ) -> None:
        if end_inclusive_ms <= start_exclusive_ms:
            return
        generation = self._control_generation
        frames = await self._hass.async_add_executor_job(
            partial(
                self._read_frames_range_sync,
                index.frames_file,
                start_exclusive_ms=start_exclusive_ms,
                end_inclusive_ms=end_inclusive_ms,
                seek_index=index.seek_index,
                race_start_utc=index.race_start_utc,
            )
        )
        if not self._control_is_current(index, generation):
            return
        if coalesce_position_z:
            frames = self._coalesce_seek_frames(frames)
        deadline = self._hass.loop.time() + REPLAY_CATCHUP_YIELD_INTERVAL_S
        for frame_number, frame in enumerate(frames, 1):
            if not self._control_is_current(index, generation):
                return
            if isinstance(frame.payload, dict):
                self._live_bus.inject_message(
                    frame.stream,
                    timing_source_payload(
                        frame.stream,
                        frame.payload,
                        source_time=frame.timestamp_ms / 1000,
                    ),
                )
            if (
                frame_number % REPLAY_CATCHUP_BATCH_FRAMES == 0
                or self._hass.loop.time() >= deadline
            ):
                await asyncio.sleep(0)
                deadline = self._hass.loop.time() + REPLAY_CATCHUP_YIELD_INTERVAL_S

    async def _run_replay_reset_callbacks(self) -> None:
        callbacks = self._get_registry().get("replay_reset_callbacks", [])
        for callback in list(callbacks):
            try:
                result = callback()
                if isawaitable(result):
                    await result
            except Exception:  # noqa: BLE001
                _LOGGER.debug("Replay reset callback failed", exc_info=True)

    def _reset_track_map_runtime(self) -> None:
        registry = self._get_registry()
        target = registry.get("track_map_replay_adapter") or registry.get(
            "track_map_store"
        )
        reset_for_replay = getattr(target, "reset_for_replay", None)
        if callable(reset_for_replay):
            try:
                reset_for_replay()
            except Exception:  # noqa: BLE001
                _LOGGER.debug("Track map replay reset failed", exc_info=True)

    async def _prepare_track_map_replay_index(self, index: ReplayIndex) -> None:
        adapter = self._get_registry().get("track_map_replay_adapter")
        prepare = getattr(adapter, "async_prepare_replay_index", None)
        if not callable(prepare):
            return
        try:
            result = prepare(index)
            if isawaitable(result):
                await result
        except Exception:  # noqa: BLE001
            _LOGGER.debug("Track map replay geometry preload failed", exc_info=True)

    async def _stop_active_replay_transport(self) -> None:
        transport, self._transport = self._transport, None
        if transport is not None:
            await transport.close()

        await self._live_bus.async_close()

        if self._playback_task is not None:
            self._playback_task.cancel()
            with suppress(asyncio.CancelledError):
                await self._playback_task
            self._playback_task = None

    def _ensure_replay_active(self) -> None:
        if not self._replay_active:
            self._original_transport_factory = self._live_bus._transport_factory
            self._replay_active = True
        self._live_bus.set_heartbeat_expectation(False)
        if self._live_state is not None:
            self._live_state.set_state(True, "replay")

    def _replay_transport_factory(self) -> ReplayTransport:
        if not self._replay_active or self._transport is None:
            _LOGGER.warning("Replay transport factory called without active transport")
            raise RuntimeError("Replay transport is not available")
        if self._transport._closed:
            _LOGGER.info("Replay transport is closed - stopping reconnect attempts")
            self._replay_active = False
            raise RuntimeError("Replay transport is closed - playback complete")
        return self._transport

    def _inject_initial_state(self, initial_state: dict[str, Any] | None) -> None:
        if not initial_state:
            return
        _LOGGER.info(
            "Injecting initial state for %d streams: %s",
            len(initial_state),
            list(initial_state.keys()),
        )
        # Bind the session and restore full lap evidence before merged timing
        # snapshots seed the latest lap and make the history appear non-empty.
        ordered = sorted(
            initial_state.items(),
            key=lambda item: _REPLAY_CONTEXT_ORDER.get(item[0], 3),
        )
        for stream, payload in ordered:
            if isinstance(payload, dict):
                self._live_bus.inject_message(
                    stream, timing_source_payload(stream, payload, snapshot=True)
                )

    def _inject_formation_ready_if_applicable(self, index: ReplayIndex) -> None:
        """Inject formation start state from the index, bypassing any HTTP probe.

        Called after _inject_initial_state so the tracker is already set up with
        session info and phase before we push the formation ready state.
        """
        if self._formation_tracker is None:
            return
        if index.formation_start_utc is None:
            return
        self._formation_tracker.inject_formation_ready(index.formation_start_utc)

    async def _start_transport(
        self,
        index: ReplayIndex,
        *,
        start_from_ms: int,
        include_start_frame: bool,
        paused: bool,
    ) -> None:
        self._transport = ReplayTransport(
            self._hass,
            index,
            start_from_session_start=False,
            start_from_ms=start_from_ms,
            include_start_frame=include_start_frame,
        )
        if paused:
            self._transport.pause()
        # Catch-up has already consumed source frames in the reset generation.
        # A transport handoff must not invalidate that exact prepared evidence.
        observation_epoch = getattr(self._live_bus, "observation_epoch", None)
        if isinstance(observation_epoch, str) and observation_epoch:
            await self._live_bus.swap_transport(
                self._replay_transport_factory,
                preserve_observation_epoch=observation_epoch,
            )
        else:
            await self._live_bus.swap_transport(self._replay_transport_factory)
        self._playback_task = self._hass.async_create_task(self._run_playback())

    async def async_seek_by(self, seconds: int) -> None:
        """Seek relative to the current or planned replay position."""
        index = self._session_manager.get_loaded_index()
        if index is None:
            raise RuntimeError("No replay index loaded")
        target_ms = self._current_or_pending_position_ms(index) + (int(seconds) * 1000)
        await self.async_seek_to_ms(target_ms)

    async def async_seek_to_position(self, position_s: float) -> None:
        """Seek to an absolute position in seconds from the replay start reference."""
        index = self._session_manager.get_loaded_index()
        if index is None:
            raise RuntimeError("No replay index loaded")
        playback_start_ms, _initial_state = self._resolve_playback_start(
            index, log=False
        )
        await self.async_seek_to_ms(playback_start_ms + round(float(position_s) * 1000))

    async def async_seek_to_ms(self, target_ms: int) -> None:
        """Seek to an absolute millisecond position within the loaded replay."""
        if self._session_manager.state not in (
            ReplayState.READY,
            ReplayState.PLAYING,
            ReplayState.PAUSED,
        ):
            raise RuntimeError("Replay must be loaded before seeking")

        index = self._session_manager.get_loaded_index()
        if index is None:
            raise RuntimeError("No replay index loaded")

        baseline_ms, initial_state = self._resolve_playback_start(index, log=False)
        target_ms = max(baseline_ms, min(int(target_ms), index.duration_ms))

        if self._session_manager.state == ReplayState.READY:
            self._pending_start_ms = target_ms
            self._set_state(ReplayState.READY)
            return

        previous_state = self._session_manager.state
        current_ms = self._current_or_pending_position_ms(index)
        if target_ms == current_ms:
            return

        await self._run_control_operation(
            partial(
                self._async_seek,
                index,
                baseline_ms,
                initial_state,
                current_ms,
                target_ms,
                previous_state,
            )
        )

    async def _async_seek(
        self,
        index: ReplayIndex,
        baseline_ms: int,
        initial_state: dict[str, Any] | None,
        current_ms: int,
        target_ms: int,
        previous_state: ReplayState,
        generation: int,
    ) -> None:
        if not self._control_is_current(index, generation):
            return
        self._set_state(ReplayState.SEEKING)
        self._pending_start_ms = target_ms

        await self._stop_active_replay_transport()
        if not self._control_is_current(index, generation):
            return

        checkpoint: dict[str, Any] | None = None
        if (
            target_ms > current_ms
            and target_ms - current_ms >= SEEK_CHECKPOINT_MIN_FORWARD_DELTA_MS
        ):
            checkpoint = _seek_state_checkpoint_for_ms(
                index.seek_checkpoints,
                after_ms=current_ms,
                target_ms=target_ms,
            )
        elif target_ms < current_ms:
            checkpoint = _seek_state_checkpoint_for_ms(
                index.seek_checkpoints,
                after_ms=baseline_ms,
                target_ms=target_ms,
            )

        if checkpoint is not None:
            checkpoint_ms = int(checkpoint["t"])
            await self._run_replay_reset_callbacks()
            if not self._control_is_current(index, generation):
                return
            self._inject_initial_state(checkpoint["state"])
            await self._prepare_track_map_replay_index(index)
            if not self._control_is_current(index, generation):
                return
            self._inject_formation_ready_if_applicable(index)
            await self._replay_frames_range(
                index,
                start_exclusive_ms=checkpoint_ms,
                end_inclusive_ms=target_ms,
                coalesce_position_z=True,
            )
        elif target_ms < current_ms:
            await self._run_replay_reset_callbacks()
            if not self._control_is_current(index, generation):
                return
            self._inject_initial_state(initial_state)
            await self._prepare_track_map_replay_index(index)
            if not self._control_is_current(index, generation):
                return
            self._inject_formation_ready_if_applicable(index)
            await self._replay_frames_range(
                index,
                start_exclusive_ms=baseline_ms,
                end_inclusive_ms=target_ms,
                coalesce_position_z=True,
            )
        else:
            await self._replay_frames_range(
                index,
                start_exclusive_ms=current_ms,
                end_inclusive_ms=target_ms,
                coalesce_position_z=True,
            )

        await asyncio.sleep(0)
        if not self._control_is_current(index, generation):
            return
        await self._start_transport(
            index,
            start_from_ms=target_ms,
            include_start_frame=False,
            paused=previous_state == ReplayState.PAUSED,
        )
        if not self._control_is_current(index, generation):
            return
        self._pending_start_ms = None
        self._set_state(previous_state)

    def _reset_formation_tracker(self) -> None:
        if self._formation_tracker is None:
            return
        try:
            self._formation_tracker.reset()
        except Exception:  # noqa: BLE001
            _LOGGER.debug(
                "Failed to reset formation tracker after replay", exc_info=True
            )

    async def async_prepare_and_load_session(self) -> None:
        """Stop live data, clear all sensors, then load the selected session.

        Called by the Load button so that sensors are empty and ready
        before the user presses Play.
        """
        if self._session_manager.state != ReplayState.SELECTED:
            raise RuntimeError("No session selected for loading")

        generation = await self._cancel_control_operation()
        if generation != self._control_generation:
            return
        # Lock replay state first so the supervisor cannot re-arm the bus
        # while we await async_close below
        self._pending_start_ms = None
        self._reset_track_map_runtime()
        if self._live_state is not None:
            self._live_state.set_state(False, "replay-preparing")

        # Close the old replay reader and playback monitor as well as the bus.
        # A session selection does not by itself stop its previous transport.
        await self._stop_active_replay_transport()
        if generation != self._control_generation:
            return
        if self._replay_active:
            self._live_bus._transport_factory = self._original_transport_factory
            self._original_transport_factory = None
            self._replay_active = False

        # Download and index the session
        await self._run_replay_reset_callbacks()
        if generation != self._control_generation:
            return
        await self._session_manager.async_load_session()
        if generation != self._control_generation:
            return

        # If loading failed (state reverted to SELECTED), release the
        # replay lock so the supervisor can resume live data
        if self._session_manager.state != ReplayState.READY:
            if self._live_state is not None:
                self._live_state.set_state(False, "replay-stopped")
            if self._on_replay_ended is not None:
                self._on_replay_ended()

    async def async_initialize(self) -> None:
        """Initialize the controller."""
        await self._session_manager.async_initialize()

    async def async_play(self) -> None:
        """Start playback of loaded session."""
        if self._session_manager.state != ReplayState.READY:
            raise RuntimeError("Session not ready for playback")

        index = self._session_manager.get_loaded_index()
        if not index:
            raise RuntimeError("No replay index loaded")

        await self._run_control_operation(partial(self._async_play, index))

    async def _async_play(self, index: ReplayIndex, generation: int) -> None:
        if not self._control_is_current(index, generation):
            return
        baseline_ms, initial_state = self._resolve_playback_start(index, log=True)
        start_from_ms = self._resolve_requested_start_ms(index)
        include_start_frame = start_from_ms <= baseline_ms
        self._set_state(ReplayState.SEEKING)
        self._ensure_replay_active()
        await self._stop_active_replay_transport()
        if not self._control_is_current(index, generation):
            return
        await self._run_replay_reset_callbacks()
        if not self._control_is_current(index, generation):
            return
        self._inject_initial_state(initial_state)
        await self._prepare_track_map_replay_index(index)
        if not self._control_is_current(index, generation):
            return
        self._inject_formation_ready_if_applicable(index)
        if start_from_ms > baseline_ms:
            await self._replay_frames_range(
                index,
                start_exclusive_ms=baseline_ms,
                end_inclusive_ms=start_from_ms,
                coalesce_position_z=True,
            )
            include_start_frame = False

        # Flush the last coalesced driver publication before playback resumes.
        await asyncio.sleep(0)
        if not self._control_is_current(index, generation):
            return
        await self._start_transport(
            index,
            start_from_ms=start_from_ms,
            include_start_frame=include_start_frame,
            paused=False,
        )
        if not self._control_is_current(index, generation):
            return
        self._pending_start_ms = None
        self._set_state(ReplayState.PLAYING)
        _LOGGER.info("Replay playback started")

    async def async_pause(self) -> None:
        """Pause playback."""
        if self._transport and self._session_manager.state == ReplayState.PLAYING:
            self._transport.pause()
            self._set_state(ReplayState.PAUSED)

    async def async_resume(self) -> None:
        """Resume playback."""
        if self._transport and self._session_manager.state == ReplayState.PAUSED:
            self._transport.resume()
            self._set_state(ReplayState.PLAYING)

    async def async_stop(self) -> None:
        """Stop playback and return to idle."""
        _LOGGER.info("Stopping replay playback")
        generation = await self._cancel_control_operation()
        if generation != self._control_generation:
            return
        had_replay_state = (
            self._replay_active
            or self._transport is not None
            or self._session_manager.get_loaded_index() is not None
        )
        # Claim explicit stop before cancellation can run the playback monitor's
        # natural-completion cleanup and wake live data a second time.
        self._set_state(ReplayState.IDLE)

        # IMPORTANT: Restore factory FIRST, then close bus to avoid race condition
        # where LiveSessionSupervisor restarts bus with old replay factory
        if self._replay_active:
            self._replay_active = False
            _LOGGER.debug("Restoring original transport factory and stopping LiveBus")
            # Restore factory BEFORE closing - prevents supervisor race condition
            if self._original_transport_factory is not None:
                self._live_bus._transport_factory = self._original_transport_factory
                self._original_transport_factory = None
            else:
                self._live_bus._transport_factory = None
            if self._transport:
                await self._transport.close()
                if generation != self._control_generation:
                    return
            # Now safe to close the bus
            await self._live_bus.async_close()
            if generation != self._control_generation:
                return

        self._transport = None

        if self._playback_task:
            self._playback_task.cancel()
            with suppress(asyncio.CancelledError):
                await self._playback_task
            if generation != self._control_generation:
                return
            self._playback_task = None

        self._pending_start_ms = None
        self._reset_track_map_runtime()
        if had_replay_state:
            await self._run_replay_reset_callbacks()
            if generation != self._control_generation:
                return

        # Restore live state to idle - let LiveSessionSupervisor control it
        if self._live_state is not None:
            _LOGGER.info("Restoring live_state to idle after replay stop")
            self._live_state.set_state(False, "replay-stopped")

        self._reset_formation_tracker()

        # Wake the supervisor so it can reconnect if a live session is active
        if self._on_replay_ended is not None:
            self._on_replay_ended()

        await self._session_manager.async_unload()

    async def async_close(self) -> None:
        """Stop replay resources without rearming live transport during unload."""
        self._on_replay_ended = None
        await self.async_stop()
        self._listeners.clear()

    async def _run_playback(self) -> None:
        """Background task - the LiveBus is already running with our transport."""
        try:
            # Just wait until the transport is closed (playback complete or stopped)
            # Use short interval to detect completion quickly and stop reconnect loop
            while self._transport and not self._transport._closed:
                await asyncio.sleep(0.25)
        except asyncio.CancelledError:
            return
        except Exception as err:
            _LOGGER.error("Replay playback error: %s", err)
        finally:
            # If playback ended naturally (not stopped by user), clean up properly
            if self._session_manager.state in (ReplayState.PLAYING, ReplayState.PAUSED):
                _LOGGER.info("Replay playback ended naturally - cleaning up")

                # IMPORTANT: Restore factory FIRST, then close bus to avoid race condition
                # where LiveSessionSupervisor restarts bus with old replay factory
                self._replay_active = False

                # Restore original transport factory (or None for SignalR fallback)
                # Do this BEFORE closing to prevent supervisor from restarting with replay factory
                if self._original_transport_factory is not None:
                    self._live_bus._transport_factory = self._original_transport_factory
                    self._original_transport_factory = None
                else:
                    # Explicitly set to None so live SignalR client is used on reconnect
                    self._live_bus._transport_factory = None

                # Now safe to close the bus - supervisor will use restored factory on restart
                await self._live_bus.async_close()

                # Clean up transport
                if self._transport:
                    self._transport = None

                await self._run_replay_reset_callbacks()

                # Restore live state
                if self._live_state is not None:
                    self._live_state.set_state(False, "replay-completed")

                self._reset_formation_tracker()
                self._reset_track_map_runtime()

                # Wake the supervisor so it can reconnect if a live session is active
                if self._on_replay_ended is not None:
                    self._on_replay_ended()

                # Update session state to IDLE (not READY - session is done)
                self._pending_start_ms = None
                self._set_state(ReplayState.IDLE)

                # Clean up cache
                await self._session_manager.async_unload()

    def get_sync_points(self) -> list[dict[str, int | float | str]]:
        """Return exact lap or qualifying starts relative to the replay baseline."""
        index = self._session_manager.get_loaded_index()
        session = self._session_manager.selected_session
        if index is None or session is None:
            return []

        session_kind = f"{session.session_type} {session.session_name}".lower()
        if "qualifying" in session_kind:
            marker_kind = (
                "sprint_qualifying_part"
                if "sprint" in session_kind
                else "qualifying_part"
            )
            markers = index.qualifying_part_start_ms or {}
        elif "race" in session_kind or "sprint" in session_kind:
            marker_kind = "lap"
            markers = index.lap_start_ms or {}
        else:
            return []

        playback_start_ms, _initial_state = self._resolve_playback_start(
            index, log=False
        )
        sync_points: list[dict[str, int | float | str]] = []
        for marker, timestamp_ms in sorted(markers.items()):
            if timestamp_ms < playback_start_ms or timestamp_ms > index.duration_ms:
                continue
            sync_points.append(
                {
                    "id": f"{marker_kind}:{marker}",
                    "kind": marker_kind,
                    "value": marker,
                    "position_s": round((timestamp_ms - playback_start_ms) / 1000, 3),
                }
            )
        return sync_points

    def get_planned_playback_details(self) -> dict[str, int]:
        """Return playback offsets/duration for the loaded index (if any)."""
        index = self._session_manager.get_loaded_index()
        if not index:
            return {}
        playback_start_ms, _initial_state = self._resolve_playback_start(
            index, log=False
        )
        position_ms = self._resolve_requested_start_ms(index)
        return {
            "session_start_ms": index.session_started_at_ms,
            "playback_start_ms": playback_start_ms,
            "position_ms": position_ms,
            "duration_ms": index.duration_ms,
        }

    def get_playback_status(self) -> dict:
        """Get current playback position and status."""
        if self._transport is not None:
            index = self._session_manager.get_loaded_index()
            session_start_ms = self._transport.get_session_start_offset_ms()
            playback_start_ms = self._transport.get_playback_start_offset_ms()
            duration_ms = self._transport.get_total_duration_ms()
            if index is not None:
                session_start_ms = index.session_started_at_ms
                playback_start_ms, _initial_state = self._resolve_playback_start(
                    index, log=False
                )
                duration_ms = index.duration_ms
            return {
                "position_ms": self._transport.get_playback_position_ms(),
                "session_start_ms": session_start_ms,
                "playback_start_ms": playback_start_ms,
                "duration_ms": duration_ms,
                "paused": self._transport.is_paused(),
                "elapsed_s": self._transport._get_elapsed_playback_time(),
            }

        index = self._session_manager.get_loaded_index()
        if index is None:
            return {"position_ms": 0, "duration_ms": 0, "paused": False, "elapsed_s": 0}

        playback_start_ms, _initial_state = self._resolve_playback_start(
            index, log=False
        )
        return {
            "position_ms": self._resolve_requested_start_ms(index),
            "session_start_ms": index.session_started_at_ms,
            "playback_start_ms": playback_start_ms,
            "duration_ms": index.duration_ms,
            "paused": self._session_manager.state == ReplayState.PAUSED,
            "elapsed_s": 0,
        }
