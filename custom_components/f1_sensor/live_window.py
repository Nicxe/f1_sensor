from __future__ import annotations

import asyncio
from collections.abc import Callable, Iterable
import contextlib
from contextlib import suppress
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta, timezone
import json
import logging
import re
import time
from typing import TYPE_CHECKING, Any, Protocol
from urllib.parse import urlsplit

from aiohttp import ClientSession
from homeassistant.util import dt as dt_util

from .archive import F1ArchiveClient
from .const import (
    DOMAIN,
    EVENT_TRACKER_ACTIVE_CACHE_TTL,
    EVENT_TRACKER_API_BASE_URL,
    EVENT_TRACKER_DEFAULT_API_KEY,
    EVENT_TRACKER_DEFAULT_LOCALE,
    EVENT_TRACKER_ENDPOINT,
    EVENT_TRACKER_ENV_REFRESH_TTL,
    EVENT_TRACKER_ENV_SOURCE_URL,
    EVENT_TRACKER_FALLBACK_ENABLED,
    EVENT_TRACKER_IDLE_CACHE_TTL,
    EVENT_TRACKER_MEETING_ENDPOINT_PREFIX,
    EVENT_TRACKER_REQUEST_TIMEOUT,
)
from .signalr import LiveBus, LiveConnectionState
from .stream_state import has_recent_stream_activity

if TYPE_CHECKING:
    from . import LiveSessionCoordinator
    from .live_delay import LiveDelayController

_LOGGER = logging.getLogger(f"custom_components.{DOMAIN}")

_NO_SPOILER_MANAGER_KEY = "no_spoiler_manager"

STATIC_BASE = "https://livetiming.formula1.com/static"
SESSION_END_STATES = {"Finished", "Finalised", "Ends"}
SESSION_RUNNING_STATES = {"Started", "Resumed"}
DEFAULT_PRE_WINDOW = timedelta(minutes=60)
DEFAULT_POST_WINDOW = timedelta(minutes=15)
POST_WINDOW_EXTENSION_CAP = timedelta(minutes=30)
POST_WINDOW_EXTENSION_STEP = timedelta(minutes=5)
PATHLESS_RACE_PROBE_HORIZON = timedelta(hours=2)
RACE_MAX_DURATION = timedelta(hours=3)
SESSION_END_DRAIN = timedelta(seconds=60)
SCHEDULE_RECONCILIATION_HORIZON = timedelta(hours=48)
SCHEDULE_TIME_MISMATCH_THRESHOLD = timedelta(minutes=5)
IDLE_REFRESH = timedelta(minutes=15)
ACTIVE_REFRESH = timedelta(seconds=20)
HEARTBEAT_DRAIN_SECONDS = 60.0
FALLBACK_WINDOW_DURATION = timedelta(minutes=20)
PRIMARY_RECOVERY_CHECK_INTERVAL = timedelta(minutes=1)
LIVE_DISCOVERY_TIMEOUT = timedelta(seconds=20)
LIVE_DISCOVERY_INTERVAL = IDLE_REFRESH
LIVE_ACTIVITY_STREAMS: tuple[str, ...] = (
    "SessionStatus",
    "SessionInfo",
    "RaceControlMessages",
    "TrackStatus",
    "TimingData",
    "TimingAppData",
    "DriverList",
    "LapCount",
    "WeatherData",
)


@dataclass
class SessionWindow:
    meeting_name: str
    session_name: str
    path: str
    start_utc: datetime
    end_utc: datetime
    connect_at: datetime
    disconnect_at: datetime
    meeting_key: int | None = None
    session_key: int | None = None

    @property
    def label(self) -> str:
        return f"{self.meeting_name} – {self.session_name}".strip(" –")


class LiveAvailabilityTracker:
    """Fan-out tracker so coordinators can react to live/offline transitions."""

    # Reasons that indicate replay mode is controlling state
    _REPLAY_REASONS = frozenset(
        {"replay", "replay-preparing", "replay-completed", "replay-stopped"}
    )

    def __init__(self) -> None:
        self._listeners: list[Callable[[bool, str | None], None]] = []
        self._feed_health_listeners: set[Callable[[], None]] = set()
        self._feed_healthy: bool | None = None
        self._state = False
        self._scheduled_idle = False
        self._reason: str | None = "init"
        self._replay_locked = False  # When True, only replay can change state
        self._replay_generation = 0

    @property
    def is_live(self) -> bool:
        return self._state

    @property
    def is_scheduled_idle(self) -> bool:
        """Return whether the schedule or a confirmed session end explains the pause."""
        return self._scheduled_idle

    @property
    def reason(self) -> str | None:
        return self._reason

    @property
    def replay_locked(self) -> bool:
        """True when replay controls the state and the supervisor should stay idle."""
        return self._replay_locked

    @property
    def replay_generation(self) -> int:
        """Identify replay takeovers, including those already stopped."""
        return self._replay_generation

    def set_state(
        self, is_live: bool, reason: str | None = None, *, scheduled_idle: bool = False
    ) -> None:
        is_replay_reason = reason in self._REPLAY_REASONS

        # If replay has locked the state, only replay reasons can change it
        if self._replay_locked and not is_replay_reason:
            _LOGGER.debug(
                "Live state change blocked (replay active): would change to %s (%s)",
                "LIVE" if is_live else "IDLE",
                reason,
            )
            return

        # Update replay lock based on reason
        if reason in ("replay", "replay-preparing"):
            if not self._replay_locked:
                self._replay_generation += 1
            self._replay_locked = True
        elif reason in ("replay-completed", "replay-stopped"):
            self._replay_locked = False

        if (
            self._state == is_live
            and (reason is None or reason == self._reason)
            and self._scheduled_idle == scheduled_idle
        ):
            return
        if self._state != is_live or is_replay_reason:
            self._feed_healthy = None
        self._state = is_live
        self._scheduled_idle = scheduled_idle
        self._reason = reason
        state_label = "LIVE" if is_live else "IDLE"
        if _LOGGER.isEnabledFor(logging.INFO):
            _LOGGER.info(
                "Live timing availability -> %s (%s)",
                state_label,
                reason or "no-reason",
            )
        for callback in list(self._listeners):
            try:
                callback(is_live, reason)
            except Exception:  # noqa: BLE001 - defensive
                _LOGGER.debug("Live availability listener raised", exc_info=True)

    def add_listener(
        self, callback: Callable[[bool, str | None], None]
    ) -> Callable[[], None]:
        self._listeners.append(callback)
        # Fire immediately with current state
        try:
            callback(self._state, self._reason)
        except Exception:  # noqa: BLE001
            _LOGGER.debug("Live availability listener failed on attach", exc_info=True)

        def _remove() -> None:
            try:
                if callback in self._listeners:
                    self._listeners.remove(callback)
            except Exception:  # noqa: BLE001
                _LOGGER.debug("Failed to remove availability listener", exc_info=True)

        return _remove

    def add_feed_health_listener(
        self, callback: Callable[[], None]
    ) -> Callable[[], None]:
        """Notify an observer when source activity changes within a live window."""
        self._feed_health_listeners.add(callback)
        return lambda: self._feed_health_listeners.discard(callback)

    def update_feed_health(self, healthy: bool) -> None:
        """Refresh entity observations without resetting live coordinators."""
        if self._feed_healthy is healthy:
            return
        self._feed_healthy = healthy
        for callback in tuple(self._feed_health_listeners):
            try:
                callback()
            except Exception:  # noqa: BLE001
                _LOGGER.debug("Feed health listener raised", exc_info=True)


def _parse_offset(offset: str | None) -> timedelta:
    if not offset:
        return timedelta()
    try:
        sign = -1 if offset.startswith("-") else 1
        parts = [
            abs(int(part))
            for part in offset.replace("+", "").replace("-", "").split(":")
            if part != ""
        ]
        if len(parts) == 1:
            hh, mm, ss = parts[0], 0, 0
        elif len(parts) == 2:
            hh, mm, ss = parts[0], parts[1], 0
        elif len(parts) >= 3:
            hh, mm, ss = parts[0], parts[1], parts[2]
        else:
            return timedelta()
        return timedelta(seconds=sign * (hh * 3600 + mm * 60 + ss))
    except Exception:  # noqa: BLE001
        return timedelta()


def _to_utc(date_str: str | None, gmt_offset: str | None) -> datetime | None:
    if not date_str:
        return None
    try:
        if date_str.endswith("Z"):
            dt_val = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
        else:
            dt_val = datetime.fromisoformat(date_str)
    except ValueError:
        return None
    try:
        offset = _parse_offset(gmt_offset)
        tzinfo = timezone(offset)
    except Exception:  # noqa: BLE001
        tzinfo = UTC
    if dt_val.tzinfo is None:
        dt_val = dt_val.replace(tzinfo=tzinfo)
    return dt_val.astimezone(UTC)


def _normalize_path(path: str | None) -> str | None:
    if not path:
        return None
    cleaned = path.strip().strip("/")
    if not cleaned:
        return None
    if not cleaned.endswith("/"):
        cleaned = f"{cleaned}/"
    return cleaned


def race_start_is_stale(event_utc: datetime, scheduled_start_utc: datetime) -> bool:
    """Some race archives include Started from before the connection window."""
    return event_utc < scheduled_start_utc - DEFAULT_PRE_WINDOW


def _ensure_sequence(value: Any) -> list:
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        try:
            return list(value.values())
        except Exception:  # noqa: BLE001
            return []
    return []


def _iter_meeting_sessions(index_payload: Any) -> Iterable[tuple[dict, dict]]:
    payload = index_payload or {}
    meetings = _ensure_sequence(payload.get("Meetings") or payload.get("meetings"))
    if meetings:
        for meeting in meetings:
            sessions = _ensure_sequence(
                meeting.get("Sessions") or meeting.get("sessions")
            )
            for session in sessions:
                yield meeting, session
        return
    # Fallback: some builds expose Sessions at root with embedded Meeting
    sessions = _ensure_sequence(payload.get("Sessions") or payload.get("sessions"))
    for session in sessions:
        meeting = session.get("Meeting") or session.get("meeting") or {}
        yield meeting, session


def _debug_payload_preview(payload: Any) -> str:
    try:
        if isinstance(payload, dict):
            keys = list(payload.keys())
            preview = {}
            for key in keys[:2]:
                preview[key] = payload.get(key)
            return json.dumps(
                {
                    "type": type(payload).__name__,
                    "keys": keys[:10],
                    "preview": preview,
                },
                default=str,
            )
        return f"type={type(payload).__name__}"
    except Exception:  # noqa: BLE001
        return "<unprintable>"


def build_session_windows(
    index_payload: Any,
    *,
    pre_window: timedelta = DEFAULT_PRE_WINDOW,
    post_window: timedelta = DEFAULT_POST_WINDOW,
) -> list[SessionWindow]:
    windows: list[SessionWindow] = []
    for meeting, session in _iter_meeting_sessions(index_payload):
        path = _normalize_path(session.get("Path"))
        start = _to_utc(session.get("StartDate"), session.get("GmtOffset"))
        end = _to_utc(session.get("EndDate"), session.get("GmtOffset")) or start
        if not start:
            continue
        if not end or end <= start:
            end = start + timedelta(hours=2)
        connect_at = start - pre_window
        disconnect_at = end + post_window
        windows.append(
            SessionWindow(
                meeting_name=(
                    meeting.get("Name") or meeting.get("OfficialName") or "F1"
                ).strip(),
                session_name=(
                    session.get("Name") or session.get("Type") or "Session"
                ).strip(),
                path=path or "",
                start_utc=start,
                end_utc=end,
                connect_at=connect_at,
                disconnect_at=disconnect_at,
                meeting_key=meeting.get("Key"),
                session_key=session.get("Key"),
            )
        )
    windows.sort(key=lambda w: w.start_utc)
    return windows


def _as_int(value: Any) -> int | None:
    try:
        if value is None:
            return None
        text = str(value).strip()
        if not text:
            return None
        return int(text)
    except (TypeError, ValueError):
        return None


def _clean_text(*values: Any, default: str = "") -> str:
    for value in values:
        if value is None:
            continue
        text = str(value).strip()
        if text:
            return text
    return default


def _normalize_match_text(value: Any) -> str:
    text = str(value or "").casefold().replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def _normalize_session_match_text(value: Any) -> str:
    text = _normalize_match_text(value)
    compact = text.replace(" ", "")
    aliases = {
        "fp1": "practice 1",
        "freepractice1": "practice 1",
        "firstpractice": "practice 1",
        "practice1": "practice 1",
        "fp2": "practice 2",
        "freepractice2": "practice 2",
        "secondpractice": "practice 2",
        "practice2": "practice 2",
        "fp3": "practice 3",
        "freepractice3": "practice 3",
        "thirdpractice": "practice 3",
        "practice3": "practice 3",
        "sprintq": "sprint qualifying",
        "sprintqualifying": "sprint qualifying",
        "sprintshootout": "sprint qualifying",
    }
    return aliases.get(compact, text)


def _keys_match(primary: SessionWindow, candidate: SessionWindow) -> bool:
    primary_meeting = _as_int(primary.meeting_key)
    candidate_meeting = _as_int(candidate.meeting_key)
    primary_session = _as_int(primary.session_key)
    candidate_session = _as_int(candidate.session_key)
    if primary_session is None or candidate_session is None:
        return False
    if primary_meeting is not None and candidate_meeting is not None:
        return (
            primary_meeting == candidate_meeting
            and primary_session == candidate_session
        )
    return primary_session == candidate_session


def _names_match(primary: SessionWindow, candidate: SessionWindow) -> bool:
    primary_meeting = _normalize_match_text(primary.meeting_name)
    candidate_meeting = _normalize_match_text(candidate.meeting_name)
    if primary_meeting and candidate_meeting and primary_meeting != candidate_meeting:
        return False
    primary_session = _normalize_session_match_text(primary.session_name)
    candidate_session = _normalize_session_match_text(candidate.session_name)
    return bool(primary_session and primary_session == candidate_session)


def _same_session(primary: SessionWindow, candidate: SessionWindow) -> bool:
    return _keys_match(primary, candidate) or _names_match(primary, candidate)


def _find_matching_window(
    primary: SessionWindow,
    candidates: list[SessionWindow],
) -> SessionWindow | None:
    for candidate in candidates:
        if _keys_match(primary, candidate):
            return candidate
    for candidate in candidates:
        if _names_match(primary, candidate):
            return candidate
    return None


def _window_times_differ(
    primary: SessionWindow,
    candidate: SessionWindow,
    *,
    threshold: timedelta = SCHEDULE_TIME_MISMATCH_THRESHOLD,
) -> bool:
    start_delta = abs(primary.start_utc - candidate.start_utc)
    end_delta = abs(primary.end_utc - candidate.end_utc)
    return start_delta > threshold or end_delta > threshold


def _merge_index_metadata(
    primary: SessionWindow,
    candidate: SessionWindow,
) -> SessionWindow:
    return replace(
        candidate,
        meeting_name=primary.meeting_name or candidate.meeting_name,
        session_name=primary.session_name or candidate.session_name,
        path=primary.path or candidate.path,
        meeting_key=primary.meeting_key
        if primary.meeting_key is not None
        else candidate.meeting_key,
        session_key=primary.session_key
        if primary.session_key is not None
        else candidate.session_key,
    )


@dataclass
class ScheduleFetchResult:
    windows: list[SessionWindow]
    source: str
    index_http_status: int | None = None
    last_error: str | None = None

    @property
    def confirms_schedule(self) -> bool:
        """Only usable sessions from a successful source can establish a quiet period."""
        return (
            bool(self.windows)
            and self.last_error is None
            and (self.source != "index" or self.index_http_status == 200)
        )


class LiveScheduleSource(Protocol):
    async def async_fetch_windows(
        self,
        *,
        pre_window: timedelta,
        post_window: timedelta,
        active: bool = False,
    ) -> ScheduleFetchResult:
        """Return schedule windows for this source."""


class IndexScheduleSource:
    """Primary schedule source backed by LiveTiming Index.json."""

    def __init__(self, session_coord: LiveSessionCoordinator) -> None:
        self._session_coord = session_coord

    async def async_fetch_windows(
        self,
        *,
        pre_window: timedelta,
        post_window: timedelta,
        active: bool = False,
    ) -> ScheduleFetchResult:
        del active
        data = getattr(self._session_coord, "data", None)
        year = dt_util.utcnow().year
        if not data or getattr(self._session_coord, "year", year) != year:
            try:
                await self._session_coord.async_refresh()
                data = getattr(self._session_coord, "data", None)
            except Exception as err:  # noqa: BLE001
                return ScheduleFetchResult(
                    windows=[],
                    source="index",
                    index_http_status=getattr(
                        self._session_coord, "last_http_status", None
                    ),
                    last_error=str(err),
                )
        try:
            windows = build_session_windows(
                data, pre_window=pre_window, post_window=post_window
            )
            # Keep usable rows for scheduling, but an undated session could be live.
            all_sessions_parsed = len(windows) == sum(
                1 for _ in _iter_meeting_sessions(data)
            )
        except (AttributeError, TypeError, ValueError):
            return ScheduleFetchResult(
                windows=[],
                source="index",
                index_http_status=getattr(
                    self._session_coord, "last_http_status", None
                ),
                last_error="invalid-index-schedule",
            )
        error = None
        if not all_sessions_parsed:
            error = "invalid-index-schedule"
        elif windows and not getattr(
            self._session_coord, "last_index_fetch_succeeded", True
        ):
            error = "using-cached-index-after-failed-refresh"
        return ScheduleFetchResult(
            windows=windows,
            source="index",
            index_http_status=getattr(self._session_coord, "last_http_status", None),
            last_error=error,
        )


class _EventTrackerHttpError(RuntimeError):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(f"HTTP {status}: {message}")
        self.status = status


class EventTrackerScheduleSource:
    """Secondary schedule source backed by api.formula1.com event-tracker."""

    def __init__(
        self,
        http_session: ClientSession,
        *,
        fallback_enabled: bool = EVENT_TRACKER_FALLBACK_ENABLED,
        base_url: str = EVENT_TRACKER_API_BASE_URL,
        endpoint: str = EVENT_TRACKER_ENDPOINT,
        meeting_endpoint_prefix: str = EVENT_TRACKER_MEETING_ENDPOINT_PREFIX,
        api_key: str = EVENT_TRACKER_DEFAULT_API_KEY,
        locale: str = EVENT_TRACKER_DEFAULT_LOCALE,
        request_timeout: int = EVENT_TRACKER_REQUEST_TIMEOUT,
        active_cache_ttl: int = EVENT_TRACKER_ACTIVE_CACHE_TTL,
        idle_cache_ttl: int = EVENT_TRACKER_IDLE_CACHE_TTL,
        env_refresh_ttl: int = EVENT_TRACKER_ENV_REFRESH_TTL,
        env_source_url: str = EVENT_TRACKER_ENV_SOURCE_URL,
    ) -> None:
        self._http = http_session
        self._enabled = bool(fallback_enabled)
        candidate_base_url = str(base_url).rstrip("/")
        self._base_url = (
            candidate_base_url
            if self._is_allowed_base_url(candidate_base_url)
            else EVENT_TRACKER_API_BASE_URL.rstrip("/")
        )
        self._endpoint = self._normalize_endpoint(endpoint)
        self._meeting_endpoint_prefix = self._normalize_endpoint(
            meeting_endpoint_prefix
        )
        self._api_key = str(api_key or "").strip()
        self._locale = str(locale or "en").strip() or "en"
        self._timeout = int(10 if request_timeout is None else request_timeout)
        self._active_cache_ttl = max(
            0, int(60 if active_cache_ttl is None else active_cache_ttl)
        )
        self._idle_cache_ttl = max(
            0, int(900 if idle_cache_ttl is None else idle_cache_ttl)
        )
        self._env_refresh_ttl = max(
            60, int(3600 if env_refresh_ttl is None else env_refresh_ttl)
        )
        self._env_source_url = str(env_source_url or EVENT_TRACKER_ENV_SOURCE_URL)

        self._cache_expires_at = 0.0
        self._cache_result = ScheduleFetchResult(windows=[], source="event_tracker")
        self._last_env_refresh = 0.0

    @staticmethod
    def _normalize_endpoint(value: str) -> str:
        text = str(value or "").strip()
        if not text:
            return "/"
        if not text.startswith("/"):
            text = f"/{text}"
        return text

    @staticmethod
    def _is_allowed_base_url(value: str) -> bool:
        """Allow API keys only on HTTPS Formula 1 hosts."""
        parsed = urlsplit(value)
        hostname = (parsed.hostname or "").rstrip(".").lower()
        return (
            parsed.scheme == "https"
            and parsed.username is None
            and parsed.password is None
            and not parsed.query
            and not parsed.fragment
            and (hostname == "formula1.com" or hostname.endswith(".formula1.com"))
        )

    @staticmethod
    def _extract_env_value(raw_text: str, key: str) -> str | None:
        patterns = (
            rf'{re.escape(key)}":"(?P<value>[^"]+)"',
            rf'{re.escape(key)}\\":\\"(?P<value>[^"\\]+)\\"',
        )
        for pattern in patterns:
            match = re.search(pattern, raw_text)
            if not match:
                continue
            value = match.group("value").replace("\\/", "/").strip()
            if value:
                return value
        return None

    async def _refresh_dynamic_config(self, *, force: bool = False) -> None:
        now = time.monotonic()
        if not force and now - self._last_env_refresh < self._env_refresh_ttl:
            return
        self._last_env_refresh = now
        if not self._env_source_url:
            return
        try:
            async with asyncio.timeout(self._timeout):
                async with self._http.get(self._env_source_url) as resp:
                    if resp.status != 200:
                        return
                    text = await resp.text()
        except Exception:  # noqa: BLE001
            return

        updated = False
        base_url = self._extract_env_value(text, "PUBLIC_GLOBAL_APIGEE_BASEURL")
        endpoint = self._extract_env_value(text, "PUBLIC_GLOBAL_EVENTTRACKER_ENDPOINT")
        meeting_prefix = self._extract_env_value(
            text, "PUBLIC_GLOBAL_EVENTTRACKER_MEETINGENDPOINT"
        )
        api_key = self._extract_env_value(text, "PUBLIC_GLOBAL_EVENTTRACKER_APIKEY")
        if base_url:
            candidate_base_url = base_url.rstrip("/")
            if not self._is_allowed_base_url(candidate_base_url):
                _LOGGER.warning("Ignored unsafe event-tracker API base URL")
                return
            self._base_url = candidate_base_url
            updated = True
        if endpoint:
            self._endpoint = self._normalize_endpoint(endpoint)
            updated = True
        if meeting_prefix:
            self._meeting_endpoint_prefix = self._normalize_endpoint(meeting_prefix)
            updated = True
        if api_key:
            self._api_key = api_key
            updated = True
        if updated and _LOGGER.isEnabledFor(logging.INFO):
            _LOGGER.info("Updated event-tracker fallback configuration from live-lite")

    def _build_url(self, endpoint: str) -> str:
        return f"{self._base_url}{endpoint}"

    def _meeting_endpoint(self, meeting_key: int) -> str:
        prefix = self._meeting_endpoint_prefix
        if "{meeting_key}" in prefix:
            return prefix.format(meeting_key=meeting_key)
        if not prefix.endswith("/"):
            prefix = f"{prefix}/"
        return f"{prefix}{meeting_key}"

    async def _fetch_tracker_json(
        self,
        endpoint: str,
        *,
        allow_retry: bool = True,
        endpoint_kind: str = "direct",
        meeting_key: int | None = None,
    ) -> dict:
        headers = {
            "apiKey": self._api_key,
            "locale": self._locale,
        }
        url = self._build_url(endpoint)
        async with asyncio.timeout(self._timeout):
            async with self._http.get(url, headers=headers) as resp:
                text = await resp.text()
                if resp.status != 200:
                    preview = (text or "").strip()[:200]
                    if allow_retry and resp.status in (401, 403):
                        old_endpoint = self._endpoint
                        old_meeting_prefix = self._meeting_endpoint_prefix
                        await self._refresh_dynamic_config(force=True)
                        retry_endpoint = endpoint
                        if endpoint_kind == "root" and old_endpoint == endpoint:
                            retry_endpoint = self._endpoint
                        elif (
                            endpoint_kind == "meeting"
                            and meeting_key is not None
                            and old_meeting_prefix
                        ):
                            retry_endpoint = self._meeting_endpoint(meeting_key)
                        return await self._fetch_tracker_json(
                            retry_endpoint,
                            allow_retry=False,
                            endpoint_kind=endpoint_kind,
                            meeting_key=meeting_key,
                        )
                    raise _EventTrackerHttpError(
                        resp.status, preview or "unknown-error"
                    )
        payload = json.loads((text or "null").lstrip("\ufeff"))
        if not isinstance(payload, dict):
            raise RuntimeError("event-tracker payload is not a dict")
        return payload

    @staticmethod
    def _extract_meeting_key(payload: dict | None) -> int | None:
        if not isinstance(payload, dict):
            return None
        season_ctx = payload.get("seasonContext") or {}
        meeting_ctx = payload.get("meetingContext") or {}
        for candidate in (
            season_ctx.get("currentOrNextMeetingKey"),
            meeting_ctx.get("meetingKey"),
            payload.get("fomRaceId"),
        ):
            meeting_key = _as_int(candidate)
            if meeting_key is not None:
                return meeting_key
        return None

    @staticmethod
    def _extract_timetables(payload: dict | None) -> list[dict]:
        if not isinstance(payload, dict):
            return []
        season_ctx = payload.get("seasonContext") or {}
        event = payload.get("event") or {}
        meeting_ctx = payload.get("meetingContext") or {}
        for candidate in (
            season_ctx.get("timetables"),
            event.get("timetables"),
            meeting_ctx.get("timetables"),
        ):
            if isinstance(candidate, list):
                rows = [item for item in candidate if isinstance(item, dict)]
                if rows:
                    return rows
        return []

    @staticmethod
    def _extract_meeting_name(payload: dict | None) -> str:
        if not isinstance(payload, dict):
            return "F1"
        race = payload.get("race") or {}
        event = payload.get("event") or {}
        meeting_ctx = payload.get("meetingContext") or {}
        return _clean_text(
            race.get("meetingOfficialName"),
            race.get("meetingName"),
            event.get("meetingOfficialName"),
            event.get("meetingName"),
            meeting_ctx.get("meetingKey"),
            default="F1",
        )

    def _windows_from_payload(
        self,
        payload: dict | None,
        *,
        pre_window: timedelta,
        post_window: timedelta,
        meeting_key: int | None = None,
    ) -> list[SessionWindow]:
        timetables = self._extract_timetables(payload)
        meeting_name = self._extract_meeting_name(payload)
        if meeting_key is None:
            meeting_key = self._extract_meeting_key(payload)
        windows: list[SessionWindow] = []
        for item in timetables:
            start = _to_utc(item.get("startTime"), item.get("gmtOffset"))
            end = _to_utc(item.get("endTime"), item.get("gmtOffset")) or start
            if not start:
                continue
            if not end or end <= start:
                end = start + timedelta(hours=2)
            session_name = _clean_text(
                item.get("description"),
                item.get("shortName"),
                item.get("sessionType"),
                item.get("session"),
                default="Session",
            )
            windows.append(
                SessionWindow(
                    meeting_name=meeting_name,
                    session_name=session_name,
                    path="",
                    start_utc=start,
                    end_utc=end,
                    connect_at=start - pre_window,
                    disconnect_at=end + post_window,
                    meeting_key=meeting_key,
                    session_key=_as_int(item.get("meetingSessionKey")),
                )
            )
        windows.sort(key=lambda w: w.start_utc)
        return windows

    async def async_fetch_windows(
        self,
        *,
        pre_window: timedelta,
        post_window: timedelta,
        active: bool = False,
    ) -> ScheduleFetchResult:
        if not self._enabled:
            return ScheduleFetchResult(
                windows=[],
                source="event_tracker",
                last_error="fallback-disabled",
            )

        now_mono = time.monotonic()
        if now_mono < self._cache_expires_at:
            return self._cache_result

        ttl = self._active_cache_ttl if active else self._idle_cache_ttl
        await self._refresh_dynamic_config()

        errors: list[str] = []
        windows: list[SessionWindow] = []
        meeting_key: int | None = None

        try:
            schedule_payload = await self._fetch_tracker_json(
                self._endpoint,
                endpoint_kind="root",
            )
            meeting_key = self._extract_meeting_key(schedule_payload)
            windows = self._windows_from_payload(
                schedule_payload,
                pre_window=pre_window,
                post_window=post_window,
                meeting_key=meeting_key,
            )
        except Exception as err:  # noqa: BLE001
            errors.append(f"root:{err}")
            schedule_payload = None

        if not windows and meeting_key is None:
            meeting_key = self._extract_meeting_key(schedule_payload)
        if not windows and meeting_key is not None:
            try:
                schedule_payload = await self._fetch_tracker_json(
                    self._meeting_endpoint(meeting_key),
                    endpoint_kind="meeting",
                    meeting_key=meeting_key,
                )
                windows = self._windows_from_payload(
                    schedule_payload,
                    pre_window=pre_window,
                    post_window=post_window,
                    meeting_key=meeting_key,
                )
            except Exception as err:  # noqa: BLE001
                errors.append(f"meeting:{err}")

        if windows and len(windows) != len(self._extract_timetables(schedule_payload)):
            errors.append("invalid-event-tracker-schedule")
        result = ScheduleFetchResult(
            windows=windows,
            source="event_tracker",
            last_error=("; ".join(errors) if errors else None),
        )
        self._cache_result = result
        self._cache_expires_at = now_mono + float(ttl)
        return result


def _build_static_url(path: str, resource: str) -> str:
    normalized = path.strip("/")
    return f"{STATIC_BASE}/{normalized}/{resource}"


def _clock_finished(clock: dict | None) -> bool:
    if not isinstance(clock, dict):
        return False
    try:
        remaining = clock.get("Remaining") or ""
        extrapolating = bool(clock.get("Extrapolating"))
        if extrapolating:
            return False
        parts = remaining.split(":")
        if len(parts) != 3:
            return False
        hours, minutes, seconds = (int(part) for part in parts)
        return hours == minutes == seconds == 0
    except Exception:  # noqa: BLE001
        return False


def _session_status_running(status_payload: dict | None) -> bool:
    if not isinstance(status_payload, dict):
        return False
    status = str(status_payload.get("Status") or "").strip()
    started = str(status_payload.get("Started") or "").strip()
    return status in SESSION_RUNNING_STATES or started in SESSION_RUNNING_STATES


def _session_final_status(status_payload: dict | None) -> str | None:
    if not isinstance(status_payload, dict):
        return None
    values = {
        str(status_payload.get(field) or "").strip()
        for field in ("Status", "Message", "Started")
    }
    for status in ("Ends", "Finalised"):
        if status in values:
            return status
    return None


def _session_data_race_start(session_data: dict | None) -> datetime | None:
    if not isinstance(session_data, dict):
        return None
    series = session_data.get("StatusSeries")
    if isinstance(series, dict):
        items = series.values()
    elif isinstance(series, list):
        items = series
    else:
        return None
    starts: list[datetime] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        if str(item.get("SessionStatus") or "").strip() != "Started":
            continue
        started_at = _to_utc(str(item.get("Utc") or ""), None)
        if started_at is not None:
            starts.append(started_at)
    return min(starts) if starts else None


def _window_identity(window: SessionWindow) -> tuple[Any, ...]:
    if window.meeting_key is not None and window.session_key is not None:
        return (window.meeting_key, window.session_key)
    return (
        window.meeting_name.casefold(),
        window.session_name.casefold(),
        window.start_utc,
    )


def _live_session_info(payload: Any) -> dict[str, Any] | None:
    """Exclude retained replay identity from live lifecycle ownership."""
    if not isinstance(payload, dict):
        return None
    observation = payload.get("_f1_observation")
    context = observation.get("context") if isinstance(observation, dict) else None
    if payload.get("_f1_source_domain") == "replay_offset" or (
        isinstance(context, dict) and context.get("source") != "live"
    ):
        return None
    return payload


@dataclass
class _LiveSessionStatus:
    """Keep session identity with status across incremental stream updates."""

    session_key: int | None = None
    payload: dict[str, Any] | None = None
    completion_status: str | None = None
    started: bool = False
    info: dict[str, Any] | None = None
    source_time: float | None = None
    explicit_status: bool = False
    info_time: float | None = None
    identity_time: float | None = None
    retired_keys: set[int] = field(default_factory=set)

    def update_info(self, payload: Any) -> None:
        if not isinstance(payload, dict):
            return
        if "Key" in payload and (
            _as_int(payload["Key"]) is None
            or _as_int(payload["Key"]) in self.retired_keys
        ):
            return
        source_time = payload.get("_f1_source_time")
        if isinstance(source_time, (int, float)):
            known_times = [
                timestamp
                for timestamp in (self.info_time, self.source_time)
                if timestamp is not None
            ]
            if known_times and source_time < max(known_times):
                return
            self.info_time = float(source_time)
        if "Key" in payload:
            session_key = _as_int(payload["Key"])
            if session_key is None:
                return
            if session_key in self.retired_keys:
                return
            if session_key != self.session_key:
                if self.session_key is not None:
                    self.retired_keys.add(self.session_key)
                self.session_key = session_key
                self.payload = None
                self.completion_status = None
                self.started = False
                self.info = None
                self.source_time = None
                self.explicit_status = False
                self.identity_time = (
                    float(source_time)
                    if isinstance(source_time, (int, float))
                    else None
                )
        self.info = {**(self.info or {}), **payload}
        if "SessionStatus" in payload and (
            self.payload is None or isinstance(source_time, (int, float))
        ):
            # Same-session snapshots can lag behind the live status stream.
            self.update_status(
                {
                    "Status": payload["SessionStatus"],
                    **{
                        key: payload[key]
                        for key in ("_f1_source_time", "_f1_snapshot")
                        if key in payload
                    },
                },
                allow_resume=False,
            )

    def update_status(self, payload: Any, *, allow_resume: bool = True) -> None:
        if not isinstance(payload, dict) or self.session_key is None:
            return
        source_time = payload.get("_f1_source_time")
        previous_time = self.source_time
        if isinstance(source_time, (int, float)):
            known_times = [
                timestamp
                for timestamp in (self.source_time, self.identity_time)
                if timestamp is not None
            ]
            if known_times and source_time < max(known_times):
                return
        status = str(payload.get("Status") or payload.get("Message") or "").strip()
        if (
            payload.get("_f1_snapshot")
            and (self.explicit_status or self.source_time is not None)
            and not isinstance(source_time, (int, float))
        ):
            return
        if (
            self.completion_status is not None
            and payload.get("_f1_snapshot")
            and status in SESSION_RUNNING_STATES
            and (
                not isinstance(source_time, (int, float))
                or previous_time is not None
                and source_time <= previous_time
            )
        ):
            return
        if isinstance(source_time, (int, float)):
            self.source_time = float(source_time)
        self.payload = {**(self.payload or {}), **payload}
        if allow_resume and status and not payload.get("_f1_snapshot"):
            self.explicit_status = True
        if status in SESSION_RUNNING_STATES or (
            status == "Inactive"
            and str(payload.get("Started") or "").strip() in {"Started", "Finished"}
        ):
            self.started = True
        if status in {"Aborted", "Finished", "Finalised", "Ends"}:
            self.started = True
        final_status = _session_final_status(payload)
        if final_status is not None:
            if self.completion_status != "Ends":
                self.completion_status = final_status
        elif allow_resume and isinstance(payload, dict):
            if any(
                str(payload.get(field) or "").strip() in SESSION_RUNNING_STATES
                for field in ("Status", "Message")
            ):
                self.completion_status = None

    def update_data(self, payload: Any) -> None:
        """Use dated lifecycle history to order reconnect snapshots safely."""
        if not isinstance(payload, dict):
            return
        series = payload.get("StatusSeries")
        values = series.values() if isinstance(series, dict) else series
        if not isinstance(values, (list, tuple)) and not isinstance(series, dict):
            return
        events = []
        for item in values:
            if not isinstance(item, dict) or not item.get("SessionStatus"):
                continue
            raw_time = item.get("Utc")
            event_time = _to_utc(raw_time if isinstance(raw_time, str) else None, None)
            if event_time is not None:
                events.append((event_time.timestamp(), item["SessionStatus"]))
        for timestamp, status in sorted(events):
            self.update_status(
                {
                    "Status": status,
                    "_f1_source_time": timestamp,
                    "_f1_snapshot": bool(payload.get("_f1_snapshot")),
                }
            )

    def owns(self, window: SessionWindow) -> bool:
        """Recognise a started session across pauses and transport recovery."""
        return (
            self.started
            and self.session_key is not None
            and self.session_key == _as_int(window.session_key)
        )

    def finalised(self, window: SessionWindow) -> bool:
        session_key = _as_int(window.session_key)
        return (
            session_key is not None
            and self.session_key == session_key
            and self.completion_status is not None
        )

    def ended(self, window: SessionWindow) -> bool:
        # Finished also marks qualifying/testing breaks; Finalised can precede
        # Ends by several minutes. Only Ends starts the final live-data drain.
        return self.finalised(window) and self.completion_status == "Ends"


class LiveSessionSupervisor:
    """Coordinates when the SignalR connection should run."""

    def __init__(
        self,
        hass,
        session_coord: LiveSessionCoordinator,
        bus: LiveBus,
        *,
        http_session: ClientSession,
        archive_client: F1ArchiveClient | None = None,
        delay_controller: LiveDelayController | None = None,
        index_source: LiveScheduleSource | None = None,
        fallback_source: LiveScheduleSource | None = None,
        pre_window: timedelta = DEFAULT_PRE_WINDOW,
        post_window: timedelta = DEFAULT_POST_WINDOW,
    ) -> None:
        self._hass = hass
        self._session_coord = session_coord
        self._bus = bus
        self._http = http_session
        self._archive_client = archive_client
        self._delay_controller = delay_controller
        self._index_source = index_source or IndexScheduleSource(session_coord)
        self._fallback_source = fallback_source
        self._pre_window = pre_window
        self._post_window = post_window
        self._task: asyncio.Task | None = None
        self._stopped = False
        self._current_window: SessionWindow | None = None
        self._current_window_source: str = "none"
        self._last_event_tracker_window: SessionWindow | None = None
        self._availability = LiveAvailabilityTracker()
        self._schedule_source: str = "none"
        self._index_http_status: int | None = None
        self._fallback_active = False
        self._last_schedule_error: str | None = None
        self._last_primary_recovery_check = 0.0
        self._terminal_sessions: set[tuple[Any, ...]] = set()
        self._terminal_source_times: dict[tuple[Any, ...], float] = {}
        self._observed_status: _LiveSessionStatus | None = None
        self._observed_generation = self._availability.replay_generation
        self._known_windows: list[SessionWindow] = []
        self._has_confirmed_schedule = False
        self._last_live_probe: float | None = None
        self._monitor_needs_fresh_info = False
        # Throttle noisy logs (e.g. missing index at season rollover)
        self._log_throttle: dict[str, float] = {}
        # Event used to interrupt sleep cycles (e.g. after replay ends)
        self._wake_event = asyncio.Event()

    def _should_log(self, key: str, *, interval_seconds: float) -> bool:
        now = time.monotonic()
        last = self._log_throttle.get(key, 0.0)
        if now - last < interval_seconds:
            return False
        self._log_throttle[key] = now
        return True

    @property
    def availability(self) -> LiveAvailabilityTracker:
        return self._availability

    @property
    def current_window(self) -> SessionWindow | None:
        return self._current_window

    @property
    def current_window_source(self) -> str:
        return self._current_window_source

    @property
    def schedule_source(self) -> str:
        return self._schedule_source

    @property
    def index_http_status(self) -> int | None:
        return self._index_http_status

    @property
    def fallback_active(self) -> bool:
        return self._fallback_active

    @property
    def last_schedule_error(self) -> str | None:
        return self._last_schedule_error

    @property
    def fallback_source(self) -> LiveScheduleSource | None:
        return self._fallback_source

    def _set_schedule_state(
        self,
        *,
        source: str,
        fallback_active: bool,
        index_http_status: int | None = None,
        error: str | None = None,
        log_context: str | None = None,
    ) -> None:
        prev_source = self._schedule_source
        self._schedule_source = source
        self._fallback_active = fallback_active
        self._index_http_status = index_http_status
        self._last_schedule_error = error
        if source == "index" and prev_source != "index":
            if prev_source == "event_tracker":
                _LOGGER.info("switching back to index source")
            else:
                _LOGGER.info("schedule source selected: index")
            return
        if source == "event_tracker" and prev_source != "event_tracker":
            _LOGGER.info(
                "schedule source selected: event_tracker (%s)",
                log_context or "index-unavailable",
            )
            return
        if source == "none" and prev_source != "none":
            _LOGGER.info("schedule source selected: none (fail-closed idle)")

    @property
    def _is_no_spoiler_active(self) -> bool:
        """Return True when No Spoiler Mode is active."""
        try:
            mgr = (self._hass.data.get(DOMAIN) or {}).get(_NO_SPOILER_MANAGER_KEY)
            return mgr is not None and bool(mgr.is_active)
        except Exception:  # noqa: BLE001
            return False

    def wake(self) -> None:
        """Interrupt the supervisor sleep cycle so it re-evaluates immediately."""
        self._wake_event.set()

    async def _interruptible_sleep(self, seconds: float) -> None:
        """Sleep that can be interrupted by wake()."""
        try:
            async with asyncio.timeout(seconds):
                await self._wake_event.wait()
        except TimeoutError:
            pass
        finally:
            self._wake_event.clear()

    async def async_start(self) -> None:
        if self._task is None or self._task.done():
            self._task = self._hass.loop.create_task(self._runner())

    async def async_close(self) -> None:
        self._stopped = True
        if self._task:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
            self._task = None

    async def _runner(self) -> None:
        with suppress(asyncio.CancelledError):
            while not self._stopped:
                window, source = await self._resolve_window()
                now = dt_util.utcnow()
                if window is None or now < window.connect_at:
                    discovered = await self._discover_live_window()
                    if discovered is not None:
                        window, source = discovered
                        now = dt_util.utcnow()
                if window is None:
                    self._availability.set_state(
                        False,
                        "no-session-found",
                        scheduled_idle=self._has_confirmed_schedule
                        and not self._is_no_spoiler_active,
                    )
                    await self._interruptible_sleep(IDLE_REFRESH.total_seconds())
                    continue
                if now < window.connect_at:
                    wait = max(
                        30.0,
                        min(
                            IDLE_REFRESH.total_seconds(),
                            (window.connect_at - now).total_seconds(),
                        ),
                    )
                    _LOGGER.debug(
                        "Next session %s opens in %.0fs (connect window %s – %s)",
                        window.label,
                        wait,
                        window.connect_at.isoformat(),
                        window.disconnect_at.isoformat(),
                    )
                    self._availability.set_state(
                        False,
                        f"waiting-{window.session_name}",
                        scheduled_idle=self._has_confirmed_schedule
                        and not self._is_no_spoiler_active,
                    )
                    await self._interruptible_sleep(wait)
                    continue
                # Defer activation while replay controls the bus
                if self._availability.replay_locked:
                    await self._interruptible_sleep(ACTIVE_REFRESH.total_seconds())
                    continue
                # Defer activation while No Spoiler Mode is active
                if self._is_no_spoiler_active:
                    self._availability.set_state(False, "no-spoiler")
                    await self._interruptible_sleep(IDLE_REFRESH.total_seconds())
                    continue
                await self._activate_window(window, source=source)

    async def _select_window(
        self,
        windows: list[SessionWindow],
        *,
        source: str,
    ) -> SessionWindow | None:
        active = self._live_window(windows)
        if active is not None:
            return active
        if not windows:
            return None
        now = dt_util.utcnow()
        upcoming = [
            window
            for window in windows
            if now <= window.disconnect_at
            and _window_identity(window) not in self._terminal_sessions
        ]
        if not upcoming:
            last = windows[-1]
            if (
                source == "index"
                and _window_identity(last) not in self._terminal_sessions
            ):
                extension_reason: str | None = None
                if last.path and await self._session_active(last):
                    extension_reason = "SessionStatus still active"
                elif (
                    not last.path
                    and "race" in last.session_name.casefold()
                    and now <= last.end_utc + PATHLESS_RACE_PROBE_HORIZON
                ):
                    extension_reason = "recent Race has no archive path"
                if extension_reason is not None:
                    extended = replace(
                        last,
                        connect_at=min(last.connect_at, now - timedelta(minutes=5)),
                        disconnect_at=now + FALLBACK_WINDOW_DURATION,
                    )
                    _LOGGER.info(
                        "Extending session window for %s until %s (%s)",
                        extended.label,
                        extended.disconnect_at.isoformat(),
                        extension_reason,
                    )
                    return extended
            if self._should_log(
                f"all_sessions_finished_{source}", interval_seconds=1800
            ):
                _LOGGER.info(
                    "All sessions for source %s are finished (last disconnect %s UTC)",
                    source,
                    last.disconnect_at.isoformat(),
                )
            return None
        window = upcoming[0]
        _LOGGER.debug(
            "Selected session window %s from %s (start %s, end %s, connect %s, disconnect %s, now %s)",
            window.label,
            source,
            window.start_utc.isoformat(),
            window.end_utc.isoformat(),
            window.connect_at.isoformat(),
            window.disconnect_at.isoformat(),
            now.isoformat(),
        )
        return window

    def _status_observer(self) -> _LiveSessionStatus:
        """Seed identity and status only from one coherent SessionInfo payload."""
        if self._observed_generation != self._availability.replay_generation:
            self._observed_status = None
            self._observed_generation = self._availability.replay_generation
        status = self._observed_status or _LiveSessionStatus()
        status.update_info(_live_session_info(self._cached_bus_payload("SessionInfo")))
        return status

    def _watch_status(
        self,
        subscriptions: contextlib.ExitStack,
        status: _LiveSessionStatus,
        *,
        seed_cache: bool = True,
    ) -> None:
        # subscribe() replays independently cached streams. The status cache can
        # still belong to the preceding session; only new frames may join it to
        # the identity established above.
        registering = True

        def update_info(payload: Any) -> None:
            if seed_cache or not registering:
                status.update_info(_live_session_info(payload))

        def update(payload: Any) -> None:
            if not registering:
                status.update_status(payload)

        subscriptions.callback(self._bus.subscribe("SessionInfo", update_info))
        subscriptions.callback(self._bus.subscribe("SessionStatus", update))
        subscriptions.callback(
            self._bus.subscribe(
                "SessionData",
                lambda payload: None if registering else status.update_data(payload),
            )
        )
        registering = False
        self._observed_status = status
        self._observed_generation = self._availability.replay_generation

    def _live_window(
        self,
        windows: list[SessionWindow],
        *,
        status: _LiveSessionStatus | None = None,
        allow_terminal: bool = False,
    ) -> SessionWindow | None:
        """Prefer identified live evidence to the schedule, including late joins."""
        if (
            self._availability.replay_locked
            or getattr(self._bus, "connection_state", None)
            is LiveConnectionState.STOPPED
        ):
            return None
        status = status or self._status_observer()
        if status.session_key is None or not status.started:
            return None
        info = status.info or {}
        observation = info.get("_f1_observation")
        context = observation.get("context") if isinstance(observation, dict) else None
        if (
            info.get("_f1_source_domain") == "replay_offset"
            or isinstance(context, dict)
            and context.get("source") != "live"
        ):
            return None
        candidates = [
            window
            for window in windows
            if _as_int(window.session_key) == status.session_key
        ]
        if not candidates:
            candidates = build_session_windows({"Sessions": [info]})
        if not candidates:
            return None
        window = candidates[0]
        if status.ended(window) and not allow_terminal:
            return None
        identity = _window_identity(window)
        if identity in self._terminal_sessions:
            terminal_time = self._terminal_source_times.get(identity)
            phase = (status.payload or {}).get("Status") or (status.payload or {}).get(
                "Message"
            )
            if (
                phase not in SESSION_RUNNING_STATES
                or terminal_time is None
                or status.source_time is None
                or status.source_time <= terminal_time
            ):
                return None
            self._terminal_sessions.discard(identity)
            self._terminal_source_times.pop(identity, None)
        # A previously delivered cache is not proof of a current live feed.
        # Session status itself may legitimately be old during a long red flag.
        ages = (
            self._bus.last_heartbeat_age(),
            self._bus.last_stream_activity_age(LIVE_ACTIVITY_STREAMS),
        )
        if not any(
            isinstance(age, (int, float)) and age <= HEARTBEAT_DRAIN_SECONDS
            for age in ages
        ):
            return None
        self._observed_status = status
        return replace(window, connect_at=min(window.connect_at, dt_util.utcnow()))

    async def _discover_live_window(self) -> tuple[SessionWindow, str] | None:
        """Ask the existing live connection before waiting for a future schedule."""
        if self._availability.replay_locked or self._is_no_spoiler_active:
            return None
        mono_now = time.monotonic()
        if (
            self._last_live_probe is not None
            and mono_now - self._last_live_probe
            < LIVE_DISCOVERY_INTERVAL.total_seconds()
        ):
            return None
        self._last_live_probe = mono_now
        generation = self._availability.replay_generation
        status = _LiveSessionStatus()
        discovered = None
        try:
            with contextlib.ExitStack() as subscriptions:
                self._watch_status(subscriptions, status, seed_cache=False)
                await self._bus.start()
                for _ in range(int(LIVE_DISCOVERY_TIMEOUT.total_seconds())):
                    if (
                        self._stopped
                        or self._availability.replay_locked
                        or self._availability.replay_generation != generation
                        or self._is_no_spoiler_active
                    ):
                        break
                    window = self._live_window(self._known_windows, status=status)
                    if window is not None:
                        discovered = (window, "live")
                        break
                    await self._interruptible_sleep(1)
        finally:
            if (
                discovered is None
                and not self._availability.replay_locked
                and self._availability.replay_generation == generation
            ):
                await self._bus.async_close()
        return discovered

    def _should_reconcile_window(self, window: SessionWindow) -> bool:
        if self._fallback_active:
            return True
        now = dt_util.utcnow()
        return now <= window.disconnect_at and (
            window.start_utc - now <= SCHEDULE_RECONCILIATION_HORIZON
        )

    def _recent_event_tracker_window(
        self,
        primary_window: SessionWindow,
        *,
        fallback_error: str | None,
    ) -> SessionWindow | None:
        if not fallback_error:
            return None
        recent = self._last_event_tracker_window
        if recent is None:
            return None
        now = dt_util.utcnow()
        if now > recent.disconnect_at:
            return None
        if not _same_session(primary_window, recent):
            return None
        if not _window_times_differ(primary_window, recent):
            return None
        log_key = f"retain_event_tracker_{primary_window.meeting_key}_{primary_window.session_key}"
        if self._should_log(log_key, interval_seconds=300):
            _LOGGER.info(
                "Retaining recent event-tracker timing for %s while fallback is unavailable (%s)",
                recent.label,
                fallback_error,
            )
        return recent

    async def _reconcile_primary_window(
        self,
        primary_window: SessionWindow,
    ) -> tuple[SessionWindow | None, str | None]:
        if self._fallback_source is None or not self._should_reconcile_window(
            primary_window
        ):
            return None, None

        fallback_result = await self._fallback_source.async_fetch_windows(
            pre_window=self._pre_window,
            post_window=self._post_window,
            active=self._fallback_active,
        )
        fallback_error = fallback_result.last_error
        fallback_window = _find_matching_window(primary_window, fallback_result.windows)
        if fallback_window is None:
            recent = self._recent_event_tracker_window(
                primary_window, fallback_error=fallback_error
            )
            if recent is not None:
                return recent, fallback_error
            return None, fallback_error
        if not _window_times_differ(primary_window, fallback_window):
            return None, fallback_error

        reconciled = _merge_index_metadata(primary_window, fallback_window)
        log_key = f"index_time_mismatch_{primary_window.meeting_key}_{primary_window.session_key}"
        if self._should_log(log_key, interval_seconds=300):
            _LOGGER.info(
                "Using event-tracker timing for %s because index differs "
                "(index=%s – %s, event_tracker=%s – %s)",
                primary_window.label,
                primary_window.start_utc.isoformat(),
                primary_window.end_utc.isoformat(),
                fallback_window.start_utc.isoformat(),
                fallback_window.end_utc.isoformat(),
            )
        return reconciled, fallback_error

    async def _resolve_primary_window(
        self,
        *,
        active_window: SessionWindow | None = None,
    ) -> SessionWindow | None:
        primary = await self._index_source.async_fetch_windows(
            pre_window=self._pre_window,
            post_window=self._post_window,
        )
        self._index_http_status = primary.index_http_status
        if primary.last_error:
            self._last_schedule_error = primary.last_error
        current_window = active_window or self._current_window
        status = self._observed_status
        if (
            current_window is not None
            and status is not None
            and status.owns(current_window)
        ):
            return next(
                (
                    candidate
                    for candidate in primary.windows
                    if _as_int(candidate.session_key) == status.session_key
                ),
                None,
            )
        primary_window = await self._select_window(primary.windows, source="index")
        if primary_window is None:
            return None
        if current_window is not None:
            if not _same_session(primary_window, current_window):
                return None
            if _window_times_differ(primary_window, current_window):
                return None
        return primary_window

    @staticmethod
    def _fallback_context(primary: ScheduleFetchResult) -> str:
        if primary.last_error:
            return "index-error"
        status = primary.index_http_status
        if status is not None and status != 200:
            return f"index-unavailable-http-{status}"
        if not primary.windows:
            return "index-empty"
        return "index-stale"

    async def _resolve_window(self) -> tuple[SessionWindow | None, str]:
        primary = await self._index_source.async_fetch_windows(
            pre_window=self._pre_window,
            post_window=self._post_window,
        )
        self._known_windows = list(primary.windows)
        self._has_confirmed_schedule = primary.confirms_schedule
        self._index_http_status = primary.index_http_status
        if primary.last_error:
            self._last_schedule_error = primary.last_error

        primary_window = await self._select_window(primary.windows, source="index")
        if primary_window is not None:
            reconciled_window, fallback_error = await self._reconcile_primary_window(
                primary_window
            )
            if fallback_error:
                self._last_schedule_error = fallback_error
            if reconciled_window is not None:
                # Retained fallback timing after a failed refresh can still arm
                # the bus, but cannot independently establish a healthy pause.
                self._has_confirmed_schedule = fallback_error is None
                selected_window = await self._select_window(
                    [reconciled_window], source="event_tracker"
                )
                if selected_window is None:
                    self._set_schedule_state(
                        source="none",
                        fallback_active=False,
                        index_http_status=primary.index_http_status,
                        error=fallback_error or primary.last_error,
                    )
                    return None, "none"
                self._set_schedule_state(
                    source="event_tracker",
                    fallback_active=True,
                    index_http_status=primary.index_http_status,
                    error=fallback_error or primary.last_error,
                    log_context="index-time-mismatch",
                )
                self._last_event_tracker_window = selected_window
                return selected_window, "event_tracker"
            self._set_schedule_state(
                source="index",
                fallback_active=False,
                index_http_status=primary.index_http_status,
                error=primary.last_error,
            )
            self._last_event_tracker_window = None
            return primary_window, "index"

        status = primary.index_http_status
        fallback_context = self._fallback_context(primary)
        if self._fallback_source is None:
            self._set_schedule_state(
                source="none",
                fallback_active=False,
                index_http_status=status,
                error=primary.last_error,
            )
            return None, "none"

        if self._should_log(f"fallback_probe_{fallback_context}", interval_seconds=300):
            _LOGGER.info(
                "Index has no selectable session window; trying event-tracker fallback (%s)",
                fallback_context,
            )

        fallback_result = await self._fallback_source.async_fetch_windows(
            pre_window=self._pre_window,
            post_window=self._post_window,
            active=self._fallback_active,
        )
        self._known_windows.extend(fallback_result.windows)
        if fallback_result.last_error:
            self._last_schedule_error = fallback_result.last_error
        fallback_window = await self._select_window(
            fallback_result.windows, source="event_tracker"
        )
        if fallback_window is not None:
            self._has_confirmed_schedule = fallback_result.confirms_schedule
            self._set_schedule_state(
                source="event_tracker",
                fallback_active=True,
                index_http_status=status,
                error=fallback_result.last_error or primary.last_error,
                log_context=fallback_context,
            )
            self._last_event_tracker_window = fallback_window
            return fallback_window, "event_tracker"

        self._has_confirmed_schedule |= fallback_result.confirms_schedule
        self._set_schedule_state(
            source="none",
            fallback_active=False,
            index_http_status=status,
            error=fallback_result.last_error or primary.last_error,
        )
        return None, "none"

    async def _session_active(self, window: SessionWindow) -> bool:
        if not window.path:
            return False
        now = dt_util.utcnow()
        try:
            data = await self._fetch_json(
                _build_static_url(window.path, "SessionStatus.jsonStream")
            )
        except Exception as err:
            # Live no-auth sessions cannot rely on this endpoint always being
            # reachable. Keep the session armed for a bounded slack window so
            # transient fetch failures do not flap live availability.
            slack = window.end_utc + timedelta(hours=2)
            if now <= slack:
                _LOGGER.warning(
                    "SessionStatus fetch failed for %s (%s); assuming session still active",
                    window.label,
                    err,
                )
                return True
            _LOGGER.debug(
                "SessionStatus fetch failed for %s beyond slack window (%s)",
                window.label,
                err,
            )
            return False
        if not isinstance(data, dict):
            _LOGGER.debug(
                "SessionStatus payload invalid for %s: %s", window.label, data
            )
            return False
        status = _LiveSessionStatus(session_key=_as_int(window.session_key))
        status.update_status(data)
        return status.owns(window) and not status.ended(window)

    async def _activate_window(self, window: SessionWindow, *, source: str) -> None:
        replay_generation = self._availability.replay_generation
        self._current_window = window
        self._current_window_source = source
        label = window.label
        _LOGGER.info(
            "Arming live timing for %s via %s (connect=%s, disconnect=%s)",
            label,
            source,
            window.connect_at.isoformat(),
            window.disconnect_at.isoformat(),
        )
        reason = "interrupted"
        try:
            self._monitor_needs_fresh_info = (
                getattr(self._bus, "connection_state", None)
                is LiveConnectionState.STOPPED
            )
            await self._bus.start()
            if (
                self._availability.replay_locked
                or self._availability.replay_generation != replay_generation
            ):
                reason = "replay-takeover"
            else:
                self._bus.set_heartbeat_expectation(True)
                self._availability.set_state(True, f"live-{window.session_name}")
                reason = await self._monitor_window(window, source=source)
        finally:
            # Replay can replace the transport during sleep or a schedule fetch.
            # A completed replay must not restore this old window's ownership.
            owns_bus = (
                not self._availability.replay_locked
                and self._availability.replay_generation == replay_generation
            )
            try:
                if owns_bus:
                    self._bus.set_heartbeat_expectation(False)
                    await self._bus.async_close()
            finally:
                self._current_window = None
                self._current_window_source = "none"
                owns_bus = (
                    owns_bus
                    and not self._availability.replay_locked
                    and self._availability.replay_generation == replay_generation
                )
                if owns_bus:
                    availability_reason = (
                        "no-spoiler"
                        if reason == "no-spoiler-activated"
                        else f"finished-{window.session_name}"
                    )
                    self._availability.set_state(
                        False,
                        availability_reason,
                        scheduled_idle=reason == "session-finished",
                    )
                    _LOGGER.info("Live timing closed for %s (%s)", window.label, reason)
                else:
                    _LOGGER.debug(
                        "Live window released after replay takeover: %s", label
                    )
            if owns_bus and reason != "interrupted":
                try:
                    await self._session_coord.async_request_refresh()
                except Exception:  # noqa: BLE001
                    _LOGGER.debug(
                        "Session index refresh failed after %s", label, exc_info=True
                    )

    def _cached_bus_payload(self, stream: str) -> dict[str, Any] | None:
        getter = getattr(self._bus, "get_last_payload", None)
        if not callable(getter):
            return None
        try:
            payload = getter(stream)
        except Exception:  # noqa: BLE001
            return None
        return payload if isinstance(payload, dict) else None

    def _race_extension_cap(self, window: SessionWindow) -> datetime:
        session_data = self._cached_bus_payload("SessionData")
        actual_start = _session_data_race_start(session_data)
        if actual_start is not None:
            return actual_start + RACE_MAX_DURATION + self._post_window
        return window.end_utc + PATHLESS_RACE_PROBE_HORIZON

    async def _monitor_window(self, window: SessionWindow, *, source: str) -> str:
        seed_cache = not self._monitor_needs_fresh_info
        status = self._status_observer() if seed_cache else _LiveSessionStatus()
        self._monitor_needs_fresh_info = False
        with contextlib.ExitStack() as subscriptions:
            self._watch_status(subscriptions, status, seed_cache=seed_cache)
            return await self._monitor_session_window(
                window, source=source, status=status
            )

    async def _monitor_session_window(
        self, window: SessionWindow, *, source: str, status: _LiveSessionStatus
    ) -> str:
        replay_generation = self._availability.replay_generation
        label = window.label
        reason = "interrupted"
        max_disconnect_at = window.disconnect_at + POST_WINDOW_EXTENSION_CAP
        terminal_seen_at: datetime | None = None
        confirmed_owner = status.owns(window)
        while not self._stopped:
            await self._interruptible_sleep(ACTIVE_REFRESH.total_seconds())
            if (
                self._availability.replay_locked
                or self._availability.replay_generation != replay_generation
            ):
                return "replay-takeover"
            # If No Spoiler Mode was activated mid-session, close the connection immediately.
            if self._is_no_spoiler_active:
                _LOGGER.info(
                    "No Spoiler Mode activated mid-session; closing live connection for %s",
                    label,
                )
                reason = "no-spoiler-activated"
                break
            now = dt_util.utcnow()
            hb_age = self._bus.last_heartbeat_age()
            activity_age = self._bus.last_stream_activity_age(LIVE_ACTIVITY_STREAMS)
            self._availability.update_feed_health(has_recent_stream_activity(self._bus))
            if status.session_key != _as_int(window.session_key) and status.started:
                successor = self._live_window(
                    self._known_windows, status=status, allow_terminal=True
                )
                if successor is not None:
                    if confirmed_owner:
                        self._terminal_sessions.add(_window_identity(window))
                    for field_name in SessionWindow.__dataclass_fields__:
                        setattr(window, field_name, getattr(successor, field_name))
                    label = window.label
                    terminal_seen_at = None
                    confirmed_owner = True
                    max_disconnect_at = window.disconnect_at + POST_WINDOW_EXTENSION_CAP
                    self._availability.set_state(True, f"live-{window.session_name}")
            session_status = self._cached_bus_payload("SessionStatus")
            session_finalised = status.finalised(window)
            if status.ended(window):
                if terminal_seen_at is None:
                    terminal_seen_at = now
                    _LOGGER.info(
                        "SessionStatus Ends received for %s; draining live updates",
                        label,
                    )
                # Normal shutdown clears delayed ingest queues. Keep the live
                # generation available until its final frames have been shown.
                drain = SESSION_END_DRAIN + timedelta(
                    seconds=(
                        self._delay_controller.current
                        if self._delay_controller is not None
                        else 0
                    )
                )
                if now >= terminal_seen_at + drain:
                    identity = _window_identity(window)
                    self._terminal_sessions.add(identity)
                    self._terminal_source_times[identity] = (
                        status.source_time
                        if status.source_time is not None
                        else now.timestamp()
                    )
                    reason = "session-finished"
                    break
                continue
            terminal_seen_at = None

            fresh_activity = (
                hb_age is not None and hb_age <= HEARTBEAT_DRAIN_SECONDS
            ) or (activity_age is not None and activity_age <= HEARTBEAT_DRAIN_SECONDS)
            session_finishing = (
                status.session_key is not None
                and status.session_key == _as_int(window.session_key)
                and isinstance(status.payload, dict)
                and str(
                    status.payload.get("Status") or status.payload.get("Message") or ""
                ).strip()
                == "Finished"
            )
            extension_cap = max_disconnect_at
            if "race" in window.session_name.casefold() and (
                _session_status_running(session_status)
                or session_finishing
                or session_finalised
            ):
                # Finished still permits final laps. Recalculate the cap so a
                # late actual start can replace the provisional schedule limit.
                extension_cap = max(
                    extension_cap,
                    self._race_extension_cap(window),
                )
            session_name_l = window.session_name.lower()
            allow_post_finish_inactivity = (
                window.end_utc <= now < window.disconnect_at
                and ("qualifying" in session_name_l or "shootout" in session_name_l)
            )
            confirmed_owner = confirmed_owner or status.owns(window)
            confirmed = confirmed_owner
            if now >= window.disconnect_at and not confirmed:
                should_extend = window.disconnect_at < extension_cap and fresh_activity
                if should_extend:
                    extension = min(
                        POST_WINDOW_EXTENSION_STEP,
                        extension_cap - window.disconnect_at,
                    )
                    window.disconnect_at += extension
                    _LOGGER.info(
                        "Extending disconnect window for %s by %.0fs (new disconnect %s) "
                        "due to live feed activity (heartbeat_age=%s, activity_age=%s)",
                        label,
                        extension.total_seconds(),
                        window.disconnect_at.isoformat(),
                        f"{hb_age:.0f}s" if hb_age is not None else "n/a",
                        f"{activity_age:.0f}s" if activity_age is not None else "n/a",
                    )
                    continue
                _LOGGER.info("Disconnect window expired for %s", label)
                reason = "disconnect-window-expired"
                break
            if (
                hb_age is not None
                and hb_age > HEARTBEAT_DRAIN_SECONDS
                and not fresh_activity
                and not session_finalised
                and not allow_post_finish_inactivity
                and not confirmed
            ):
                _LOGGER.info(
                    "Heartbeat aged %.0fs for %s; assuming feed idle", hb_age, label
                )
                reason = f"heartbeat-timeout-{hb_age:.0f}s"
                break
            if source == "event_tracker":
                mono_now = time.monotonic()
                if (
                    mono_now - self._last_primary_recovery_check
                    >= PRIMARY_RECOVERY_CHECK_INTERVAL.total_seconds()
                ):
                    self._last_primary_recovery_check = mono_now
                    candidate = await self._resolve_primary_window(active_window=window)
                    if (
                        self._availability.replay_locked
                        or self._availability.replay_generation != replay_generation
                    ):
                        return "replay-takeover"
                    if candidate is not None:
                        _LOGGER.info(
                            "switching back to index source (recovered): %s",
                            candidate.label,
                        )
                        # This is a metadata correction for the same owner, not
                        # a session boundary. Closing would discard delayed data
                        # and let the next schedule hide an ongoing overrun.
                        window.path = candidate.path or window.path
                        window.start_utc = candidate.start_utc
                        window.end_utc = candidate.end_utc
                        window.connect_at = candidate.connect_at
                        window.disconnect_at = max(
                            window.disconnect_at, candidate.disconnect_at
                        )
                        self._current_window_source = "index"
                        self._set_schedule_state(
                            source="index",
                            fallback_active=False,
                            index_http_status=self._index_http_status,
                        )
                        source = "index"
        return reason

    async def _session_finished(self, window: SessionWindow) -> bool:
        url = _build_static_url(window.path, "SessionStatus.jsonStream")
        try:
            data = await self._fetch_json(url)
        except Exception:  # noqa: BLE001
            return False
        if not isinstance(data, dict):
            return False
        status = (data or {}).get("Status")
        started = (data or {}).get("Started")
        if status in SESSION_END_STATES:
            return True
        if status in SESSION_RUNNING_STATES or started in SESSION_RUNNING_STATES:
            return False
        return False

    async def _fetch_json(self, url: str) -> Any:
        async with asyncio.timeout(10):
            request_client = self._archive_client or self._http
            async with request_client.get(url) as resp:
                if resp.status == 404:
                    return None
                resp.raise_for_status()
                text = await resp.text()
        payload = (text or "").lstrip("\ufeff").strip()
        if not payload:
            return None
        try:
            return json.loads(payload)
        except json.JSONDecodeError:
            # Some jsonStream endpoints may return concatenated values.
            decoder = json.JSONDecoder()
            cursor = 0
            last_structured: Any = None
            while cursor < len(payload):
                while cursor < len(payload) and payload[cursor].isspace():
                    cursor += 1
                if cursor >= len(payload):
                    break
                try:
                    parsed, end = decoder.raw_decode(payload, cursor)
                except json.JSONDecodeError:
                    next_candidates = [
                        pos
                        for pos in (
                            payload.find("{", cursor + 1),
                            payload.find("[", cursor + 1),
                        )
                        if pos != -1
                    ]
                    if not next_candidates:
                        break
                    cursor = min(next_candidates)
                    continue
                if isinstance(parsed, (dict, list)):
                    last_structured = parsed
                cursor = end
            if last_structured is not None:
                return last_structured
            raise
