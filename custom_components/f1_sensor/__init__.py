from __future__ import annotations

import asyncio
from collections import deque
from collections.abc import Awaitable, Callable, Iterator
from contextlib import suppress
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from functools import partial
import hashlib
import json
import logging
import math
from pathlib import Path
import re
import time
from typing import Any
from urllib.parse import urljoin

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall, callback as ha_callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv, entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.entity_platform import async_get_platforms
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util
import voluptuous as vol
from yarl import URL

from . import const
from .analysis import Phase4AnalysisStore
from .analysis_websocket import (
    ANALYSIS_WS_MARKER,
    async_register_analysis_websocket,
)
from .archive import F1ArchiveClient
from .auth import (
    AUTH_REPAIR_STATUSES,
    AUTH_RUNTIME_STATUS,
    AUTH_RUNTIME_STATUS_REFRESH_UNSUB,
    async_cancel_f1tv_auth_status_refresh,
    async_schedule_f1tv_auth_status_refresh,
    async_set_runtime_f1tv_auth_status,
    async_update_f1tv_auth_repair_issue,
    evaluate_f1tv_auth_header,
    is_auth_feature_enabled,
    is_auth_transport_enabled,
    rejected_f1tv_auth_status,
)
from .auth_http import (
    AUTH_HTTP_VIEW_REGISTERED,
    AUTH_PAIRING_SESSIONS,
    async_setup_f1tv_auth_http,
)
from .calibration import LiveDelayCalibrationManager
from .card_data import CardDataStore, available_card_features
from .card_data_sources import CardDataSources
from .card_data_websocket import (
    CARD_DATA_WS_MARKER,
    CARD_RACE_CONTROL_EVENT,
    async_register_card_data_websocket,
)
from .card_events_websocket import (
    CARD_EVENTS_WS_MARKER,
    async_register_card_events_websocket,
)
from .const import (
    API_URL,
    CONF_LEGACY_RACE_CONTROL_EVENTS,
    CONF_LIVE_DELAY_REFERENCE,
    CONF_LIVE_TIMING_AUTH_HEADER,
    CONF_OPERATION_MODE,
    CONF_REPLAY_FILE,
    CONF_REPLAY_START_REFERENCE,
    CONSTRUCTOR_STANDINGS_URL,
    DEFAULT_LIVE_DELAY_REFERENCE,
    DEFAULT_OPERATION_MODE,
    DEFAULT_REPLAY_START_REFERENCE,
    DELAY_DRAIN_MAX_ITEMS,
    DELAY_DRAIN_MAX_SECONDS,
    DELAY_DRAIN_YIELD_SECONDS,
    DOMAIN,
    DRIVER_STANDINGS_URL,
    FIA_DOCS_FETCH_TIMEOUT,
    FIA_DOCS_POLL_INTERVAL,
    FIA_DOCUMENTS_BASE_URL,
    FIA_SEASON_LIST_URL,
    LAST_RACE_RESULTS_URL,
    LATEST_TRACK_STATUS,
    LIVETIMING_INDEX_URL,
    OPERATION_MODE_DEVELOPMENT,
    OPERATION_MODE_LIVE,
    OPT_IN_SENSOR_KEYS,
    PLATFORMS,
    QUALIFYING_RESULTS_URL,
    RACE_SWITCH_GRACE,
    RCM_OVERTAKE_DISABLED,
    RCM_OVERTAKE_ENABLED,
    RCM_STRAIGHT_DISABLED,
    RCM_STRAIGHT_LOW,
    RCM_STRAIGHT_NORMAL,
    SEASON_RESULTS_URL,
    SPRINT_RESULTS_URL,
    STRAIGHT_MODE_DISABLED,
    STRAIGHT_MODE_LOW,
    STRAIGHT_MODE_NORMAL,
    SUPPORTED_SENSOR_KEYS,
)
from .data_catalog import card_feature_requirements, static_source_requirements
from .data_choice import async_dismiss_card_data_notice, async_notify_card_data
from .data_helpers import _session_status_mapping_context
from .dhl_archive import async_close_pit_stop_archive, async_remove_pit_stop_archive
from .entity import (
    async_prepare_translation_names,
    entry_runtime_registry,
    register_entry_name_settings,
    unregister_entry_name_settings,
)
from .entity_map_websocket import (
    ENTITY_MAP_WS_MARKER,
    async_register_entity_map_websocket,
)
from .favorite_driver import FavoriteDriverController
from .feature_plan import FeaturePlan, build_feature_plan
from .formation_start import FormationStartTracker
from .frontend import async_reconcile_live_data_card_frontend
from .helpers import (
    PersistentCache,
    build_user_agent,
    fetch_json,
    fetch_text,
    get_next_race,
    normalize_track_status,
    parse_fia_documents,
)
from .history import (
    LAP_ANALYSIS_STREAMS,
    HistoryService,
    LapAnalysisStore,
    merge_analysis_session_info,
)
from .history_websocket import HISTORY_WS_MARKER, async_register_history_websocket
from .incident_detection import (
    CONFIDENCE_ORDER,
    DATA_QUALITY_BOOTSTRAP,
    DATA_QUALITY_LIVE,
    DATA_QUALITY_REPLAY,
    IncidentChange,
    IncidentDetector,
    IncidentLocationContext,
    SessionMetadata,
    normalize_stream,
)
from .jolpica import (
    JOLPICA_CLIENT_KEY,
    JolpicaClient,
    JolpicaRouteNotFoundError,
)
from .jolpica_pagination import (
    JolpicaPaginationError,
    async_paginate_jolpica,
    jolpica_season,
    lap_leaf_keys,
    merge_result_pages,
    race_leaf_keys,
    result_leaf_keys,
    standings_leaf_keys,
    validate_jolpica_season,
    validate_single_page_jolpica,
)
from .lap_history import MAX_TYRE_STINTS_PER_DRIVER, record_lap_time
from .lap_position_websocket import (
    LAP_POSITION_WS_MARKER,
    async_register_lap_position_websocket,
)
from .live_delay import LiveDelayController, LiveDelayReferenceController
from .live_window import (
    DEFAULT_PRE_WINDOW,
    EventTrackerScheduleSource,
    LiveAvailabilityTracker,
    LiveSessionSupervisor,
    _to_utc,
    race_start_is_stale,
)
from .minisector_websocket import (
    MINISECTOR_WS_MARKER,
    async_register_minisector_websocket,
)
from .minisectors import MiniSectorStateStore
from .mode_rules import (
    low_grip_disables_overtake,
    safety_car_disables_overtake,
    straight_mode_for_grip,
)
from .no_spoiler import NoSpoilerModeManager
from .podium import RaceSummaryTracker, podium_result_key
from .providers import ProviderRegistry
from .push_laps import PushLapTracker, empty_push_lap
from .qualifying_deltas import empty_push_lap_delta
from .race_briefing import build_briefing
from .race_trace_observation import pending_observation
from .race_weather import F1RaceWeatherCoordinator
from .replay import ReplaySignalRClient
from .replay_mode import ReplayController, ReplayState
from .replay_start import ReplayStartReferenceController
from .replay_telemetry import ReplayTelemetryService
from .runtime import (
    OPTION_KEYS,
    AnalysisRuntime,
    CacheRuntime,
    CapabilityState,
    F1ConfigEntry,
    F1RuntimeData,
    HistoryRuntime,
    LiveRuntime,
    ProviderRuntime,
    ReplayRuntime,
    StaticRuntime,
    active_sensor_demand,
    effective_entry_settings,
    entry_value,
    track_sensor_demand,
)
from .schedule_laps import (
    add_scheduled_laps,
    scheduled_laps_query_url,
    validate_session_page,
)
from .sector_bests import (
    INTERRUPTED,
    SectorBests,
    completed_sector_lap,
    pit_finish_correction,
)
from .session_rain_risk import SessionRainRiskCoordinator
from .signalr import (
    AUTH_GATED_LIVE_STREAMS,
    PUBLIC_LIVE_STREAMS,
    REPLAY_ONLY_STREAMS,
    LiveBus,
    build_live_subscribe_streams,
)
from .starting_grid import (
    GridStream,
    StartingGridCoordinator,
    parse_grid_position,
    resolve_grid_positions,
)
from .storage import async_remove_entry_storage
from .team_radio_common import resolve_team_radio_source_url
from .team_radio_media import async_register_team_radio_media_view
from .team_radio_transcription import (
    TRANSCRIPTION_MANAGER_KEY,
    TeamRadioTranscriptionManager,
    async_register_team_radio_transcription_service,
    team_radio_clip_id,
)
from .track_map import (
    TRACK_MAP_SOURCE_LIVE,
    TRACK_MAP_SOURCE_REPLAY,
    TrackMapReplayAdapter,
    TrackMapRuntimeData,
    TrackMapStore,
)
from .track_map_annotation_contract import load_annotation_catalog
from .track_map_websocket import TRACK_MAP_WS_MARKER, async_register_track_map_websocket
from .tyre_history import (
    current_physical_stint,
    current_tyre_counter,
    is_tyre_continuation,
    lap_count,
    normalize_compound,
    observe_pit_stint,
    observe_tyre_boundaries,
    record_stint_best,
    restore_tyre_boundaries,
)

_LOGGER = logging.getLogger(__name__)


def _format_update_error(err: Exception) -> str:
    """Return a useful message for exceptions with empty string output."""
    if isinstance(err, TimeoutError):
        return "request timed out"
    message = str(err).strip()
    return message or err.__class__.__name__


CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

_JOLPICA_STATS_KEY = "__jolpica_stats__"
_JOLPICA_CLIENT_INIT_TASK_KEY = "__jolpica_client_init_task__"
_JOLPICA_SETUP_OWNERS_KEY = "__jolpica_setup_owners__"
_REPLAY_DELAY_REASONS = frozenset({"replay", "replay-mode", "replay-preparing"})
_REPLAY_ONLY_ACTIVE_REASONS = frozenset({"replay", "replay-mode"})
RACE_CONTROL_LOG_MAX_ITEMS = 500
RACE_CONTROL_LOG_MAX_FIELD_CHARS = 512
RACE_CONTROL_LOG_EVENT_ID_CHARS = 40
MAX_DELAY_QUEUE_ITEMS = 2048
DELAY_QUEUE_DROP_LOG_INTERVAL = 60.0
MAX_TYRE_STINT_INDEX = MAX_TYRE_STINTS_PER_DRIVER - 1
PITSTOP_MAX_HISTORY_PER_CAR = 10
PITSTOP_MAX_CARS = 30
PITSTOP_MAX_CARS_PER_PAYLOAD = 60
PITSTOP_MAX_ENTRIES_PER_PAYLOAD = 200
PITSTOP_MAX_RACING_NUMBER_CHARS = 3
PITSTOP_MAX_TEXT_CHARS = 80
_RC_LOG_SERVICE_MARKER = "__race_control_log_service_registered__"
_RC_LOG_WS_MARKER = "__race_control_log_ws_registered__"
_RC_LOG_SERVICE = "clear_race_control_log"
_RC_LOG_STORE_KEY = "race_control_log_store"
_RC_LOG_EVENT = f"{DOMAIN}_race_control_event"
_RC_LOG_RESET_EVENT = f"{DOMAIN}_race_control_log_reset_event"
_RC_LOG_WS_TYPE = f"{DOMAIN}/race_control_log/get"
_INCIDENT_EVENT = f"{DOMAIN}_incident"
_INCIDENT_STREAMS: tuple[str, ...] = (
    "DriverList",
    "SessionInfo",
    "SessionData",
    "SessionStatus",
    "TrackStatus",
    "RaceControlMessages",
    "TimingData",
    "CarData.z",
)
_INCIDENT_BOOTSTRAP_SKIP_STREAMS = frozenset({"RaceControlMessages", "TrackStatus"})
_DOMAIN_ROOT_INTERNAL_KEYS = frozenset(
    {
        _JOLPICA_STATS_KEY,
        JOLPICA_CLIENT_KEY,
        _JOLPICA_CLIENT_INIT_TASK_KEY,
        _JOLPICA_SETUP_OWNERS_KEY,
        _RC_LOG_SERVICE_MARKER,
        _RC_LOG_WS_MARKER,
        AUTH_HTTP_VIEW_REGISTERED,
        AUTH_PAIRING_SESSIONS,
        LAP_POSITION_WS_MARKER,
        HISTORY_WS_MARKER,
        ANALYSIS_WS_MARKER,
        MINISECTOR_WS_MARKER,
        TRACK_MAP_WS_MARKER,
        ENTITY_MAP_WS_MARKER,
        CARD_DATA_WS_MARKER,
        CARD_EVENTS_WS_MARKER,
    }
)
_FINISHING_PLUS_LAPS_RE = re.compile(r"^\+\d+\s+Laps?$", re.IGNORECASE)


def _is_replay_delay_reason(reason: str | None) -> bool:
    return reason in _REPLAY_DELAY_REASONS


def _is_replay_only_active_reason(reason: str | None) -> bool:
    return reason in _REPLAY_ONLY_ACTIVE_REASONS


def _rc_cleanup_string(
    value: Any, *, max_chars: int = RACE_CONTROL_LOG_MAX_FIELD_CHARS
) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if len(text) > max_chars:
        text = text[:max_chars]
    return text or None


def _normalize_race_control_timestamp(value: Any) -> str | None:
    text = _rc_cleanup_string(value)
    if not text:
        return None
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        return dt.astimezone(UTC).isoformat(timespec="seconds")
    except Exception:
        return text


def _format_race_control_state(payload: dict[str, Any]) -> str:
    message = _rc_cleanup_string(payload.get("Message") or payload.get("Text"))
    if message:
        return message[:255]
    flag = _rc_cleanup_string(payload.get("Flag"))
    category = _rc_cleanup_string(
        payload.get("Category") or payload.get("CategoryType")
    )
    scope = _rc_cleanup_string(payload.get("Scope"))
    sector = _rc_cleanup_string(payload.get("Sector"))
    parts = [part for part in (flag, category, scope, sector) if part]
    return " - ".join(parts) if parts else "Race control update"


def _race_control_message_id(item: dict[str, Any]) -> str:
    try:
        ts = _rc_cleanup_string(
            item.get("Utc")
            or item.get("utc")
            or item.get("processedAt")
            or item.get("timestamp")
            or ""
        )
        text = _rc_cleanup_string(
            item.get("Message") or item.get("Text") or item.get("Flag") or ""
        )
        cat = _rc_cleanup_string(item.get("Category") or item.get("CategoryType") or "")
        material = f"{ts or ''}|{cat or ''}|{text or ''}"
    except Exception:
        material = json.dumps(item, sort_keys=True, default=str)
    return hashlib.sha1(material.encode("utf-8", errors="ignore")).hexdigest()


def _normalize_race_control_log_item(
    payload: dict[str, Any],
    *,
    received_at: str | None = None,
    sequence: int | None = None,
) -> dict[str, Any]:
    utc = _normalize_race_control_timestamp(
        payload.get("Utc")
        or payload.get("utc")
        or payload.get("processedAt")
        or payload.get("timestamp")
    )
    category = _rc_cleanup_string(
        payload.get("Category") or payload.get("CategoryType")
    )
    flag = _rc_cleanup_string(payload.get("Flag"))
    scope = _rc_cleanup_string(payload.get("Scope"))
    sector = _rc_cleanup_string(payload.get("Sector") or payload.get("TrackSegment"))
    car_number = _rc_cleanup_string(
        payload.get("CarNumber")
        or payload.get("Number")
        or payload.get("Car")
        or payload.get("Driver")
    )
    message = _rc_cleanup_string(payload.get("Message") or payload.get("Text"))
    event_id = _race_control_message_id(payload)
    item = {
        "event_id": event_id,
        "utc": utc,
        "received_at": received_at or dt_util.utcnow().isoformat(timespec="seconds"),
        "category": category,
        "flag": flag,
        "scope": scope,
        "sector": sector,
        "car_number": car_number,
        "message": message or _format_race_control_state(payload),
        "sequence": sequence,
    }
    return item


def _normalize_stored_race_control_log_item(
    item: dict[str, Any],
) -> dict[str, Any] | None:
    event_id_raw = str(item.get("event_id") or "").strip()
    event_id = (
        hashlib.sha1(event_id_raw.encode("utf-8", errors="ignore")).hexdigest()
        if len(event_id_raw) > RACE_CONTROL_LOG_EVENT_ID_CHARS
        else event_id_raw
    )
    if not event_id:
        event_id = _race_control_message_id(item)
    try:
        sequence = int(item.get("sequence") or 0) or None
    except (TypeError, ValueError):
        sequence = None
    message = _rc_cleanup_string(item.get("message") or item.get("Message"))
    return {
        "event_id": event_id,
        "utc": _normalize_race_control_timestamp(item.get("utc") or item.get("Utc")),
        "received_at": _rc_cleanup_string(item.get("received_at")),
        "category": _rc_cleanup_string(item.get("category") or item.get("Category")),
        "flag": _rc_cleanup_string(item.get("flag") or item.get("Flag")),
        "scope": _rc_cleanup_string(item.get("scope") or item.get("Scope")),
        "sector": _rc_cleanup_string(item.get("sector") or item.get("Sector")),
        "car_number": _rc_cleanup_string(
            item.get("car_number") or item.get("CarNumber")
        ),
        "message": message or _format_race_control_state(item),
        "sequence": sequence,
    }


def _resolve_race_control_session_label(info: dict[str, Any]) -> str | None:
    session_type = str(info.get("Type") or "").strip()
    session_name = str(info.get("Name") or "").strip()
    try:
        number = int(info.get("Number")) if info.get("Number") is not None else None
    except Exception:
        number = None

    if session_type == "Practice":
        return f"Practice {number}" if number else (session_name or "Practice")
    if session_type == "Qualifying":
        lowered = session_name.lower()
        if lowered.startswith("sprint qualifying") or lowered.startswith(
            "sprint shootout"
        ):
            return "Sprint Qualifying"
        return "Qualifying"
    if session_type == "Race":
        lowered = session_name.lower()
        if lowered.startswith("sprint qualifying") or lowered.startswith(
            "sprint shootout"
        ):
            return "Sprint Qualifying"
        if lowered.startswith("sprint"):
            return "Sprint"
        return session_name or "Race"
    return session_name or session_type or None


def _race_control_entity_id_for_entry(hass: HomeAssistant, entry_id: str) -> str | None:
    registry = er.async_get(hass)
    return registry.async_get_entity_id("sensor", DOMAIN, f"{entry_id}_race_control")


def _resolve_race_control_log_entry_id(
    hass: HomeAssistant, entity_id: str
) -> str | None:
    registry = er.async_get(hass)
    entry = registry.async_get(entity_id)
    if entry is None or entry.platform != DOMAIN:
        return None
    if entry.unique_id != f"{entry.config_entry_id}_race_control":
        return None
    return entry.config_entry_id


class RaceControlLogStore:
    """Persist the full Race Control history for the active or latest session."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
        *,
        session_info_coordinator: DataUpdateCoordinator | None = None,
        session_status_coordinator: DataUpdateCoordinator | None = None,
        storage_version: int = 1,
    ) -> None:
        self._hass = hass
        self._entry_id = entry_id
        self._session_info_coordinator = session_info_coordinator
        self._session_status_coordinator = session_status_coordinator
        self._store = Store(
            hass,
            storage_version,
            f"{DOMAIN}_{entry_id}_race_control_log_v{storage_version}",
        )
        self._session_key: str | None = None
        self._items: list[dict[str, Any]] = []
        self._event_ids: set[str] = set()
        self._next_sequence = 1
        self._listeners: list[Callable[[], None]] = []
        self._save_task: asyncio.Task | None = None
        self._loaded = False

    async def async_initialize(self) -> None:
        stored = await self._store.async_load()
        if isinstance(stored, dict):
            self._session_key = _rc_cleanup_string(stored.get("session_key"))
            raw_items = stored.get("items")
            if isinstance(raw_items, list):
                self._items = []
                for item in raw_items[-RACE_CONTROL_LOG_MAX_ITEMS:]:
                    if not isinstance(item, dict):
                        continue
                    normalized = _normalize_stored_race_control_log_item(item)
                    if normalized is not None:
                        self._items.append(normalized)
            self._event_ids = {
                str(item.get("event_id"))
                for item in self._items
                if item.get("event_id")
            }
            last_sequence = 0
            for item in self._items:
                try:
                    last_sequence = max(last_sequence, int(item.get("sequence") or 0))
                except Exception:
                    continue
            self._next_sequence = (
                last_sequence + 1 if last_sequence > 0 else len(self._items) + 1
            )
        self._loaded = True
        if self._session_info_coordinator is not None:
            self._listeners.append(
                self._session_info_coordinator.async_add_listener(
                    self._handle_session_context_update
                )
            )
        if self._session_status_coordinator is not None:
            self._listeners.append(
                self._session_status_coordinator.async_add_listener(
                    self._handle_session_context_update
                )
            )
        self._sync_session_context(fire_reset=False)

    async def async_close(self) -> None:
        while self._listeners:
            unsub = self._listeners.pop()
            with suppress(Exception):
                unsub()
        if self._save_task and not self._save_task.done():
            self._save_task.cancel()
            with suppress(asyncio.CancelledError):
                await self._save_task
        self._save_task = None

    @property
    def session_key(self) -> str | None:
        return self._session_key

    def get_items(
        self, limit: int = RACE_CONTROL_LOG_MAX_ITEMS
    ) -> list[dict[str, Any]]:
        max_items = min(RACE_CONTROL_LOG_MAX_ITEMS, max(0, int(limit or 0)))
        if max_items <= 0:
            return []
        return [dict(item) for item in reversed(self._items[-max_items:])]

    def append(
        self, payload: dict[str, Any], *, received_at: str | None = None
    ) -> dict[str, Any] | None:
        if not isinstance(payload, dict):
            return None
        self._sync_session_context(force=True)
        item = _normalize_race_control_log_item(
            payload,
            received_at=received_at,
            sequence=self._next_sequence,
        )
        event_id = item.get("event_id")
        if event_id and event_id in self._event_ids:
            return None
        self._items.append(item)
        if event_id:
            self._event_ids.add(str(event_id))
        while len(self._items) > RACE_CONTROL_LOG_MAX_ITEMS:
            old = self._items.pop(0)
            old_event_id = old.get("event_id")
            if old_event_id:
                self._event_ids.discard(str(old_event_id))
        self._next_sequence += 1
        self._schedule_save()
        return dict(item)

    async def async_clear(self, *, reason: str = "manual") -> None:
        self._clear(reason=reason)

    def reset_for_replay(self) -> None:
        """Invalidate the module's log before replay restores its message history."""
        if self._items:
            self._clear(reason="replay_seek")

    def clear_for_source_stop(self, *, reason: str | None = None) -> None:
        """Clear saved history when the active source goes unavailable."""
        clear_reason = _rc_cleanup_string(reason) or "source_unavailable"
        if clear_reason == "init":
            return
        self._clear(reason=clear_reason)

    def _clear(self, *, reason: str, fire_event: bool = True) -> None:
        had_items = bool(self._items)
        self._items = []
        self._event_ids = set()
        self._next_sequence = 1
        self._schedule_save()
        if fire_event and (had_items or reason == "session_change"):
            self._fire_reset_event(reason)

    def _schedule_save(self) -> None:
        if not self._loaded:
            return
        if self._save_task and not self._save_task.done():
            self._save_task.cancel()
            self._save_task = None

        async def _save() -> None:
            try:
                await self._store.async_save(
                    {
                        "session_key": self._session_key,
                        "items": list(self._items),
                    }
                )
            except Exception:
                _LOGGER.debug("Failed to persist race control log", exc_info=True)

        self._save_task = self._hass.async_create_task(_save())

    def _handle_session_context_update(self) -> None:
        self._sync_session_context(fire_reset=True)

    def _sync_session_context(
        self,
        *,
        fire_reset: bool = True,
        force: bool = False,
    ) -> None:
        new_key = self._compute_session_key()
        if not new_key:
            return
        if self._session_key is None:
            self._session_key = new_key
            self._schedule_save()
            return
        if new_key == self._session_key:
            return
        if not force and not self._is_session_active():
            return
        self._session_key = new_key
        self._clear(
            reason="session_change" if fire_reset else "init",
            fire_event=fire_reset,
        )

    def _is_session_active(self) -> bool:
        data = (
            self._session_status_coordinator.data
            if self._session_status_coordinator is not None
            else None
        )
        if not isinstance(data, dict):
            return False
        status = str(data.get("Status") or data.get("Message") or "").strip()
        started = data.get("Started")
        if started is True:
            return True
        return status in {"Started", "Green", "GreenFlag", "Resumed"}

    def _compute_session_key(self) -> str | None:
        info = (
            self._session_info_coordinator.data
            if self._session_info_coordinator is not None
            else None
        )
        if not isinstance(info, dict):
            return None
        meeting = info.get("Meeting") if isinstance(info.get("Meeting"), dict) else {}
        label = _resolve_race_control_session_label(info)
        meeting_key = meeting.get("Key")
        start = info.get("StartDate")
        if not (meeting_key or start or label):
            return None
        parts = [
            str(meeting_key or "").strip(),
            str(start or "").strip(),
            str(label or "").strip(),
        ]
        return "|".join(parts)

    def _fire_reset_event(self, reason: str) -> None:
        try:
            self._hass.bus.async_fire(
                _RC_LOG_RESET_EVENT,
                {
                    "entry_id": self._entry_id,
                    "entity_id": _race_control_entity_id_for_entry(
                        self._hass,
                        self._entry_id,
                    ),
                    "reason": reason,
                    "session_key": self._session_key,
                    "cleared_at": dt_util.utcnow().isoformat(timespec="seconds"),
                },
            )
        except Exception:
            _LOGGER.debug(
                "Failed to publish race control log reset event", exc_info=True
            )


def _get_race_control_log_store_for_entity(
    hass: HomeAssistant, entity_id: str
) -> RaceControlLogStore | None:
    entry_id = _resolve_race_control_log_entry_id(hass, entity_id)
    if not entry_id:
        return None
    data = hass.data.get(DOMAIN, {}).get(entry_id, {}) or {}
    store = data.get(_RC_LOG_STORE_KEY)
    return store if isinstance(store, RaceControlLogStore) else None


@websocket_api.websocket_command(
    {
        vol.Required("type"): _RC_LOG_WS_TYPE,
        vol.Exclusive("entity_id", "address"): cv.entity_id,
        vol.Exclusive("entry_id", "address"): str,
    }
)
@websocket_api.async_response
async def _ws_get_race_control_log(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> None:
    entity_id = msg.get("entity_id")
    if entry_id := msg.get("entry_id"):
        entry = hass.config_entries.async_get_entry(entry_id)
        data = hass.data.get(DOMAIN, {}).get(entry_id, {})
        store = (
            data.get(_RC_LOG_STORE_KEY)
            if entry is not None and entry.domain == DOMAIN
            else None
        )
        manager = hass.data.get(DOMAIN, {}).get(_NO_SPOILER_MANAGER_KEY)
        if manager is None or manager.is_active:
            connection.send_result(
                msg["id"], {"entry_id": entry_id, "status": "blocked", "items": []}
            )
            return
    else:
        store = (
            _get_race_control_log_store_for_entity(hass, entity_id)
            if entity_id
            else None
        )
    if store is None:
        connection.send_error(
            msg["id"],
            "not_found",
            "Race Control log is not available for this entity",
        )
        return
    connection.send_result(
        msg["id"],
        {
            **(
                {"entry_id": msg["entry_id"]}
                if "entry_id" in msg
                else {"entity_id": entity_id}
            ),
            "session_key": store.session_key,
            "items": store.get_items(),
        },
    )


async def _async_handle_clear_race_control_log(
    hass: HomeAssistant, call: ServiceCall
) -> None:
    entity_id = call.data.get("entity_id")
    if entry_id := call.data.get("entry_id"):
        entry = hass.config_entries.async_get_entry(entry_id)
        data = hass.data.get(DOMAIN, {}).get(entry_id, {})
        store = (
            data.get(_RC_LOG_STORE_KEY)
            if entry is not None and entry.domain == DOMAIN
            else None
        )
    else:
        store = (
            _get_race_control_log_store_for_entity(hass, entity_id)
            if entity_id
            else None
        )
    if store is None:
        raise ServiceValidationError(
            f"Race Control log is not available for {entity_id}"
        )
    await store.async_clear(reason="manual")


def _async_register_race_control_log_interfaces(hass: HomeAssistant) -> None:
    root = hass.data.setdefault(DOMAIN, {})
    if not root.get(_RC_LOG_SERVICE_MARKER):
        hass.services.async_register(
            DOMAIN,
            _RC_LOG_SERVICE,
            partial(_async_handle_clear_race_control_log, hass),
            schema=vol.Schema(
                {
                    vol.Exclusive("entity_id", "address"): cv.entity_id,
                    vol.Exclusive("entry_id", "address"): str,
                }
            ),
        )
        root[_RC_LOG_SERVICE_MARKER] = True
    if not root.get(_RC_LOG_WS_MARKER):
        websocket_api.async_register_command(hass, _ws_get_race_control_log)
        root[_RC_LOG_WS_MARKER] = True


def _compute_session_fingerprint(index_payload: Any) -> str | None:
    """Best-effort fingerprint used to reset between sessions/weekends."""
    if not isinstance(index_payload, dict):
        return None
    try:
        meetings = index_payload.get("Meetings") or index_payload.get("meetings")
        sessions = index_payload.get("Sessions") or index_payload.get("sessions")
        minimal = {"Meetings": meetings, "Sessions": sessions}
        return json.dumps(minimal, sort_keys=True, default=str)[:20000]
    except Exception:
        return None


def _stream_session_key(payload: Any) -> str | None:
    """Read confirmed session identity without treating metadata deltas as new sessions."""
    if not isinstance(payload, dict) or payload.get("Key") is None:
        return None
    return str(payload["Key"]).strip() or None


def _refresh_session_fingerprint(
    current: str | None, index_payload: Any
) -> tuple[str | None, bool]:
    fp = _compute_session_fingerprint(index_payload)
    if fp is None:
        return current, False
    if current is None:
        return fp, False
    return fp, fp != current


def _stream_owns_session_data(live_state: LiveAvailabilityTracker | None) -> bool:
    """Keep index metadata changes outside an active live or replay generation."""
    return live_state is not None and (live_state.is_live or live_state.replay_locked)


def _schedule_deliver_handle(
    loop: asyncio.AbstractEventLoop,
    handle: asyncio.Handle | None,
    delay: float,
    callback: Callable[[], None],
) -> asyncio.Handle | None:
    if handle:
        with suppress(Exception):
            handle.cancel()
    try:
        if delay > 0:
            return loop.call_later(delay, callback)
        return loop.call_soon(callback)
    except Exception:
        return None


def _schedule_message_delivery(
    loop: asyncio.AbstractEventLoop,
    handle: asyncio.Handle | None,
    delay: float,
    deliver: Callable[[dict], None],
    msg: dict,
) -> asyncio.Handle | None:
    return _schedule_deliver_handle(loop, handle, delay, lambda m=msg: deliver(m))


def _cancel_handle(handle: asyncio.Handle | None) -> asyncio.Handle | None:
    if handle:
        with suppress(Exception):
            handle.cancel()
    return None


def _call_unsub(unsub: Callable[[], None] | None) -> Callable[[], None] | None:
    if unsub:
        with suppress(Exception):
            unsub()
    return None


def _close_unsubs(unsubs: list[Callable[[], None]]) -> None:
    for u in list(unsubs):
        _call_unsub(u)
    unsubs.clear()


def _cancel_handles(handles: list[asyncio.Handle]) -> None:
    for handle in list(handles):
        with suppress(Exception):
            handle.cancel()
    handles.clear()


def _invoke_on_loop(
    loop: asyncio.AbstractEventLoop, callback: Callable[[], None]
) -> None:
    """Run callback on the Home Assistant loop from any thread."""
    try:
        running = asyncio.get_running_loop()
    except RuntimeError:
        running = None
    if running is loop:
        callback()
        return
    loop.call_soon_threadsafe(callback)


def _init_delayed_ingest_state(instance: Any) -> None:
    instance._delay_queue: deque[tuple[float, Callable[[], None]]] = deque()
    instance._delay_queue_handle = None
    instance._delay_queue_generation = 0
    instance._delay_queue_dropped = 0
    instance._delay_queue_last_drop_log = 0.0
    instance._delay_queue_resume_at = 0.0


def _clear_delayed_ingest_state(instance: Any) -> None:
    generation = int(getattr(instance, "_delay_queue_generation", 0) or 0)
    instance._delay_queue_generation = generation + 1
    instance._delay_queue_handle = _cancel_handle(
        getattr(instance, "_delay_queue_handle", None)
    )
    queue = getattr(instance, "_delay_queue", None)
    if isinstance(queue, deque):
        queue.clear()
    instance._delay_queue_dropped = 0
    instance._delay_queue_last_drop_log = 0.0
    instance._delay_queue_resume_at = 0.0


def _close_delayed_ingest_state(instance: Any) -> None:
    _clear_delayed_ingest_state(instance)


def _arm_delayed_ingest_queue(instance: Any) -> None:
    queue = getattr(instance, "_delay_queue", None)
    if not isinstance(queue, deque) or not queue:
        instance._delay_queue_handle = _cancel_handle(
            getattr(instance, "_delay_queue_handle", None)
        )
        return
    delay = (
        0
        if bool(getattr(instance, "_replay_mode", False))
        else max(0, int(getattr(instance, "_delay", 0) or 0))
    )
    now_mono = time.monotonic()
    wait = max(0.0, getattr(instance, "_delay_queue_resume_at", 0.0) - now_mono)
    if delay > 0:
        wait = max(wait, queue[0][0] + delay - now_mono)
    instance._delay_queue_handle = _schedule_deliver_handle(
        instance.hass.loop,
        getattr(instance, "_delay_queue_handle", None),
        wait,
        lambda: _drain_delayed_ingest_queue(instance),
    )


def _drain_delayed_ingest_queue(instance: Any) -> None:
    instance._delay_queue_handle = _cancel_handle(
        getattr(instance, "_delay_queue_handle", None)
    )
    queue = getattr(instance, "_delay_queue", None)
    if not isinstance(queue, deque):
        return
    generation = int(getattr(instance, "_delay_queue_generation", 0) or 0)
    deadline = time.monotonic() + DELAY_DRAIN_MAX_SECONDS
    processed = 0
    while queue:
        delay = (
            0
            if bool(getattr(instance, "_replay_mode", False))
            else max(0, int(getattr(instance, "_delay", 0) or 0))
        )
        now_mono = time.monotonic()
        received_at, callback = queue[0]
        if delay > 0 and (received_at + delay) > (now_mono + 0.001):
            break
        queue.popleft()
        try:
            callback()
        except Exception:  # noqa: BLE001
            _LOGGER.debug("Delayed ingest callback failed", exc_info=True)
        if generation != int(getattr(instance, "_delay_queue_generation", 0) or 0):
            break
        processed += 1
        now_mono = time.monotonic()
        if processed >= DELAY_DRAIN_MAX_ITEMS or now_mono >= deadline:
            # A short timer also gives socket polling and due timers a turn.
            # New arrivals must not rearm this continuation ahead of the yield.
            instance._delay_queue_resume_at = now_mono + DELAY_DRAIN_YIELD_SECONDS
            break
    _arm_delayed_ingest_queue(instance)


def _queue_delayed_ingest(instance: Any, callback: Callable[[], None]) -> None:
    """Delay callback application from raw stream receipt time without debouncing."""
    received_at = time.monotonic()
    generation = int(getattr(instance, "_delay_queue_generation", 0) or 0)

    def _enqueue() -> None:
        if generation != int(getattr(instance, "_delay_queue_generation", 0) or 0):
            return
        delay = (
            0
            if bool(getattr(instance, "_replay_mode", False))
            else max(0, int(getattr(instance, "_delay", 0) or 0))
        )
        queue = getattr(instance, "_delay_queue", None)
        if delay <= 0 and not queue:
            try:
                callback()
            except Exception:  # noqa: BLE001
                _LOGGER.debug("Immediate delayed-ingest callback failed", exc_info=True)
            return
        if not isinstance(queue, deque):
            _init_delayed_ingest_state(instance)
            queue = instance._delay_queue
        if len(queue) >= MAX_DELAY_QUEUE_ITEMS:
            queue.popleft()
            instance._delay_queue_dropped = (
                int(getattr(instance, "_delay_queue_dropped", 0) or 0) + 1
            )
            now_mono = time.monotonic()
            last_log = float(getattr(instance, "_delay_queue_last_drop_log", 0.0) or 0)
            if now_mono - last_log >= DELAY_QUEUE_DROP_LOG_INTERVAL:
                instance._delay_queue_last_drop_log = now_mono
                _LOGGER.warning(
                    "Delayed ingest queue reached %d items; dropped oldest payloads=%d",
                    MAX_DELAY_QUEUE_ITEMS,
                    instance._delay_queue_dropped,
                )
        queue.append((received_at, callback))
        _arm_delayed_ingest_queue(instance)

    _invoke_on_loop(instance.hass.loop, _enqueue)


def _apply_delay_with_queue(instance: Any, seconds: int) -> None:
    new_delay = max(0, int(seconds or 0))

    def _apply() -> None:
        if new_delay == getattr(instance, "_delay", 0):
            return
        instance._delay = new_delay
        queue = getattr(instance, "_delay_queue", None)
        if not isinstance(queue, deque) or not queue:
            return
        if new_delay <= 0 or bool(getattr(instance, "_replay_mode", False)):
            _drain_delayed_ingest_queue(instance)
            return
        _arm_delayed_ingest_queue(instance)

    _invoke_on_loop(instance.hass.loop, _apply)


def _wrap_delayed_handler(
    instance: Any, handler: Callable[[Any], None]
) -> Callable[[Any], None]:
    """Return a subscription callback that delays raw message application."""

    def _wrapped(payload: Any) -> None:
        _queue_delayed_ingest(
            instance,
            lambda payload=payload: handler(payload),
        )

    return _wrapped


class _DelayedAnalysisBus:
    """Deliver one ordered, delayed input to the dependent analysis stores."""

    def __init__(
        self,
        hass: HomeAssistant,
        bus: LiveBus,
        delay_seconds: int,
        delay_controller: LiveDelayController | None,
        live_state: LiveAvailabilityTracker | None,
    ) -> None:
        self.hass = hass
        self._handlers: dict[str, list[Callable[[Any], None]]] = {}
        self._last_payload: dict[str, Any] = {}
        self._stream_unsubs: dict[str, Callable[[], None]] = {}
        self._observation_reset_listeners: list[Callable[[], None]] = []
        self._closed = False
        _init_stream_delay_state(
            self,
            delay_seconds,
            bus=bus,
            delay_controller=delay_controller,
            live_state=live_state,
        )

    def subscribe(
        self, stream: str, handler: Callable[[Any], None]
    ) -> Callable[[], None]:
        """Preserve registration order with one raw subscription per stream."""
        handlers = self._handlers.setdefault(stream, [])
        handlers.append(handler)
        if stream not in self._stream_unsubs:
            self._stream_unsubs[stream] = self._bus.subscribe(
                stream,
                _wrap_delayed_handler(
                    self, lambda payload: self._dispatch(stream, payload)
                ),
            )
        elif stream in self._last_payload:
            handler(self._last_payload[stream])

        def _unsubscribe() -> None:
            with suppress(ValueError):
                handlers.remove(handler)

        return _unsubscribe

    def _dispatch(self, stream: str, payload: Any) -> None:
        if self._closed or _is_no_spoiler_blocked(self):
            return
        self._last_payload[stream] = payload
        for handler in tuple(self._handlers.get(stream, ())):
            handler(payload)

    def set_delay(self, seconds: int) -> None:
        if max(0, int(seconds or 0)) != self._delay:
            self._invalidate_observations()
        _apply_delay_with_queue(self, seconds)

    def consumed_observation(self, payload: Any) -> dict[str, Any]:
        """Expose only provenance from this bus's actually delivered callback."""
        observe = getattr(self._bus, "consumed_observation", None)
        return (
            observe(payload, self._delay)
            if callable(observe)
            else pending_observation()
        )

    def add_observation_reset_listener(
        self, listener: Callable[[], None]
    ) -> Callable[[], None]:
        self._observation_reset_listeners.append(listener)

        def _unsubscribe() -> None:
            with suppress(ValueError):
                self._observation_reset_listeners.remove(listener)

        return _unsubscribe

    def _invalidate_observations(self) -> None:
        for listener in tuple(self._observation_reset_listeners):
            listener()

    def _handle_live_state(self, is_live: bool, reason: str | None) -> None:
        if reason == "init":
            return
        replay_mode = _is_replay_delay_reason(reason)
        if (
            replay_mode != self._replay_mode
            or not is_live
            or _is_no_spoiler_live_state(reason)
        ):
            self.reset_for_replay()
        self._replay_mode = replay_mode

    def reset_for_replay(self) -> None:
        """Discard raw frames from the previous playback generation."""
        self._invalidate_observations()
        _clear_delayed_ingest_state(self)
        self._last_payload.clear()

    async def async_close(self) -> None:
        """Cancel delayed work before releasing the raw stream subscriptions."""
        self._closed = True
        _close_stream_delay_state(self)
        for unsubscribe in self._stream_unsubs.values():
            unsubscribe()
        self._stream_unsubs.clear()
        self._handlers.clear()
        self._observation_reset_listeners.clear()
        self._last_payload.clear()


def _apply_delay_simple(instance: Any, seconds: int) -> None:
    new_delay = max(0, int(seconds or 0))
    if new_delay == instance._delay:
        return
    instance._delay = new_delay
    instance._deliver_handle = _cancel_handle(instance._deliver_handle)


def _init_stream_delay_state(
    instance: Any,
    delay_seconds: int,
    *,
    bus: LiveBus | None,
    delay_controller: LiveDelayController | None,
    live_state: LiveAvailabilityTracker | None,
) -> None:
    instance._deliver_handle = None
    instance._bus = bus
    instance._unsub = None
    instance._delay_listener = None
    _init_delayed_ingest_state(instance)
    instance._delay = max(0, int(delay_seconds or 0))
    instance._replay_mode = False
    if delay_controller is not None:
        instance._delay_listener = delay_controller.add_listener(instance.set_delay)
    instance._live_state_unsub = None
    if live_state is not None:
        instance._live_state_unsub = live_state.add_listener(
            instance._handle_live_state
        )


def _close_stream_delay_state(instance: Any) -> None:
    instance._unsub = _call_unsub(instance._unsub)
    instance._deliver_handle = _cancel_handle(instance._deliver_handle)
    instance._delay_listener = _call_unsub(instance._delay_listener)
    instance._live_state_unsub = _call_unsub(instance._live_state_unsub)
    _close_delayed_ingest_state(instance)


def _apply_delay_handles_only(
    instance: Any, seconds: int, handles: list[asyncio.Handle]
) -> None:
    new_delay = max(0, int(seconds or 0))
    if new_delay == instance._delay:
        return
    instance._delay = new_delay
    _cancel_handles(handles)


def _apply_delay_with_handles(
    instance: Any, seconds: int, handles: list[asyncio.Handle]
) -> None:
    new_delay = max(0, int(seconds or 0))
    if new_delay == instance._delay:
        return
    instance._delay = new_delay
    instance._deliver_handle = _cancel_handle(instance._deliver_handle)
    _cancel_handles(handles)


def _init_signalr_state(
    instance: Any,
    hass: HomeAssistant,
    session_coord: Any,
    delay_seconds: int,
    *,
    bus: LiveBus | None,
    delay_controller: LiveDelayController | None,
    live_state: LiveAvailabilityTracker | None,
) -> None:
    instance._session = async_get_clientsession(hass)
    instance._session_coord = session_coord
    instance.available = True
    instance._last_message = None
    instance.data_list = []
    instance._deliver_handle = None
    instance._bus = bus
    instance._unsub = None
    instance._delay_listener = None
    _init_delayed_ingest_state(instance)
    instance._delay = max(0, int(delay_seconds or 0))
    instance._replay_mode = False
    if delay_controller is not None:
        instance._delay_listener = delay_controller.add_listener(instance.set_delay)
    instance._live_state_unsub = None
    if live_state is not None:
        instance._live_state_unsub = live_state.add_listener(
            instance._handle_live_state
        )


class _SessionFingerprintMixin:
    _session_coord: Any
    _session_fingerprint: str | None
    _session_live_state: LiveAvailabilityTracker | None = None

    def _on_session_index_update(self) -> None:
        fp, changed = _refresh_session_fingerprint(
            self._session_fingerprint, getattr(self._session_coord, "data", None)
        )
        if fp is None:
            return
        self._session_fingerprint = fp
        if changed and not _stream_owns_session_data(self._session_live_state):
            _clear_delayed_ingest_state(self)
            self._reset_store()


def _seed_driver_map_from_ergast(
    hass: HomeAssistant,
    config_entry: ConfigEntry | None,
    driver_map: dict[str, dict[str, Any]],
) -> None:
    """Fallback identity mapping using Ergast/Jolpica driver standings."""
    try:
        if not config_entry:
            return
        reg = hass.data.get(DOMAIN, {}).get(config_entry.entry_id)
        if not isinstance(reg, dict):
            return
        driver_coord = reg.get("driver_coordinator")
        data = getattr(driver_coord, "data", None) or {}
        standings = (
            (data.get("MRData") or {})
            .get("StandingsTable", {})
            .get("StandingsLists", [])
        )
        if not isinstance(standings, list) or not standings:
            return
        ds = (standings[0] or {}).get("DriverStandings", [])
        if not isinstance(ds, list):
            return
        for item in ds:
            if not isinstance(item, dict):
                continue
            driver = item.get("Driver") or {}
            if not isinstance(driver, dict):
                continue
            rn = str(driver.get("permanentNumber") or "").strip()
            if (
                not rn
                or not rn.isdecimal()
                or len(rn) > PITSTOP_MAX_RACING_NUMBER_CHARS
            ):
                continue
            rn = str(int(rn))
            existing = driver_map.get(rn)
            if isinstance(existing, dict) and (
                existing.get("tla") or existing.get("name") or existing.get("team")
            ):
                continue
            code = driver.get("code") or driver.get("driverId")
            given = driver.get("givenName")
            family = driver.get("familyName")
            name = None
            try:
                parts = [p for p in (given, family) if p]
                name = " ".join(parts) if parts else None
            except Exception:
                name = None
            constructors = item.get("Constructors") or []
            team = None
            if isinstance(constructors, list) and constructors:
                c0 = constructors[0]
                if isinstance(c0, dict):
                    team = c0.get("name")
            driver_map[rn] = {
                "tla": str(code).strip()[:PITSTOP_MAX_TEXT_CHARS] if code else None,
                "name": str(name).strip()[:PITSTOP_MAX_TEXT_CHARS] if name else None,
                "team": str(team).strip()[:PITSTOP_MAX_TEXT_CHARS] if team else None,
            }
            if len(driver_map) >= PITSTOP_MAX_CARS:
                break
    except Exception:
        return


def _ensure_jolpica_stats_reporting(hass: HomeAssistant) -> None:
    """Register a dev-only periodic log of Jolpica network MISS counts."""
    if not const.ENABLE_DEVELOPMENT_MODE_UI:
        return
    root = hass.data.setdefault(DOMAIN, {})
    stats = root.get(_JOLPICA_STATS_KEY)
    if isinstance(stats, dict) and callable(stats.get("unsub")):
        return

    root[_JOLPICA_STATS_KEY] = {
        "since": dt_util.utcnow().isoformat(),
        "unsub": None,
    }

    async def _log_and_reset(_now) -> None:
        # Snapshot and reset counts (counts live in hass.data[DOMAIN][_JOLPICA_STATS_KEY])
        root2 = hass.data.get(DOMAIN, {}) or {}
        s = root2.get(_JOLPICA_STATS_KEY) or {}
        counts = s.get("counts") if isinstance(s, dict) else None
        if not isinstance(counts, dict) or not counts:
            # Still update since to avoid misleading "since" windows.
            with suppress(Exception):
                s["since"] = dt_util.utcnow().isoformat()
            return

        total = 0
        try:
            total = int(sum(int(v) for v in counts.values()))
        except Exception:
            total = 0

        # Top endpoints by MISS count
        try:
            top = sorted(counts.items(), key=lambda kv: int(kv[1]), reverse=True)[:10]
        except Exception:
            top = []

        since = s.get("since")
        until = dt_util.utcnow().isoformat()
        _LOGGER.info(
            "Jolpica MISS summary (dev) since=%s until=%s total=%s top=%s",
            since,
            until,
            total,
            [(k, int(v)) for k, v in top],
        )

        # Reset
        with suppress(Exception):
            s["counts"] = {}
            s["since"] = until

    unsub = async_track_time_interval(hass, _log_and_reset, timedelta(days=1))
    with suppress(Exception):
        root[_JOLPICA_STATS_KEY]["unsub"] = unsub


# Keep treating the current Grand Prix as "next" for a short period after
# lights out, so helpers and sensors do not jump to the following weekend
# immediately when a race starts.


class CoordinatorLogger(logging.LoggerAdapter):
    """Logger adapter that can suppress noisy manual-update debug lines."""

    def __init__(
        self,
        logger: logging.Logger,
        *,
        suppress_manual: bool = False,
        extra: dict | None = None,
    ) -> None:
        super().__init__(logger, extra or {})
        self._suppress_manual = suppress_manual

    def debug(self, msg: str, *args, **kwargs):
        if (
            self._suppress_manual
            and isinstance(msg, str)
            and msg.startswith("Manually updated ")
        ):
            return
        super().debug(msg, *args, **kwargs)


def coordinator_logger(
    name: str, *, suppress_manual: bool = False
) -> CoordinatorLogger:
    return CoordinatorLogger(
        logging.getLogger(f"{__name__}.{name}"),
        suppress_manual=suppress_manual,
    )


_NO_SPOILER_MANAGER_KEY = "no_spoiler_manager"
_NO_SPOILER_LIVE_STATE_REASON = "no-spoiler"


def _is_no_spoiler_live_state(reason: str | None) -> bool:
    """Return True for live availability changes caused by No Spoiler Mode."""
    return reason == _NO_SPOILER_LIVE_STATE_REASON


def _is_no_spoiler_blocked(coordinator: DataUpdateCoordinator) -> bool:
    """Return True when No Spoiler Mode is active and live data should be frozen.

    Replay data is never blocked — the replay_mode flag bypasses this gate.
    """
    try:
        mgr = (coordinator.hass.data.get(DOMAIN) or {}).get(_NO_SPOILER_MANAGER_KEY)
        return (
            mgr is not None
            and mgr.is_active
            and not getattr(coordinator, "_replay_mode", False)
        )
    except Exception:  # noqa: BLE001
        return False


def _is_no_spoiler_jolpica_blocked(coordinator: DataUpdateCoordinator) -> bool:
    """Return True when No Spoiler Mode is active for a Jolpica/Ergast coordinator.

    Coordinators that are not spoiler-sensitive (e.g. race schedule) opt out by
    setting ``_no_spoiler_sensitive = False`` on the instance.
    """
    try:
        if not getattr(coordinator, "_no_spoiler_sensitive", True):
            return False
        mgr = (coordinator.hass.data.get(DOMAIN) or {}).get(_NO_SPOILER_MANAGER_KEY)
        return mgr is not None and mgr.is_active
    except Exception:  # noqa: BLE001
        return False


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Create the global NoSpoilerModeManager once when the domain first loads."""
    domain_root = hass.data.setdefault(DOMAIN, {})
    if _NO_SPOILER_MANAGER_KEY not in domain_root:
        manager = NoSpoilerModeManager(hass)
        await manager.async_load()
        domain_root[_NO_SPOILER_MANAGER_KEY] = manager
    async_setup_f1tv_auth_http(hass)
    async_register_entity_map_websocket(hass)
    async_register_card_data_websocket(hass)
    async_register_card_events_websocket(hass)
    async_register_team_radio_media_view(hass)
    _async_register_race_control_log_interfaces(hass)
    async_register_team_radio_transcription_service(hass)
    return True


class _SetupTransaction:
    """Track resources until config-entry runtime ownership is published."""

    def __init__(self) -> None:
        self._resources: list[Any] = []
        self._committed = False

    def track(self, *resources: Any) -> None:
        """Track closeable resources in creation order."""
        self._resources.extend(
            resource for resource in resources if resource is not None
        )

    def commit(self) -> None:
        """Transfer cleanup ownership to the published runtime."""
        self._committed = True
        self._resources.clear()

    async def async_rollback(self) -> None:
        """Close tracked resources in reverse creation order."""
        if self._committed:
            return
        seen: set[int] = set()
        for resource in reversed(self._resources):
            resource_id = id(resource)
            if resource_id in seen:
                continue
            seen.add(resource_id)
            close = getattr(resource, "async_close", None)
            if not callable(close):
                continue
            with suppress(Exception):
                result = close()
                if asyncio.iscoroutine(result):
                    await result
        self._resources.clear()


async def _async_close_runtime_mapping(data: dict[str, Any]) -> None:
    """Close every entry-owned runtime object exactly once."""
    seen: set[int] = set()
    # Cancel any queued automation before awaiting source or platform cleanup.
    if summary := data.get("race_summary_tracker"):
        await summary.async_close()
        seen.add(id(summary))
    if sources := data.get("card_data_sources"):
        await sources.async_close()
        seen.add(id(sources))
    for name, obj in reversed(list(data.items())):
        if obj is None or name == "jolpica_client":
            continue
        obj_id = id(obj)
        if obj_id in seen:
            continue
        seen.add(obj_id)
        if name.endswith("_unsub") and callable(obj):
            with suppress(Exception):
                obj()
            continue
        close = getattr(obj, "async_close", None)
        if callable(close):
            with suppress(Exception):
                result = close()
                if asyncio.iscoroutine(result):
                    await result


async def _async_close_shared_client_if_unused(hass: HomeAssistant) -> None:
    """Close the domain client only when no setup or loaded entry owns it."""
    root = hass.data.get(DOMAIN)
    if not isinstance(root, dict):
        return
    if root.get(_JOLPICA_SETUP_OWNERS_KEY):
        return
    initialization = root.get(_JOLPICA_CLIENT_INIT_TASK_KEY)
    if isinstance(initialization, _JolpicaClientInitialization):
        if initialization.waiters:
            return
        root.pop(_JOLPICA_CLIENT_INIT_TASK_KEY, None)
        await initialization.async_close()
    if any(
        isinstance(value, dict)
        for key, value in root.items()
        if key not in _DOMAIN_ROOT_INTERNAL_KEYS and key != _NO_SPOILER_MANAGER_KEY
    ):
        return
    client = root.pop(JOLPICA_CLIENT_KEY, None)
    close = getattr(client, "async_close", None)
    if callable(close):
        with suppress(Exception):
            await close()


async def async_migrate_entry(hass: HomeAssistant, entry: F1ConfigEntry) -> bool:
    """Migrate legacy sensor allowlists and establish single-instance identity."""
    if entry.version > 4:
        _LOGGER.error("Cannot migrate config entry from version %s", entry.version)
        return False

    data = dict(entry.data)
    options = dict(entry.options)
    changed = False
    if entry.version < 2 and "disabled_sensors" not in data:
        raw_enabled = data.get("enabled_sensors")
        if isinstance(raw_enabled, (list, tuple, set, frozenset)):
            normalized = {
                "next_race" if str(key) == "next_session" else str(key)
                for key in raw_enabled
            }
            enabled = normalized & SUPPORTED_SENSOR_KEYS
            data["disabled_sensors"] = sorted(SUPPORTED_SENSOR_KEYS - enabled)
        else:
            data["disabled_sensors"] = []
        changed = True

    if entry.version < 3:
        for key in OPTION_KEYS:
            if key in data and key not in options:
                options[key] = data[key]
            if key in data:
                data.pop(key)
                changed = True

    if entry.version < 4:
        disabled = set(options.get("disabled_sensors") or [])
        disabled.update(OPT_IN_SENSOR_KEYS)
        options["disabled_sensors"] = sorted(disabled)
        changed = True

    if entry.version < 4 or entry.minor_version < 2:
        # Before feature-based demand, enabling live timing also enabled Race
        # Control events regardless of the selected sensors. Preserve that
        # contract for existing event automations without creating extra sensors.
        data[CONF_LEGACY_RACE_CONTROL_EVENTS] = bool(
            options.get("enable_race_control", data.get("enable_race_control", False))
        )
        changed = True

    unique_id = entry.unique_id
    if unique_id is None:
        conflicting = any(
            candidate.entry_id != entry.entry_id and candidate.unique_id == DOMAIN
            for candidate in hass.config_entries.async_entries(DOMAIN)
        )
        if not conflicting:
            unique_id = DOMAIN
            changed = True

    if entry.version < 4 or entry.minor_version < 5:
        data.pop("install_legacy_cards", None)
        options.pop("install_legacy_cards", None)
        changed = True
    if entry.version < 4 or entry.minor_version < 6:
        disabled = set(
            options.get("disabled_sensors", data.get("disabled_sensors")) or []
        )
        options["disabled_sensors"] = sorted(disabled | {"teammate_duels"})
        changed = True
    if changed or entry.version != 4:
        hass.config_entries.async_update_entry(
            entry,
            data=data,
            options=options,
            unique_id=unique_id,
            version=4,
            minor_version=max(entry.minor_version, 6) if entry.version == 4 else 6,
        )
    return True


class _JolpicaClientInitialization:
    """Own one initialization until a waiting setup claims its client."""

    def __init__(self, hass: HomeAssistant, session: Any, user_agent: str) -> None:
        self.waiters = 0
        self.task = hass.loop.create_task(
            self._async_initialize(hass, session, user_agent)
        )

    async def _async_initialize(
        self, hass: HomeAssistant, session: Any, user_agent: str
    ) -> JolpicaClient:
        client = JolpicaClient(hass, session, user_agent)
        try:
            await client.async_initialize()
        except BaseException:
            with suppress(Exception):
                await client.async_close()
            raise
        return client

    async def async_close(self) -> None:
        """Cancel unfinished initialization or close an unclaimed result."""
        if not self.task.done():
            self.task.cancel()
        result = (await asyncio.gather(self.task, return_exceptions=True))[0]
        if not isinstance(result, BaseException):
            with suppress(Exception):
                await result.async_close()


async def _async_get_shared_jolpica_client(
    hass: HomeAssistant,
    session: Any,
    user_agent: str,
) -> JolpicaClient:
    """Return the one domain-wide initialized Jolpica client."""
    domain_root = hass.data.setdefault(DOMAIN, {})
    client = domain_root.get(JOLPICA_CLIENT_KEY)
    if isinstance(client, JolpicaClient):
        return client

    initialization = domain_root.get(_JOLPICA_CLIENT_INIT_TASK_KEY)
    if not isinstance(initialization, _JolpicaClientInitialization):
        initialization = _JolpicaClientInitialization(hass, session, user_agent)
        domain_root[_JOLPICA_CLIENT_INIT_TASK_KEY] = initialization

    initialization.waiters += 1
    try:
        client = await asyncio.shield(initialization.task)
        # Only a live waiter may publish; the background task never publishes.
        domain_root[JOLPICA_CLIENT_KEY] = client
        return client
    finally:
        initialization.waiters -= 1
        if not initialization.waiters:
            if domain_root.get(_JOLPICA_CLIENT_INIT_TASK_KEY) is initialization:
                domain_root.pop(_JOLPICA_CLIENT_INIT_TASK_KEY, None)
            task = initialization.task
            claimed = (
                task.done()
                and not task.cancelled()
                and task.exception() is None
                and domain_root.get(JOLPICA_CLIENT_KEY) is task.result()
            )
            if not claimed:
                await initialization.async_close()


def _has_runtime_entries(hass: HomeAssistant) -> bool:
    """Registration flags may outlive entries, including after a failed setup."""
    root = hass.data.get(DOMAIN, {})
    return any(
        entry.entry_id in root for entry in hass.config_entries.async_entries(DOMAIN)
    )


async def async_setup_entry(hass: HomeAssistant, entry: F1ConfigEntry) -> bool:
    """Set up one config entry transactionally."""
    await async_notify_card_data(hass, entry)
    transaction = _SetupTransaction()
    existing_platforms = {
        id(platform) for platform in async_get_platforms(hass, DOMAIN)
    }
    root = hass.data.setdefault(DOMAIN, {})
    owners = root.setdefault(_JOLPICA_SETUP_OWNERS_KEY, set())
    owner = object()
    owners.add(owner)
    try:
        return await _async_setup_entry(hass, entry, transaction)
    except BaseException:
        # Only unload platforms created for this attempt. HA may retain platform
        # objects from earlier unloads in its entity-platform registry.
        started_platforms = [
            platform.domain
            for platform in async_get_platforms(hass, DOMAIN)
            if platform.config_entry is entry and id(platform) not in existing_platforms
        ]
        if started_platforms:
            with suppress(Exception):
                await hass.config_entries.async_unload_platforms(
                    entry, started_platforms
                )
        data_root = hass.data.get(DOMAIN)
        data = (
            data_root.pop(entry.entry_id, None) if isinstance(data_root, dict) else None
        )
        if isinstance(data, dict):
            await _async_close_runtime_mapping(data)
        else:
            await transaction.async_rollback()
        async_cancel_f1tv_auth_status_refresh(hass, entry.entry_id)
        unregister_entry_name_settings(entry.entry_id)
        entry.runtime_data = None
        # A dashboard can request a season before platform setup finishes.
        if not _has_runtime_entries(hass):
            await async_close_pit_stop_archive(hass)
        raise
    finally:
        owners.discard(owner)
        if not owners and root.get(_JOLPICA_SETUP_OWNERS_KEY) is owners:
            root.pop(_JOLPICA_SETUP_OWNERS_KEY, None)
        await _async_close_shared_client_if_unused(hass)


async def _async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload an entry after its user-editable options change."""
    hass.bus.async_fire("f1_sensor_data_configuration", {"entry_id": entry.entry_id})
    await hass.config_entries.async_reload(entry.entry_id)


async def _async_setup_race_summary(
    hass: HomeAssistant,
    entry: ConfigEntry,
    data: dict[str, Any],
    sensor_demand: set[str],
) -> None:
    """Observe existing Last Race Results reads without acquiring a polling listener."""
    if (
        "last_race_results" not in sensor_demand
        or data["operation_mode"] != OPERATION_MODE_LIVE
    ):
        try:
            await RaceSummaryTracker.async_deactivate(hass, entry.entry_id)
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Could not reset the disabled GP podium event baseline")
        return

    results = data["last_race_coordinator"]
    calendar = data.get("race_coordinator")
    sources = data.get("card_data_sources")
    last_schedule = getattr(calendar, "data", None)
    replay = data.get("replay_controller")
    spoiler = hass.data[DOMAIN].get(_NO_SPOILER_MANAGER_KEY)
    delay = data.get("live_delay_controller")
    if delay is None:
        # A static-only entry has no live controls, but can retain a saved delay.
        delay = LiveDelayController(hass, entry.entry_id)
        data["race_summary_delay"] = delay

    def replay_blocks_event() -> bool:
        return replay is not None and (
            replay.replay_active
            or replay.state
            in {
                ReplayState.LOADING,
                ReplayState.SEEKING,
                ReplayState.PLAYING,
                ReplayState.PAUSED,
            }
        )

    def requested_schedule() -> dict | None:
        if sources is None:
            return last_schedule
        if not sources.is_needed(calendar):
            return None
        if last_schedule is not None and (cache := data.get("http_cache")) is not None:
            # A reopened card can display its expired calendar during a refresh
            # or after a timeout. The next valid raw response can confirm the GP.
            url = calendar._request_url
            fetch = data["http_inflight"].get(url)
            expires, payload = cache.get(url, (0, None))
            if (
                not calendar.last_update_success
                or sources.is_preparing("race_coordinator")
                or (fetch is not None and not fetch.done())
            ) and (expires <= time.monotonic() or payload is not last_schedule):
                return {}
        return last_schedule or {}

    tracker = RaceSummaryTracker(
        hass,
        entry.entry_id,
        is_blocked=lambda: bool(spoiler and spoiler.is_active) or replay_blocks_event(),
        get_delay=lambda: delay.current,
        get_calendar=requested_schedule,
    )
    data["race_summary_tracker"] = tracker
    try:
        if "race_summary_delay" in data:
            await delay.async_load(
                effective_entry_settings(entry).get("live_delay_seconds", 0)
            )
        await tracker.async_start()
    except Exception:  # noqa: BLE001
        _LOGGER.exception("Could not initialize GP podium events")
        return

    observation_failed = False

    async def observe(
        schedule: dict | None, result: dict, fetched_at: float | None
    ) -> None:
        nonlocal observation_failed
        try:
            await tracker.async_observe(schedule, result, result_fetched_at=fetched_at)
        except Exception:  # noqa: BLE001
            if not observation_failed:
                _LOGGER.exception("Could not process GP podium event")
            observation_failed = True
        else:
            if observation_failed:
                _LOGGER.info("GP podium event processing recovered")
            observation_failed = False

    cache = data.get("http_persist", {})

    def result_fetched_at(payload: dict | None) -> float | None:
        # fetch_json shares the same payload object with its persisted record,
        # including a hit restored into the in-memory cache at startup.
        record = cache.get(LAST_RACE_RESULTS_URL)
        if isinstance(record, dict) and record.get("data") is payload:
            with suppress(TypeError, ValueError, OverflowError):
                return float(record.get("saved_at"))
        return None

    last_result = results.data
    last_result_key = podium_result_key(last_result)
    last_result_fetched_at = result_fetched_at(last_result)

    async def observe_results(payload: dict) -> None:
        nonlocal last_result, last_result_key, last_result_fetched_at
        key = podium_result_key(payload)
        fetched_at = result_fetched_at(payload)
        # A late read of the previous GP cannot replace the classification
        # waiting for its calendar. Same-round corrections and withdrawals can.
        if key is None or last_result_key is None or key >= last_result_key:
            last_result = payload
            last_result_key = key
            last_result_fetched_at = fetched_at
        await observe(requested_schedule(), payload, fetched_at)

    results.observe_race_summary = observe_results
    if calendar is not None:

        async def observe_calendar(payload: dict) -> None:
            nonlocal last_schedule
            last_schedule = payload
            # A coordinator publishes .data after this callback. Pair the latest
            # successful reads even when both normal refreshes overlap.
            schedule = requested_schedule()
            if last_result is not None and schedule is not None:
                await observe(schedule, last_result, last_result_fetched_at)

        calendar.observe_race_summary = observe_calendar

    def stop_observing() -> None:
        results.observe_race_summary = None
        if calendar is not None:
            calendar.observe_race_summary = None

    data["race_summary_sources_unsub"] = stop_observing

    def context_changed(_value: Any) -> None:
        tracker.context_changed()

    data["race_summary_delay_unsub"] = delay.add_listener(context_changed)
    if spoiler is not None:
        data["race_summary_spoiler_unsub"] = spoiler.add_listener(context_changed)
    if replay is not None:
        was_blocked = replay_blocks_event()

        def replay_changed(_snapshot: dict) -> None:
            nonlocal was_blocked
            blocked = replay_blocks_event()
            if blocked != was_blocked:
                was_blocked = blocked
                tracker.context_changed()

        data["race_summary_replay_unsub"] = replay.session_manager.add_listener(
            replay_changed
        )


async def _async_setup_entry(
    hass: HomeAssistant,
    entry: F1ConfigEntry,
    transaction: _SetupTransaction,
) -> bool:
    """Set up integration via config flow."""
    # Explicit exposure changes are applied only after acknowledgement. Registry
    # disabling remains HA-owned; entries for selected disabled sensors survive.
    selected = entry.options.get("exposed_sensor_keys")
    if isinstance(selected, (list, tuple)):
        registry = er.async_get(hass)
        for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
            prefix = f"{entry.entry_id}_"
            if not entity.unique_id.startswith(prefix):
                continue
            suffix = entity.unique_id.removeprefix(prefix)
            key = (
                "top_three"
                if suffix.startswith("top_three_p")
                else "championship_prediction"
                if suffix.startswith("championship_prediction_")
                else suffix
            )
            if key in SUPPORTED_SENSOR_KEYS and key not in selected:
                registry.async_remove(entity.entity_id)
    elif "teammate_duels" in (entry.options.get("disabled_sensors") or ()):
        # Entries without an exposure allowlist also need to retire the optional
        # duel entity after deselection, including a user-renamed entity ID.
        registry = er.async_get(hass)
        entity_id = registry.async_get_entity_id(
            "sensor", DOMAIN, f"{entry.entry_id}_teammate_duels"
        )
        if (
            entity_id
            and registry.async_get(entity_id).config_entry_id == entry.entry_id
        ):
            registry.async_remove(entity_id)
    # Dev-only: periodically report how many Jolpica requests actually hit the network.
    _ensure_jolpica_stats_reporting(hass)
    settings = effective_entry_settings(entry)
    register_entry_name_settings(entry.entry_id, settings)
    await async_prepare_translation_names(hass, entry.entry_id)
    # Build the effective set of enabled sensors.
    # ``disabled_sensors`` stores the keys the user explicitly unchecked.
    # Everything else is enabled; migrations add explicitly opt-in keys to the
    # disabled set until the user chooses them in integration options.
    raw_disabled = settings.get("disabled_sensors") or []
    disabled: set[str] = {k for k in raw_disabled if k in SUPPORTED_SENSOR_KEYS}
    sensor_demand = active_sensor_demand(hass, entry, SUPPORTED_SENSOR_KEYS - disabled)
    sensor_sources = static_source_requirements(sensor_demand)
    enabled = sensor_demand | card_feature_requirements(available_card_features(entry))
    enable_rc = bool(settings.get("enable_race_control", False))
    configured_operation_mode = settings.get(
        CONF_OPERATION_MODE, DEFAULT_OPERATION_MODE
    )

    # Determine which Jolpica/Ergast coordinators are actually required.
    need_race = any(
        k in enabled
        for k in (
            "next_race",
            "current_season",
            "weather",
            "race_week",
            "track_time",
            "fia_documents",
            "driver_points_progression",
            "constructor_points_progression",
            "season_results",
            "teammate_duels",
            "teammate_gp_stats",
            "team_gp_stats",
            "sprint_results",
            "teammate_sprint",
            "team_sprint_stats",
            "teammate_qualifying",
            "team_qualifying",
            "lap_position_progression",
            "calendar",
        )
    )
    need_driver = any(
        k in enabled for k in ("driver_standings", "driver_points_progression")
    )
    need_constructor = any(
        k in enabled
        for k in ("constructor_standings", "constructor_points_progression")
    )
    need_last_race = "last_race_results" in enabled
    need_season_results = any(
        k in enabled
        for k in (
            "season_results",
            "teammate_duels",
            "teammate_gp_stats",
            "team_gp_stats",
            "driver_points_progression",
            "constructor_points_progression",
            "lap_position_progression",
        )
    )
    need_sprint_results = any(
        k in enabled
        for k in (
            "sprint_results",
            "teammate_sprint",
            "team_sprint_stats",
            "driver_points_progression",
            "constructor_points_progression",
            "lap_position_progression",
        )
    )
    need_lap_position_progression = "lap_position_progression" in enabled
    need_fia_docs = "fia_documents" in enabled

    # Jolpica/Ergast TTL strategy (network-efficient; dashboards can tolerate delay).
    # Units: seconds.
    TTL_CURRENT = 24 * 3600  # current season schedule (rarely changes)
    TTL_STANDINGS = 24 * 3600  # standings change after race weekends
    TTL_LAST_RESULTS = 24 * 3600
    TTL_SPRINT = 24 * 3600
    TTL_NEXT_RACE_HISTORY = 365 * 24 * 3600
    # Season results are paginated; we refresh the latest page more often inside the coordinator.
    TTL_SEASON_STABLE_PAGE = 30 * 24 * 3600  # older pages: effectively static
    TTL_SEASON_RECENT_PAGE = 24 * 3600  # second-to-last-ish pages
    TTL_SEASON_LATEST_PAGE = 6 * 3600  # latest page: updated after weekends
    TTL_LAP_POSITION_STABLE = 30 * 24 * 3600
    TTL_LAP_POSITION_LATEST = 6 * 3600
    TTL_LAP_POSITION_PENDING = 6 * 3600

    # Build custom User-Agent for Jolpica/Ergast. Note: HA's async_create_clientsession
    # does not reliably override the default UA in recent core versions, so we apply
    # this UA per request in the coordinators instead.
    ua_string = await build_user_agent(hass)
    http_session = async_get_clientsession(hass)
    jolpica_client = await _async_get_shared_jolpica_client(
        hass,
        http_session,
        ua_string,
    )
    _LOGGER.debug(
        "Configured User-Agent for Jolpica/Ergast (per-request): %s", ua_string
    )

    # Per-entry shared HTTP cache and in-flight maps (for Jolpica/Ergast only)
    http_cache: dict = {}
    http_inflight: dict = {}
    # Persistent cache (across restarts) for rarely-changing endpoints
    persisted = PersistentCache(hass, entry.entry_id)
    transaction.track(persisted)
    persisted_map = await persisted.load()
    provider_registry = ProviderRegistry()
    history_service = HistoryService(
        hass,
        http_session,
        cache=http_cache,
        inflight=http_inflight,
        persisted=persisted_map,
        persist_save=persisted.schedule_save,
        registry=provider_registry,
    )

    # Seed in-memory cache from persisted content with conservative startup TTLs
    with suppress(Exception):
        from time import monotonic as _mono

        from yarl import URL

        now = _mono()
        wall_now = time.time()

        def _startup_ttl_for_key(k: str) -> int:
            """Return TTL for persisted cache entries (seconds).

            This is a conservative mapping that favors fewer network requests
            while ensuring the newest season results page refreshes within hours.
            """
            kk = str(k)
            if "/f1/alpha/core/sessions/?year=" in kk:
                return TTL_CURRENT
            if "/ergast/f1/current.json" in kk:
                return TTL_CURRENT
            if (
                "/ergast/f1/current/driverstandings.json" in kk
                or "/ergast/f1/current/constructorstandings.json" in kk
            ):
                return TTL_STANDINGS
            if "/ergast/f1/current/last/results.json" in kk:
                return TTL_LAST_RESULTS
            if "/ergast/f1/current/sprint.json" in kk:
                return TTL_SPRINT
            if "/ergast/f1/" in kk and "/laps.json" in kk:
                return TTL_LAP_POSITION_STABLE
            if "/ergast/f1/current/results.json" in kk:
                # Best-effort per-page TTL from offset (latest pages have higher offsets).
                try:
                    q = URL(kk).query
                    offset_raw = str(q.get("offset") or "0")
                    offset = int(offset_raw) if offset_raw.isdigit() else 0
                except Exception:
                    offset = 0
                # Heuristic: higher offsets tend to be nearer the latest results.
                if offset >= 300:
                    return TTL_SEASON_LATEST_PAGE
                if offset >= 100:
                    return TTL_SEASON_RECENT_PAGE
                return 7 * 24 * 3600
            if "/ergast/f1/circuits/" in kk and (
                "/races.json" in kk
                or "/results/1.json" in kk
                or "/qualifying.json" in kk
            ):
                return TTL_NEXT_RACE_HISTORY
            if re.search(r"/ergast/f1/\d{4}/\d+/(results|qualifying)\.json", kk):
                return TTL_NEXT_RACE_HISTORY
            # Default: keep a modest TTL
            return 6 * 3600

        for k, v in (persisted_map or {}).items():
            data = v.get("data") if isinstance(v, dict) else None
            if data is None:
                continue
            stored_ttl = v.get("ttl_seconds") if isinstance(v, dict) else None
            try:
                ttl = max(1, int(stored_ttl))
            except (TypeError, ValueError):
                ttl = int(_startup_ttl_for_key(str(k)) or 0)
            saved_at = None
            try:
                saved_at = float(v.get("saved_at")) if isinstance(v, dict) else None
            except Exception:
                saved_at = None
            # Apply remaining TTL relative to saved_at, so old persisted data does not
            # get an artificially "fresh" expiry after restarts.
            try:
                age = max(0.0, wall_now - float(saved_at)) if saved_at else 0.0
            except Exception:
                age = 0.0
            remaining = max(0.0, float(ttl) - float(age))
            http_cache[k] = (now + remaining, data)
        if _LOGGER.isEnabledFor(logging.DEBUG):
            _LOGGER.debug(
                "Seeded in-memory cache from persistent store with %d keys",
                len(http_cache),
            )
    race_coordinator = (
        F1DataCoordinator(
            hass,
            API_URL,
            "F1 Race Data Coordinator",
            session=http_session,
            user_agent=ua_string,
            cache=http_cache,
            inflight=http_inflight,
            ttl_seconds=TTL_CURRENT,
            persist_map=persisted_map,
            persist_save=persisted.schedule_save,
            provider_registry=provider_registry,
            config_entry=entry,
        )
        if need_race
        else None
    )
    # The race coordinator provides schedule/calendar data that is never spoiler-sensitive.
    if race_coordinator is not None:
        race_coordinator._no_spoiler_sensitive = False
    next_race_history_coordinator = (
        F1NextRaceHistoryCoordinator(
            hass,
            race_coordinator,
            "F1 Next Race History Coordinator",
            session=http_session,
            user_agent=ua_string,
            cache=http_cache,
            inflight=http_inflight,
            ttl_seconds=TTL_NEXT_RACE_HISTORY,
            persist_map=persisted_map,
            persist_save=persisted.schedule_save,
            config_entry=entry,
            auto_start=False,
        )
        if race_coordinator is not None and "next_race" in enabled
        else None
    )
    if next_race_history_coordinator is not None:
        next_race_history_coordinator._no_spoiler_sensitive = False
    race_weather_coordinator = (
        F1RaceWeatherCoordinator(
            hass,
            race_coordinator,
            session=http_session,
            config_entry=entry,
        )
        if race_coordinator is not None and "weather" in enabled
        else None
    )
    driver_coordinator = (
        F1DataCoordinator(
            hass,
            DRIVER_STANDINGS_URL,
            "F1 Driver Standings Coordinator",
            session=http_session,
            user_agent=ua_string,
            cache=http_cache,
            inflight=http_inflight,
            ttl_seconds=TTL_STANDINGS,
            persist_map=persisted_map,
            persist_save=persisted.schedule_save,
            provider_registry=provider_registry,
            config_entry=entry,
        )
        if need_driver
        else None
    )
    constructor_coordinator = (
        F1DataCoordinator(
            hass,
            CONSTRUCTOR_STANDINGS_URL,
            "F1 Constructor Standings Coordinator",
            session=http_session,
            user_agent=ua_string,
            cache=http_cache,
            inflight=http_inflight,
            ttl_seconds=TTL_STANDINGS,
            persist_map=persisted_map,
            persist_save=persisted.schedule_save,
            provider_registry=provider_registry,
            config_entry=entry,
        )
        if need_constructor
        else None
    )
    last_race_coordinator = (
        F1DataCoordinator(
            hass,
            LAST_RACE_RESULTS_URL,
            "F1 Last Race Results Coordinator",
            session=http_session,
            user_agent=ua_string,
            cache=http_cache,
            inflight=http_inflight,
            ttl_seconds=TTL_LAST_RESULTS,
            persist_map=persisted_map,
            persist_save=persisted.schedule_save,
            provider_registry=provider_registry,
            config_entry=entry,
        )
        if need_last_race
        else None
    )

    def _season_results_source(
        url: str, name: str, collection: str
    ) -> F1SeasonResultsCoordinator:
        return F1SeasonResultsCoordinator(
            hass,
            url,
            name,
            collection=collection,
            session=http_session,
            user_agent=ua_string,
            cache=http_cache,
            inflight=http_inflight,
            ttl_seconds=TTL_SEASON_LATEST_PAGE,
            ttl_stable=TTL_SEASON_STABLE_PAGE,
            ttl_recent=TTL_SEASON_RECENT_PAGE,
            ttl_latest=TTL_SEASON_LATEST_PAGE,
            persist_map=persisted_map,
            persist_save=persisted.schedule_save,
            config_entry=entry,
            season_source=race_coordinator,
        )

    season_results_coordinator = (
        _season_results_source(
            SEASON_RESULTS_URL, "F1 Season Results Coordinator", "Results"
        )
        if need_season_results
        else None
    )
    qualifying_results_coordinator = (
        _season_results_source(
            QUALIFYING_RESULTS_URL,
            "F1 Qualifying Results Coordinator",
            "QualifyingResults",
        )
        if {"teammate_qualifying", "team_qualifying"} & enabled
        else None
    )
    sprint_results_coordinator = (
        F1SprintResultsCoordinator(
            hass,
            SPRINT_RESULTS_URL,
            "F1 Sprint Results Coordinator",
            session=http_session,
            user_agent=ua_string,
            cache=http_cache,
            inflight=http_inflight,
            ttl_seconds=TTL_SPRINT,
            season_source=race_coordinator,
            persist_map=persisted_map,
            persist_save=persisted.schedule_save,
            config_entry=entry,
        )
        if need_sprint_results
        else None
    )
    lap_position_progression_coordinator = (
        F1LapPositionProgressionCoordinator(
            hass,
            race_coordinator,
            season_results_coordinator,
            sprint_results_coordinator,
            "F1 Lap Position Progression Coordinator",
            session=http_session,
            user_agent=ua_string,
            cache=http_cache,
            inflight=http_inflight,
            ttl_stable=TTL_LAP_POSITION_STABLE,
            ttl_latest=TTL_LAP_POSITION_LATEST,
            ttl_pending=TTL_LAP_POSITION_PENDING,
            persist_map=persisted_map,
            persist_save=persisted.schedule_save,
            config_entry=entry,
        )
        if need_lap_position_progression
        else None
    )
    fia_documents_coordinator = (
        FiaDocumentsCoordinator(
            hass,
            race_coordinator,
            session=http_session,
            user_agent=ua_string,
            cache=http_cache,
            inflight=http_inflight,
            ttl_seconds=FIA_DOCS_POLL_INTERVAL,
            persist_map=persisted_map,
            persist_save=persisted.schedule_save,
            config_entry=entry,
        )
        if (need_fia_docs and race_coordinator is not None)
        else None
    )
    transaction.track(
        race_coordinator,
        next_race_history_coordinator,
        race_weather_coordinator,
        driver_coordinator,
        constructor_coordinator,
        last_race_coordinator,
        season_results_coordinator,
        sprint_results_coordinator,
        qualifying_results_coordinator,
        lap_position_progression_coordinator,
        fia_documents_coordinator,
    )
    operation_mode = configured_operation_mode
    replay_source = str(settings.get(CONF_REPLAY_FILE, "") or "").strip()
    transport_factory = None
    if operation_mode == OPERATION_MODE_DEVELOPMENT:
        if not replay_source:
            _LOGGER.warning(
                "Development mode selected but no replay file configured; falling back to live SignalR"
            )
            operation_mode = OPERATION_MODE_LIVE
        else:
            replay_path = Path(replay_source).expanduser()
            if not await hass.async_add_executor_job(replay_path.is_file):
                _LOGGER.warning(
                    "Replay file %s not found; falling back to live SignalR",
                    replay_path,
                )
                operation_mode = OPERATION_MODE_LIVE
            else:
                _LOGGER.info(
                    "Starting F1 Sensor in development replay mode using %s",
                    replay_path,
                )

                def _transport_factory() -> ReplaySignalRClient:
                    return ReplaySignalRClient(hass, replay_path)

                transport_factory = _transport_factory

    feature_plan: FeaturePlan = build_feature_plan(
        enabled,
        live_enabled=enable_rc,
        development_mode=operation_mode == OPERATION_MODE_DEVELOPMENT,
        legacy_race_control_events=bool(
            entry.data.get(CONF_LEGACY_RACE_CONTROL_EVENTS, False)
        ),
    )
    sensor_event_plan = build_feature_plan(
        sensor_demand,
        live_enabled=enable_rc,
        development_mode=operation_mode == OPERATION_MODE_DEVELOPMENT,
        legacy_race_control_events=bool(
            entry.data.get(CONF_LEGACY_RACE_CONTROL_EVENTS, False)
        ),
    )
    static_sources = {
        "race_coordinator": race_coordinator,
        "next_race_history_coordinator": next_race_history_coordinator,
        "race_weather_coordinator": race_weather_coordinator,
        "driver_coordinator": driver_coordinator,
        "constructor_coordinator": constructor_coordinator,
        "last_race_coordinator": last_race_coordinator,
        "season_results_coordinator": season_results_coordinator,
        "sprint_results_coordinator": sprint_results_coordinator,
        "qualifying_results_coordinator": qualifying_results_coordinator,
        "lap_position_progression_coordinator": lap_position_progression_coordinator,
        "fia_documents_coordinator": fia_documents_coordinator,
    }
    card_data_sources = CardDataSources(
        hass, static_sources, sensor_sources, config_entry=entry
    )
    transaction.track(card_data_sources)

    if not feature_plan.live_required:
        track_map_store = TrackMapStore(
            entry.entry_id,
            annotation_records=await hass.async_add_executor_job(
                load_annotation_catalog
            ),
        )
        transaction.track(track_map_store)
        dormant_live_bus = None
        dormant_live_state = None
        track_map_replay_adapter = None
        static_auth_status = evaluate_f1tv_auth_header(
            entry.data.get(CONF_LIVE_TIMING_AUTH_HEADER, "")
            if is_auth_feature_enabled()
            else ""
        )
        if enable_rc:
            dormant_live_state = LiveAvailabilityTracker()
            if operation_mode == OPERATION_MODE_DEVELOPMENT:
                dormant_live_state.set_state(True, "replay-mode")
            dormant_live_bus = LiveBus(
                hass,
                async_get_clientsession(hass),
                transport_factory=transport_factory,
                auth_header=(
                    static_auth_status.header
                    if operation_mode == OPERATION_MODE_LIVE
                    and is_auth_transport_enabled()
                    and static_auth_status.status not in AUTH_REPAIR_STATUSES
                    else ""
                ),
                requested_streams=(),
                provider_registry=provider_registry,
            )
            track_map_replay_adapter = TrackMapReplayAdapter(
                track_map_store,
                dormant_live_bus,
                hass=hass,
                position_source_resolver=lambda: (
                    TRACK_MAP_SOURCE_REPLAY
                    if operation_mode == OPERATION_MODE_DEVELOPMENT
                    else TRACK_MAP_SOURCE_LIVE
                ),
            )
            transaction.track(dormant_live_bus, track_map_replay_adapter)
        static_entry_data: dict[str, Any] = {
            "card_data_sources": card_data_sources,
            "http_session": http_session,
            "user_agent": ua_string,
            "jolpica_client": jolpica_client,
            "http_persistent_cache": persisted,
            "http_cache": http_cache,
            "http_inflight": http_inflight,
            "http_persist": persisted_map,
            "history_service": history_service,
            "race_coordinator": race_coordinator,
            "next_race_history_coordinator": next_race_history_coordinator,
            "race_weather_coordinator": race_weather_coordinator,
            "driver_coordinator": driver_coordinator,
            "constructor_coordinator": constructor_coordinator,
            "last_race_coordinator": last_race_coordinator,
            "season_results_coordinator": season_results_coordinator,
            "sprint_results_coordinator": sprint_results_coordinator,
            "qualifying_results_coordinator": qualifying_results_coordinator,
            "lap_position_progression_coordinator": (
                lap_position_progression_coordinator
            ),
            "fia_documents_coordinator": fia_documents_coordinator,
            "track_map_store": track_map_store,
            "track_map_replay_adapter": track_map_replay_adapter,
            "live_bus": dormant_live_bus,
            "live_state": dormant_live_state,
            "signalr_stream_capabilities": {
                "public_live_streams": frozenset(PUBLIC_LIVE_STREAMS),
                "auth_gated_live_streams": frozenset(AUTH_GATED_LIVE_STREAMS),
                "replay_only_streams": frozenset(REPLAY_ONLY_STREAMS),
                "auth_enabled": bool(
                    dormant_live_bus is not None and dormant_live_bus.auth_enabled
                ),
                "requested_streams": frozenset(),
                "active_live_streams": frozenset(),
                "stream_reasons": {},
            },
            AUTH_RUNTIME_STATUS: static_auth_status,
            "operation_mode": operation_mode,
            "replay_file": replay_source,
            "activity_filter_unsub": None,
            "no_spoiler_unsub": None,
        }
        hass.data.setdefault(DOMAIN, {})[entry.entry_id] = static_entry_data
        entry.runtime_data = F1RuntimeData(
            static=StaticRuntime(
                coordinators={
                    key: value
                    for key, value in static_entry_data.items()
                    if key.endswith("_coordinator") and value is not None
                }
            ),
            live=(
                LiveRuntime(
                    bus=dormant_live_bus,
                    availability=dormant_live_state,
                )
                if dormant_live_bus is not None
                else None
            ),
            replay=None,
            track_map=TrackMapRuntimeData(track_map_store=track_map_store),
            cache=CacheRuntime(
                persistent=persisted,
                memory=http_cache,
                inflight=http_inflight,
                persisted=persisted_map,
            ),
            providers=ProviderRuntime(registry=provider_registry),
            history=HistoryRuntime(service=history_service),
            capabilities=CapabilityState(
                requested_features=feature_plan.requested_features,
                requested_streams=frozenset(),
                active_streams=frozenset(),
                stream_reasons={},
            ),
            legacy=static_entry_data,
        )
        await _async_setup_race_summary(hass, entry, static_entry_data, sensor_demand)
        card_data_store = CardDataStore(hass, entry, static_entry_data)
        static_entry_data["card_data_store"] = card_data_store
        entry.runtime_data.card_data = card_data_store
        transaction.track(card_data_store)
        await card_data_store.async_start()
        if lap_position_progression_coordinator is not None:
            async_register_lap_position_websocket(hass)
        async_register_history_websocket(hass)
        async_register_analysis_websocket(hass)
        async_register_minisector_websocket(hass)
        async_register_track_map_websocket(hass)
        async_register_entity_map_websocket(hass)
        no_spoiler_mgr: NoSpoilerModeManager | None = hass.data.get(DOMAIN, {}).get(
            _NO_SPOILER_MANAGER_KEY
        )
        if no_spoiler_mgr is not None:
            blocked_refresh = tuple(
                coordinator
                for coordinator in (
                    driver_coordinator,
                    constructor_coordinator,
                    last_race_coordinator,
                    season_results_coordinator,
                    sprint_results_coordinator,
                    qualifying_results_coordinator,
                    lap_position_progression_coordinator,
                    fia_documents_coordinator,
                )
                if coordinator is not None
            )

            def _on_static_no_spoiler_changed(active: bool) -> None:
                if active:
                    return
                for coordinator in blocked_refresh:
                    if not card_data_sources.is_needed(coordinator):
                        continue
                    hass.async_create_task(coordinator.async_request_refresh())

            static_entry_data["no_spoiler_unsub"] = no_spoiler_mgr.add_listener(
                _on_static_no_spoiler_changed
            )
        await async_reconcile_live_data_card_frontend(hass)
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
        if track_map_replay_adapter is not None:
            track_map_replay_adapter.start()
        entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
        entry.async_on_unload(track_sensor_demand(hass, entry))
        transaction.commit()
        hass.bus.async_fire(
            "f1_sensor_data_configuration", {"entry_id": entry.entry_id}
        )
        return True

    year = dt_util.utcnow().year
    session_coordinator = LiveSessionCoordinator(hass, year, config_entry=entry)
    transaction.track(session_coordinator)
    configured_delay = int(settings.get("live_delay_seconds", 0) or 0)
    delay_controller = LiveDelayController(hass, entry.entry_id)
    transaction.track(delay_controller)
    live_delay = await delay_controller.async_initialize(configured_delay)
    reference_controller = LiveDelayReferenceController(hass, entry.entry_id)
    transaction.track(reference_controller)
    await reference_controller.async_initialize(
        settings.get(CONF_LIVE_DELAY_REFERENCE, DEFAULT_LIVE_DELAY_REFERENCE)
    )
    replay_start_reference_controller = ReplayStartReferenceController(
        hass, entry.entry_id
    )
    transaction.track(replay_start_reference_controller)
    await replay_start_reference_controller.async_initialize(
        settings.get(CONF_REPLAY_START_REFERENCE, DEFAULT_REPLAY_START_REFERENCE)
    )
    track_status_coordinator = None
    session_status_coordinator = None
    session_info_coordinator = None
    session_clock_coordinator = None
    weather_data_coordinator = None
    lap_count_coordinator = None
    race_control_coordinator = None
    session_rain_risk_coordinator = None
    incident_coordinator = None
    race_control_log_store = None
    live_mode_coordinator = None
    top_three_coordinator = None
    starting_grid_coordinator = None
    track_map_store = TrackMapStore(
        entry.entry_id,
        annotation_records=await hass.async_add_executor_job(load_annotation_catalog),
    )
    transaction.track(track_map_store)
    hass.data[LATEST_TRACK_STATUS] = None
    # Create shared LiveBus (single SignalR connection). Live mode defers start to supervisor.
    session = async_get_clientsession(hass)
    auth_feature_enabled = is_auth_feature_enabled()
    live_timing_auth_status = evaluate_f1tv_auth_header(
        entry.data.get(CONF_LIVE_TIMING_AUTH_HEADER, "") if auth_feature_enabled else ""
    )
    archive_auth_header = (
        live_timing_auth_status.header
        if live_timing_auth_status.status not in AUTH_REPAIR_STATUSES
        else ""
    )
    archive_client = F1ArchiveClient(session, archive_auth_header)
    set_archive_client = getattr(session_coordinator, "set_archive_client", None)
    if callable(set_archive_client):
        set_archive_client(archive_client)
    else:
        session_coordinator._archive_client = archive_client  # noqa: SLF001
    live_timing_auth_header = archive_auth_header
    auth_transport_enabled = is_auth_transport_enabled()
    auth_can_be_used = (
        operation_mode == OPERATION_MODE_LIVE
        and auth_transport_enabled
        and bool(feature_plan.auth_streams)
        and live_timing_auth_status.status not in AUTH_REPAIR_STATUSES
    )
    if not auth_can_be_used:
        live_timing_auth_header = ""
    else:
        live_timing_auth_status = evaluate_f1tv_auth_header(
            live_timing_auth_header,
            used_for_live_timing=True,
        )

    def _handle_live_timing_auth_failed() -> None:
        entry_data = hass.data.get(DOMAIN, {}).get(entry.entry_id)
        if isinstance(entry_data, dict):
            current_auth_status = entry_data.get(AUTH_RUNTIME_STATUS)
            if current_auth_status is None:
                current_auth_status = live_timing_auth_status
            rejected_status = rejected_f1tv_auth_status(current_auth_status)
            async_set_runtime_f1tv_auth_status(hass, entry.entry_id, rejected_status)
            async_update_f1tv_auth_repair_issue(hass, entry, rejected_status)
            capabilities = entry_data.get("signalr_stream_capabilities")
            if isinstance(capabilities, dict):
                capabilities["auth_enabled"] = False
                capabilities["active_live_streams"] = frozenset(
                    build_live_subscribe_streams(
                        include_auth_gated=False,
                        requested_streams=feature_plan.requested_streams,
                    )
                )
            formation_tracker = entry_data.get("formation_start_tracker")
            if formation_tracker is not None and hasattr(formation_tracker, "reset"):
                with suppress(Exception):
                    formation_tracker.reset(status="unavailable")
            live_state = entry_data.get("live_state")
            if live_state is not None:
                for coordinator_key in (
                    "championship_prediction_coordinator",
                    "team_radio_coordinator",
                    "pitstop_coordinator",
                ):
                    coordinator = entry_data.get(coordinator_key)
                    if coordinator is not None and hasattr(
                        coordinator, "_handle_live_state"
                    ):
                        with suppress(Exception):
                            coordinator._handle_live_state(  # noqa: SLF001
                                bool(getattr(live_state, "is_live", False)),
                                getattr(live_state, "reason", None),
                            )

    archive_client.set_auth_failed_callback(_handle_live_timing_auth_failed)

    live_bus = LiveBus(
        hass,
        session,
        transport_factory=transport_factory,
        auth_header=live_timing_auth_header,
        auth_failed_callback=(
            _handle_live_timing_auth_failed if live_timing_auth_header else None
        ),
        requested_streams=feature_plan.requested_streams,
        provider_registry=provider_registry,
    )
    transaction.track(live_bus)
    live_supervisor: LiveSessionSupervisor | None = None
    event_tracker_source: EventTrackerScheduleSource | None = None
    live_state: LiveAvailabilityTracker
    if operation_mode == OPERATION_MODE_LIVE:
        event_tracker_source = EventTrackerScheduleSource(session)
        live_supervisor = LiveSessionSupervisor(
            hass,
            session_coordinator,
            live_bus,
            http_session=session,
            archive_client=archive_client,
            delay_controller=delay_controller,
            fallback_source=event_tracker_source,
        )
        transaction.track(live_supervisor)
        live_state = live_supervisor.availability
    else:
        live_state = LiveAvailabilityTracker()
        live_state.set_state(True, "replay-mode")

    def _formation_start_stream_active() -> bool:
        if operation_mode == OPERATION_MODE_DEVELOPMENT:
            return True
        if not bool(getattr(live_state, "is_live", False)):
            return False
        reason = getattr(live_state, "reason", None)
        if _is_replay_delay_reason(reason):
            return True
        capabilities = (
            hass.data.get(DOMAIN, {})
            .get(entry.entry_id, {})
            .get("signalr_stream_capabilities")
        )
        if isinstance(capabilities, dict):
            auth_gated_streams = capabilities.get("auth_gated_live_streams")
            return bool(
                capabilities.get("auth_enabled")
                and isinstance(auth_gated_streams, (set, frozenset, tuple, list))
                and "CarData.z" in auth_gated_streams
            )
        return bool(live_bus.auth_enabled and "CarData.z" in AUTH_GATED_LIVE_STREAMS)

    formation_tracker = FormationStartTracker(
        hass,
        bus=live_bus,
        http_session=session,
        archive_client=archive_client,
        availability_guard=_formation_start_stream_active,
        live_state=live_state,
    )
    transaction.track(formation_tracker)

    def _reload_entry():
        hass.async_create_task(hass.config_entries.async_reload(entry.entry_id))

    # Create replay controller for historical session playback
    replay_controller = ReplayController(
        hass,
        entry.entry_id,
        http_session,
        live_bus,
        live_state=live_state,
        start_reference_controller=replay_start_reference_controller,
        formation_tracker=formation_tracker,
        on_replay_ended=live_supervisor.wake if live_supervisor else None,
        archive_client=archive_client,
        requested_streams=(
            feature_plan.requested_streams | LAP_ANALYSIS_STREAMS | {"Position.z"}
        ),
    )
    transaction.track(replay_controller)
    await replay_controller.async_initialize()

    def _observation_replay_session_id() -> str | None:
        return replay_controller.active_session_id

    def _lap_analysis_provider() -> str:
        replay_active = replay_controller.replay_active
        return "replay" if replay_active else "f1_live"

    live_bus.configure_observations(
        entry.entry_id,
        delay_controller,
        _observation_replay_session_id,
        source_provider=lambda: (
            "replay"
            if operation_mode == OPERATION_MODE_DEVELOPMENT
            or _lap_analysis_provider() == "replay"
            else "live"
        ),
        transport_ready=lambda: (
            not replay_controller.replay_active
            or replay_controller.transport is not None
        ),
    )

    def _lap_analysis_session_type() -> str | None:
        data = getattr(session_coordinator, "data", None)
        if not isinstance(data, dict):
            return None
        for key in ("session_type", "type", "session_name", "name"):
            value = data.get(key)
            if value:
                return str(value)
        return None

    analysis_bus = _DelayedAnalysisBus(
        hass, live_bus, live_delay, delay_controller, live_state
    )
    transaction.track(analysis_bus)
    lap_analysis_store = LapAnalysisStore(
        analysis_bus,
        source_provider=_lap_analysis_provider,
        session_type=_lap_analysis_session_type,
    )
    transaction.track(lap_analysis_store)
    phase4_analysis_store = Phase4AnalysisStore(
        analysis_bus,
        lap_analysis_store,
        source_provider=_lap_analysis_provider,
    )
    replay_telemetry_service = ReplayTelemetryService(
        hass,
        http_session,
        getattr(replay_controller, "session_manager", None),
        archive_client=archive_client,
    )
    transaction.track(phase4_analysis_store, replay_telemetry_service)

    calibration_manager = LiveDelayCalibrationManager(
        hass,
        delay_controller,
        bus=live_bus,
        timeout_seconds=120,
        reload_callback=_reload_entry,
        reference_controller=reference_controller,
        formation_tracker=formation_tracker,
        replay_controller=replay_controller,
    )
    transaction.track(calibration_manager)

    if feature_plan.needs("starting_grid"):
        starting_grid_coordinator = StartingGridCoordinator(
            hass,
            session_coordinator,
            bus=live_bus,
            session=http_session,
            archive_client=archive_client,
            user_agent=ua_string,
            cache=http_cache,
            inflight=http_inflight,
            persist_map=persisted_map,
            persist_save=persisted.schedule_save,
            config_entry=entry,
            live_state=live_state,
        )

    if feature_plan.needs("track_status"):
        track_status_coordinator = TrackStatusCoordinator(
            hass,
            session_coordinator,
            live_delay,
            bus=live_bus,
            config_entry=entry,
            delay_controller=delay_controller,
            live_state=live_state,
        )
    if feature_plan.needs("session_status"):
        session_status_coordinator = SessionStatusCoordinator(
            hass,
            session_coordinator,
            live_delay,
            bus=live_bus,
            config_entry=entry,
            delay_controller=delay_controller,
            live_state=live_state,
            live_supervisor=live_supervisor,
        )
    if feature_plan.needs("session_info"):
        session_info_coordinator = SessionInfoCoordinator(
            hass,
            session_coordinator,
            live_delay,
            bus=live_bus,
            config_entry=entry,
            delay_controller=delay_controller,
            live_state=live_state,
        )
    if feature_plan.needs("race_control"):
        if session_info_coordinator is None or session_status_coordinator is None:
            raise RuntimeError("Race control dependencies are incomplete")
        race_control_log_store = RaceControlLogStore(
            hass,
            entry.entry_id,
            session_info_coordinator=session_info_coordinator,
            session_status_coordinator=session_status_coordinator,
        )
        transaction.track(race_control_log_store)
        await race_control_log_store.async_initialize()
        race_control_coordinator = RaceControlCoordinator(
            hass,
            session_coordinator,
            live_delay,
            bus=live_bus,
            config_entry=entry,
            delay_controller=delay_controller,
            live_state=live_state,
            log_store=race_control_log_store,
            publish_events=sensor_event_plan.needs("race_control"),
            publish_card_data=True,
        )
    if feature_plan.needs("weather_data"):
        weather_data_coordinator = WeatherDataCoordinator(
            hass,
            session_coordinator,
            live_delay,
            bus=live_bus,
            config_entry=entry,
            delay_controller=delay_controller,
            live_state=live_state,
        )
    if feature_plan.needs("session_rain_risk"):
        session_rain_risk_coordinator = SessionRainRiskCoordinator(
            hass,
            config_entry=entry,
            bus=analysis_bus,
            session_info=session_info_coordinator,
            session_status=session_status_coordinator,
            live_state=live_state,
            delay_controller=delay_controller,
        )
        transaction.track(session_rain_risk_coordinator)
        await session_rain_risk_coordinator.async_initialize()
    if feature_plan.needs("lap_count"):
        lap_count_coordinator = LapCountCoordinator(
            hass,
            session_coordinator,
            live_delay,
            bus=live_bus,
            config_entry=entry,
            delay_controller=delay_controller,
            live_state=live_state,
        )
    if feature_plan.needs("incident"):
        incident_coordinator = IncidentCoordinator(
            hass,
            session_coordinator,
            live_delay,
            bus=live_bus,
            config_entry=entry,
            delay_controller=delay_controller,
            live_state=live_state,
            track_map_store=track_map_store,
        )
    if feature_plan.needs("live_mode"):
        if session_status_coordinator is None:
            raise RuntimeError("Live mode dependencies are incomplete")
        live_mode_coordinator = LiveModeCoordinator(
            hass,
            analysis_bus,
            delay_controller=delay_controller,
            session_status_coordinator=session_status_coordinator,
            config_entry=entry,
            live_state=live_state,
        )

    transaction.track(
        starting_grid_coordinator,
        track_status_coordinator,
        session_status_coordinator,
        session_info_coordinator,
        race_control_coordinator,
        weather_data_coordinator,
        lap_count_coordinator,
        incident_coordinator,
        race_control_log_store,
        live_mode_coordinator,
    )

    await session_coordinator.async_config_entry_first_refresh()
    if starting_grid_coordinator:
        await starting_grid_coordinator.async_config_entry_first_refresh()
    if track_status_coordinator:
        await track_status_coordinator.async_config_entry_first_refresh()
    if session_status_coordinator:
        await session_status_coordinator.async_config_entry_first_refresh()
    if session_info_coordinator:
        await session_info_coordinator.async_config_entry_first_refresh()
    if race_control_coordinator:
        await race_control_coordinator.async_config_entry_first_refresh()
    if live_mode_coordinator:
        await live_mode_coordinator.async_config_entry_first_refresh()
    if weather_data_coordinator:
        await weather_data_coordinator.async_config_entry_first_refresh()
    if lap_count_coordinator:
        await lap_count_coordinator.async_config_entry_first_refresh()
    if incident_coordinator:
        await incident_coordinator.async_config_entry_first_refresh()

    # Create only the coordinators required by the declarative feature plan.
    if feature_plan.needs("session_clock"):
        session_clock_coordinator = SessionClockCoordinator(
            hass,
            session_coordinator,
            live_delay,
            bus=live_bus,
            config_entry=entry,
            delay_controller=delay_controller,
            live_state=live_state,
            live_supervisor=live_supervisor,
            replay_controller=replay_controller,
        )
        transaction.track(session_clock_coordinator)
        await session_clock_coordinator.async_config_entry_first_refresh()

    drivers_coordinator = None
    if feature_plan.needs("drivers"):
        drivers_coordinator = LiveDriversCoordinator(
            hass,
            session_coordinator,
            delay_seconds=live_delay,
            bus=live_bus,
            config_entry=entry,
            delay_controller=delay_controller,
            live_state=live_state,
            starting_grid=starting_grid_coordinator,
        )
        transaction.track(drivers_coordinator)
        await drivers_coordinator.async_config_entry_first_refresh()

    favorite_driver_controller = None
    if (
        drivers_coordinator is not None
        and "favorite_driver" in feature_plan.active_live_features
    ):
        favorite_driver_controller = FavoriteDriverController(
            hass,
            entry.entry_id,
            drivers_coordinator,
        )
        await favorite_driver_controller.async_load()
        favorite_driver_controller.start()
        transaction.track(favorite_driver_controller)

    if feature_plan.needs("top_three"):
        top_three_coordinator = TopThreeCoordinator(
            hass,
            session_coordinator,
            live_delay,
            bus=live_bus,
            config_entry=entry,
            delay_controller=delay_controller,
            live_state=live_state,
        )
        transaction.track(top_three_coordinator)
        await top_three_coordinator.async_config_entry_first_refresh()

    team_radio_coordinator = None
    team_radio_transcription_manager = None
    if feature_plan.needs("team_radio"):
        team_radio_coordinator = TeamRadioCoordinator(
            hass,
            session_coordinator,
            live_delay,
            bus=live_bus,
            config_entry=entry,
            delay_controller=delay_controller,
            live_state=live_state,
        )
        transaction.track(team_radio_coordinator)
        await team_radio_coordinator.async_config_entry_first_refresh()

        def _team_radio_source_url(capture: dict[str, Any]) -> str | None:
            window = getattr(live_supervisor, "current_window", None)
            return resolve_team_radio_source_url(
                capture,
                session_path=getattr(window, "path", None),
                session_key=getattr(window, "session_key", None),
                session_info=getattr(session_info_coordinator, "data", None),
                year=session_coordinator.year,
            )

        team_radio_transcription_manager = TeamRadioTranscriptionManager(
            hass,
            team_radio_coordinator,
            archive_client=archive_client,
            source_url_resolver=_team_radio_source_url,
        )
        transaction.track(team_radio_transcription_manager)

    pitstop_coordinator = None
    if feature_plan.needs("pitstops"):
        pitstop_coordinator = PitStopCoordinator(
            hass,
            session_coordinator,
            live_delay,
            bus=live_bus,
            config_entry=entry,
            delay_controller=delay_controller,
            live_state=live_state,
            history_limit=10,
            drivers_coordinator=drivers_coordinator,
        )
        transaction.track(pitstop_coordinator)
        await pitstop_coordinator.async_config_entry_first_refresh()

    championship_prediction_coordinator = None
    if feature_plan.needs("championship_prediction"):
        championship_prediction_coordinator = ChampionshipPredictionCoordinator(
            hass,
            session_coordinator,
            live_delay,
            bus=live_bus,
            config_entry=entry,
            delay_controller=delay_controller,
            live_state=live_state,
        )
        transaction.track(championship_prediction_coordinator)
        await championship_prediction_coordinator.async_config_entry_first_refresh()

    def _track_map_position_source() -> str:
        if operation_mode == OPERATION_MODE_DEVELOPMENT:
            return TRACK_MAP_SOURCE_REPLAY
        reason = getattr(live_state, "reason", None)
        if _is_replay_delay_reason(reason) or _is_replay_only_active_reason(reason):
            return TRACK_MAP_SOURCE_REPLAY
        return TRACK_MAP_SOURCE_LIVE

    track_map_replay_adapter = TrackMapReplayAdapter(
        track_map_store,
        live_bus,
        hass=hass,
        replay_controller=replay_controller,
        position_source_resolver=_track_map_position_source,
        delay_controller=delay_controller,
    )
    transaction.track(track_map_replay_adapter)

    entry_data: dict[str, Any] = {
        "card_data_sources": card_data_sources,
        "http_session": http_session,
        "archive_client": archive_client,
        "user_agent": ua_string,
        "jolpica_client": jolpica_client,
        "http_persistent_cache": persisted,
        "http_cache": http_cache,
        "http_inflight": http_inflight,
        "http_persist": persisted_map,
        "race_coordinator": race_coordinator,
        "next_race_history_coordinator": next_race_history_coordinator,
        "race_weather_coordinator": race_weather_coordinator,
        "driver_coordinator": driver_coordinator,
        "constructor_coordinator": constructor_coordinator,
        "last_race_coordinator": last_race_coordinator,
        "season_results_coordinator": season_results_coordinator,
        "sprint_results_coordinator": sprint_results_coordinator,
        "qualifying_results_coordinator": qualifying_results_coordinator,
        "lap_position_progression_coordinator": lap_position_progression_coordinator,
        "session_coordinator": session_coordinator,
        "track_status_coordinator": track_status_coordinator,
        "session_status_coordinator": session_status_coordinator,
        "session_info_coordinator": session_info_coordinator,
        "session_clock_coordinator": session_clock_coordinator,
        "race_control_coordinator": race_control_coordinator,
        "session_rain_risk_coordinator": session_rain_risk_coordinator,
        "incident_coordinator": incident_coordinator,
        _RC_LOG_STORE_KEY: race_control_log_store,
        "live_mode_coordinator": live_mode_coordinator,
        "starting_grid_coordinator": starting_grid_coordinator,
        "weather_data_coordinator": weather_data_coordinator,
        "lap_count_coordinator": lap_count_coordinator,
        "top_three_coordinator": top_three_coordinator,
        "team_radio_coordinator": team_radio_coordinator,
        TRANSCRIPTION_MANAGER_KEY: team_radio_transcription_manager,
        "pitstop_coordinator": pitstop_coordinator,
        "championship_prediction_coordinator": championship_prediction_coordinator,
        "drivers_coordinator": drivers_coordinator,
        "favorite_driver_controller": favorite_driver_controller,
        "fia_documents_coordinator": fia_documents_coordinator,
        "track_map_store": track_map_store,
        "track_map_replay_adapter": track_map_replay_adapter,
        "live_bus": live_bus,
        "live_supervisor": live_supervisor,
        "live_schedule_fallback_source": event_tracker_source,
        "live_state": live_state,
        "signalr_stream_capabilities": {
            "public_live_streams": frozenset(PUBLIC_LIVE_STREAMS),
            "auth_gated_live_streams": frozenset(AUTH_GATED_LIVE_STREAMS),
            "replay_only_streams": frozenset(REPLAY_ONLY_STREAMS),
            "auth_enabled": live_bus.auth_enabled,
            "requested_streams": feature_plan.requested_streams,
            "active_live_streams": live_bus.active_streams,
            "stream_reasons": feature_plan.stream_reasons,
        },
        AUTH_RUNTIME_STATUS: live_timing_auth_status,
        AUTH_RUNTIME_STATUS_REFRESH_UNSUB: None,
        "operation_mode": operation_mode,
        "replay_file": replay_source,
        "live_delay_controller": delay_controller,
        "delay_reference_controller": reference_controller,
        "replay_start_reference_controller": replay_start_reference_controller,
        "calibration_manager": calibration_manager,
        "formation_start_tracker": formation_tracker,
        "replay_controller": replay_controller,
        "history_service": history_service,
        "analysis_bus": analysis_bus,
        "lap_analysis_store": lap_analysis_store,
        "phase4_analysis_store": phase4_analysis_store,
        "replay_telemetry_service": replay_telemetry_service,
        "replay_reset_callbacks": _build_replay_reset_callbacks(
            live_bus,
            track_status_coordinator,
            session_status_coordinator,
            session_info_coordinator,
            session_clock_coordinator,
            race_control_coordinator,
            session_rain_risk_coordinator,
            live_mode_coordinator,
            weather_data_coordinator,
            lap_count_coordinator,
            incident_coordinator,
            top_three_coordinator,
            team_radio_coordinator,
            pitstop_coordinator,
            championship_prediction_coordinator,
            drivers_coordinator,
            track_map_replay_adapter,
            analysis_bus,
            lap_analysis_store,
            phase4_analysis_store,
        ),
        "activity_filter_unsub": None,
        "no_spoiler_unsub": None,
    }
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = entry_data

    stream_capabilities = entry_data["signalr_stream_capabilities"]
    active_streams = frozenset(stream_capabilities["active_live_streams"])
    entry.runtime_data = F1RuntimeData(
        static=StaticRuntime(
            coordinators={
                key: value
                for key, value in entry_data.items()
                if key.endswith("_coordinator")
                and key
                in {
                    "race_coordinator",
                    "next_race_history_coordinator",
                    "race_weather_coordinator",
                    "driver_coordinator",
                    "constructor_coordinator",
                    "last_race_coordinator",
                    "season_results_coordinator",
                    "sprint_results_coordinator",
                    "qualifying_results_coordinator",
                    "lap_position_progression_coordinator",
                    "fia_documents_coordinator",
                }
            }
        ),
        live=LiveRuntime(
            bus=live_bus,
            availability=live_state,
            supervisor=live_supervisor,
            coordinators={
                key: value
                for key, value in entry_data.items()
                if key.endswith("_coordinator")
                and key
                not in {
                    "race_coordinator",
                    "next_race_history_coordinator",
                    "race_weather_coordinator",
                    "driver_coordinator",
                    "constructor_coordinator",
                    "last_race_coordinator",
                    "season_results_coordinator",
                    "sprint_results_coordinator",
                    "qualifying_results_coordinator",
                    "lap_position_progression_coordinator",
                    "fia_documents_coordinator",
                }
            },
        ),
        replay=ReplayRuntime(
            controller=replay_controller,
            track_map_adapter=track_map_replay_adapter,
        ),
        track_map=TrackMapRuntimeData(track_map_store=track_map_store),
        cache=CacheRuntime(
            persistent=persisted,
            memory=http_cache,
            inflight=http_inflight,
            persisted=persisted_map,
        ),
        providers=ProviderRuntime(registry=provider_registry),
        history=HistoryRuntime(
            service=history_service,
            lap_analysis=lap_analysis_store,
        ),
        capabilities=CapabilityState(
            requested_features=feature_plan.requested_features,
            requested_streams=feature_plan.requested_streams,
            active_streams=active_streams,
            stream_reasons=feature_plan.stream_reasons,
        ),
        legacy=entry_data,
        analysis=AnalysisRuntime(
            store=phase4_analysis_store,
            telemetry=replay_telemetry_service,
        ),
    )

    await _async_setup_race_summary(hass, entry, entry_data, sensor_demand)
    card_data_store = CardDataStore(hass, entry, entry_data)
    entry_data["card_data_store"] = card_data_store
    entry.runtime_data.card_data = card_data_store
    transaction.track(card_data_store)
    entry_data["replay_reset_callbacks"].insert(0, card_data_store.reset_for_replay)
    await card_data_store.async_start()
    if lap_position_progression_coordinator is not None:
        async_register_lap_position_websocket(hass)
    async_register_history_websocket(hass)
    async_register_analysis_websocket(hass)
    async_register_minisector_websocket(hass)
    async_register_track_map_websocket(hass)
    async_register_entity_map_websocket(hass)

    hass_data = hass.data.setdefault(DOMAIN, {}).get(entry.entry_id)
    if isinstance(hass_data, dict):
        async_update_f1tv_auth_repair_issue(hass, entry, live_timing_auth_status)
        async_schedule_f1tv_auth_status_refresh(hass, entry)

        # Register no-spoiler listener for catch-up on deactivation.
        no_spoiler_mgr: NoSpoilerModeManager | None = hass.data.get(DOMAIN, {}).get(
            _NO_SPOILER_MANAGER_KEY
        )
        if no_spoiler_mgr is not None:
            _blocked_jolpica = [
                coord
                for coord in (
                    driver_coordinator,
                    constructor_coordinator,
                    last_race_coordinator,
                    season_results_coordinator,
                    sprint_results_coordinator,
                    qualifying_results_coordinator,
                    lap_position_progression_coordinator,
                    fia_documents_coordinator,
                )
                if coord is not None
            ]
            _blocked_refresh = [
                *_blocked_jolpica,
                *(
                    [starting_grid_coordinator]
                    if starting_grid_coordinator is not None
                    else []
                ),
            ]

            def _on_no_spoiler_changed(active: bool) -> None:
                if active:
                    # Activated: wake supervisor so it drops any active connection.
                    _sup = hass_data.get("live_supervisor") if hass_data else None
                    if _sup is not None and callable(getattr(_sup, "wake", None)):
                        _sup.wake()
                    return
                # Deactivated: trigger catch-up for blocked spoiler-sensitive coordinators.
                for coord in _blocked_refresh:
                    if (
                        coord in static_sources.values()
                        and not card_data_sources.is_needed(coord)
                    ):
                        continue
                    hass.async_create_task(coord.async_request_refresh())
                # Wake supervisor so it re-evaluates session windows.
                _sup = hass_data.get("live_supervisor") if hass_data else None
                if _sup is not None and callable(getattr(_sup, "wake", None)):
                    _sup.wake()

            hass_data["no_spoiler_unsub"] = no_spoiler_mgr.add_listener(
                _on_no_spoiler_changed
            )

    await async_reconcile_live_data_card_frontend(hass)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    track_map_replay_adapter.start()
    if operation_mode == OPERATION_MODE_LIVE and live_supervisor is not None:
        await live_supervisor.async_start()
    else:
        await live_bus.start()
    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
    entry.async_on_unload(track_sensor_demand(hass, entry))
    transaction.commit()
    hass.bus.async_fire("f1_sensor_data_configuration", {"entry_id": entry.entry_id})
    return True


class WeatherDataCoordinator(DataUpdateCoordinator):
    """Coordinator for WeatherData updates using SignalR, mirrors Track/Session behavior."""

    def __init__(
        self,
        hass: HomeAssistant,
        session_coord: LiveSessionCoordinator,
        delay_seconds: int = 0,
        bus: LiveBus | None = None,
        config_entry: ConfigEntry | None = None,
        delay_controller: LiveDelayController | None = None,
        live_state: LiveAvailabilityTracker | None = None,
    ):
        super().__init__(
            hass,
            coordinator_logger("weather", suppress_manual=True),
            name="F1 Weather Data Coordinator",
            update_interval=None,
            config_entry=config_entry,
        )
        _init_signalr_state(
            self,
            hass,
            session_coord,
            delay_seconds,
            bus=bus,
            delay_controller=delay_controller,
            live_state=live_state,
        )
        self.delivery_revision = 0
        self._session_info_unsub = None
        self._live_session_key = None

    async def async_close(self, *_):
        self._unsub = _call_unsub(self._unsub)
        self._session_info_unsub = _call_unsub(self._session_info_unsub)
        self._deliver_handle = _cancel_handle(self._deliver_handle)
        self._delay_listener = _call_unsub(self._delay_listener)
        self._live_state_unsub = _call_unsub(self._live_state_unsub)
        _close_delayed_ingest_state(self)

    async def _async_update_data(self):
        return self._last_message

    def _on_sessioninfo(self, payload: dict) -> None:
        session_key = _stream_session_key(payload)
        if session_key is None or session_key == self._live_session_key:
            return
        changed = self._live_session_key is not None
        self._live_session_key = session_key
        if changed:
            self._last_message = None
            self.data_list = []
            self.async_set_updated_data(None)

    def _on_bus_message(self, msg: dict) -> None:
        if not isinstance(msg, dict):
            return
        # Skip duplicate snapshots without timestamp to avoid heartbeat churn
        if self._should_skip_duplicate(msg):
            return
        self._deliver(msg)

    @staticmethod
    def _has_timestamp(d: dict) -> bool:
        try:
            return any(k in d for k in ("Utc", "utc", "processedAt", "timestamp"))
        except Exception:
            return False

    def _should_skip_duplicate(self, msg: dict) -> bool:
        """Return True if msg is duplicate of last and has no timestamp.

        Compares core weather fields to avoid treating heartbeat-returned snapshots
        as fresh data.
        """
        if not isinstance(msg, dict):
            return False
        if self._has_timestamp(msg):
            return False
        last = self._last_message if isinstance(self._last_message, dict) else None
        if not last:
            return False
        keys = (
            "AirTemp",
            "TrackTemp",
            "Humidity",
            "Pressure",
            "Rainfall",
            "WindDirection",
            "WindSpeed",
        )
        try:
            for k in keys:
                if str(last.get(k)) != str(msg.get(k)):
                    return False
            return True
        except Exception:
            return False

    @staticmethod
    def _parse_message(data):
        if not isinstance(data, dict):
            return None
        messages = data.get("M")
        if isinstance(messages, list):
            for update in messages:
                args = update.get("A", [])
                if len(args) >= 2 and args[0] == "WeatherData":
                    return args[1]
        result = data.get("R")
        if isinstance(result, dict) and "WeatherData" in result:
            return result.get("WeatherData")
        return None

    def _deliver(self, msg: dict) -> None:
        if _is_no_spoiler_blocked(self):
            return
        self.available = True
        self._last_message = msg
        self.data_list = [msg]
        self.delivery_revision += 1
        self.async_set_updated_data(msg)
        if _LOGGER.isEnabledFor(logging.DEBUG):
            with suppress(Exception):
                keys = list((msg or {}).keys())[:6]
                _LOGGER.debug(
                    "WeatherData delivered at %s keys=%s",
                    dt_util.utcnow().isoformat(timespec="seconds"),
                    keys,
                )

    async def async_config_entry_first_refresh(self):
        await super().async_config_entry_first_refresh()
        # Subscribe to shared live bus
        try:
            bus = self._bus or self.hass.data.get(DOMAIN, {}).get("live_bus")
            self._session_info_unsub = bus.subscribe(
                "SessionInfo", _wrap_delayed_handler(self, self._on_sessioninfo)
            )
        except Exception:
            self._session_info_unsub = None
        try:
            self._unsub = (
                self._bus or self.hass.data.get(DOMAIN, {}).get("live_bus")
            ).subscribe(
                "WeatherData", _wrap_delayed_handler(self, self._on_bus_message)
            )  # type: ignore[attr-defined]
        except Exception:
            self._unsub = None

    def set_delay(self, seconds: int) -> None:
        _apply_delay_with_queue(self, seconds)

    def _handle_live_state(self, is_live: bool, reason: str | None) -> None:
        # Ignore initial attach callback so we don't mark entities unavailable
        # before the LiveSessionSupervisor has decided whether to arm a window.
        if reason == "init":
            return
        self._replay_mode = _is_replay_delay_reason(reason)
        if self._replay_mode:
            _clear_delayed_ingest_state(self)
        if _is_no_spoiler_live_state(reason):
            _clear_delayed_ingest_state(self)
            return
        self.available = is_live
        if not is_live:
            _clear_delayed_ingest_state(self)
            self._live_session_key = None
            self._last_message = None
            self.data_list = []
            # Notify entities to clear their state
            self.async_set_updated_data(self._last_message)


class RaceControlCoordinator(DataUpdateCoordinator):
    """Coordinator for RaceControlMessages that publishes HA events for new items.

    - Mirrors logging/delay patterns from Track/Session coordinators
    - Publishes Home Assistant events only for new Race Control items (avoids replay on startup)
    """

    def __init__(
        self,
        hass: HomeAssistant,
        session_coord: LiveSessionCoordinator,
        delay_seconds: int = 0,
        bus: LiveBus | None = None,
        config_entry: ConfigEntry | None = None,
        delay_controller: LiveDelayController | None = None,
        live_state: LiveAvailabilityTracker | None = None,
        log_store: RaceControlLogStore | None = None,
        publish_events: bool = True,
        publish_card_data: bool = False,
    ):
        super().__init__(
            hass,
            coordinator_logger("race_control", suppress_manual=True),
            name="F1 Race Control Coordinator",
            update_interval=None,
            config_entry=config_entry,
        )
        self._session = async_get_clientsession(hass)
        self._session_coord = session_coord
        self.available = False
        self._last_message = None
        self.data_list: list[dict] = []
        self._deliver_handles: list[asyncio.Handle] = []
        self._bus = bus
        self._unsub: Callable[[], None] | None = None
        self._session_info_unsub: Callable[[], None] | None = None
        self._live_session_key: str | None = None
        self._delivered_session_key: str | None = None
        self.history_generation = 0
        self._delay_listener: Callable[[], None] | None = None
        self._delay = max(0, int(delay_seconds or 0))
        self._replay_mode = False
        if delay_controller is not None:
            self._delay_listener = delay_controller.add_listener(self.set_delay)
        # For duplicate filtering and startup replay suppression
        self._seen_ids_set: set[str] = set()
        self._seen_ids_order = deque(maxlen=1024)
        self._startup_cutoff: datetime | None = None
        self._dev_mode = (
            bool(config_entry)
            and entry_value(
                config_entry,
                CONF_OPERATION_MODE,
                DEFAULT_OPERATION_MODE,
            )
            == OPERATION_MODE_DEVELOPMENT
        )
        self._log_store = log_store
        self._publish_events = publish_events
        self._publish_card_data = publish_card_data
        self._live_state_unsub: Callable[[], None] | None = None
        if live_state is not None:
            self._live_state_unsub = live_state.add_listener(self._handle_live_state)

    async def async_close(self, *_):
        self._session_info_unsub = _call_unsub(self._session_info_unsub)
        if self._unsub:
            with suppress(Exception):
                self._unsub()
            self._unsub = None
        if self._deliver_handles:
            for handle in list(self._deliver_handles):
                with suppress(Exception):
                    handle.cancel()
            self._deliver_handles.clear()
        if self._delay_listener:
            with suppress(Exception):
                self._delay_listener()
            self._delay_listener = None
        if self._live_state_unsub:
            with suppress(Exception):
                self._live_state_unsub()
            self._live_state_unsub = None
        _close_delayed_ingest_state(self)

    async def _async_update_data(self):
        return self._last_message

    @property
    def session_key(self) -> str | None:
        """Return the session identity at the delayed delivery boundary."""
        return self._delivered_session_key

    def _apply_sessioninfo(self, session_key: str, changed: bool) -> None:
        self._delivered_session_key = session_key
        if changed:
            self.reset_history()

    def reset_history(self) -> None:
        """Retire the previous session or replay position before rebuilding."""
        self.history_generation += 1
        self._last_message = None
        self.data_list = []
        self.async_set_updated_data(None)

    def _on_sessioninfo(self, payload: dict) -> None:
        session_key = _stream_session_key(payload)
        if session_key is None or session_key == self._live_session_key:
            return
        changed = self._live_session_key is not None
        self._live_session_key = session_key
        if changed:
            # Dedupe receives raw messages before the delayed context changes.
            self._seen_ids_set.clear()
            self._seen_ids_order.clear()
        callback = partial(self._apply_sessioninfo, session_key, changed)
        delay = 0 if self._replay_mode else self._delay
        handle = (
            self.hass.loop.call_later(delay, callback)
            if delay > 0
            else self.hass.loop.call_soon(callback)
        )
        self._deliver_handles.append(handle)

    @staticmethod
    def _parse_message(data):
        if not isinstance(data, dict):
            return None
        # Live feed entries
        messages = data.get("M")
        if isinstance(messages, list):
            for update in messages:
                args = update.get("A", [])
                if len(args) >= 2 and args[0] == "RaceControlMessages":
                    return args[1]
        # RPC response
        result = data.get("R")
        if isinstance(result, dict) and "RaceControlMessages" in result:
            return result.get("RaceControlMessages")
        return None

    @staticmethod
    def _extract_items(msg) -> list[dict]:
        # RaceControl feed can be a list of entries or a dict with list under key
        if isinstance(msg, list):
            return [m for m in msg if isinstance(m, dict) and m]
        if isinstance(msg, dict):
            # Some payloads contain { "Messages": [ ... ] }
            messages = msg.get("Messages")
            if isinstance(messages, list):
                return [m for m in messages if isinstance(m, dict) and m]
            # Some payloads contain { "Messages": { "1": {...}, "2": {...}, ... } }
            if isinstance(messages, dict):
                try:
                    keys = [
                        key
                        for key, value in messages.items()
                        if isinstance(value, dict) and value
                    ]
                    # Replay checkpoints also use timestamps or source IDs. Keep
                    # their insertion order, including mixed timestamp/index maps.
                    if all(str(key).isdigit() for key in keys):
                        keys.sort(key=lambda key: int(key))
                    result: list[dict] = []
                    for key in keys:
                        item = dict(messages[key])
                        # Provide the existing numeric source ID when available.
                        if str(key).isdigit():
                            item.setdefault("id", int(key))
                        result.append(item)
                    return result
                except Exception:  # noqa: BLE001
                    _LOGGER.debug(
                        "RaceControlMessages: failed to normalize Messages dict",
                        exc_info=True,
                    )
                    return []
            if "Messages" in msg:
                return []
            # Or a single message
            return [msg] if msg else []
        return []

    @staticmethod
    def _message_id(item: dict) -> str:
        return _race_control_message_id(item)

    def _on_bus_message(self, msg: dict) -> None:
        if not isinstance(msg, (dict, list)):
            return
        items = self._extract_items(msg)
        if not items:
            return
        for item in items:
            # Startup cutoff: ignore historical within 30s before now
            with suppress(Exception):
                ts_raw = (
                    item.get("Utc")
                    or item.get("utc")
                    or item.get("processedAt")
                    or item.get("timestamp")
                )
                if ts_raw:
                    ts = datetime.fromisoformat(str(ts_raw).replace("Z", "+00:00"))
                    if ts.tzinfo is None:
                        ts = ts.replace(tzinfo=UTC)
                    if self._startup_cutoff and ts < self._startup_cutoff:
                        continue
            ident = self._message_id(item)
            if ident in self._seen_ids_set:
                continue
            # Evict if needed then add
            if len(self._seen_ids_order) == self._seen_ids_order.maxlen:
                with suppress(Exception):
                    old = self._seen_ids_order.popleft()
                    self._seen_ids_set.discard(old)
            self._seen_ids_order.append(ident)
            self._seen_ids_set.add(ident)
            # Schedule/coalesce delivery
            self._schedule_deliver(item)

    def _schedule_deliver(self, item: dict) -> None:
        handle: asyncio.Handle | None = None

        def _callback(m=item):
            nonlocal handle
            try:
                self._deliver(m)
            finally:
                if handle:
                    with suppress(ValueError):
                        self._deliver_handles.remove(handle)
                    handle = None

        loop = self.hass.loop
        delay = 0 if self._replay_mode else self._delay
        if delay > 0:
            handle = loop.call_later(delay, _callback)
        else:
            handle = loop.call_soon(_callback)
        self._deliver_handles.append(handle)

    def set_delay(self, seconds: int) -> None:
        _apply_delay_handles_only(self, seconds, self._deliver_handles)

    def _handle_live_state(self, is_live: bool, reason: str | None) -> None:
        if reason == "init":
            return
        self._replay_mode = _is_replay_delay_reason(reason)
        if self._replay_mode and self._deliver_handles:
            for handle in list(self._deliver_handles):
                with suppress(Exception):
                    handle.cancel()
            self._deliver_handles.clear()
        if _is_no_spoiler_live_state(reason):
            for handle in list(self._deliver_handles):
                with suppress(Exception):
                    handle.cancel()
            self._deliver_handles.clear()
            return
        self.available = is_live
        if not is_live:
            self._live_session_key = None
            self._delivered_session_key = None
            self._seen_ids_set.clear()
            self._seen_ids_order.clear()
            self._last_message = None
            self.data_list = []
            if self._log_store is not None:
                self._log_store.clear_for_source_stop(reason=reason)
            # Notify entities to clear their state
            self.async_set_updated_data(self._last_message)
        # In replay mode, disable the startup cutoff so historical messages are accepted
        if is_live and reason == "replay":
            self._startup_cutoff = None
            self._seen_ids_set.clear()
            self._seen_ids_order.clear()
            _LOGGER.debug("RaceControl: disabled startup cutoff for replay mode")

    def _deliver(self, item: dict) -> None:
        if _is_no_spoiler_blocked(self):
            return
        self.available = True
        received_at = dt_util.utcnow().isoformat(timespec="seconds")
        # Maintain last message for visibility and parity with other coordinators
        self._last_message = item
        self.data_list = [item]
        self.async_set_updated_data(item)
        log_item = None
        if self._log_store is not None:
            log_item = self._log_store.append(item, received_at=received_at)
        if _LOGGER.isEnabledFor(logging.DEBUG):
            with suppress(Exception):
                cat = item.get("Category") or item.get("CategoryType")
                flag = item.get("Flag")
                text = item.get("Message") or item.get("Text")
                ts = item.get("Utc") or item.get("utc") or item.get("timestamp")
                _LOGGER.debug(
                    "RaceControl delivered at %s ts=%s cat=%s flag=%s text=%s",
                    dt_util.utcnow().isoformat(timespec="seconds"),
                    ts,
                    cat,
                    flag,
                    (str(text)[:60] if isinstance(text, str) else text),
                )
        # Publish on HA event bus with a consistent event name
        try:
            payload = {
                "entry_id": self.config_entry.entry_id if self.config_entry else None,
                "entity_id": (
                    _race_control_entity_id_for_entry(
                        self.hass,
                        self.config_entry.entry_id,
                    )
                    if self.config_entry is not None
                    else None
                ),
                "message": item,
                "received_at": received_at,
                "event_id": self._message_id(item),
                "log_item": log_item,
                "session_key": (
                    self._log_store.session_key if self._log_store is not None else None
                ),
            }
            if self._publish_events:
                self.hass.bus.async_fire(_RC_LOG_EVENT, payload)
            if self._publish_card_data:
                self.hass.bus.async_fire(CARD_RACE_CONTROL_EVENT, payload)
        except Exception:
            _LOGGER.debug("RaceControl: Failed to publish event for item")

    async def async_config_entry_first_refresh(self):
        await super().async_config_entry_first_refresh()
        # Establish startup cutoff for replay suppression
        if self._dev_mode:
            self._startup_cutoff = None
        else:
            try:
                t0 = datetime.now(UTC)
                self._startup_cutoff = t0 - timedelta(seconds=30)
            except Exception:
                self._startup_cutoff = None
        # Subscribe to LiveBus
        try:
            self._session_info_unsub = (
                self._bus or self.hass.data.get(DOMAIN, {}).get("live_bus")
            ).subscribe("SessionInfo", self._on_sessioninfo)
        except Exception:
            self._session_info_unsub = None
        try:
            self._unsub = (
                self._bus or self.hass.data.get(DOMAIN, {}).get("live_bus")
            ).subscribe("RaceControlMessages", self._on_bus_message)  # type: ignore[attr-defined]
        except Exception:
            self._unsub = None


class IncidentCoordinator(DataUpdateCoordinator):
    """Coordinator that bridges live timing streams to incident events."""

    def __init__(
        self,
        hass: HomeAssistant,
        session_coord: LiveSessionCoordinator,
        delay_seconds: int = 0,
        bus: LiveBus | None = None,
        config_entry: ConfigEntry | None = None,
        delay_controller: LiveDelayController | None = None,
        live_state: LiveAvailabilityTracker | None = None,
        track_map_store: TrackMapStore | None = None,
    ) -> None:
        super().__init__(
            hass,
            coordinator_logger("incident", suppress_manual=True),
            name="F1 Incident Coordinator",
            update_interval=None,
            config_entry=config_entry,
        )
        self._session_coord = session_coord
        self._bus = bus
        self._track_map_store = track_map_store
        self._detector = IncidentDetector(
            location_resolver=self._resolve_location_context
        )
        self._session_metadata = SessionMetadata()
        self._drivers: dict[str, Any] = {}
        self._state = self._empty_state()
        self._latest_change: IncidentChange | None = None
        self._published_event_keys: set[tuple[str, str, str, str, str]] = set()
        self._published_event_order: deque[tuple[str, str, str, str, str]] = deque(
            maxlen=512
        )
        self._unsubs: list[Callable[[], None]] = []
        self._delay_listener: Callable[[], None] | None = None
        self._live_state_unsub: Callable[[], None] | None = None
        self._delay = max(0, int(delay_seconds or 0))
        self._replay_mode = False
        self._closed = False
        self.available = True
        _init_delayed_ingest_state(self)
        if delay_controller is not None:
            self._delay_listener = delay_controller.add_listener(self.set_delay)
        if live_state is not None:
            self._replay_mode = _is_replay_delay_reason(live_state.reason)
            self.available = bool(live_state.is_live)
            self._live_state_unsub = live_state.add_listener(self._handle_live_state)

    @staticmethod
    def _empty_state() -> dict[str, Any]:
        return {
            "active_count": 0,
            "highest_confidence": None,
            "latest_incident_id": None,
            "latest_driver_number": None,
            "latest_driver_tla": None,
            "latest_reason": None,
            "latest_phase": None,
            "session_type": None,
            "session_name": None,
            "data_quality": None,
            "latest_location": None,
            "active_incidents": [],
        }

    async def async_close(self, *_) -> None:
        self._closed = True
        for unsub in self._unsubs:
            with suppress(Exception):
                unsub()
        self._unsubs.clear()
        self._delay_listener = _call_unsub(self._delay_listener)
        self._live_state_unsub = _call_unsub(self._live_state_unsub)
        _close_delayed_ingest_state(self)

    async def _async_update_data(self) -> dict[str, Any]:
        return self._state

    async def async_config_entry_first_refresh(self) -> None:
        await super().async_config_entry_first_refresh()
        bus = self._bus or self.hass.data.get(DOMAIN, {}).get("live_bus")
        if bus is None:
            return
        for stream in _INCIDENT_STREAMS:
            self._subscribe_stream(bus, stream)

    def _subscribe_stream(self, bus: LiveBus, stream: str) -> None:
        replaying_cached_payload = True

        def _callback(payload: Any) -> None:
            nonlocal replaying_cached_payload
            is_bootstrap = replaying_cached_payload and not self._replay_mode
            self._queue_stream_payload(
                stream,
                payload,
                is_bootstrap=is_bootstrap,
            )

        try:
            self._unsubs.append(bus.subscribe(stream, _callback))
        except Exception:
            _LOGGER.debug("Incident: failed to subscribe to %s", stream, exc_info=True)
        finally:
            replaying_cached_payload = False

    def _queue_stream_payload(
        self, stream: str, payload: Any, *, is_bootstrap: bool
    ) -> None:
        if self._closed:
            return
        observed_at = datetime.now(UTC)
        if self._replay_mode:
            data_quality = DATA_QUALITY_REPLAY
        elif is_bootstrap:
            data_quality = DATA_QUALITY_BOOTSTRAP
        else:
            data_quality = DATA_QUALITY_LIVE
        _queue_delayed_ingest(
            self,
            lambda stream=stream, payload=payload, observed_at=observed_at, data_quality=data_quality: (
                self._handle_stream_payload(
                    stream,
                    payload,
                    observed_at=observed_at,
                    data_quality=data_quality,
                )
            ),
        )

    def _handle_stream_payload(
        self,
        stream: str,
        payload: Any,
        *,
        observed_at: datetime,
        data_quality: str,
    ) -> None:
        if self._closed or not self.available or _is_no_spoiler_blocked(self):
            return
        if (
            data_quality == DATA_QUALITY_BOOTSTRAP
            and stream in _INCIDENT_BOOTSTRAP_SKIP_STREAMS
        ):
            return
        signals = normalize_stream(
            stream,
            payload,
            observed_at,
            session=self._session_metadata,
            drivers=self._drivers,
            data_quality=data_quality,
        )
        if not signals:
            return
        for signal in signals:
            if signal.kind == "session_context" and signal.session is not None:
                self._session_metadata = signal.session
            if signal.kind == "driver_metadata" and signal.driver is not None:
                self._drivers[signal.driver.racing_number] = signal.driver
        changes = self._detector.process_signals(signals)
        if not changes:
            if (
                self._state["data_quality"] is None
                and data_quality == DATA_QUALITY_LIVE
                and stream
                in {"TrackStatus", "TimingData", "RaceControlMessages", "CarData.z"}
            ):
                # The detector has now observed the current feed with no incidents.
                self._state = {**self._state, "data_quality": data_quality}
                self.async_set_updated_data(self._state)
            return
        self._refresh_state(changes[-1])
        if data_quality == DATA_QUALITY_BOOTSTRAP:
            return
        for change in changes:
            self._publish_change(change)

    def _publish_change(self, change: IncidentChange) -> None:
        event_key = (
            change.incident_id,
            change.phase,
            change.confidence,
            change.reason,
            change.updated_at.isoformat(),
        )
        if event_key in self._published_event_keys:
            return
        if len(self._published_event_order) == self._published_event_order.maxlen:
            old = self._published_event_order.popleft()
            self._published_event_keys.discard(old)
        self._published_event_order.append(event_key)
        self._published_event_keys.add(event_key)

        payload = {
            "entry_id": self.config_entry.entry_id if self.config_entry else None,
            **change.to_event_payload(),
        }
        self.hass.bus.async_fire(_INCIDENT_EVENT, payload)
        _LOGGER.debug(
            "Incident event phase=%s confidence=%s reason=%s driver=%s",
            change.phase,
            change.confidence,
            change.reason,
            change.driver.racing_number,
        )

    def _refresh_state(self, latest_change: IncidentChange | None = None) -> None:
        if latest_change is not None:
            self._latest_change = latest_change
        active = list(self._detector.active_incidents())
        highest = None
        if active:
            highest = max(
                (change.confidence for change in active),
                key=lambda value: CONFIDENCE_ORDER.get(value, -1),
            )
        latest = self._latest_change
        self._state = {
            "active_count": len(active),
            "highest_confidence": highest,
            "latest_incident_id": latest.incident_id if latest else None,
            "latest_driver_number": latest.driver.racing_number if latest else None,
            "latest_driver_tla": latest.driver.tla if latest else None,
            "latest_reason": latest.reason if latest else None,
            "latest_phase": latest.phase if latest else None,
            "session_type": latest.session.session_type if latest else None,
            "session_name": latest.session.session_name if latest else None,
            "data_quality": latest.data_quality if latest else None,
            "latest_location": (
                latest.location.to_event_payload()
                if latest and latest.location.status is not None
                else None
            ),
            "active_incidents": [change.to_event_payload() for change in active],
        }
        self.async_set_updated_data(self._state)

    def reset_for_replay(self) -> None:
        self._detector = IncidentDetector(
            location_resolver=self._resolve_location_context
        )
        self._session_metadata = SessionMetadata()
        self._drivers.clear()
        self._latest_change = None
        self._published_event_keys.clear()
        self._published_event_order.clear()
        self._state = self._empty_state()
        _clear_delayed_ingest_state(self)
        self.async_set_updated_data(self._state)

    def set_delay(self, seconds: int) -> None:
        _apply_delay_with_queue(self, seconds)

    def _handle_live_state(self, is_live: bool, reason: str | None) -> None:
        if reason == "init":
            return
        replay_mode = _is_replay_delay_reason(reason)
        if replay_mode and not self._replay_mode:
            self.reset_for_replay()
        self._replay_mode = replay_mode
        self.available = is_live
        if not is_live:
            self.reset_for_replay()

    def _resolve_location_context(
        self, racing_number: str, observed_at: datetime
    ) -> IncidentLocationContext | None:
        store = self._track_map_store
        if store is None:
            return None
        context = None
        with suppress(Exception):
            context = store.location_context(racing_number, now=observed_at)
        if context is None:
            return None
        payload = context.as_dict()
        distance = payload.get("distance_to_track")
        if isinstance(distance, (int, float)):
            distance = round(float(distance), 1)
        else:
            distance = None
        return IncidentLocationContext(
            status=payload.get("status"),
            source=payload.get("source"),
            stale=payload.get("stale"),
            confidence=payload.get("confidence"),
            description=payload.get("description"),
            sector=payload.get("sector"),
            approximate_track_third=payload.get("approximate_track_third"),
            sector_basis=payload.get("sector_basis"),
            corner=payload.get("corner"),
            pit_lane=payload.get("pit_lane"),
            track_segment=payload.get("track_segment"),
            distance_to_track=distance,
            geometry_source=payload.get("geometry_source"),
            fallback_state=payload.get("fallback_state"),
            updated_at=getattr(context, "timestamp", None),
        )


class LiveModeCoordinator(DataUpdateCoordinator):
    """Session-bound permissions from the shared, ordered live and replay feed."""

    def __init__(
        self,
        hass,
        bus,
        session_status_coordinator=None,
        config_entry=None,
        live_state=None,
        delay_controller=None,
    ):
        super().__init__(
            hass,
            coordinator_logger("live_mode", suppress_manual=True),
            name="F1 Live Mode Coordinator",
            update_interval=None,
            config_entry=config_entry,
        )
        self._bus = bus
        self._session_status_coordinator = session_status_coordinator
        self._live_state = live_state
        self._delay_controller = delay_controller
        self._previous_session_status = None
        self._started_at = dt_util.utcnow().timestamp()
        self._unsubs = []
        self._store = (
            Store(hass, 1, f"{DOMAIN}_{config_entry.entry_id}_session_modes_v1")
            if config_entry is not None
            else None
        )
        self._saved = None
        self._dirty = False
        self._restore_handle: asyncio.TimerHandle | None = None
        self._replay_mode = False
        self.available = False
        self._info = {}
        self._pending = deque(maxlen=128)
        self.delivery_revision = 0
        self._clear_mode_state()
        if live_state is not None:
            self._unsubs.append(live_state.add_listener(self._handle_live_state))

    def _clear_mode_state(self):
        self._state = {
            "overtake_enabled": None,
            "straight_mode": None,
            "track_grip": None,
        }
        self._times: dict[str, float] = {}
        self._order: dict[str, int] = {}
        self._sequence = 0
        self._safety_car_report: tuple[float, int] | None = None
        self._restored: set[str] = set()
        self._restore_handle = _cancel_handle(self._restore_handle)

    @property
    def mode_session_key(self) -> str | None:
        return _stream_session_key(self._info)

    def is_restored(self, field: str) -> bool:
        return field in self._restored

    async def _async_update_data(self):
        return (
            dict(self._state)
            if any(v is not None for v in self._state.values())
            else None
        )

    def _publish_state(self, *, observed=False):
        # A late card can use this replay's mode even without a listener at
        # delivery. A reset or availability notification is not new evidence.
        if observed and self._state["straight_mode"] is not None:
            self.delivery_revision += 1
        self.async_set_updated_data(
            dict(self._state)
            if any(v is not None for v in self._state.values())
            else None
        )

    def _persist(self):
        if self._store is None or self._replay_mode or self.mode_session_key is None:
            return
        value = {
            "session": self.mode_session_key,
            "state": dict(self._state),
            "times": dict(self._times),
        }
        # A changed viewing delay may put a previously delivered report in the
        # viewer's future. Keep that saved field until it is safe to expose.
        if (
            self._restore_handle
            and self._saved
            and self._saved.get("session") == self.mode_session_key
        ):
            for field, stamp in self._saved["times"].items():
                if stamp > value["times"].get(field, float("-inf")):
                    value["state"][field] = self._saved["state"][field]
                    value["times"][field] = stamp
        if self._saved != value:
            self._saved = value
            self._dirty = True
            self._store.async_delay_save(lambda: self._saved, 1)

    def _restore(self):
        saved = self._saved
        if (
            self._replay_mode
            or not isinstance(saved, dict)
            or saved.get("session") != self.mode_session_key
            or self.mode_session_key is None
        ):
            return
        values = saved.get("state")
        times = saved.get("times")
        if not isinstance(values, dict) or not isinstance(times, dict):
            return
        latest = self._viewer_time()
        future = []
        for key, allowed in (
            ("track_grip", ("low", "normal")),
            (
                "straight_mode",
                (STRAIGHT_MODE_NORMAL, STRAIGHT_MODE_LOW, STRAIGHT_MODE_DISABLED),
            ),
            ("overtake_enabled", (True, False)),
        ):
            value = values.get(key)
            when = times.get(key)
            if (
                value is not None
                and type(value) is type(allowed[0])
                and value in allowed
                and isinstance(when, (int, float))
                and when > self._times.get(key, 0)
            ):
                if when <= latest:
                    self._set(key, value, when, restored=True)
                else:
                    future.append(when)
        self._restore_handle = _cancel_handle(self._restore_handle)
        if future:
            self._restore_handle = self.hass.loop.call_later(
                min(future) - latest, self._restore_due
            )

    def _restore_due(self):
        self._restore_handle = None
        if (
            self._replay_mode
            or self.session_is_terminal
            or _is_no_spoiler_blocked(self)
        ):
            return
        self._restore()
        self._publish_state()

    def _viewer_time(self) -> float:
        delay = getattr(self._delay_controller, "current", 0)
        return dt_util.utcnow().timestamp() - delay

    def _set(self, field, value, when, *, restored=False, order=None):
        order = self._sequence if order is None else order
        # The session checkpoint already represents the final field value when
        # several reports share a source second. Metadata alone cannot revise it.
        if field in self._times and (when, order) <= (
            self._times[field],
            self._order[field],
        ):
            return
        self._order[field] = order
        self._state[field] = value
        self._times[field] = when
        if restored:
            self._restored.add(field)
        else:
            self._restored.discard(field)

    def _message_time(self, item):
        stamp = item.get("Utc") or item.get("utc") or item.get("_f1_source_utc")
        if isinstance(stamp, str):
            utc = _to_utc(stamp, None)
            if utc is not None:
                return utc.timestamp()
        return None

    def _handle_session_info(self, payload):
        if not isinstance(payload, dict) or _is_no_spoiler_blocked(self):
            return
        key = _stream_session_key(payload)
        if key is None and self.mode_session_key is None and not self._replay_mode:
            return
        changed = key is not None and key != self.mode_session_key
        if changed:
            if self.mode_session_key is not None:
                self._pending.clear()
                self._previous_session_status = getattr(
                    self._session_status_coordinator, "data", None
                )
            self._info = {}
            self._clear_mode_state()
        self._info = SessionInfoCoordinator._merge_message(self._info, payload)
        if self.session_is_terminal:
            self._handle_session_status_update()
            return
        if changed:
            self._restore()
        before = (dict(self._state), set(self._restored))
        if self._safety_car_report and safety_car_disables_overtake(self._info):
            when, order = self._safety_car_report
            self._set("overtake_enabled", False, when, order=order)
        grip = self._state["track_grip"]
        inferred = straight_mode_for_grip(self._info, grip)
        if inferred is not None and (
            self._state["straight_mode"] is None or grip is not None
        ):
            self._set(
                "straight_mode",
                inferred,
                self._times.get("track_grip", 0),
                restored=self.is_restored("track_grip"),
                order=self._order.get("track_grip", 0),
            )
        if grip == "low" and low_grip_disables_overtake(self._info):
            self._set(
                "overtake_enabled",
                False,
                self._times["track_grip"],
                restored=self.is_restored("track_grip"),
                order=self._order.get("track_grip", 0),
            )
        if self._pending and (self._replay_mode or self._info.get("StartDate")):
            pending = list(self._pending)
            self._pending.clear()
            for item in pending:
                self._apply_item(item)
        if changed or before != (self._state, self._restored):
            self.available = True
            self._publish_state(observed=True)
            self._persist()

    def _apply_item(self, item):
        self._sequence += 1
        when = self._message_time(item)
        # Reconnect snapshots can contain an earlier session. Confirm the source
        # time against this SessionInfo before any historical item can seed state.
        start = _to_utc(self._info.get("StartDate"), self._info.get("GmtOffset"))
        if (
            when is not None
            and not self._replay_mode
            and start is None
            and when < self._started_at - 30
        ):
            self._pending.append(item)
            return
        if (
            when is not None
            and start is not None
            and when < (start - DEFAULT_PRE_WINDOW).timestamp()
        ):
            return
        if (
            not self._replay_mode
            and when is not None
            and when > self._viewer_time() + 1
        ):
            return
        when = (
            when
            if when is not None
            else (
                max(self._times.values(), default=0)
                if self._replay_mode
                else self._viewer_time()
            )
        )
        if (
            item.get("Category") == "SafetyCar"
            and item.get("Message") == "SAFETY CAR DEPLOYED"
        ):
            report = (when, self._sequence)
            if self._safety_car_report is None or report > self._safety_car_report:
                self._safety_car_report = report
            if safety_car_disables_overtake(self._info):
                self._set("overtake_enabled", False, when)
            return
        if item.get("Category") != "Other":
            return
        msg = item.get("Message")
        if not isinstance(msg, str):
            return
        if msg in (RCM_OVERTAKE_ENABLED, RCM_OVERTAKE_DISABLED):
            enabled = msg == RCM_OVERTAKE_ENABLED
            if (
                enabled
                and self._state["track_grip"] == "low"
                and low_grip_disables_overtake(self._info)
            ):
                return
            self._set("overtake_enabled", enabled, when)
        elif msg in (RCM_STRAIGHT_NORMAL, RCM_STRAIGHT_LOW, RCM_STRAIGHT_DISABLED):
            self._set(
                "straight_mode",
                {
                    RCM_STRAIGHT_NORMAL: STRAIGHT_MODE_NORMAL,
                    RCM_STRAIGHT_LOW: STRAIGHT_MODE_LOW,
                    RCM_STRAIGHT_DISABLED: STRAIGHT_MODE_DISABLED,
                }[msg],
                when,
            )
        elif msg in ("LOW GRIP CONDITIONS", "NORMAL GRIP CONDITIONS"):
            if when < self._times.get("track_grip", float("-inf")):
                return
            grip = "low" if msg == "LOW GRIP CONDITIONS" else "normal"
            self._set("track_grip", grip, when)
            inferred = straight_mode_for_grip(self._info, grip)
            if inferred is not None:
                self._set("straight_mode", inferred, when)
            if grip == "low" and low_grip_disables_overtake(self._info):
                self._set("overtake_enabled", False, when)

    def _on_messages(self, payload):
        if self.session_is_terminal or _is_no_spoiler_blocked(self):
            return
        items = [
            item
            for item in RaceControlCoordinator._extract_items(payload)
            if self._is_mode_item(item)
        ]
        if not items:
            return
        if self.mode_session_key is None and not (self._replay_mode and self._info):
            # Before SessionInfo, retain only timestamped, relevant evidence.
            self._pending.extend(
                item for item in items if self._message_time(item) is not None
            )
            return
        previous = (dict(self._state), set(self._restored))
        for item in items:
            self._apply_item(item)
        if previous != (self._state, self._restored):
            self.available = True
            self._publish_state(observed=True)
        self._persist()

    @staticmethod
    def _is_mode_item(item):
        return item.get("Message") in (
            RCM_OVERTAKE_ENABLED,
            RCM_OVERTAKE_DISABLED,
            RCM_STRAIGHT_NORMAL,
            RCM_STRAIGHT_LOW,
            RCM_STRAIGHT_DISABLED,
            "LOW GRIP CONDITIONS",
            "NORMAL GRIP CONDITIONS",
            "SAFETY CAR DEPLOYED",
        )

    def _on_track_status(self, payload):
        if not isinstance(payload, dict) or normalize_track_status(payload) != "SC":
            return
        self._on_messages(
            {**payload, "Category": "SafetyCar", "Message": "SAFETY CAR DEPLOYED"}
        )

    @property
    def session_is_terminal(self) -> bool:
        payload = getattr(self._session_status_coordinator, "data", None)
        if not isinstance(payload, dict) or payload is self._previous_session_status:
            return False
        status = str(payload.get("Status") or payload.get("Message") or "").strip()
        if status == "Finished":
            context = self._session_status_coordinator
            if bool(getattr(context, "is_testing_session", False)):
                return False
            is_qualifying, part = _session_status_mapping_context(
                context, use_status_part=True
            )
            if is_qualifying:
                return part not in (None, 1, 2)
            return True
        return status in {"Finalised", "Ends"}

    def _handle_session_status_update(self):
        if self.session_is_terminal:
            self._pending.clear()
            self._clear_mode_state()
            self._publish_state()
            self._persist()

    def reset_for_replay(self):
        self._previous_session_status = getattr(
            self._session_status_coordinator, "data", None
        )
        self._info = {}
        self._pending.clear()
        self._clear_mode_state()
        self._publish_state()

    def _handle_live_state(self, is_live, reason):
        if reason == "init" or _is_no_spoiler_live_state(reason):
            return
        replay = _is_replay_delay_reason(reason)
        self.available = is_live
        if not is_live or replay != self._replay_mode:
            self.reset_for_replay()
        else:
            self._publish_state()
        self._replay_mode = replay

    async def async_config_entry_first_refresh(self):
        await super().async_config_entry_first_refresh()
        if self._store is not None:
            self._saved = await self._store.async_load()
        if self._session_status_coordinator is not None:
            self._unsubs.append(
                self._session_status_coordinator.async_add_listener(
                    self._handle_session_status_update
                )
            )
        for stream, handler in (
            ("SessionInfo", self._handle_session_info),
            ("RaceControlMessages", self._on_messages),
            ("TrackStatus", self._on_track_status),
        ):
            self._unsubs.append(self._bus.subscribe(stream, handler))

    async def async_close(self, *_):
        for unsubscribe in self._unsubs:
            unsubscribe()
        self._unsubs.clear()
        self._restore_handle = _cancel_handle(self._restore_handle)
        if self._store is not None and self._dirty:
            await self._store.async_save(self._saved)


class LapCountCoordinator(DataUpdateCoordinator):
    """Coordinator for LapCount updates using SignalR, mirrors other live feeds."""

    def __init__(
        self,
        hass: HomeAssistant,
        session_coord: LiveSessionCoordinator,
        delay_seconds: int = 0,
        bus: LiveBus | None = None,
        config_entry: ConfigEntry | None = None,
        delay_controller: LiveDelayController | None = None,
        live_state: LiveAvailabilityTracker | None = None,
    ):
        super().__init__(
            hass,
            coordinator_logger("lap_count", suppress_manual=True),
            name="F1 Lap Count Coordinator",
            update_interval=None,
            config_entry=config_entry,
        )
        _init_signalr_state(
            self,
            hass,
            session_coord,
            delay_seconds,
            bus=bus,
            delay_controller=delay_controller,
            live_state=live_state,
        )
        self._session_info_unsub = None
        self._live_session_key = None
        self.delivery_revision = 0

    async def async_close(self, *_):
        self._unsub = _call_unsub(self._unsub)
        self._session_info_unsub = _call_unsub(self._session_info_unsub)
        self._deliver_handle = _cancel_handle(self._deliver_handle)
        self._delay_listener = _call_unsub(self._delay_listener)
        self._live_state_unsub = _call_unsub(self._live_state_unsub)
        _close_delayed_ingest_state(self)

    async def _async_update_data(self):
        return self._last_message

    @staticmethod
    def _parse_message(data):
        if not isinstance(data, dict):
            return None
        messages = data.get("M")
        if isinstance(messages, list):
            for update in messages:
                args = update.get("A", [])
                if len(args) >= 2 and args[0] == "LapCount":
                    return args[1]
        result = data.get("R")
        if isinstance(result, dict) and "LapCount" in result:
            return result.get("LapCount")
        return None

    def _on_bus_message(self, msg: dict) -> None:
        if not isinstance(msg, dict):
            return
        self._deliver(msg)

    def _on_sessioninfo(self, payload: dict) -> None:
        session_key = _stream_session_key(payload)
        if session_key is None or session_key == self._live_session_key:
            return
        changed = self._live_session_key is not None
        self._live_session_key = session_key
        if changed:
            # Keep later frames already queued for the new session.
            self._reset_store()

    def _reset_store(self) -> None:
        self._last_message = None
        self.data_list = []
        self.async_set_updated_data(None)

    def _deliver(self, msg: dict) -> None:
        if _is_no_spoiler_blocked(self):
            return
        current = self._last_message
        msg = dict(msg)
        if (
            "TotalLaps" not in msg
            and isinstance(current, dict)
            and "TotalLaps" in current
        ):
            msg["TotalLaps"] = current["TotalLaps"]
        self.available = True
        self._last_message = msg
        self.data_list = [msg]
        self.delivery_revision += 1
        self.async_set_updated_data(msg)
        if _LOGGER.isEnabledFor(logging.DEBUG):
            with suppress(Exception):
                _LOGGER.debug(
                    "LapCount delivered at %s current=%s total=%s",
                    dt_util.utcnow().isoformat(timespec="seconds"),
                    (msg or {}).get("CurrentLap") or (msg or {}).get("LapCount"),
                    (msg or {}).get("TotalLaps"),
                )

    async def async_config_entry_first_refresh(self):
        await super().async_config_entry_first_refresh()
        bus = self._bus or self.hass.data.get(DOMAIN, {}).get("live_bus")
        try:
            self._session_info_unsub = bus.subscribe(
                "SessionInfo", _wrap_delayed_handler(self, self._on_sessioninfo)
            )
        except Exception:
            self._session_info_unsub = None
        try:
            self._unsub = bus.subscribe(
                "LapCount", _wrap_delayed_handler(self, self._on_bus_message)
            )
        except Exception:
            self._unsub = None

    def set_delay(self, seconds: int) -> None:
        _apply_delay_with_queue(self, seconds)

    def _handle_live_state(self, is_live: bool, reason: str | None) -> None:
        if reason == "init":
            return
        previous_replay_mode = self._replay_mode
        self._replay_mode = _is_replay_delay_reason(reason)
        if self._replay_mode:
            _clear_delayed_ingest_state(self)
        if _is_no_spoiler_live_state(reason):
            _clear_delayed_ingest_state(self)
            return
        self.available = is_live
        if not is_live or previous_replay_mode != self._replay_mode:
            _clear_delayed_ingest_state(self)
            self._live_session_key = None
            # Notify entities to clear their state
            self._reset_store()


class TeamRadioCoordinator(_SessionFingerprintMixin, DataUpdateCoordinator):
    """Coordinator for TeamRadio updates using SignalR."""

    def __init__(
        self,
        hass: HomeAssistant,
        session_coord: LiveSessionCoordinator,
        delay_seconds: int = 0,
        bus: LiveBus | None = None,
        config_entry: ConfigEntry | None = None,
        delay_controller: LiveDelayController | None = None,
        live_state: LiveAvailabilityTracker | None = None,
        history_limit: int = 20,
    ) -> None:
        super().__init__(
            hass,
            coordinator_logger("team_radio", suppress_manual=True),
            name="F1 Team Radio Coordinator",
            update_interval=None,
            config_entry=config_entry,
        )
        self._session_coord = session_coord
        self._session_live_state = live_state
        self.available = False
        self._bus = bus
        self._config_entry = config_entry
        self._unsubs: list[Callable[[], None]] = []
        self._delay_listener: Callable[[], None] | None = None
        _init_delayed_ingest_state(self)
        self._delay = max(0, int(delay_seconds or 0))
        self._replay_mode = False
        self._history_limit = max(1, int(history_limit or 20))
        self._driver_identities: dict[str, dict[str, str | None]] = {}
        self._state: dict[str, Any] = {"latest": None, "history": []}
        if delay_controller is not None:
            self._delay_listener = delay_controller.add_listener(self.set_delay)
        self._live_state_unsub: Callable[[], None] | None = None
        if live_state is not None:
            self._live_state_unsub = live_state.add_listener(self._handle_live_state)
        self._session_unsub: Callable[[], None] | None = None
        self._session_fingerprint: str | None = None
        self._live_session_key: str | None = None

    async def async_close(self, *_):
        _close_unsubs(self._unsubs)
        self._delay_listener = _call_unsub(self._delay_listener)
        self._live_state_unsub = _call_unsub(self._live_state_unsub)
        self._session_unsub = _call_unsub(self._session_unsub)
        _close_delayed_ingest_state(self)

    async def _async_update_data(self):
        return self._state

    def _handle_live_state(self, is_live: bool, reason: str | None) -> None:
        if reason == "init":
            return
        self._replay_mode = _is_replay_delay_reason(reason)
        if self._replay_mode:
            _clear_delayed_ingest_state(self)
        if _is_no_spoiler_live_state(reason):
            _clear_delayed_ingest_state(self)
            return
        replay_available = bool(is_live and self._replay_mode)
        auth_live_available = bool(
            is_live
            and not self._replay_mode
            and self._bus is not None
            and getattr(self._bus, "auth_enabled", False)
        )
        self.available = replay_available or auth_live_available
        if not self.available:
            _clear_delayed_ingest_state(self)
            self._live_session_key = None
            self._reset_store()

    def set_delay(self, seconds: int) -> None:
        _apply_delay_with_queue(self, seconds)

    def _on_sessioninfo(self, payload: dict) -> None:
        session_key = _stream_session_key(payload)
        if session_key is None or session_key == self._live_session_key:
            return
        changed = self._live_session_key is not None
        self._live_session_key = session_key
        if changed:
            self._reset_store()

    def _reset_store(self) -> None:
        self._driver_identities = {}
        self._state = {"latest": None, "history": []}
        with suppress(Exception):
            self.async_set_updated_data(self._state)

    @staticmethod
    def _identity_value(value: Any) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None

    @staticmethod
    def _team_color(value: Any) -> str | None:
        text = TeamRadioCoordinator._identity_value(value)
        if text is None:
            return None
        return text if text.startswith("#") else f"#{text}"

    @staticmethod
    def _driver_tla_from_path(path: Any, racing_number: str | None) -> str | None:
        text = TeamRadioCoordinator._identity_value(path)
        if text is None:
            return None
        match = re.search(r"(?:^|/)([A-Za-z]{3})_([0-9]+)_", text)
        if match is None:
            return None
        if racing_number is not None and match.group(2) != racing_number:
            return None
        return match.group(1).upper()

    def _enrich_capture(self, capture: dict[str, Any]) -> dict[str, Any]:
        enriched = dict(capture)
        racing_number = self._identity_value(capture.get("RacingNumber"))
        identity = self._driver_identities.get(racing_number or "", {})
        enriched["driver_tla"] = (
            identity.get("driver_tla")
            or self._identity_value(capture.get("driver_tla"))
            or self._driver_tla_from_path(capture.get("Path"), racing_number)
        )
        enriched["driver_name"] = identity.get("driver_name") or self._identity_value(
            capture.get("driver_name")
        )
        enriched["team_name"] = identity.get("team_name") or self._identity_value(
            capture.get("team_name")
        )
        enriched["team_color"] = identity.get("team_color") or self._team_color(
            capture.get("team_color")
        )
        return enriched

    def _on_driverlist(self, payload: dict) -> None:
        """Merge driver identities and enrich radio clips already received."""
        if not isinstance(payload, dict):
            return
        drivers = payload.get("Drivers")
        if not isinstance(drivers, dict):
            drivers = payload
        identity_changed = False
        for key, info in drivers.items():
            if not isinstance(info, dict):
                continue
            racing_number = self._identity_value(info.get("RacingNumber") or key)
            if racing_number is None:
                continue
            current = self._driver_identities.get(racing_number, {})
            incoming = {
                "driver_tla": self._identity_value(info.get("Tla")),
                "driver_name": self._identity_value(
                    info.get("FullName") or info.get("BroadcastName")
                ),
                "team_name": self._identity_value(info.get("TeamName")),
                "team_color": self._team_color(
                    info.get("TeamColour") or info.get("TeamColor")
                ),
            }
            merged = {
                field: value if value is not None else current.get(field)
                for field, value in incoming.items()
            }
            if merged != current:
                self._driver_identities[racing_number] = merged
                identity_changed = True
        if not identity_changed:
            return

        latest = self._state.get("latest")
        enriched_latest = (
            self._enrich_capture(latest) if isinstance(latest, dict) else latest
        )
        history = [
            self._enrich_capture(item) if isinstance(item, dict) else item
            for item in self._state.get("history") or []
        ]
        next_state = {"latest": enriched_latest, "history": history}
        if next_state != self._state:
            self._state = next_state
            self.async_set_updated_data(self._state)

    def set_transcription(self, clip_id: str, result: dict[str, Any]) -> bool:
        """Attach a transcription result to a known team radio capture."""
        changed = False

        def _updated(item: Any) -> Any:
            nonlocal changed
            if not isinstance(item, dict) or team_radio_clip_id(item) != clip_id:
                return item
            changed = True
            updated = dict(item)
            updated["Transcription"] = dict(result)
            return updated

        latest = _updated(self._state.get("latest"))
        history = [_updated(item) for item in self._state.get("history") or []]
        if not changed:
            return False
        self._state = {"latest": latest, "history": history}
        self.async_set_updated_data(self._state)
        return True

    @staticmethod
    def _normalize_captures(payload: dict) -> list[dict]:
        """Extract a flat list of TeamRadio capture dictionaries."""
        if not isinstance(payload, dict):
            return []
        captures = payload.get("Captures")
        static_root = payload.get("_static_root")
        result: list[dict] = []

        def _append_capture(item: Any) -> None:
            if not isinstance(item, dict):
                return
            capture = dict(item)
            if static_root and "_static_root" not in capture:
                capture["_static_root"] = static_root
            result.append(capture)

        if isinstance(captures, list):
            for item in captures:
                _append_capture(item)
        elif isinstance(captures, dict):
            numeric_keys = [key for key in captures if str(key).isdigit()]
            if numeric_keys:
                for key in sorted(numeric_keys, key=lambda value: int(str(value))):
                    _append_capture(captures.get(key))
            elif any(key in captures for key in ("Utc", "RacingNumber", "Path")):
                _append_capture(captures)
        elif any(key in payload for key in ("Utc", "RacingNumber", "Path")):
            _append_capture(payload)

        return result

    def _on_bus_message(self, msg: dict) -> None:
        if not isinstance(msg, dict) or _is_no_spoiler_blocked(self):
            return
        captures = self._normalize_captures(msg)
        if not captures:
            return
        history: list[dict] = [
            dict(item)
            for item in (self._state.get("history") or [])
            if isinstance(item, dict)
        ]
        captures = [self._enrich_capture(capture) for capture in captures]
        history.extend(captures)
        if len(history) > self._history_limit:
            history = history[-self._history_limit :]
        self._state = {
            "latest": captures[-1],
            "history": history,
        }
        self.async_set_updated_data(self._state)
        _LOGGER.debug(
            "TeamRadio delivered latest=%s history_len=%s",
            {
                "Utc": captures[-1].get("Utc"),
                "RacingNumber": captures[-1].get("RacingNumber"),
                "Path": captures[-1].get("Path"),
            },
            len(history),
        )

    async def async_config_entry_first_refresh(self):
        await super().async_config_entry_first_refresh()
        try:
            self._session_fingerprint = _compute_session_fingerprint(
                getattr(self._session_coord, "data", None)
            )
            self._session_unsub = self._session_coord.async_add_listener(
                self._on_session_index_update
            )
        except Exception:
            self._session_unsub = None
        bus = self._bus or self.hass.data.get(DOMAIN, {}).get("live_bus")
        with suppress(Exception):
            self._unsubs.append(
                bus.subscribe(
                    "SessionInfo", _wrap_delayed_handler(self, self._on_sessioninfo)
                )
            )
        with suppress(Exception):
            self._unsubs.append(
                bus.subscribe(
                    "DriverList",
                    _wrap_delayed_handler(self, self._on_driverlist),
                )
            )
        with suppress(Exception):
            self._unsubs.append(
                bus.subscribe(
                    "TeamRadio",
                    _wrap_delayed_handler(self, self._on_bus_message),
                )
            )


class PitStopCoordinator(_SessionFingerprintMixin, DataUpdateCoordinator):
    """Coordinator aggregating live pit stops for all cars.

    Exposes:
        data = {
          "total_stops": int,
          "cars": {
            "44": {"count": 2, "stops": [ {stop}, ... ]},
            ...
          },
          "last_update": "2025-12-07T14:07:19+00:00",
        }
    """

    def __init__(
        self,
        hass: HomeAssistant,
        session_coord: LiveSessionCoordinator,
        delay_seconds: int = 0,
        bus: LiveBus | None = None,
        config_entry: ConfigEntry | None = None,
        delay_controller: LiveDelayController | None = None,
        live_state: LiveAvailabilityTracker | None = None,
        history_limit: int = 10,
        drivers_coordinator: LiveDriversCoordinator | None = None,
    ) -> None:
        super().__init__(
            hass,
            coordinator_logger("pitstops", suppress_manual=True),
            name="F1 PitStop Coordinator",
            update_interval=None,
            config_entry=config_entry,
        )
        self._session = async_get_clientsession(hass)
        self._session_coord = session_coord
        self._session_live_state = live_state
        self.available = False
        self._bus = bus
        self._config_entry = config_entry
        self._unsubs: list[Callable[[], None]] = []
        self._drivers_unsub: Callable[[], None] | None = None
        self._delay_listener: Callable[[], None] | None = None
        _init_delayed_ingest_state(self)
        self._delay = max(0, int(delay_seconds or 0))
        self._replay_mode = False
        if delay_controller is not None:
            self._delay_listener = delay_controller.add_listener(self.set_delay)
        self._live_state_unsub: Callable[[], None] | None = None
        if live_state is not None:
            self._live_state_unsub = live_state.add_listener(self._handle_live_state)

        self._session_unsub: Callable[[], None] | None = None
        self._session_fingerprint: str | None = None
        self._live_session_key: str | None = None

        self._history_limit = min(
            PITSTOP_MAX_HISTORY_PER_CAR,
            max(1, int(history_limit or PITSTOP_MAX_HISTORY_PER_CAR)),
        )
        self._by_car: dict[str, list[dict]] = {}
        self._dedup: set[tuple] = set()
        self._driver_map: dict[str, dict[str, Any]] = {}
        self._driver_pit_counts: dict[str, int] = {}
        self._lane_partial: dict[str, dict[str, Any]] = {}
        self._deliver_handle: asyncio.Handle | None = None
        self._drivers_coord = drivers_coordinator

        self._state: dict[str, Any] = {
            "total_stops": 0,
            "cars": {},
            "last_update": None,
            "last_reset": dt_util.utcnow().isoformat(timespec="seconds"),
        }

    async def async_close(self, *_):
        _close_unsubs(self._unsubs)
        self._deliver_handle = _cancel_handle(self._deliver_handle)
        self._delay_listener = _call_unsub(self._delay_listener)
        self._live_state_unsub = _call_unsub(self._live_state_unsub)
        self._drivers_unsub = _call_unsub(self._drivers_unsub)
        self._session_unsub = _call_unsub(self._session_unsub)
        _close_delayed_ingest_state(self)

    async def _async_update_data(self):
        return self._state

    def _handle_live_state(self, is_live: bool, reason: str | None) -> None:
        if reason == "init":
            return
        self._replay_mode = _is_replay_delay_reason(reason)
        if self._replay_mode:
            _clear_delayed_ingest_state(self)
        if _is_no_spoiler_live_state(reason):
            _clear_delayed_ingest_state(self)
            self._lane_partial.clear()
            return
        replay_available = bool(is_live and self._replay_mode)
        auth_live_available = bool(
            is_live
            and not self._replay_mode
            and self._bus is not None
            and getattr(self._bus, "auth_enabled", False)
        )
        self.available = replay_available or auth_live_available
        if not self.available:
            _clear_delayed_ingest_state(self)
            self._reset_store()

    def set_delay(self, seconds: int) -> None:
        _apply_delay_with_queue(self, seconds)

    def _on_sessioninfo(self, payload: dict) -> None:
        session_key = _stream_session_key(payload)
        if session_key is None or session_key == self._live_session_key:
            return
        changed = self._live_session_key is not None
        self._live_session_key = session_key
        if changed:
            self._reset_store()

    def _reset_store(self) -> None:
        self._by_car = {}
        self._dedup = set()
        self._driver_pit_counts = {}
        self._lane_partial = {}
        self._state = {
            "total_stops": 0,
            "cars": {},
            "last_update": None,
            "last_reset": dt_util.utcnow().isoformat(timespec="seconds"),
        }
        with suppress(Exception):
            self.async_set_updated_data(self._state)

    @staticmethod
    def _parse_int(value: Any) -> int | None:
        try:
            if value is None:
                return None
            if isinstance(value, int):
                return value
            text = str(value).strip()
            if not text:
                return None
            if text.isdigit():
                return int(text)
            return int(float(text))
        except Exception:
            return None

    @staticmethod
    def _parse_float(value: Any) -> float | None:
        try:
            if value is None:
                return None
            if isinstance(value, (int, float)):
                return float(value)
            text = str(value).strip()
            if not text:
                return None
            return float(text)
        except Exception:
            return None

    @staticmethod
    def _normalize_racing_number(value: Any) -> str | None:
        text = str(value or "").strip()
        if (
            not text
            or not text.isdecimal()
            or len(text) > PITSTOP_MAX_RACING_NUMBER_CHARS
        ):
            return None
        parsed = int(text)
        return str(parsed) if parsed > 0 else None

    @staticmethod
    def _bounded_text(value: Any) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        if not text:
            return None
        return text[:PITSTOP_MAX_TEXT_CHARS]

    @staticmethod
    def _dedup_key(
        rn: str,
        lap: int | None,
        timestamp: str | None,
        pit_lane_time: float | None,
        pit_stop_time: float | None,
    ) -> tuple[Any, ...]:
        if timestamp:
            return (rn, "ts", timestamp, pit_lane_time, pit_stop_time)
        return (rn, "no_ts", lap, pit_lane_time, pit_stop_time)

    def _rebuild_pitstop_dedup(self) -> None:
        keys: set[tuple[Any, ...]] = set()
        for rn, stops in (self._by_car or {}).items():
            if not isinstance(stops, list):
                continue
            for stop in stops:
                if not isinstance(stop, dict):
                    continue
                keys.add(
                    self._dedup_key(
                        str(rn),
                        self._parse_int(stop.get("lap")),
                        self._bounded_text(stop.get("timestamp")),
                        self._parse_float(stop.get("pit_lane_time")),
                        self._parse_float(stop.get("pit_stop_time")),
                    )
                )
        self._dedup = keys

    def _schedule_deliver(self) -> None:
        self._deliver()

    def _add_stop(self, racing_number: str, stop: dict) -> bool:
        rn = self._normalize_racing_number(racing_number)
        if rn is None:
            return False
        if rn not in self._by_car and len(self._by_car) >= PITSTOP_MAX_CARS:
            return False
        lap = self._parse_int(stop.get("lap"))
        ts = self._bounded_text(stop.get("timestamp"))
        pit_stop_time = self._parse_float(stop.get("pit_stop_time"))
        pit_lane_time = self._parse_float(stop.get("pit_lane_time"))
        source = stop.get("source", "PitStopSeries")
        lane_only = source == "PitLaneTimeCollection"
        entry = {
            "lap": lap,
            "timestamp": ts,
            "pit_stop_time": pit_stop_time,
            "pit_lane_time": pit_lane_time,
            "pit_delta": None,
            "source": source,
        }
        lst = self._by_car.get(rn, [])
        if lane_only and any(
            item.get("lap") == lap
            and item.get("source", "PitStopSeries") == "PitStopSeries"
            for item in lst
        ):
            return False

        for index, previous in enumerate(lst):
            same_fallback = (
                lane_only
                and previous.get("source") == source
                and previous.get("lap") == lap
            )
            same_series = (
                not lane_only
                and ts is not None
                and previous.get("source", "PitStopSeries") == "PitStopSeries"
                and previous.get("timestamp") == ts
            )
            if not (same_fallback or same_series):
                continue
            if same_series:
                # Corrections can omit unchanged fields; the event timestamp is
                # the identity, whereas different timestamps remain distinct stops.
                entry = {**previous, **{k: v for k, v in entry.items() if k in stop}}
                entry["source"] = "PitStopSeries"
                if previous.get("lap") != entry.get("lap"):
                    entry["pit_delta"] = None
            self._maybe_update_pit_delta(rn, entry)
            updated = [*lst[:index], entry, *lst[index + 1 :]]
            if same_series and entry.get("lap") is not None:
                updated = [
                    item
                    for item in updated
                    if not (
                        item.get("source") == "PitLaneTimeCollection"
                        and item.get("lap") == entry["lap"]
                    )
                ]
            if entry == previous and len(updated) == len(lst):
                return False
            self._by_car[rn] = updated
            self._rebuild_pitstop_dedup()
            return True

        if not lane_only and lap is not None:
            # A collection has no stable stop identifier. Prefer real Series
            # events over an ambiguous car/lap fallback, without attaching its
            # duration or stationary time to an arbitrary event.
            lst = [
                item
                for item in lst
                if not (
                    item.get("source") == "PitLaneTimeCollection"
                    and item.get("lap") == lap
                )
            ]
            if len(lst) != len(self._by_car.get(rn, [])):
                self._by_car[rn] = lst
                self._rebuild_pitstop_dedup()
        key = self._dedup_key(rn, lap, ts, pit_lane_time, pit_stop_time)
        if key in self._dedup:
            return False
        self._maybe_update_pit_delta(rn, entry)
        self._by_car[rn] = [*lst, entry][-self._history_limit :]
        self._rebuild_pitstop_dedup()
        return True

    def _on_bus_pit_lane_times(self, msg: dict) -> None:
        """Keep live lane records after their transient collection entries expire."""
        if (
            not isinstance(msg, dict)
            or self._replay_mode
            or self._live_session_key is None
            or not getattr(self._bus, "auth_enabled", False)
            or _is_no_spoiler_blocked(self)
        ):
            return
        if msg.get("_kf") is True:
            self._lane_partial.clear()
        pit_times = msg.get("PitTimes")
        if not isinstance(pit_times, dict):
            return
        deleted = pit_times.get("_deleted")
        if isinstance(deleted, list):
            for raw_rn in deleted[:PITSTOP_MAX_CARS_PER_PAYLOAD]:
                self._lane_partial.pop(self._normalize_racing_number(raw_rn), None)
        changed = False
        for car_index, (raw_rn, update) in enumerate(pit_times.items()):
            if car_index >= PITSTOP_MAX_CARS_PER_PAYLOAD:
                break
            rn = self._normalize_racing_number(raw_rn)
            if rn is None or not isinstance(update, dict):
                continue
            if (
                "RacingNumber" in update
                and self._normalize_racing_number(update["RacingNumber"]) != rn
            ):
                continue
            if (
                rn not in self._lane_partial
                and len(self._lane_partial) >= PITSTOP_MAX_CARS
            ):
                continue
            partial = dict(self._lane_partial.get(rn, {}))
            if "Lap" in update:
                raw_lap = update["Lap"]
                lap = (
                    int(str(raw_lap).strip())
                    if not isinstance(raw_lap, bool)
                    and isinstance(raw_lap, (int, str))
                    and str(raw_lap).strip().isdecimal()
                    else None
                )
                if lap is None or lap < 1:
                    self._lane_partial.pop(rn, None)
                    continue
                if lap != partial.get("lap"):
                    partial = {"lap": lap}
            if "Duration" in update:
                raw_duration = update["Duration"]
                duration = (
                    self._parse_float(raw_duration)
                    if not isinstance(raw_duration, bool)
                    else None
                )
                if duration is None or not math.isfinite(duration) or duration <= 0:
                    partial.pop("pit_lane_time", None)
                else:
                    partial["pit_lane_time"] = duration
            self._lane_partial[rn] = partial
            if "lap" not in partial or "pit_lane_time" not in partial:
                continue
            changed |= self._add_stop(
                rn,
                {
                    **partial,
                    "timestamp": None,
                    "pit_stop_time": None,
                    "source": "PitLaneTimeCollection",
                },
            )
        if changed:
            self._schedule_deliver()

    def _ingest_pitstopseries(self, msg: dict) -> None:
        pit_times = (msg or {}).get("PitTimes")
        if not isinstance(pit_times, dict):
            return
        processed_entries = 0
        for car_index, (rn, entries) in enumerate(pit_times.items()):
            if car_index >= PITSTOP_MAX_CARS_PER_PAYLOAD:
                break
            if processed_entries >= PITSTOP_MAX_ENTRIES_PER_PAYLOAD:
                break
            if isinstance(entries, list):
                iterable = entries
            elif isinstance(entries, dict):
                iterable = entries.values()
            else:
                continue
            for item in iterable:
                if processed_entries >= PITSTOP_MAX_ENTRIES_PER_PAYLOAD:
                    break
                processed_entries += 1
                if not isinstance(item, dict):
                    continue
                pitstop = item.get("PitStop")
                if not isinstance(pitstop, dict):
                    continue
                self._add_stop(
                    pitstop.get("RacingNumber") or rn,
                    {
                        **{
                            field: pitstop[key]
                            for field, key in (
                                ("lap", "Lap"),
                                ("pit_stop_time", "PitStopTime"),
                                ("pit_lane_time", "PitLaneTime"),
                            )
                            if key in pitstop
                        },
                        **(
                            {"timestamp": item["Timestamp"]}
                            if "Timestamp" in item
                            else {}
                        ),
                    },
                )

    def _on_driverlist(self, payload: dict) -> None:
        """Merge DriverList into an rn -> {tla,name,team} mapping."""
        if not isinstance(payload, dict):
            return
        for rn, info in (payload or {}).items():
            if not isinstance(info, dict):
                continue
            racing_number = self._normalize_racing_number(
                info.get("RacingNumber") or rn
            )
            if racing_number is None:
                continue
            self._driver_map[racing_number] = {
                "tla": self._bounded_text(info.get("Tla")),
                "name": self._bounded_text(
                    info.get("FullName") or info.get("BroadcastName")
                ),
                "team": self._bounded_text(info.get("TeamName")),
            }

    def _seed_driver_map_from_ergast(self) -> None:
        """Fallback identity mapping using Ergast/Jolpica driver standings.

        This is especially important in replay mode where only one stream dump
        (e.g. PitStopSeries) is replayed, meaning DriverList frames are absent.
        """
        _seed_driver_map_from_ergast(
            self.hass,
            self._config_entry,
            self._driver_map,
        )

    def _on_bus_pitstopseries(self, msg: dict) -> None:
        if not isinstance(msg, dict):
            return
        self._ingest_pitstopseries(msg)
        self._schedule_deliver()

    def _deliver(self) -> None:
        if _is_no_spoiler_blocked(self):
            return
        self._refresh_pit_deltas()
        cars: dict[str, Any] = {}
        total = 0
        try:
            car_numbers: set[str] = set()
            for rn in self._by_car or {}:
                normalized = self._normalize_racing_number(rn)
                if normalized is not None:
                    car_numbers.add(normalized)
            for rn, count in (self._driver_pit_counts or {}).items():
                normalized = self._normalize_racing_number(rn)
                if normalized is not None and int(count or 0) > 0:
                    car_numbers.add(normalized)
            sorted_car_numbers = sorted(car_numbers, key=int)[:PITSTOP_MAX_CARS]
            for rn, stops in sorted(
                ((rn, self._by_car.get(rn, [])) for rn in sorted_car_numbers),
                key=lambda kv: int(str(kv[0])),
            ):
                lst = deepcopy(stops or [])
                fallback_count = int(self._driver_pit_counts.get(str(rn), 0))
                stop_count = max(len(lst), fallback_count)
                ident = self._get_identity(str(rn))
                cars[str(rn)] = {
                    "tla": ident.get("tla"),
                    "name": ident.get("name"),
                    "team": ident.get("team"),
                    "count": stop_count,
                    "stops": lst,
                }
                total += stop_count
        except Exception:
            cars = {}
            combined: dict[str, list[dict[str, Any]]] = {}
            for rn, stops in (self._by_car or {}).items():
                normalized = self._normalize_racing_number(rn)
                if normalized is not None:
                    combined[normalized] = stops
            for rn, count in (self._driver_pit_counts or {}).items():
                normalized = self._normalize_racing_number(rn)
                if normalized is not None and int(count or 0) > 0:
                    combined.setdefault(normalized, self._by_car.get(normalized, []))
            for rn in sorted(combined, key=int)[:PITSTOP_MAX_CARS]:
                stops = combined.get(rn, [])
                cars[rn] = {
                    "count": max(
                        len(stops or []),
                        int(self._driver_pit_counts.get(rn, 0)),
                    ),
                    "stops": deepcopy(stops or []),
                }
            try:
                total = sum(
                    v.get("count", 0) for v in cars.values() if isinstance(v, dict)
                )
            except Exception:
                total = 0

        self._state = {
            "total_stops": int(total),
            "cars": cars,
            "last_update": dt_util.utcnow().isoformat(timespec="seconds"),
            "last_reset": self._state.get("last_reset"),
        }
        self.async_set_updated_data(self._state)

    async def async_config_entry_first_refresh(self):
        await super().async_config_entry_first_refresh()
        # Seed identity mapping from Ergast/Jolpica so replay mode still shows TLA/name/team.
        self._seed_driver_map_from_ergast()
        # Reset when LiveTiming index changes (session/weekend rollover)
        try:
            self._session_fingerprint = _compute_session_fingerprint(
                getattr(self._session_coord, "data", None)
            )
            self._session_unsub = self._session_coord.async_add_listener(
                self._on_session_index_update
            )
        except Exception:
            self._session_unsub = None
        # Subscribe to shared live bus streams
        bus = self._bus or self.hass.data.get(DOMAIN, {}).get("live_bus")
        with suppress(Exception):
            self._unsubs.append(
                bus.subscribe(
                    "SessionInfo", _wrap_delayed_handler(self, self._on_sessioninfo)
                )
            )
        with suppress(Exception):
            self._unsubs.append(
                bus.subscribe(
                    "DriverList", _wrap_delayed_handler(self, self._on_driverlist)
                )
            )  # type: ignore[attr-defined]
        with suppress(Exception):
            self._unsubs.append(
                bus.subscribe(
                    "PitStopSeries",
                    _wrap_delayed_handler(self, self._on_bus_pitstopseries),
                )
            )
        with suppress(Exception):
            self._unsubs.append(
                bus.subscribe(
                    "PitLaneTimeCollection",
                    _wrap_delayed_handler(self, self._on_bus_pit_lane_times),
                )
            )
        if self._drivers_coord is not None:
            try:
                self._drivers_unsub = self._drivers_coord.async_add_listener(
                    self._on_drivers_update
                )
            except Exception:
                self._drivers_unsub = None
        seeded = self._refresh_pit_counts_from_coordinator()
        if self._refresh_driver_map_from_coordinator():
            seeded = True
        if self._refresh_pit_deltas():
            seeded = True
        if seeded:
            self._schedule_deliver()

    def _on_drivers_update(self) -> None:
        changed = self._refresh_pit_counts_from_coordinator()
        if self._refresh_pit_deltas():
            changed = True
        if self._refresh_driver_map_from_coordinator():
            changed = True
        if changed:
            self._schedule_deliver()

    def _refresh_pit_counts_from_coordinator(self) -> bool:
        if not self._drivers_coord:
            return False
        data = self._drivers_coord.data
        if not isinstance(data, dict):
            return False
        drivers = data.get("drivers")
        if not isinstance(drivers, dict):
            return False
        next_counts: dict[str, int] = {}
        for rn, info in drivers.items():
            if len(next_counts) >= PITSTOP_MAX_CARS:
                break
            if not isinstance(info, dict):
                continue
            normalized = self._normalize_racing_number(rn)
            if normalized is None:
                continue
            timing = info.get("timing")
            if not isinstance(timing, dict):
                continue
            pit_stops = self._parse_int(timing.get("pit_stops"))
            if pit_stops is None:
                continue
            next_counts[normalized] = max(0, pit_stops)
        if next_counts == self._driver_pit_counts:
            return False
        self._driver_pit_counts = next_counts
        return True

    def _refresh_driver_map_from_coordinator(self) -> bool:
        updated = False
        if not self._drivers_coord:
            return False
        data = self._drivers_coord.data
        if not isinstance(data, dict):
            return False
        drivers = data.get("drivers")
        if not isinstance(drivers, dict):
            return False
        for rn, info in drivers.items():
            if not isinstance(info, dict):
                continue
            key = self._normalize_racing_number(rn)
            if key is None:
                continue
            identity = info.get("identity")
            if not isinstance(identity, dict):
                continue
            entry = self._driver_map.setdefault(key, {})
            new_tla = self._bounded_text(identity.get("tla"))
            new_name = self._bounded_text(identity.get("name"))
            new_team = self._bounded_text(identity.get("team"))
            if new_tla and entry.get("tla") != new_tla:
                entry["tla"] = new_tla
                updated = True
            if new_name and entry.get("name") != new_name:
                entry["name"] = new_name
                updated = True
            if new_team and entry.get("team") != new_team:
                entry["team"] = new_team
                updated = True
        return updated

    def _get_identity(self, rn: str) -> dict[str, Any]:
        ident = (
            self._driver_map.get(str(rn), {})
            if isinstance(self._driver_map, dict)
            else {}
        )
        if ident.get("tla") or ident.get("name") or ident.get("team"):
            return ident
        if not self._drivers_coord:
            return ident
        data = self._drivers_coord.data
        if not isinstance(data, dict):
            return ident
        drivers = data.get("drivers")
        if not isinstance(drivers, dict):
            return ident
        info = drivers.get(str(rn))
        if not isinstance(info, dict):
            return ident
        identity = info.get("identity")
        if not isinstance(identity, dict):
            return ident
        return {
            "tla": self._bounded_text(identity.get("tla")),
            "name": self._bounded_text(identity.get("name")),
            "team": self._bounded_text(identity.get("team")),
        }

    def _refresh_pit_deltas(self) -> bool:
        changed = False
        if not self._drivers_coord:
            return False
        for rn, stops in (self._by_car or {}).items():
            if not isinstance(stops, list):
                continue
            for stop in stops:
                if not isinstance(stop, dict):
                    continue
                if self._maybe_update_pit_delta(str(rn), stop):
                    changed = True
        return changed

    def _maybe_update_pit_delta(self, rn: str, stop: dict) -> bool:
        if stop.get("pit_delta") is not None:
            return False
        delta = self._compute_pit_delta(rn, stop)
        if delta is None:
            with suppress(Exception):
                lap = self._parse_int(stop.get("lap"))
                if lap is not None:
                    laps = self._get_lap_history(rn) or {}
                    if str(lap + 1) not in laps:
                        _LOGGER.debug(
                            "Pit delta pending for %s (lap %s): waiting for lap %s time",
                            rn,
                            lap,
                            lap + 1,
                        )
            return False
        stop["pit_delta"] = delta
        with suppress(Exception):
            lap = self._parse_int(stop.get("lap"))
            _LOGGER.debug(
                "Pit delta computed for %s (lap %s): %.3fs",
                rn,
                lap if lap is not None else "?",
                delta,
            )
        return True

    def _compute_pit_delta(self, rn: str, stop: dict) -> float | None:
        lap = self._parse_int(stop.get("lap"))
        if lap is None:
            return None
        laps = self._get_lap_history(rn)
        if not laps:
            return None
        pit_secs = self._select_pit_lap_secs(laps, lap)
        if pit_secs is None:
            return None
        normal_secs = self._select_reference_lap_secs(laps, lap)
        if normal_secs is None:
            return None
        return round(pit_secs - normal_secs, 3)

    def _get_lap_history(self, rn: str) -> dict[str, str] | None:
        if not self._drivers_coord:
            return None
        data = self._drivers_coord.data
        if not isinstance(data, dict):
            return None
        drivers = data.get("drivers")
        if not isinstance(drivers, dict):
            return None
        info = drivers.get(str(rn))
        if not isinstance(info, dict):
            return None
        lap_history = info.get("lap_history")
        if not isinstance(lap_history, dict):
            return None
        laps = lap_history.get("laps")
        if not isinstance(laps, dict):
            return None
        return laps

    @staticmethod
    def _select_pit_lap_secs(laps: dict[str, str], lap: int) -> float | None:
        next_lap_time = laps.get(str(lap + 1))
        if next_lap_time is None:
            return None
        candidates: list[float] = []
        for lap_time in (laps.get(str(lap)), next_lap_time):
            lap_secs = LiveDriversCoordinator._parse_laptime_secs(lap_time)
            if lap_secs is not None:
                candidates.append(lap_secs)
        if not candidates:
            return None
        return max(candidates)

    @staticmethod
    def _select_reference_lap_secs(laps: dict[str, str], lap: int) -> float | None:
        candidates: list[float] = []
        for offset in (1, 2, 3):
            lap_time = laps.get(str(lap - offset))
            lap_secs = LiveDriversCoordinator._parse_laptime_secs(lap_time)
            if lap_secs is not None:
                candidates.append(lap_secs)
        if not candidates:
            for offset in (2, 3, 4):
                lap_time = laps.get(str(lap + offset))
                lap_secs = LiveDriversCoordinator._parse_laptime_secs(lap_time)
                if lap_secs is not None:
                    candidates.append(lap_secs)
        if not candidates:
            return None
        candidates.sort()
        mid = len(candidates) // 2
        if len(candidates) % 2 == 1:
            return candidates[mid]
        return (candidates[mid - 1] + candidates[mid]) / 2.0


class ChampionshipPredictionCoordinator(
    _SessionFingerprintMixin, DataUpdateCoordinator
):
    """Coordinator for ChampionshipPrediction updates using SignalR.

    Maintains merged state across incremental payloads:
        data = {
          "drivers": { rn: {...merged fields...}, ... },
          "teams": { team_key: {...merged fields...}, ... },
          "predicted_driver_p1": { "racing_number": str|None, "tla": str|None, "points": float|None, "entry": dict|None },
          "predicted_team_p1": { "team_key": str|None, "team_name": str|None, "points": float|None, "entry": dict|None },
          "last_update": ISO string,
        }
    """

    def __init__(
        self,
        hass: HomeAssistant,
        session_coord: LiveSessionCoordinator,
        delay_seconds: int = 0,
        bus: LiveBus | None = None,
        config_entry: ConfigEntry | None = None,
        delay_controller: LiveDelayController | None = None,
        live_state: LiveAvailabilityTracker | None = None,
    ) -> None:
        super().__init__(
            hass,
            coordinator_logger("championship_prediction", suppress_manual=True),
            name="F1 Championship Prediction Coordinator",
            update_interval=None,
            config_entry=config_entry,
        )
        self._session = async_get_clientsession(hass)
        self._session_coord = session_coord
        self._session_live_state = live_state
        self.available = False
        self._bus = bus
        self._config_entry = config_entry

        self._unsubs: list[Callable[[], None]] = []
        self._delay_listener: Callable[[], None] | None = None
        _init_delayed_ingest_state(self)
        self._delay = max(0, int(delay_seconds or 0))
        self._replay_mode = False
        if delay_controller is not None:
            self._delay_listener = delay_controller.add_listener(self.set_delay)

        self._live_state_unsub: Callable[[], None] | None = None
        if live_state is not None:
            self._live_state_unsub = live_state.add_listener(self._handle_live_state)

        self._session_unsub: Callable[[], None] | None = None
        self._session_fingerprint: str | None = None

        self._drivers: dict[str, dict[str, Any]] = {}
        self._teams: dict[str, dict[str, Any]] = {}
        self._driver_map: dict[str, dict[str, Any]] = {}
        self._prediction_session_key: str | None = None
        self._prediction_meeting_key: str | None = None
        self._prediction_session_info: dict[str, Any] = {}
        self._prediction_session_kind: str | None = None
        self.delivery_revision = 0

        self._deliver_handle: asyncio.Handle | None = None
        self._state: dict[str, Any] = {
            "drivers": {},
            "teams": {},
            "predicted_driver_p1": {
                "racing_number": None,
                "tla": None,
                "points": None,
                "entry": None,
            },
            "predicted_team_p1": {
                "team_key": None,
                "team_name": None,
                "points": None,
                "entry": None,
            },
            "last_update": None,
            "session_key": None,
            "session_type": None,
            "prediction_status": "waiting_for_session",
        }

    async def async_close(self, *_):
        _close_unsubs(self._unsubs)
        self._deliver_handle = _cancel_handle(self._deliver_handle)
        self._delay_listener = _call_unsub(self._delay_listener)
        self._live_state_unsub = _call_unsub(self._live_state_unsub)
        self._session_unsub = _call_unsub(self._session_unsub)
        _close_delayed_ingest_state(self)

    async def _async_update_data(self):
        return self._state

    def _handle_live_state(self, is_live: bool, reason: str | None) -> None:
        if reason == "init":
            return
        self._replay_mode = _is_replay_delay_reason(reason)
        if self._replay_mode:
            _clear_delayed_ingest_state(self)
        if _is_no_spoiler_live_state(reason):
            _clear_delayed_ingest_state(self)
            return
        replay_available = bool(is_live and self._replay_mode)
        auth_live_available = bool(
            is_live
            and not self._replay_mode
            and self._bus is not None
            and self._bus.auth_enabled
        )
        self.available = replay_available or auth_live_available
        if not self.available:
            _clear_delayed_ingest_state(self)
            self._reset_store()
        else:
            # Reconnection makes the source available before fresh SessionInfo.
            # Publish that pending state even when unbound predictions are dropped.
            self._schedule_deliver()

    def set_delay(self, seconds: int) -> None:
        _apply_delay_with_queue(self, seconds)

    def _reset_store(self) -> None:
        self._drivers = {}
        self._teams = {}
        self._driver_map = {}
        self._prediction_session_key = None
        self._prediction_meeting_key = None
        self._prediction_session_info = {}
        self._prediction_session_kind = None
        self._state = {
            "drivers": {},
            "teams": {},
            "predicted_driver_p1": {
                "racing_number": None,
                "tla": None,
                "points": None,
                "entry": None,
            },
            "predicted_team_p1": {
                "team_key": None,
                "team_name": None,
                "points": None,
                "entry": None,
            },
            "last_update": None,
            "session_key": None,
            "session_type": None,
            "prediction_status": "waiting_for_session",
        }
        with suppress(Exception):
            self.async_set_updated_data(self._state)

    def _on_session_info(self, payload: Any) -> None:
        """Bind eligibility to delivered session metadata, preserving sparse deltas."""
        if not isinstance(payload, dict):
            return
        raw_key = payload.get("Key", payload.get("SessionKey"))
        key = str(raw_key).strip() if raw_key is not None else None
        meeting = payload.get("Meeting")
        raw_meeting = meeting.get("Key") if isinstance(meeting, dict) else None
        meeting_key = str(raw_meeting).strip() if raw_meeting is not None else None
        changed = (
            key is not None
            and self._prediction_session_key is not None
            and key != self._prediction_session_key
        ) or (
            meeting_key is not None
            and self._prediction_meeting_key is not None
            and meeting_key != self._prediction_meeting_key
        )
        if changed:
            # Earlier callbacks have already been delivered in receipt order.
            # Keep later queued frames: they belong after this boundary.
            self._reset_store()
        if key:
            self._prediction_session_key = key
        if meeting_key:
            self._prediction_meeting_key = meeting_key
        for field in ("Type", "Name"):
            value = payload.get(field)
            if isinstance(value, str) and value.strip():
                self._prediction_session_info[field] = value.strip()
        text = " ".join(self._prediction_session_info.values()).lower()
        if any(
            word in text for word in ("qualifying", "shootout", "practice", "testing")
        ):
            kind = "other"
        elif "sprint" in text:
            kind = "sprint"
        elif "race" in text:
            kind = "race"
        else:
            kind = None
        self._prediction_session_kind = kind
        self._schedule_deliver()

    def _prediction_status(self) -> str:
        if not self._prediction_session_key or self._prediction_session_kind is None:
            return "waiting_for_session"
        if self._prediction_session_kind not in {"race", "sprint"}:
            return "not_applicable"
        return "ready" if self._drivers or self._teams else "waiting_for_prediction"

    @property
    def prediction_context(self) -> dict[str, str | None]:
        """Return the delivered identity required for restoring prediction state."""
        return {
            "session_key": self._prediction_session_key,
            "session_type": self._prediction_session_kind,
        }

    def _schedule_deliver(self) -> None:
        self._deliver()

    @staticmethod
    def _deep_merge(dst: object, src: dict[str, Any]) -> dict[str, Any]:
        """Copy changed branches so a delta cannot rewrite published HA states."""
        merged = dst.copy() if isinstance(dst, dict) else {}
        for key, value in src.items():
            if isinstance(value, dict):
                value = ChampionshipPredictionCoordinator._deep_merge(
                    merged.get(key), value
                )
            merged[key] = value
        return merged

    def _ingest_prediction(self, msg: dict) -> None:
        if not isinstance(msg, dict):
            return
        drivers = msg.get("Drivers")
        if isinstance(drivers, dict):
            for key, patch in drivers.items():
                if not isinstance(patch, dict):
                    continue
                rn = str(patch.get("RacingNumber") or key).strip()
                if not rn:
                    continue
                cur = self._drivers.get(rn) or {"RacingNumber": rn}
                self._drivers[rn] = self._deep_merge(cur, patch)

        teams = msg.get("Teams")
        if isinstance(teams, dict):
            for team_key, patch in teams.items():
                if not isinstance(patch, dict):
                    continue
                tk = str(team_key).strip()
                if not tk:
                    continue
                cur = self._teams.get(tk) or {"TeamKey": tk}
                self._teams[tk] = self._deep_merge(cur, patch)

    def _on_driverlist(self, payload: dict) -> None:
        if not isinstance(payload, dict):
            return
        for rn, info in (payload or {}).items():
            if not isinstance(info, dict):
                continue
            racing_number = str(info.get("RacingNumber") or rn).strip()
            if not racing_number:
                continue
            current = self._driver_map.get(racing_number) or {}
            tla = info.get("Tla")
            name = info.get("FullName") or info.get("BroadcastName")
            team = info.get("TeamName")
            self._driver_map[racing_number] = {
                "tla": tla if tla not in (None, "") else current.get("tla"),
                "name": name if name not in (None, "") else current.get("name"),
                "team": team if team not in (None, "") else current.get("team"),
            }
        # identity update can change sensor state even without prediction deltas
        self._schedule_deliver()

    def _seed_driver_map_from_ergast(self) -> None:
        """Fallback identity mapping using Ergast/Jolpica driver standings (replay-friendly)."""
        _seed_driver_map_from_ergast(
            self.hass,
            self._config_entry,
            self._driver_map,
        )

    @staticmethod
    def _to_int(value: Any) -> int | None:
        try:
            if value is None:
                return None
            if isinstance(value, int):
                return value
            text = str(value).strip()
            if not text:
                return None
            if text.isdigit():
                return int(text)
            return int(float(text))
        except Exception:
            return None

    @staticmethod
    def _to_float(value: Any) -> float | None:
        try:
            if value is None:
                return None
            if isinstance(value, (int, float)):
                return float(value)
            text = str(value).strip()
            if not text:
                return None
            return float(text)
        except Exception:
            return None

    def _pick_predicted_driver_p1(self) -> tuple[str | None, dict | None]:
        best_rn = None
        best_entry = None
        best_pos = None
        for rn, entry in (self._drivers or {}).items():
            if not isinstance(entry, dict):
                continue
            pos = self._to_int(entry.get("PredictedPosition"))
            if pos is None:
                continue
            if best_pos is None or pos < best_pos:
                best_pos = pos
                best_rn = str(entry.get("RacingNumber") or rn)
                best_entry = entry
        return best_rn, best_entry

    def _pick_predicted_team_p1(self) -> tuple[str | None, dict | None]:
        best_key = None
        best_entry = None
        best_pos = None
        for key, entry in (self._teams or {}).items():
            if not isinstance(entry, dict):
                continue
            pos = self._to_int(entry.get("PredictedPosition"))
            if pos is None:
                continue
            if best_pos is None or pos < best_pos:
                best_pos = pos
                best_key = str(entry.get("TeamKey") or key)
                best_entry = entry
        return best_key, best_entry

    def _deliver(self) -> None:
        if _is_no_spoiler_blocked(self):
            return

        if self._prediction_status() in {"waiting_for_session", "not_applicable"}:
            self._drivers.clear()
            self._teams.clear()
        p1_rn, p1_entry = self._pick_predicted_driver_p1()
        ident = self._driver_map.get(str(p1_rn), {}) if p1_rn else {}
        p1_tla = ident.get("tla") if isinstance(ident, dict) else None
        p1_pts = (
            self._to_float((p1_entry or {}).get("PredictedPoints"))
            if isinstance(p1_entry, dict)
            else None
        )

        t1_key, t1_entry = self._pick_predicted_team_p1()
        team_name = None
        if isinstance(t1_entry, dict):
            team_name = t1_entry.get("TeamName") or t1_entry.get("teamName")
        if not team_name and t1_key:
            team_name = str(t1_key)
        t1_pts = (
            self._to_float((t1_entry or {}).get("PredictedPoints"))
            if isinstance(t1_entry, dict)
            else None
        )

        self._state = {
            "drivers": dict(self._drivers),
            "teams": dict(self._teams),
            "predicted_driver_p1": {
                "racing_number": p1_rn,
                "tla": p1_tla,
                "points": p1_pts,
                "entry": dict(p1_entry) if isinstance(p1_entry, dict) else None,
            },
            "predicted_team_p1": {
                "team_key": t1_key,
                "team_name": team_name,
                "points": t1_pts,
                "entry": dict(t1_entry) if isinstance(t1_entry, dict) else None,
            },
            "last_update": dt_util.utcnow().isoformat(timespec="seconds"),
            "session_key": self._prediction_session_key,
            "session_type": self._prediction_session_kind,
            "prediction_status": self._prediction_status(),
        }
        if self._state["prediction_status"] == "ready":
            self.delivery_revision += 1
        self.async_set_updated_data(self._state)

    def _on_bus_message(self, msg: dict) -> None:
        if not isinstance(msg, dict):
            return
        if self._prediction_status() in {"waiting_for_session", "not_applicable"}:
            return
        self._ingest_prediction(msg)
        self._schedule_deliver()

    async def async_config_entry_first_refresh(self):
        await super().async_config_entry_first_refresh()
        # Driver identity does not establish session eligibility.
        self._seed_driver_map_from_ergast()
        # Reset on index/session rollover
        try:
            self._session_fingerprint = _compute_session_fingerprint(
                getattr(self._session_coord, "data", None)
            )
            self._session_unsub = self._session_coord.async_add_listener(
                self._on_session_index_update
            )
        except Exception:
            self._session_unsub = None
        # Subscriptions
        bus = self._bus or self.hass.data.get(DOMAIN, {}).get("live_bus")
        with suppress(Exception):
            self._unsubs.append(
                bus.subscribe(
                    "SessionInfo", _wrap_delayed_handler(self, self._on_session_info)
                )
            )
        with suppress(Exception):
            self._unsubs.append(
                bus.subscribe(
                    "ChampionshipPrediction",
                    _wrap_delayed_handler(self, self._on_bus_message),
                )
            )
        with suppress(Exception):
            self._unsubs.append(
                bus.subscribe(
                    "DriverList", _wrap_delayed_handler(self, self._on_driverlist)
                )
            )


class LiveDriversCoordinator(DataUpdateCoordinator):
    """Coordinator aggregating DriverList, TimingData, TimingAppData, LapCount and SessionStatus.

    Exposes a consolidated structure suitable for sensors:
    data = {
      "drivers": {
         rn: {
            "identity": {"tla","name","team","team_color","racing_number"},
            "timing": {"position","gap_to_leader","interval","last_lap","best_lap","in_pit","pit_out","pit_stops","retired","stopped","status_code"},
            "tyres": {"compound","stint_laps","new"},
            "laps": {"lap_current","lap_total"},
            "sectors": {
               "current": {
                  0: {"time": float|None, "overall_fastest": bool|None, "personal_fastest": bool|None},
                  1: {"time": float|None, "overall_fastest": bool|None, "personal_fastest": bool|None},
                  2: {"time": float|None, "overall_fastest": bool|None, "personal_fastest": bool|None},
               },
               "best": {0: float|None, 1: float|None, 2: float|None},
            },
         },
      },
      "leader_rn": rn | None,
      "lap_current": int | None,
      "lap_total": int | None,
      "session_status": dict | None,
      "track_status": str | None,
      "frozen": bool,
      "fastest_lap": {
         "racing_number": str | None,
         "lap": int | None,
         "time": str | None,
         "time_secs": float | None,
         "tla": str | None,
         "name": str | None,
         "team": str | None,
         "team_color": str | None,
      },
    }
    """

    _TYRE_DATA_WARNING_THRESHOLD_S = 300.0

    def __init__(
        self,
        hass: HomeAssistant,
        session_coord: LiveSessionCoordinator,
        delay_seconds: int = 0,
        bus: LiveBus | None = None,
        config_entry: ConfigEntry | None = None,
        delay_controller: LiveDelayController | None = None,
        live_state: LiveAvailabilityTracker | None = None,
        starting_grid: StartingGridCoordinator | None = None,
    ) -> None:
        super().__init__(
            hass,
            coordinator_logger("live_drivers", suppress_manual=True),
            name="F1 Live Drivers Coordinator",
            update_interval=None,
            config_entry=config_entry,
        )
        self._session = async_get_clientsession(hass)
        self._session_coord = session_coord
        self._session_live_state = live_state
        self._deliver_handle: asyncio.Handle | None = None
        self._bus = bus
        self._unsubs: list[Callable[[], None]] = []
        self._delay_listener: Callable[[], None] | None = None
        self._session_unsub: Callable[[], None] | None = None
        self._session_fingerprint: str | None = None
        self._live_session_key: str | None = None
        # Keep explicit evidence separate from lap-history fallbacks. A Line
        # delta can resolve a duplicate GridPos for a different driver.
        self._starting_grid = starting_grid
        self._grid_evidence: dict[str, tuple[int, int | None]] = {}
        self._grid_positions: dict[str, int | None] = {}
        self._grid_stream = GridStream()
        _init_delayed_ingest_state(self)
        self._delay = max(0, int(delay_seconds or 0))
        self._replay_mode = False
        entry_id = config_entry.entry_id if config_entry is not None else None
        self._minisectors = MiniSectorStateStore(entry_id=entry_id)
        self._sector_bests = SectorBests()
        self._push_laps = PushLapTracker()
        self._push_lap_publication_keys: dict[str, tuple] = {}
        if delay_controller is not None:
            self._delay_listener = delay_controller.add_listener(self.set_delay)
        self.available = True
        self._tyre_live_started_mono: float | None = None
        self._tyre_first_compound_logged = False
        self._tyre_missing_warning_logged = False
        self._state: dict[str, Any] = {
            "drivers": {},
            "lap_history_session_type": None,
            "race_trace_observation": pending_observation(),
            "leader_rn": None,
            "lap_current": None,
            "lap_total": None,
            "session_status": None,
            "track_status": None,
            "frozen": False,
            "tyre_statistics": {},
            "fastest_lap": self._empty_fastest_lap(),
        }
        self._live_state_unsub: Callable[[], None] | None = None
        if live_state is not None:
            self._live_state_unsub = live_state.add_listener(self._handle_live_state)

        if starting_grid is not None:
            self._unsubs.append(starting_grid.async_add_listener(self._grid_updated))

    async def async_close(self, *_):
        for u in list(self._unsubs):
            with suppress(Exception):
                u()
        self._unsubs.clear()
        if self._deliver_handle:
            with suppress(Exception):
                self._deliver_handle.cancel()
            self._deliver_handle = None
        if self._delay_listener:
            with suppress(Exception):
                self._delay_listener()
            self._delay_listener = None
        if self._session_unsub:
            with suppress(Exception):
                self._session_unsub()
            self._session_unsub = None
        if self._live_state_unsub:
            with suppress(Exception):
                self._live_state_unsub()
            self._live_state_unsub = None
        _close_delayed_ingest_state(self)
        self._minisectors.close()

    async def _async_update_data(self):
        return self._state

    def minisector_snapshot(self) -> dict[str, Any]:
        """Return internal segment state without adding Home Assistant state data."""
        return self._minisectors.snapshot()

    @property
    def minisector_store(self) -> MiniSectorStateStore:
        """Expose the entry-owned store to the shared WebSocket transport."""
        return self._minisectors

    def _current_session_fingerprint(self) -> str | None:
        fingerprint = _compute_session_fingerprint(
            getattr(self._session_coord, "data", None)
        )
        if fingerprint is None:
            return None
        return hashlib.sha256(fingerprint.encode()).hexdigest()[:16]

    def _on_session_index_update(self) -> None:
        fingerprint = self._current_session_fingerprint()
        if fingerprint is None or fingerprint == self._session_fingerprint:
            return
        changed = self._session_fingerprint is not None
        self._session_fingerprint = fingerprint
        if _stream_owns_session_data(self._session_live_state):
            return
        if changed:
            _clear_delayed_ingest_state(self)
        self._minisectors.set_session(fingerprint)

    def reset_for_replay(self) -> None:
        """Discard replay-sensitive driver and segment state before rebuilding."""
        _clear_delayed_ingest_state(self)
        self._live_session_key = None
        self._reset_session_state("replay_reset")

    def _on_sessioninfo(self, payload: dict) -> None:
        if not isinstance(payload, dict):
            return
        session_key = _stream_session_key(payload)
        if session_key is not None and session_key != self._live_session_key:
            changed = self._live_session_key is not None
            self._live_session_key = session_key
            if changed:
                self._reset_session_state("session_change")
        if "Status" in payload or "Started" in payload:
            self._grid_stream.observe_status(payload)
        changed = False
        if "Type" in payload:
            raw_type = payload["Type"]
            session_type = (
                raw_type.strip() or None if isinstance(raw_type, str) else None
            )
            if self._state.get("lap_history_session_type") != session_type:
                self._state["lap_history_session_type"] = session_type
                changed = True
        self._push_laps.update("SessionInfo", payload)
        if self._publish_push_laps() or changed:
            self._schedule_deliver()

    def _reset_session_state(self, reason: str) -> None:
        """Clear previous-session timing without dropping queued current-session frames."""
        self._clear_grid_reference()
        self._grid_stream = GridStream()
        if self._deliver_handle is not None:
            self._deliver_handle.cancel()
            self._deliver_handle = None
        self._minisectors.reset(
            reason,
            source="replay" if self._replay_mode else "live",
        )
        self._push_laps.reset()
        self._sector_bests = SectorBests()
        self._state = {
            "drivers": {},
            "lap_history_session_type": None,
            "race_trace_observation": pending_observation(),
            "leader_rn": None,
            "lap_current": None,
            "lap_total": None,
            "session_status": None,
            "track_status": None,
            "frozen": False,
            "tyre_statistics": {},
            "fastest_lap": self._empty_fastest_lap(),
        }
        self.async_set_updated_data(self._state)

    def _clear_grid_reference(self) -> None:
        self._grid_stream.lines.clear()
        self._grid_stream.cleared.clear()
        self._grid_evidence.clear()
        self._grid_positions.clear()

    @property
    def modular_starting_grid_reference(self) -> dict[str, Any] | None:
        """Share the driver's resolved grid, never an inferred running order."""
        if not self._grid_positions or None in self._grid_positions.values():
            return None
        return {
            "source": "TimingAppData.GridPos",
            "session_key": self._live_session_key,
            "grid": [
                {"racing_number": rn, "grid_position": position}
                for rn, position in sorted(
                    self._grid_positions.items(), key=lambda item: (item[1], item[0])
                )
            ],
        }

    def _can_infer_grid(self, rn: str, history: dict) -> bool:
        """A missing grid may be inferred only until the feed supplies a verdict."""
        return (
            history.get("grid_position") is None
            and rn not in self._grid_evidence
            and rn not in self._grid_stream.cleared
        )

    def _grid_updated(self) -> None:
        """Retry an ambiguous live grid after the existing archive fetch."""
        if None in self._grid_positions.values() and self._apply_grid():
            self._schedule_deliver()

    def _apply_grid(self) -> bool:
        resolved = resolve_grid_positions(self._grid_evidence)
        if (
            None in resolved.values()
            and self._starting_grid is not None
            and self._live_session_key
            and self._grid_stream.started
            and not self._replay_mode
        ):
            lines = self._starting_grid.matching_grid_lines(
                self._live_session_key, self._grid_evidence
            )
            if lines:
                self._grid_stream.lines.update(lines)
                for rn, line in lines.items():
                    self._grid_evidence[rn] = (self._grid_evidence[rn][0], line)
                resolved = resolve_grid_positions(self._grid_evidence)
        changed = resolved != self._grid_positions
        for rn in self._grid_stream.cleared:
            history = self._state["drivers"].get(rn, {}).get("lap_history")
            if history and history.get("grid_position") is not None:
                history["grid_position"] = None
                changed = True
        self._grid_positions = resolved
        for rn, position in resolved.items():
            history = self._state["drivers"][rn]["lap_history"]
            history["grid_position"] = str(position) if position is not None else None
        return changed

    def _capture_grid_evidence(self, payload: dict, lines: dict) -> bool:
        if not self._live_session_key:
            return False
        saved = payload.get("_f1_pre_start_lines") if self._replay_mode else None
        if isinstance(saved, dict) and payload.get("_f1_grid_started") is True:
            self._grid_stream.observe_status({"Started": True})
        drivers = self._state["drivers"]
        return self._grid_stream.merge(
            self._grid_evidence,
            lines,
            has_laps=lambda rn: bool(
                drivers.get(rn, {}).get("lap_history", {}).get("completed_laps")
            ),
            saved_lines=saved if isinstance(saved, dict) else None,
        )

    def _publish_push_laps(self, *, update_stream_time: bool = True) -> bool:
        """Update the bounded effort projection alongside existing driver timing."""
        changed = False
        drivers = self._state.get("drivers", {})
        keys = self._push_lap_publication_keys
        if len(keys) > len(drivers):
            for rn in keys.keys() - drivers.keys():
                del keys[rn]
        for rn, driver in drivers.items():
            key = self._push_laps.publication_key(rn)
            if (
                keys.get(rn) == key
                and "push_lap" in driver
                and "push_lap_delta" in driver
            ):
                continue
            value = self._push_laps.driver_snapshot(rn)
            previous = driver["push_lap"] if "push_lap" in driver else empty_push_lap()
            if previous != value:
                changed = True
            driver["push_lap"] = value
            delta = self._push_laps.delta_snapshot(rn)
            previous = (
                driver["push_lap_delta"]
                if "push_lap_delta" in driver
                else empty_push_lap_delta()
            )
            if previous != delta:
                changed = True
            driver["push_lap_delta"] = delta
            keys[rn] = key
        status = self._push_laps.status if self.available else "unavailable"
        values = {"push_laps_status": status}
        if update_stream_time:
            values["push_laps_stream_time"] = (
                self._push_laps.stream_time if status == "available" else None
            )
        for key, value in values.items():
            default = "waiting" if key == "push_laps_status" else None
            if self._state.get(key, default) != value:
                changed = True
            self._state[key] = value
        return changed

    def _on_push_lap_clock(self, payload: dict) -> None:
        """Expire activity using the delayed provider clock, including replay pause."""
        self._push_laps.update("Heartbeat", payload)
        if self._publish_push_laps(update_stream_time=False):
            self._schedule_deliver()

    def _on_push_lap_race_control(self, payload: dict) -> None:
        """Apply delayed lap invalidations to active qualifying comparisons."""
        self._push_laps.update("RaceControlMessages", payload)
        changed = False
        for rn in self._sector_bests.observe("RaceControlMessages", payload):
            sectors = self._state["drivers"].get(rn, {}).get("sectors")
            if sectors and self._project_sector_bests(rn, sectors):
                changed = True
        if self._publish_push_laps(update_stream_time=False) or changed:
            self._schedule_deliver()

    def _merge_driverlist(self, payload: dict) -> bool:
        # payload: { rn: {Tla, FullName, TeamName, TeamColour, ...}, ... }
        drivers = self._state["drivers"]
        changed = False
        for rn, info in (payload or {}).items():
            if not isinstance(info, dict):
                continue
            rn_key = str(rn)
            # Derive headshot URLs in both small (transform) and large (original) forms
            headshot_raw = info.get("HeadshotUrl")
            headshot_small = headshot_raw if isinstance(headshot_raw, str) else None
            headshot_large = headshot_small
            try:
                if isinstance(headshot_raw, str):
                    idx = headshot_raw.find(".transform/")
                    if idx != -1:
                        headshot_large = headshot_raw[:idx]
            except Exception:
                headshot_large = headshot_small
            ident = drivers.setdefault(rn_key, {})
            ident.setdefault("identity", {})
            ident.setdefault("timing", {})
            ident.setdefault("tyres", {})
            ident.setdefault("laps", {})
            identity_updates: dict[str, Any] = {}
            if "RacingNumber" in info or "racing_number" not in ident["identity"]:
                identity_updates["racing_number"] = str(
                    info.get("RacingNumber") or rn_key
                )
            if "Tla" in info:
                identity_updates["tla"] = info.get("Tla")
            if "FullName" in info or "BroadcastName" in info:
                name = info.get("FullName") or info.get("BroadcastName")
                if name is not None:
                    identity_updates["name"] = name
            if "TeamName" in info:
                identity_updates["team"] = info.get("TeamName")
            if "TeamColour" in info:
                identity_updates["team_color"] = info.get("TeamColour")
            if "FirstName" in info:
                identity_updates["first_name"] = info.get("FirstName")
            if "LastName" in info:
                identity_updates["last_name"] = info.get("LastName")
            if headshot_small is not None:
                identity_updates["headshot_small"] = headshot_small
                identity_updates["headshot_large"] = headshot_large
            if "Reference" in info:
                identity_updates["reference"] = info.get("Reference")

            if identity_updates:
                driver_changed = False
                for key, value in identity_updates.items():
                    if ident["identity"].get(key) != value:
                        driver_changed = True
                        break
                if driver_changed:
                    ident["identity"].update(identity_updates)
                    changed = True

            fastest = self._state.get("fastest_lap")
            if isinstance(fastest, dict) and fastest.get("racing_number") == rn_key:
                team_color = self._normalize_team_color(
                    ident["identity"].get("team_color")
                )
                fastest_updates = {
                    "tla": ident["identity"].get("tla"),
                    "name": ident["identity"].get("name"),
                    "team": ident["identity"].get("team"),
                    "team_color": team_color,
                }
                if any(fastest.get(k) != v for k, v in fastest_updates.items()):
                    fastest.update(fastest_updates)
                    changed = True

            # Capture Line as the live no-auth fallback for grid position.
            if "Line" in info:
                line_raw = info.get("Line")
                try:
                    line_pos = str(int(line_raw)) if line_raw is not None else None
                except (TypeError, ValueError):
                    line_pos = None
                if line_pos is not None:
                    ident.setdefault(
                        "lap_history",
                        {
                            "laps": {},
                            "last_recorded_lap": 0,
                            "grid_position": None,
                            "completed_laps": 0,
                        },
                    )
                    lap_history = ident["lap_history"]
                    if (
                        self._can_infer_grid(rn_key, lap_history)
                        and (lap_history.get("completed_laps") or 0) == 0
                    ):
                        lap_history["grid_position"] = line_pos
                        changed = True

        return changed

    @staticmethod
    def _get_value(d: dict | None, *path, default: Any = None):
        cur: Any = d
        for p in path:
            if not isinstance(cur, dict):
                return default
            cur = cur.get(p)
        return cur if cur is not None else default

    @staticmethod
    def _parse_stream_int(value: Any) -> int | None:
        try:
            if value is None:
                return None
            if isinstance(value, int):
                return value
            text = str(value).strip()
            if not text:
                return None
            if text.isdigit():
                return int(text)
            return int(float(text))
        except Exception:
            return None

    @staticmethod
    def _iter_qualifying_best_lap_times(
        best_lap_times: object,
    ) -> Iterator[tuple[int, dict[str, Any]]]:
        """Yield qualifying segment lap payloads from dict or list streams.

        The F1 timing feed uses non-empty entries for segments the driver has
        actually reached. Future segments may be present as empty dicts, which
        must not be treated as participation.
        """
        if isinstance(best_lap_times, dict):
            items = best_lap_times.items()
        elif isinstance(best_lap_times, list):
            items = enumerate(best_lap_times)
        else:
            return

        for seg_idx_raw, lap_data in items:
            if not isinstance(lap_data, dict) or not lap_data:
                continue
            try:
                seg_num = int(seg_idx_raw) + 1
            except (TypeError, ValueError):
                continue
            if seg_num in (1, 2, 3):
                yield seg_num, lap_data

    def _ingest_completed_lap(
        self,
        rn: str,
        lap_time: str,
        lap_num: int | None = None,
        *,
        explicit_number: Any = None,
        snapshot: bool = False,
        record_stint: bool = True,
    ) -> bool:
        """Ingest a completed lap atomically across timing, history, and stint stats."""
        if not isinstance(lap_time, str) or not lap_time:
            return False

        drivers = self._state["drivers"]
        entry = drivers.setdefault(rn, {})
        entry.setdefault("identity", {})
        entry.setdefault("timing", {})
        entry.setdefault("tyres", {})
        entry.setdefault("laps", {})
        entry.setdefault("tyre_history", {"stints": [], "current_stint_index": None})
        entry.setdefault(
            "lap_history",
            {
                "laps": {},
                "last_recorded_lap": 0,
                "grid_position": None,
                "completed_laps": 0,
            },
        )

        changed = False
        timing = entry["timing"]
        if timing.get("last_lap") != lap_time:
            timing["last_lap"] = lap_time
            changed = True

        prev_best = timing.get("best_lap")
        new_secs = self._parse_laptime_secs(lap_time)
        prev_secs = (
            self._parse_laptime_secs(prev_best) if isinstance(prev_best, str) else None
        )
        if new_secs is not None and (prev_secs is None or new_secs < prev_secs):
            timing["best_lap"] = lap_time
            changed = True

        if self._record_lap_for_history(
            rn,
            lap_time,
            lap_num,
            explicit_number=explicit_number,
            snapshot=snapshot,
            # TimingAppData can repeat before the next TimingData update.
            # Only the latter establishes the time for the matching splits.
            previous_time=(
                None if record_stint else timing.get("last_lap_status", {}).get("time")
            ),
        ):
            changed = True
        # A merged LastLapTime can predate the current set. The checkpoint
        # already associated each raw delta with the set fitted at that time.
        restored = snapshot and entry["tyre_history"].get("replay_bests_restored")
        if (
            record_stint
            and not restored
            and self._record_lap_time_for_stint(rn, lap_time)
        ):
            changed = True

        return changed

    def _merge_last_lap_status(
        self,
        timing: dict,
        payload: Any,
        lap_num: int | None,
        lap_time: Any,
    ) -> bool:
        """Merge timing flags that can arrive after a completed lap value."""
        if not isinstance(payload, dict):
            return False

        current_time = lap_time if isinstance(lap_time, str) and lap_time else None
        if current_time is None:
            stored_time = timing.get("last_lap")
            current_time = (
                stored_time if isinstance(stored_time, str) and stored_time else None
            )
        if current_time is None:
            return False

        previous = timing.get("last_lap_status")
        status = (
            dict(previous)
            if isinstance(previous, dict)
            else {
                "time": None,
                "lap": None,
                "overall_fastest": False,
                "personal_fastest": False,
            }
        )
        is_new_lap = status.get("time") != current_time or status.get("lap") != lap_num
        if is_new_lap:
            status = {
                "time": current_time,
                "lap": lap_num,
                "overall_fastest": False,
                "personal_fastest": False,
            }

        for source_key, target_key in (
            ("OverallFastest", "overall_fastest"),
            ("PersonalFastest", "personal_fastest"),
        ):
            value = payload.get(source_key)
            if isinstance(value, bool):
                status[target_key] = value

        if previous == status:
            return False
        timing["last_lap_status"] = status
        return True

    def _merge_official_best_lap(self, timing: dict, payload: Any) -> bool:
        """Keep source corrections separate from incomplete observed lap history."""
        previous = timing.get("official_best_lap")
        best = (
            dict(previous)
            if isinstance(previous, dict)
            else {
                "time": None,
                "time_secs": None,
                "lap": None,
            }
        )
        if payload is None or (
            isinstance(payload, dict) and payload.get("Deleted") is True
        ):
            best = {"time": None, "time_secs": None, "lap": None}
        elif isinstance(payload, dict):
            if "Value" in payload:
                value = payload["Value"]
                value = value.strip() if isinstance(value, str) else None
                seconds = self._parse_laptime_secs(value)
                if seconds is None or not math.isfinite(seconds) or seconds <= 0:
                    value, seconds = None, None
                if best["time"] != value:
                    best["lap"] = None
                best["time"], best["time_secs"] = value, seconds
            elif previous is None:
                # Empty and lap-only deltas do not supply an authoritative time.
                return False
            if "Lap" in payload:
                lap = payload["Lap"]
                if isinstance(lap, str) and lap.strip().isdigit():
                    lap = int(lap)
                best["lap"] = lap if type(lap) is int and lap > 0 else None
            if best["time"] is None:
                best["lap"] = None
        else:
            return False
        if previous == best:
            return False
        timing["official_best_lap"] = best
        return True

    def _merge_timingdata(self, payload: dict) -> bool:
        # payload: {"Lines": { rn: {...timing...} } }
        self._minisectors.merge_timing_data(payload)
        self._push_laps.update("TimingData", payload)
        lines = (payload or {}).get("Lines", {})
        if not isinstance(lines, dict):
            return False
        drivers = self._state["drivers"]
        has_best_lap_update = any(
            isinstance(line, dict) and "BestLapTime" in line for line in lines.values()
        )
        previous_best_reference = (
            self._official_best_lap_reference() if has_best_lap_update else None
        )
        changed = False
        # A part transition and the first split may arrive in the same frame.
        if self._sector_bests.set_part(payload.get("SessionPart")):
            session = self._state.setdefault("session", {})
            if session.get("part") is not None:
                for driver in drivers.values():
                    if sectors := driver.get("sectors"):
                        self._reset_sector_state(sectors, reset_best=True)
            session["part"] = self._sector_bests.part
            changed = True
        position_changed = False
        # 1) Apply incremental updates to stored driver timing
        for rn, td in lines.items():
            if not isinstance(td, dict):
                continue
            entry = drivers.setdefault(rn, {})
            entry.setdefault("identity", {})
            entry.setdefault("timing", {})
            entry.setdefault("tyres", {})
            entry.setdefault("laps", {})
            entry.setdefault(
                "tyre_history", {"stints": [], "current_stint_index": None}
            )
            entry.setdefault(
                "lap_history",
                {
                    "laps": {},
                    "last_recorded_lap": 0,
                    "grid_position": None,
                    "completed_laps": 0,
                },
            )
            self._ensure_sector_state(entry)
            timing = entry["timing"]
            lap_history = entry["lap_history"]

            number_of_laps: int | None = None
            if "NumberOfLaps" in td:
                try:
                    num_raw = td.get("NumberOfLaps")
                    number_of_laps = int(num_raw) if num_raw is not None else None
                except (TypeError, ValueError):
                    number_of_laps = None
                if number_of_laps is not None:
                    source_laps = lap_count(td.get("NumberOfLaps"))
                    if (
                        source_laps is not None
                        and entry["tyre_history"].get("timing_completed_laps")
                        != source_laps
                    ):
                        entry["tyre_history"]["timing_completed_laps"] = source_laps
                        changed = True
                    completed = lap_history.get("completed_laps")
                    if not isinstance(completed, int) or number_of_laps > completed:
                        lap_history["completed_laps"] = number_of_laps
                        changed = True
            # IMPORTANT: Only set fields that are present in this delta payload.
            if "Position" in td:
                pos_raw = td.get("Position")
                pos_str = str(pos_raw).strip() if pos_raw is not None else None
                pos_value = pos_str or None
                if timing.get("position") != pos_value:
                    timing["position"] = pos_value
                    changed = True
                    position_changed = True
                if (
                    pos_value
                    and self._can_infer_grid(rn, lap_history)
                    and (lap_history.get("completed_laps") or 0) == 0
                ):
                    lap_history["grid_position"] = pos_value
                    changed = True
            if "GapToLeader" in td:
                gap_val = td.get("GapToLeader")
                if timing.get("gap_to_leader") != gap_val:
                    timing["gap_to_leader"] = gap_val
                    changed = True
            ival = self._get_value(td, "IntervalToPositionAhead", "Value")
            if ival is not None:
                if timing.get("interval") != ival:
                    timing["interval"] = ival
                    changed = True
            if "LastLapTime" in td:
                # Clear before lap ingestion can relabel a shared best sector.
                if (
                    not payload.get("_f1_snapshot")
                    and "_f1_sector_bests" not in payload
                    and (correction := pit_finish_correction(td)) is not None
                ):
                    td = correction
                    self._reset_sector_state(entry["sectors"], reset_best=False)
                    changed = True
                last_lap_payload = td["LastLapTime"]
                last_lap = self._get_value(td, "LastLapTime", "Value")
                lap_num = number_of_laps
                if lap_num is None:
                    completed = lap_history.get("completed_laps")
                    lap_num = completed if isinstance(completed, int) else None
                if last_lap is not None and self._ingest_completed_lap(
                    rn,
                    last_lap,
                    lap_num,
                    explicit_number=td.get("NumberOfLaps"),
                    snapshot=payload.get("_f1_snapshot") is True,
                ):
                    changed = True
                if self._merge_last_lap_status(
                    timing, last_lap_payload, lap_num, last_lap
                ):
                    changed = True
            if "BestLapTime" in td:
                previous_best = timing.get("official_best_lap", {}).get("time_secs")
                if self._merge_official_best_lap(timing, td["BestLapTime"]):
                    changed = True
                if (
                    previous_best
                    != timing.get("official_best_lap", {}).get("time_secs")
                    and "TimeDiffToFastest" not in td
                    and timing.get("practice_gap_to_fastest") is not None
                ):
                    timing["practice_gap_to_fastest"] = None
                    changed = True
            if "TimeDiffToFastest" in td:
                practice_gap = td["TimeDiffToFastest"]
                if timing.get("practice_gap_to_fastest") != practice_gap:
                    timing["practice_gap_to_fastest"] = practice_gap
                    changed = True
            best_lap = self._get_value(td, "BestLapTime", "Value")
            best_lap_num_raw = self._get_value(td, "BestLapTime", "Lap")
            best_lap_num: int | None = None
            if best_lap_num_raw is not None:
                try:
                    best_lap_num = int(best_lap_num_raw)
                except (TypeError, ValueError):
                    best_lap_num = None
            if best_lap is not None:
                if timing.get("best_lap") != best_lap:
                    timing["best_lap"] = best_lap
                    changed = True
                if best_lap_num is not None and self._update_fastest_lap(
                    rn, best_lap_num, best_lap
                ):
                    changed = True
            if "InPit" in td:
                in_pit = bool(td.get("InPit"))
                if timing.get("in_pit") != in_pit:
                    timing["in_pit"] = in_pit
                    changed = True
            if "PitOut" in td:
                pit_out = bool(td.get("PitOut"))
                if timing.get("pit_out") != pit_out:
                    timing["pit_out"] = pit_out
                    changed = True
            if "NumberOfPitStops" in td:
                pit_stops = self._parse_stream_int(td.get("NumberOfPitStops"))
                if pit_stops is not None and timing.get("pit_stops") != pit_stops:
                    timing["pit_stops"] = pit_stops
                    changed = True
            if "Retired" in td:
                retired = bool(td.get("Retired"))
                if timing.get("retired") != retired:
                    timing["retired"] = retired
                    changed = True
            if "Stopped" in td:
                stopped = bool(td.get("Stopped"))
                if timing.get("stopped") != stopped:
                    timing["stopped"] = stopped
                    changed = True
            if "Status" in td:
                status = td.get("Status")
                if timing.get("status_code") != status:
                    timing["status_code"] = status
                    changed = True
            if self._sector_bests.observe_lap(rn, td):
                changed = self._project_sector_bests(rn, entry["sectors"]) or changed
            sectors_raw = td.get("Sectors")
            if sectors_raw is not None:
                # F1 may clear the finished S3 in the pits before clearing
                # the remaining slots on exit. Missing values are not resets.
                if (
                    isinstance(sectors_raw, dict)
                    and isinstance(sectors_raw.get("2"), dict)
                    and sectors_raw["2"].get("Value") == ""
                    and (
                        (
                            timing.get("in_pit")
                            and entry["sectors"]["current"][2]["time"] is not None
                        )
                        or td.get("PitOut") is True
                    )
                ):
                    self._reset_sector_state(entry["sectors"], reset_best=False)
                    changed = True
                if self._merge_sectors(
                    rn, entry, sectors_raw, completed_lap=completed_sector_lap(td)
                ):
                    changed = True
            if self._sector_bests.confirm_replacement(rn, td):
                changed = self._project_sector_bests(rn, entry["sectors"]) or changed
            # Qualifying segment data: BestLapTimes per segment + KnockedOut flag
            q_state = entry.setdefault(
                "qualifying",
                {
                    "segments": {
                        1: {"best_time": None, "participated": False},
                        2: {"best_time": None, "participated": False},
                        3: {"best_time": None, "participated": False},
                    },
                    "knocked_out": False,
                },
            )
            if "KnockedOut" in td:
                new_ko = bool(td["KnockedOut"])
                if q_state.get("knocked_out") != new_ko:
                    q_state["knocked_out"] = new_ko
                    changed = True
            best_lap_times = list(
                self._iter_qualifying_best_lap_times(td.get("BestLapTimes"))
            )
            for seg_num, lap_data in best_lap_times:
                seg = q_state["segments"].setdefault(
                    seg_num, {"best_time": None, "participated": False}
                )
                if not seg.get("participated"):
                    seg["participated"] = True
                    changed = True
                value = lap_data.get("Value")
                best_time = str(value or "").strip() or None
                if best_time is None:
                    # A deleted time clears the active part only. New parts
                    # can also carry empty placeholders for earlier results.
                    part = payload.get(
                        "SessionPart", self._state.get("session", {}).get("part")
                    )
                    if value != "" or self._parse_stream_int(part) != seg_num:
                        continue
                if seg.get("best_time") != best_time:
                    seg["best_time"] = best_time
                    changed = True
            if observe_tyre_boundaries(
                entry,
                snapshot=payload.get("_f1_snapshot") is True,
                session_lap=self._state.get("lap_current"),
            ):
                changed = True
        if (
            has_best_lap_update
            and previous_best_reference != self._official_best_lap_reference()
        ):
            # Source gaps can precede their new leader time in another delta.
            # Once the reference changes, keep only gaps supplied in this frame.
            for rn, entry in drivers.items():
                line = lines.get(rn)
                if isinstance(line, dict) and "TimeDiffToFastest" in line:
                    continue
                timing = entry.get("timing", {})
                if timing.get("practice_gap_to_fastest") is not None:
                    timing["practice_gap_to_fastest"] = None
                    changed = True
        snapshot = payload.get("_f1_sector_bests")
        if self._replay_mode and isinstance(snapshot, dict):
            # A merged TimingData frame describes only the latest sector values.
            self._sector_bests.restore(snapshot)
            for rn, driver in drivers.items():
                if sectors := driver.get("sectors"):
                    changed = (
                        self._project_sector_bests(rn, sectors, restore=True) or changed
                    )
        if position_changed:
            self._recompute_leader_from_state()
        return self._publish_push_laps() or changed

    def _official_best_lap_reference(self) -> float | None:
        """Return the current corrected best, without using observed lap history."""
        return min(
            (
                best["time_secs"]
                for entry in self._state["drivers"].values()
                if isinstance(
                    best := entry.get("timing", {}).get("official_best_lap"), dict
                )
                and best.get("time_secs") is not None
            ),
            default=None,
        )

    @staticmethod
    def _empty_current_sector() -> dict[str, Any]:
        return {
            "time": None,
            "value": None,
            "lap": None,
            "overall_fastest": None,
            "personal_fastest": None,
            "source": None,
        }

    @staticmethod
    def _empty_personal_best_sector() -> dict[str, Any]:
        return {
            "time": None,
            "value": None,
            "lap": None,
            "session_part": None,
            "overall_fastest": None,
            "personal_fastest": None,
            "source": None,
        }

    @classmethod
    def _empty_sector_state(cls) -> dict[str, Any]:
        return {
            "current": {idx: cls._empty_current_sector() for idx in (0, 1, 2)},
            "best": {0: None, 1: None, 2: None},
            "personal_best": {
                idx: cls._empty_personal_best_sector() for idx in (0, 1, 2)
            },
            "raw": {},
            "current_lap": None,
            "pending_completed_lap": None,
            "last_completed_sector": None,
            "state": "awaiting_s1",
        }

    @classmethod
    def _normalize_current_sector(cls, value: object) -> dict[str, Any]:
        sector = cls._empty_current_sector()
        if not isinstance(value, dict):
            return sector
        sector.update(
            {
                "time": value.get("time"),
                "value": value.get("value"),
                "lap": value.get("lap"),
                "overall_fastest": value.get("overall_fastest"),
                "personal_fastest": value.get("personal_fastest"),
                "source": value.get("source"),
            }
        )
        if sector["source"] is None and sector["time"] is not None:
            sector["source"] = "current"
        return sector

    @classmethod
    def _normalize_personal_best_sector(
        cls, value: object, fallback_time: object = None
    ) -> dict[str, Any]:
        sector = cls._empty_personal_best_sector()
        if isinstance(value, dict):
            sector.update(
                {
                    "time": value.get("time"),
                    "value": value.get("value"),
                    "lap": value.get("lap"),
                    "session_part": value.get("session_part"),
                    "overall_fastest": value.get("overall_fastest"),
                    "personal_fastest": value.get("personal_fastest"),
                    "source": value.get("source"),
                }
            )
        elif fallback_time is not None:
            sector["time"] = fallback_time
        if sector["source"] is None and sector["time"] is not None:
            sector["source"] = "personal_best"
        return sector

    @classmethod
    def _derive_sector_progress_state(cls, sectors: dict[str, Any]) -> str:
        current = sectors.get("current") if isinstance(sectors, dict) else {}
        if not isinstance(current, dict):
            return "awaiting_s1"
        has_s1 = cls._normalize_current_sector(current.get(0)).get("time") is not None
        has_s2 = cls._normalize_current_sector(current.get(1)).get("time") is not None
        has_s3 = cls._normalize_current_sector(current.get(2)).get("time") is not None
        if has_s3:
            return "lap_complete"
        if has_s2:
            return "s2_done"
        if has_s1:
            return "s1_done"
        return "awaiting_s1"

    @classmethod
    def _ensure_sector_state(cls, entry: dict[str, Any]) -> dict[str, Any]:
        sectors = entry.get("sectors")
        if not isinstance(sectors, dict):
            sectors = cls._empty_sector_state()
            entry["sectors"] = sectors
            return sectors

        current = sectors.setdefault("current", {})
        if not isinstance(current, dict):
            current = {}
            sectors["current"] = current
        for idx in (0, 1, 2):
            current[idx] = cls._normalize_current_sector(current.get(idx))

        best = sectors.setdefault("best", {0: None, 1: None, 2: None})
        if not isinstance(best, dict):
            best = {0: None, 1: None, 2: None}
            sectors["best"] = best
        for idx in (0, 1, 2):
            best.setdefault(idx, None)

        personal_best = sectors.setdefault("personal_best", {})
        if not isinstance(personal_best, dict):
            personal_best = {}
            sectors["personal_best"] = personal_best
        for idx in (0, 1, 2):
            personal_best[idx] = cls._normalize_personal_best_sector(
                personal_best.get(idx), best.get(idx)
            )
            if best.get(idx) is None and personal_best[idx].get("time") is not None:
                restored_time = personal_best[idx]["time"]
                parsed_time = cls._parse_laptime_secs(str(restored_time))
                best[idx] = parsed_time if parsed_time is not None else restored_time

        sectors.setdefault("current_lap", None)
        pending_completed_lap = sectors.setdefault("pending_completed_lap", None)
        try:
            pending_completed_lap = int(pending_completed_lap)
        except (TypeError, ValueError):
            pending_completed_lap = None
        sectors["pending_completed_lap"] = (
            pending_completed_lap
            if pending_completed_lap is not None and pending_completed_lap > 0
            else None
        )
        sectors.setdefault("last_completed_sector", None)
        sectors["state"] = cls._derive_sector_progress_state(sectors)
        return sectors

    @classmethod
    def _clear_current_sector(cls, sectors: dict[str, Any], idx: int) -> bool:
        current = sectors.get("current")
        if not isinstance(current, dict) or idx not in (0, 1, 2):
            return False
        empty = cls._empty_current_sector()
        if current.get(idx) == empty:
            return False
        current[idx] = empty
        return True

    @classmethod
    def _reset_sector_state(cls, sectors: dict[str, Any], *, reset_best: bool) -> None:
        sectors["current"] = {idx: cls._empty_current_sector() for idx in (0, 1, 2)}
        sectors["raw"] = {}
        if reset_best:
            sectors["best"] = {0: None, 1: None, 2: None}
            sectors["personal_best"] = {
                idx: cls._empty_personal_best_sector() for idx in (0, 1, 2)
            }
        else:
            cls._ensure_sector_state({"sectors": sectors})
        sectors["current_lap"] = None
        sectors["pending_completed_lap"] = None
        sectors["last_completed_sector"] = None
        sectors["state"] = "awaiting_s1"

    @staticmethod
    def _driver_completed_laps(entry: dict[str, Any]) -> int | None:
        lap_history = entry.get("lap_history")
        if not isinstance(lap_history, dict):
            return None
        for key in ("completed_laps", "last_recorded_lap"):
            value = lap_history.get(key)
            try:
                parsed = int(value)
            except (TypeError, ValueError):
                continue
            if parsed >= 0:
                return parsed
        return None

    def _current_sector_lap(
        self, entry: dict[str, Any], sectors: dict[str, Any], idx: int
    ) -> int | None:
        if idx == 2:
            pending_completed_lap = sectors.get("pending_completed_lap")
            try:
                parsed_pending = int(pending_completed_lap)
            except (TypeError, ValueError):
                parsed_pending = None
            if parsed_pending is not None and parsed_pending > 0:
                return parsed_pending
        completed_laps = self._driver_completed_laps(entry)
        if idx in (1, 2):
            current_lap = sectors.get("current_lap")
            try:
                parsed = int(current_lap)
            except (TypeError, ValueError):
                parsed = None
            if parsed is not None and parsed > 0:
                # Leaving the pits can advance the count without an S1.
                if idx == 1 and completed_laps is not None:
                    return max(parsed, completed_laps + 1)
                return parsed
        return completed_laps + 1 if completed_laps is not None else None

    def _project_sector_bests(
        self, rn: str, sectors: dict, *, restore: bool = False
    ) -> bool:
        """Publish only valid records, independently of visible lap progress."""
        sectors["raw"] = self._sector_bests.raw.get(rn, {})
        changed = False
        if restore:
            # A merged lap time alone cannot tell us whether S3 is pending.
            pending = self._sector_bests.pending_s3.get(rn)
            second = sectors["raw"].get(1, {}).get("candidate")
            if (
                pending
                and second
                and second["lap"] == pending
                and pending in self._sector_bests.lap_times.get(rn, {})
                and sectors["current"][2]["time"] is None
            ):
                self._reset_sector_state(sectors, reset_best=False)
                sectors["raw"] = self._sector_bests.raw[rn]
                changed = True
            if sectors.get("pending_completed_lap") != pending:
                sectors["pending_completed_lap"] = pending
                changed = True
            # The merged count may describe a different lap from a stored split.
            # Only correct labels for values still visible in this snapshot.
            for idx, slot in sectors["raw"].items():
                split = slot.get("candidate")
                visible = sectors["current"][idx]
                if not split or not split["lap"] or split["time"] != visible["time"]:
                    continue
                visible["lap"] = split["lap"]
                last = sectors.get("last_completed_sector")
                if last and last["number"] == idx + 1:
                    last["lap"] = sectors["current_lap"] = split["lap"]
                changed = True
        for idx in range(3):
            if not restore and idx not in self._sector_bests.records.get(rn, {}):
                continue
            record = self._sector_bests.best(rn, idx)
            best = (
                {
                    **record,
                    "personal_fastest": True,
                    "session_part": self._sector_bests.part,
                    "source": "personal_best",
                }
                if record
                else self._empty_personal_best_sector()
            )
            if sectors["personal_best"][idx] != best:
                sectors["personal_best"][idx] = best
                sectors["best"][idx] = best["time"]
                changed = True
        return changed

    def _merge_sectors(
        self,
        rn: str,
        entry: dict,
        sectors_raw: object,
        *,
        completed_lap: int | None = None,
    ) -> bool:
        """Keep feed-confirmed best splits while hiding interrupted lap progress."""
        sectors = self._ensure_sector_state(entry)
        updates, flag_updates = self._sector_bests.merge(
            rn,
            sectors_raw,
            lambda idx: self._current_sector_lap(entry, sectors, idx),
            completed_lap=completed_lap,
        )
        if not updates and not flag_updates:
            return False
        if self._state.get("track_status") in INTERRUPTED:
            return self._project_sector_bests(rn, sectors)
        current = sectors["current"]
        changed = False
        full_lap_update = set(updates) == {0, 1, 2}
        pending_completed_lap = sectors.get("pending_completed_lap")
        if (
            isinstance(pending_completed_lap, int)
            and 1 in updates
            and isinstance(updates[1].get("lap"), int)
            and updates[1]["lap"] > pending_completed_lap
        ):
            sectors["pending_completed_lap"] = None
            if 2 in updates and updates[2].get("lap") == pending_completed_lap:
                updates[2]["lap"] = updates[1]["lap"]
            pending_completed_lap = None
            changed = True

        # S2 can be the first split received after a completed lap. A
        # simultaneous S3 must follow it even before the lap counter advances.
        if 1 in updates:
            previous = sectors.get("current_lap")
            lap = updates[1]["lap"]
            if previous is None and isinstance(lap, int):
                sectors["current_lap"] = lap
                changed = True
            elif isinstance(previous, int) and isinstance(lap, int) and lap > previous:
                sectors["current_lap"] = lap
                if 0 not in updates:
                    self._clear_current_sector(sectors, 0)
                if 2 not in updates:
                    self._clear_current_sector(sectors, 2)
                elif updates[2]["lap"] == previous:
                    updates[2]["lap"] = lap
                changed = True

        # New S1 starts a lap: clear S2 and S3 from the previous lap unless
        # they are also being updated in this message (rare but possible in replay)
        if 0 in updates:
            if sectors.get("current_lap") != updates[0]["lap"]:
                sectors["current_lap"] = updates[0]["lap"]
                changed = True
            for clear_idx in (1, 2):
                if clear_idx not in updates and current[clear_idx]["time"] is not None:
                    changed = self._clear_current_sector(sectors, clear_idx) or changed

        # Only Value updates advance lap progress or clear other sectors.
        for idx, data in updates.items():
            if current.get(idx) != data:
                current[idx] = data
                changed = True
            if (
                idx == 2
                and isinstance(pending_completed_lap, int)
                and isinstance(data.get("lap"), int)
                and data["lap"] >= pending_completed_lap
            ):
                sectors["pending_completed_lap"] = None
                pending_completed_lap = None
                changed = True
            sectors["last_completed_sector"] = {
                "number": idx + 1,
                **data,
            }

        if 2 in updates and not full_lap_update:
            for clear_idx in (0, 1):
                changed = self._clear_current_sector(sectors, clear_idx) or changed
            if sectors.get("current_lap") != updates[2]["lap"]:
                sectors["current_lap"] = updates[2]["lap"]
                changed = True

        for idx, data in flag_updates.items():
            visible = current[idx]
            if (
                visible["time"] == data["time"]
                and visible["lap"] == data["lap"]
                and visible != data
            ):
                current[idx] = data
                changed = True
            last = sectors.get("last_completed_sector")
            if (
                isinstance(last, dict)
                and last.get("number") == idx + 1
                and last.get("time") == data["time"]
                and last.get("lap") == data["lap"]
                and last != {"number": idx + 1, **data}
            ):
                sectors["last_completed_sector"] = {"number": idx + 1, **data}
                changed = True

        changed = self._project_sector_bests(rn, sectors) or changed
        state = self._derive_sector_progress_state(sectors)
        if sectors.get("state") != state:
            sectors["state"] = state
            changed = True

        return changed

    def _on_trackstatus(self, payload: dict, is_full: bool = False) -> None:
        """Handle TrackStatus stream messages.

        Clears current sector times for all drivers when track status transitions
        into a safety-car or VSC period so that invalid SC-lap sectors are not
        shown on the dashboard. Best sector times are not affected.
        """
        self._sector_bests.observe("TrackStatus", payload)
        status = str((payload or {}).get("Status", "1"))
        prev = self._state.get("track_status")
        self._state["track_status"] = status
        self._push_laps.update("TrackStatus", payload)
        push_changed = self._publish_push_laps()

        # Only clear on transition INTO an SC/VSC period
        if status in INTERRUPTED and prev not in INTERRUPTED:
            self._minisectors.reset("track_status_disruption", new_generation=False)
            for drv_entry in self._state["drivers"].values():
                s = drv_entry.get("sectors")
                if isinstance(s, dict):
                    self._reset_sector_state(s, reset_best=False)
            self._schedule_deliver()
        elif push_changed:
            self._schedule_deliver()

    def set_delay(self, seconds: int) -> None:
        new_delay = max(0, int(seconds or 0))
        if new_delay != self._delay:
            self._clear_grid_reference()
            self._state["race_trace_observation"] = pending_observation("delay_changed")
            for driver in self._state.get("drivers", {}).values():
                history = driver.get("lap_history", {})
                if history.get("lap_metadata"):
                    history["lap_metadata"] = {}
            self._minisectors.reset("live_delay_change")
            self._push_laps.reset()
            self._publish_push_laps()
            self._schedule_deliver()
        _apply_delay_with_queue(self, seconds)

    def _handle_live_state(self, is_live: bool, reason: str | None) -> None:
        if reason == "init":
            return
        replay_mode = _is_replay_delay_reason(reason)
        if replay_mode != self._replay_mode:
            self._grid_stream = GridStream()
            self._clear_grid_reference()
            self._minisectors.set_source("replay" if replay_mode else "live")
            self._push_laps.reset()
        self._replay_mode = replay_mode
        if self._replay_mode:
            _clear_delayed_ingest_state(self)
        if _is_no_spoiler_live_state(reason):
            self._clear_grid_reference()
            _clear_delayed_ingest_state(self)
            self._minisectors.reset("spoiler_protected")
            self._state["race_trace_observation"] = pending_observation(
                "spoiler_protected"
            )
            self._push_laps.reset()
            return
        self.available = is_live
        self._tyre_live_started_mono = None
        self._tyre_first_compound_logged = False
        self._tyre_missing_warning_logged = False
        if not is_live:
            self._grid_stream = GridStream()
            self._clear_grid_reference()
            # Clear consolidated state so a future session window does not briefly
            # show stale driver/timing information before the first live frames.
            _clear_delayed_ingest_state(self)
            self._minisectors.reset("source_unavailable")
            self._sector_bests = SectorBests()
            self._push_laps.reset()
            with suppress(Exception):
                self._state = {
                    "drivers": {},
                    "race_trace_observation": pending_observation("source_unavailable"),
                    "leader_rn": None,
                    "lap_current": None,
                    "lap_total": None,
                    "session_status": None,
                    "track_status": None,
                    "frozen": False,
                    "tyre_statistics": {},
                    "fastest_lap": self._empty_fastest_lap(),
                }
                self.async_set_updated_data(self._state)
            return
        # 2) Recompute leader from full stored state (not just current delta)
        self._recompute_leader_from_state()

    @staticmethod
    def _extract_stint_items(stints: Any) -> list[tuple[int, dict[str, Any]]]:
        """Normalize stint data into sorted `(index, payload)` pairs."""
        items: list[tuple[int, dict[str, Any]]] = []
        if isinstance(stints, list):
            for idx, stint in enumerate(stints):
                if idx > MAX_TYRE_STINT_INDEX:
                    break
                if isinstance(stint, dict):
                    items.append((idx, stint))
        elif isinstance(stints, dict):
            for key, stint in stints.items():
                key_text = str(key).strip()
                key_digits = key_text.lstrip("0") or "0"
                if (
                    not isinstance(stint, dict)
                    or not key_text.isdecimal()
                    or len(key_digits) > len(str(MAX_TYRE_STINT_INDEX))
                ):
                    continue
                with suppress(ValueError):
                    idx = int(key_text)
                    if 0 <= idx <= MAX_TYRE_STINT_INDEX:
                        items.append((idx, stint))
        items.sort(key=lambda item: item[0])
        return items

    @staticmethod
    def _parse_tyres_not_changed(value: Any) -> bool | None:
        """Normalize the live timing no-change marker."""
        normalized = str(value).strip().lower()
        if normalized in {"1", "true"}:
            return True
        if normalized in {"0", "false"}:
            return False
        return None

    @staticmethod
    def _current_valid_stint_index(tyre_history: dict) -> int | None:
        """Return the highest received stint that represents a tyre change."""
        return current_physical_stint(tyre_history)

    @classmethod
    def _current_tyre_stint_index(
        cls, tyre_history: dict, progressing_stints: set[int]
    ) -> int | None:
        """Follow the counting stint without treating mirrored rows as new sets."""
        return current_tyre_counter(tyre_history, progressing_stints)

    @classmethod
    def _current_tyre_values(cls, tyre_history: dict, stint_index: int) -> dict:
        """Project the merged stint, retaining compound during same-set gaps."""
        stints = tyre_history["stints"]
        stint = stints[stint_index]
        compound = cls._normalize_compound(stint.get("compound"))
        if compound in (None, "UNKNOWN") and stint.get("tyres_not_changed") is True:
            confirmed_index = tyre_history["current_stint_index"]
            for previous in reversed(stints[confirmed_index:stint_index]):
                previous_compound = cls._normalize_compound(previous.get("compound"))
                if previous_compound not in (None, "UNKNOWN"):
                    compound = previous_compound
                    break
        return {
            "compound": compound,
            "stint_laps": stint.get("total_laps"),
            "new": stint.get("new"),
        }

    @staticmethod
    def _extract_compound_presence(payload: dict) -> tuple[int, list[str]]:
        """Return count and sample of drivers with a meaningful tyre compound."""
        lines = (payload or {}).get("Lines", {})
        if not isinstance(lines, dict):
            return 0, []

        sample: list[str] = []
        count = 0
        for rn, app in lines.items():
            if not isinstance(app, dict):
                continue
            for _stint_idx, stint in LiveDriversCoordinator._extract_stint_items(
                app.get("Stints")
            ):
                compound = LiveDriversCoordinator._normalize_compound(
                    stint.get("Compound")
                )
                if not compound or compound == "UNKNOWN":
                    continue
                count += 1
                if len(sample) < 5:
                    sample.append(f"{rn}:{compound}")
                break
        return count, sample

    def _log_tyre_stream_observability(self, payload: dict) -> None:
        """Log once when tyre compounds first arrive, or if they stay absent too long."""
        if self._replay_mode or self._tyre_live_started_mono is None:
            return

        compound_count, sample = self._extract_compound_presence(payload)
        elapsed = max(0.0, time.monotonic() - self._tyre_live_started_mono)

        if compound_count > 0:
            if not self._tyre_first_compound_logged:
                _LOGGER.info(
                    "TimingAppData delivered first tyre compounds after %.1fs live (drivers=%s, sample=%s)",
                    elapsed,
                    compound_count,
                    ", ".join(sample) if sample else "none",
                )
                self._tyre_first_compound_logged = True
            return

        if self._tyre_first_compound_logged:
            return
        if self._tyre_missing_warning_logged:
            return
        if elapsed < self._TYRE_DATA_WARNING_THRESHOLD_S:
            return

        _LOGGER.warning(
            "TimingAppData frames received for %.0fs of live session without tyre compounds; current tyres will stay empty until upstream feed includes Compound data",
            elapsed,
        )
        self._tyre_missing_warning_logged = True

    def _recompute_leader_from_state(self) -> None:
        drivers = self._state.get("drivers", {}) or {}
        prev = self._state.get("leader_rn")
        # Prefer explicit position == "1"
        leader_rn = None
        for rn, info in drivers.items():
            pos = (info.get("timing", {}) or {}).get("position")
            if str(pos or "").strip() == "1":
                leader_rn = rn
                break
        if leader_rn is None:
            # Fallback: minimal numeric position across all stored drivers
            best: tuple[int, str] | None = None
            for rn, info in drivers.items():
                pos_str = str(
                    (info.get("timing", {}) or {}).get("position") or ""
                ).strip()
                try:
                    pos_int = int(pos_str) if pos_str.isdigit() else None
                except Exception:
                    pos_int = None
                if isinstance(pos_int, int):
                    if best is None or pos_int < best[0]:
                        best = (pos_int, rn)
            if best is not None:
                leader_rn = best[1]
        if leader_rn is None and prev:
            # If we cannot determine a leader from current positions, keep previous to avoid flapping
            leader_rn = prev
        if leader_rn is not None and leader_rn != prev:
            with suppress(Exception):
                _LOGGER.debug("LiveDrivers: leader changed %s -> %s", prev, leader_rn)
            self._state["leader_rn"] = leader_rn

    def _merge_timingapp(self, payload: dict) -> bool:
        """Merge TimingAppData payloads.

        TimingAppData supplies the confirmed starting grid plus live stint and
        tyre data.
        """
        # payload: {"Lines": { rn: {"GridPos": int, "Stints": {...} } } }
        self._log_tyre_stream_observability(payload)
        lines = (payload or {}).get("Lines", {})
        if not isinstance(lines, dict):
            return False
        grid_changed = self._capture_grid_evidence(payload, lines)
        drivers = self._state["drivers"]
        changed = False
        stints_changed = False
        for rn, app in lines.items():
            if not isinstance(app, dict):
                continue
            grid_position = parse_grid_position(app.get("GridPos"))
            has_grid_position = grid_position is not None
            stints = app.get("Stints")
            stint_items = self._extract_stint_items(stints)
            if not has_grid_position and not stint_items:
                continue

            entry = drivers.setdefault(rn, {})
            entry.setdefault("identity", {})
            entry.setdefault("timing", {})
            entry.setdefault("tyres", {})
            entry.setdefault("laps", {})
            entry.setdefault(
                "tyre_history", {"stints": [], "current_stint_index": None}
            )
            entry.setdefault(
                "lap_history",
                {
                    "laps": {},
                    "last_recorded_lap": 0,
                    "grid_position": None,
                    "completed_laps": 0,
                },
            )
            lap_history = entry["lap_history"]
            if (
                has_grid_position
                and not self._live_session_key
                and not lap_history.get("completed_laps")
            ):
                grid_position_text = str(grid_position)
                if lap_history.get("grid_position") != grid_position_text:
                    lap_history["grid_position"] = grid_position_text
                    changed = True

            if not stint_items:
                continue

            tyres = entry["tyres"]
            tyre_history = entry["tyre_history"]
            previous_stint_index = tyre_history.get("current_stint_index")

            progressing_stints: set[int] = set()
            restored = payload.get("_f1_snapshot") is True and tyre_history.get(
                "replay_bests_restored"
            )
            for stint_idx, stint_data in stint_items:
                stored_stints = tyre_history["stints"]
                first_seen = (
                    stint_idx >= len(stored_stints)
                    or stored_stints[stint_idx].get("source_seen") is False
                )
                previous_laps = (
                    stored_stints[stint_idx].get("total_laps", 0)
                    if stint_idx < len(stored_stints)
                    else 0
                )
                if self._update_stint_history(tyre_history, stint_idx, stint_data):
                    stints_changed = True
                if payload.get("_f1_snapshot") is not True:
                    observe_pit_stint(
                        tyre_history,
                        stored_stints[stint_idx],
                        first_seen=first_seen,
                        compound_updated="Compound" in stint_data,
                    )
                # Every explicitly timed row identifies its own set, including
                # late updates to a previous set in a multi-row delta.
                if (
                    not restored
                    and "LapTime" in stint_data
                    and record_stint_best(
                        tyre_history, stint_data["LapTime"], stint_idx
                    )
                ):
                    stints_changed = True
                if "TotalLaps" in stint_data and (
                    stored_stints[stint_idx].get("total_laps", 0) > previous_laps
                ):
                    progressing_stints.add(stint_idx)

            # Statistics and lap-time ownership remain attached to the physical
            # tyre set, while current tyres can follow a later same-set stint.
            if payload.get("_f1_snapshot") is True and tyre_history.pop(
                "replay_counter_restored", False
            ):
                progressing_stints.clear()
            tyre_stint_index = self._current_tyre_stint_index(
                tyre_history, progressing_stints
            )
            current_stint_index = self._current_valid_stint_index(tyre_history)
            if tyre_history["current_stint_index"] != current_stint_index:
                tyre_history["current_stint_index"] = current_stint_index
                stints_changed = True
            if tyre_history.get("current_tyres_stint_index") != tyre_stint_index:
                tyre_history["current_tyres_stint_index"] = tyre_stint_index
                stints_changed = True
            if tyre_stint_index is not None:
                current_tyres = self._current_tyre_values(
                    tyre_history, tyre_stint_index
                )
                if tyres != current_tyres:
                    tyres.update(current_tyres)
                    stints_changed = True
            if observe_tyre_boundaries(
                entry,
                previous_index=previous_stint_index,
                snapshot=payload.get("_f1_snapshot") is True,
                session_lap=self._state.get("lap_current"),
            ):
                stints_changed = True

            # Extract the latest stint entry for lap time updates
            latest = stint_items[-1][1]
            if isinstance(latest, dict):
                lap_time = latest.get("LapTime")
                if isinstance(lap_time, str) and lap_time:
                    lap_num_raw = latest.get("LapNumber")
                    try:
                        lap_num = int(lap_num_raw) if lap_num_raw is not None else None
                    except (TypeError, ValueError):
                        lap_num = None
                    if self._ingest_completed_lap(
                        rn,
                        lap_time,
                        lap_num,
                        explicit_number=lap_num_raw,
                        record_stint=False,
                        snapshot=payload.get("_f1_snapshot") is True,
                    ):
                        changed = True

        if grid_changed and self._apply_grid():
            changed = True
        if stints_changed:
            self._recompute_tyre_statistics()
            self._recompute_leader_from_state()
            changed = True

        return changed

    def _update_stint_history(
        self, tyre_history: dict, stint_idx: int, stint_data: dict
    ) -> bool:
        """Update or create a stint entry in tyre_history.

        Handles incremental updates where only TotalLaps may be present.
        """
        if stint_idx < 0 or stint_idx > MAX_TYRE_STINT_INDEX:
            return False
        stints_list = tyre_history["stints"]
        changed = False

        # Ensure the list is large enough
        while len(stints_list) <= stint_idx:
            stints_list.append(
                {
                    "stint_index": len(stints_list),
                    "source_seen": False,
                    "compound": None,
                    "new": None,
                    "tyres_not_changed": None,
                    "total_laps": 0,
                    "start_laps": None,
                    "best_lap_time": None,
                    "best_lap_time_secs": None,
                }
            )
            changed = True

        stint = stints_list[stint_idx]

        if stint.get("source_seen") is not True:
            stint["source_seen"] = True
            changed = True

        # Only update fields that are present in the delta
        if "Compound" in stint_data:
            compound = self._normalize_compound(stint_data.get("Compound"))
            if stint.get("compound") != compound:
                stint["compound"] = compound
                changed = True
        if "TotalLaps" in stint_data:
            total_laps = stint_data.get("TotalLaps")
            total_seen = lap_count(total_laps) is not None
            if stint.get("total_laps_seen") != total_seen:
                stint["total_laps_seen"] = total_seen
                changed = True
            total_laps_val = int(total_laps) if str(total_laps or "").isdigit() else 0
            if stint.get("total_laps") != total_laps_val:
                stint["total_laps"] = total_laps_val
                changed = True
        if "StartLaps" in stint_data:
            start_laps = stint_data.get("StartLaps")
            start_laps_val = lap_count(start_laps)
            if stint.get("start_laps") != start_laps_val:
                stint["start_laps"] = start_laps_val
                changed = True
        if "New" in stint_data:
            is_new = stint_data.get("New")
            s = str(is_new).lower()
            if s == "true":
                new_val: Any = True
            elif s == "false":
                new_val = False
            else:
                new_val = is_new
            if stint.get("new") != new_val:
                stint["new"] = new_val
                changed = True
        if "TyresNotChanged" in stint_data:
            tyres_not_changed = self._parse_tyres_not_changed(
                stint_data.get("TyresNotChanged")
            )
            if (
                tyres_not_changed is not None
                and stint.get("tyres_not_changed") != tyres_not_changed
            ):
                stint["tyres_not_changed"] = tyres_not_changed
                changed = True
        return changed

    def _record_lap_time_for_stint(self, rn: str, lap_time: str) -> bool:
        """Associate a completed lap with its set for tyre statistics."""
        entry = self._state["drivers"].get(rn)
        if not entry or not record_stint_best(
            entry.get("tyre_history") or {}, lap_time
        ):
            return False
        self._recompute_tyre_statistics()
        return True

    def _record_lap_for_history(
        self,
        rn: str,
        lap_time: str,
        lap_num: int | None = None,
        *,
        explicit_number: Any = None,
        snapshot: bool = False,
        previous_time: str | None = None,
    ) -> bool:
        """Record a completed lap time in the driver's lap history.

        Called when LastLapTime changes, indicating a new lap was completed.
        """
        entry = self._state["drivers"].get(rn)
        if not entry:
            return False

        lap_history = entry.get("lap_history")
        if not lap_history:
            return False

        timing = entry.get("timing", {})
        current_position = timing.get("position")

        use_lap_num, changed = record_lap_time(
            lap_history,
            lap_time,
            lap_num,
            explicit_number=explicit_number,
            snapshot=snapshot,
        )

        # Capture grid position on first lap if not already set
        if use_lap_num == 1 and self._can_infer_grid(rn, lap_history):
            lap_history["grid_position"] = current_position

        if changed:
            self._update_fastest_lap(rn, use_lap_num, lap_time)
        # A stint can echo or correct the in-lap with the previous counter.
        # Keep all three splits on their proven lap in either arrival order.
        if timing.get("in_pit") and any(
            self._sector_bests.matches_next_splits(rn, use_lap_num, value)
            for value in (lap_time, previous_time)
            if value
        ):
            return changed
        sectors_changed = self._mark_sector_lap_completed(entry, use_lap_num)
        return changed or sectors_changed

    def _mark_sector_lap_completed(self, entry: dict[str, Any], lap_num: int) -> bool:
        """Mark current sector progress as a completed lap."""
        sectors = entry.get("sectors")
        if not isinstance(sectors, dict):
            return False

        sectors = self._ensure_sector_state(entry)
        current = sectors["current"]
        changed = False
        s3 = current.get(2)
        s3_time = s3.get("time") if isinstance(s3, dict) else None

        if s3_time is not None:
            for idx in (0, 1):
                changed = self._clear_current_sector(sectors, idx) or changed
            if s3.get("lap") != lap_num:
                candidate = sectors.get("raw", {}).get(2, {}).get("candidate")
                if (
                    isinstance(candidate, dict)
                    and candidate.get("time") == s3_time
                    and candidate.get("lap") == s3.get("lap")
                ):
                    candidate["lap"] = lap_num
                s3["lap"] = lap_num
                changed = True
            last_completed = {
                "number": 3,
                **s3,
            }
            if sectors.get("last_completed_sector") != last_completed:
                sectors["last_completed_sector"] = last_completed
                changed = True
            if sectors.get("current_lap") != lap_num:
                sectors["current_lap"] = lap_num
                changed = True
            if sectors.get("pending_completed_lap") is not None:
                sectors["pending_completed_lap"] = None
                changed = True
            if sectors.get("state") != "lap_complete":
                sectors["state"] = "lap_complete"
                changed = True
            return changed

        for idx in (0, 1):
            changed = self._clear_current_sector(sectors, idx) or changed
        if sectors.get("current_lap") is not None:
            sectors["current_lap"] = None
            changed = True
        if sectors.get("pending_completed_lap") != lap_num:
            sectors["pending_completed_lap"] = lap_num
            changed = True
        state = self._derive_sector_progress_state(sectors)
        if sectors.get("state") != state:
            sectors["state"] = state
            changed = True
        return changed

    def _update_fastest_lap(self, rn: str, lap_num: int | None, lap_time: str) -> bool:
        """Update overall fastest lap if the provided lap is quicker."""
        lap_secs = self._parse_laptime_secs(lap_time)
        if lap_secs is None:
            return False

        fastest = self._state.get("fastest_lap")
        if not isinstance(fastest, dict):
            fastest = self._empty_fastest_lap()

        prev_secs = fastest.get("time_secs")
        if prev_secs is not None and lap_secs >= prev_secs:
            return False

        rn_key = str(rn)
        entry = self._state.get("drivers", {}).get(rn_key, {}) or {}
        identity = entry.get("identity", {}) if isinstance(entry, dict) else {}
        team_color = self._normalize_team_color(identity.get("team_color"))

        self._state["fastest_lap"] = {
            "racing_number": rn_key,
            "lap": lap_num,
            "time": lap_time,
            "time_secs": lap_secs,
            "tla": identity.get("tla"),
            "name": identity.get("name"),
            "team": identity.get("team"),
            "team_color": team_color,
        }
        return True

    def _recompute_fastest_lap_from_history(self) -> bool:
        """Recompute fastest lap by scanning lap history (replay init)."""
        drivers = self._state.get("drivers", {}) or {}
        best_secs: float | None = None
        best_rn: str | None = None
        best_lap: int | None = None
        best_time: str | None = None

        for rn in sorted(drivers.keys(), key=str):
            entry = drivers.get(rn, {}) or {}
            lap_history = entry.get("lap_history", {}) or {}
            laps = lap_history.get("laps", {})
            if not isinstance(laps, dict):
                continue
            for lap_key, lap_time in laps.items():
                if not isinstance(lap_time, str) or not lap_time:
                    continue
                lap_secs = self._parse_laptime_secs(lap_time)
                if lap_secs is None:
                    continue
                if best_secs is not None and lap_secs >= best_secs:
                    continue
                try:
                    lap_num = int(lap_key)
                except (TypeError, ValueError):
                    lap_num = None
                best_secs = lap_secs
                best_rn = str(rn)
                best_lap = lap_num
                best_time = lap_time

        if best_secs is None or best_rn is None or best_time is None:
            empty = self._empty_fastest_lap()
            if self._state.get("fastest_lap") != empty:
                self._state["fastest_lap"] = empty
                return True
            return False

        entry = drivers.get(best_rn, {}) or {}
        identity = entry.get("identity", {}) if isinstance(entry, dict) else {}
        team_color = self._normalize_team_color(identity.get("team_color"))

        fastest = {
            "racing_number": best_rn,
            "lap": best_lap,
            "time": best_time,
            "time_secs": best_secs,
            "tla": identity.get("tla"),
            "name": identity.get("name"),
            "team": identity.get("team"),
            "team_color": team_color,
        }
        if self._state.get("fastest_lap") != fastest:
            self._state["fastest_lap"] = fastest
            return True
        return False

    def _recompute_tyre_statistics(self) -> None:
        """Recompute aggregated tyre statistics from all driver stint history."""
        compounds_data: dict[str, dict] = {}
        start_compounds: set[str] = set()
        drivers = self._state.get("drivers", {})

        for rn, info in drivers.items():
            tyre_history = info.get("tyre_history", {})
            identity = info.get("identity", {})
            driver_name = identity.get("last_name") or identity.get("name")
            team_color = identity.get("team_color")

            stints = tyre_history.get("stints", [])
            for stint in stints:
                if is_tyre_continuation(stints, stint):
                    continue
                compound = self._normalize_compound(stint.get("compound"))
                if not compound or compound == "UNKNOWN":
                    continue
                if stint.get("stint_index") == 0:
                    start_compounds.add(compound)

                comp = compounds_data.setdefault(
                    compound,
                    {
                        "best_times": [],
                        "total_laps": 0,
                        "sets_used": 0,
                        "sets_used_total": 0,
                    },
                )

                # Accumulate laps
                comp["total_laps"] += stint.get("total_laps", 0) or 0
                comp["sets_used_total"] += 1
                if stint.get("new") is True:
                    comp["sets_used"] += 1

                # Track best times (only if we have a recorded time)
                if stint.get("best_lap_time_secs") is not None:
                    comp["best_times"].append(
                        {
                            "time": stint["best_lap_time"],
                            "time_secs": stint["best_lap_time_secs"],
                            "racing_number": rn,
                            "driver_name": driver_name,
                            "driver_tla": identity.get("tla"),
                            "team_color": team_color,
                            "stint_index": stint.get("stint_index"),
                            "new_tyre": stint.get("new"),
                        }
                    )

        # Sort and trim to top 3 per compound
        for comp in compounds_data.values():
            comp["best_times"].sort(key=lambda x: x["time_secs"])
            comp["best_times"] = comp["best_times"][:3]

        # Calculate fastest compound and deltas
        fastest_time: float | None = None
        fastest_compound: str | None = None
        for compound, data in compounds_data.items():
            if data["best_times"]:
                t = data["best_times"][0]["time_secs"]
                if fastest_time is None or t < fastest_time:
                    fastest_time = t
                    fastest_compound = compound

        deltas: dict[str, float] = {}
        for compound, data in compounds_data.items():
            if data["best_times"] and fastest_time is not None:
                deltas[compound] = round(
                    data["best_times"][0]["time_secs"] - fastest_time, 3
                )

        self._state["tyre_statistics"] = {
            "compounds": compounds_data,
            "fastest_compound": fastest_compound,
            "fastest_time": (
                self._format_laptime(fastest_time) if fastest_time else None
            ),
            "fastest_time_secs": fastest_time,
            "deltas": deltas,
            "start_compounds": self._sort_compounds(start_compounds),
        }

    @staticmethod
    def _format_laptime(secs: float | None) -> str | None:
        """Format seconds as M:SS.mmm lap time string."""
        if secs is None:
            return None
        minutes = int(secs // 60)
        remaining = secs - (minutes * 60)
        return f"{minutes}:{remaining:06.3f}"

    @staticmethod
    def _empty_fastest_lap() -> dict[str, Any]:
        return {
            "racing_number": None,
            "lap": None,
            "time": None,
            "time_secs": None,
            "tla": None,
            "name": None,
            "team": None,
            "team_color": None,
        }

    @staticmethod
    def _normalize_team_color(value: Any) -> Any:
        if not isinstance(value, str) or not value:
            return value
        if value.startswith("#"):
            return value
        return f"#{value}"

    def _merge_lapcount(self, payload: dict) -> None:
        # payload may be either {CurrentLap, TotalLaps} or wrapped
        curr = payload.get("CurrentLap") or payload.get("LapCount")
        total = payload.get("TotalLaps", self._state.get("lap_total"))
        try:
            curr_i = int(curr) if curr is not None else None
        except Exception:
            curr_i = None
        try:
            total_i = int(total) if total is not None else None
        except Exception:
            total_i = None
        self._state["lap_current"] = curr_i
        self._state["lap_total"] = total_i
        # Mirror into each driver for convenience
        for entry in self._state["drivers"].values():
            entry.setdefault("laps", {})
            entry["laps"].update({"lap_current": curr_i, "lap_total": total_i})
            observe_tyre_boundaries(entry, session_lap=curr_i)
        # Recompute leader as lap and position updates can interact
        self._recompute_leader_from_state()

    @staticmethod
    def _parse_laptime_secs(value: str | None) -> float | None:
        """Parse a lap time formatted like 'M:SS.mmm' or 'SS.mmm' to seconds."""
        if not value:
            return None
        try:
            s = value.strip()
            if ":" in s:
                minutes_str, sec_str = s.split(":", 1)
                minutes = int(minutes_str)
                seconds = float(sec_str)
                return minutes * 60.0 + seconds
            return float(s)
        except Exception:
            return None

    @staticmethod
    def _normalize_compound(value: Any) -> str | None:
        return normalize_compound(value)

    @staticmethod
    def _sort_compounds(compounds: set[str]) -> list[str]:
        order = ["SOFT", "MEDIUM", "HARD", "INTERMEDIATE", "WET"]
        order_index = {name: idx for idx, name in enumerate(order)}
        return sorted(
            compounds,
            key=lambda name: (order_index.get(name, len(order_index)), name),
        )

    def _capture_grid_positions_if_needed(self) -> None:
        """Capture current positions as grid positions on session start.

        Only captures once per session (when grid_position is still None).
        """
        drivers = self._state.get("drivers", {})
        for rn, entry in drivers.items():
            lap_history = entry.get("lap_history")
            if not lap_history:
                continue
            # Only capture if not already set
            if self._can_infer_grid(rn, lap_history):
                current_pos = entry.get("timing", {}).get("position")
                if current_pos:
                    lap_history["grid_position"] = current_pos

    def _clear_lap_history(self) -> None:
        """Clear lap history for all drivers on session end."""
        drivers = self._state.get("drivers", {})
        for _rn, entry in drivers.items():
            entry["lap_history"] = {
                "laps": {},
                "last_recorded_lap": 0,
                "grid_position": None,
                "completed_laps": 0,
            }

    def _merge_sessionstatus(self, payload: dict) -> None:
        self._push_laps.update("SessionStatus", payload)
        self._publish_push_laps()
        previous = self._state.get("session_status")
        was_running = self._session_status_is_running(previous)
        was_terminal = self._session_status_is_terminal(previous)
        self._state["session_status"] = payload
        is_running = self._session_status_is_running(payload)
        if isinstance(payload, dict):
            self._grid_stream.observe_status(payload)
        if self._grid_stream.started:
            self._grid_updated()
        if is_running and was_terminal:
            self._minisectors.reset("session_change")
        if is_running and not was_running and not self._replay_mode:
            self._tyre_live_started_mono = time.monotonic()
            self._tyre_first_compound_logged = False
            self._tyre_missing_warning_logged = False
        elif not is_running and self._session_status_is_terminal(payload):
            self._tyre_live_started_mono = None
        with suppress(Exception):
            msg = str(payload.get("Status") or payload.get("Message") or "").strip()
            started_flag = payload.get("Started")
            # Keep driver timing open through raw Finished because valid lap
            # completions can still arrive until the session is finalised.
            if msg in ("Finalised", "Ends"):
                self._state["frozen"] = True
            # Unfreeze on new session start or green running
            elif started_flag is True or msg in ("Started", "Green", "GreenFlag"):
                self._state["frozen"] = False
                # Capture grid positions when session starts
                self._capture_grid_positions_if_needed()

    @staticmethod
    def _session_status_is_running(payload: Any) -> bool:
        if not isinstance(payload, dict):
            return False
        status = str(payload.get("Status") or payload.get("Message") or "").strip()
        return payload.get("Started") is True or status in {
            "Started",
            "Green",
            "GreenFlag",
        }

    @staticmethod
    def _session_status_is_terminal(payload: Any) -> bool:
        if not isinstance(payload, dict):
            return False
        status = str(payload.get("Status") or payload.get("Message") or "").strip()
        return status in {"Finished", "Finalised", "Ends"}

    @staticmethod
    def _extract(data: dict, key: str) -> dict | None:
        if not isinstance(data, dict):
            return None
        messages = data.get("M")
        if isinstance(messages, list):
            for update in messages:
                args = update.get("A", [])
                if len(args) >= 2 and args[0] == key:
                    return args[1]
        result = data.get("R")
        if isinstance(result, dict) and key in result:
            return result.get(key)
        return None

    def _deliver(self) -> None:
        if self._deliver_handle is not None:
            self._deliver_handle.cancel()
            self._deliver_handle = None
        if _is_no_spoiler_blocked(self):
            return
        # Push deep-copied shallow dict to avoid accidental external mutation
        self.async_set_updated_data(self._state)

    def _schedule_deliver(self) -> None:
        if self._replay_mode and self.config_entry is not None:
            controller = (
                self.hass.data.get(DOMAIN, {})
                .get(self.config_entry.entry_id, {})
                .get("replay_controller")
            )
            if controller is not None and controller.state == ReplayState.SEEKING:
                # Keep every merge and lap in order, but publish once per
                # catch-up batch instead of copying growing histories per frame.
                if self._deliver_handle is None:
                    self._deliver_handle = self.hass.loop.call_soon(self._deliver)
                return
        self._deliver()

    def _on_driverlist(self, dl: dict) -> None:
        # Allow DriverList merges even when frozen so identity mapping remains available
        changed = self._merge_driverlist(dl)
        if changed:
            # Recompute tyre statistics to update driver names/TLAs
            self._recompute_tyre_statistics()
            self._schedule_deliver()

    def _on_timingdata(self, td: dict) -> None:
        if _is_no_spoiler_blocked(self):
            return
        if self._state.get("frozen") and not self._replay_mode:
            return
        observe = getattr(self._bus, "consumed_observation", None)
        observation = (
            observe(td, self._delay) if callable(observe) else pending_observation()
        )
        observation_changed = self._state.get("race_trace_observation") != observation
        self._state["race_trace_observation"] = observation
        if self._merge_timingdata(td) or observation_changed:
            self._schedule_deliver()

    def _on_timingapp(self, ta: dict) -> None:
        if self._state.get("frozen") and not self._replay_mode:
            return
        if self._merge_timingapp(ta):
            self._schedule_deliver()

    def _on_lapcount(self, lc: dict) -> None:
        if self._state.get("frozen"):
            return
        self._merge_lapcount(lc)
        self._schedule_deliver()

    def _on_sessionstatus(self, ss: dict) -> None:
        # Always process SessionStatus so we can transition out of frozen on new sessions
        self._merge_sessionstatus(ss)
        self._schedule_deliver()

    def _on_driver_race_info(self, payload: dict) -> None:
        """Handle DriverRaceInfo stream for early grid positions."""
        if not isinstance(payload, dict):
            return
        drivers = self._state["drivers"]
        changed = False
        for rn, info in payload.items():
            if not isinstance(info, dict):
                continue
            # Apply the filter in delivery order, after any queued session reset.
            # An otherwise unused row can still introduce a new driver.
            if (
                rn in drivers
                and "PitStops" not in info
                and info.get("Position") is None
            ):
                continue

            entry = drivers.setdefault(rn, {})
            entry.setdefault("identity", {})
            entry.setdefault("timing", {})
            entry.setdefault("tyres", {})
            entry.setdefault("laps", {})
            entry.setdefault(
                "tyre_history", {"stints": [], "current_stint_index": None}
            )
            entry.setdefault(
                "lap_history",
                {
                    "laps": {},
                    "last_recorded_lap": 0,
                    "grid_position": None,
                    "completed_laps": 0,
                },
            )

            timing = entry["timing"]
            if "PitStops" in info:
                pit_stops = self._parse_stream_int(info.get("PitStops"))
                if pit_stops is not None and timing.get("pit_stops") != pit_stops:
                    timing["pit_stops"] = pit_stops
                    changed = True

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

            lap_history = entry["lap_history"]
            # Set grid_position only if not already set and no laps completed
            if (
                self._can_infer_grid(rn, lap_history)
                and (lap_history.get("completed_laps") or 0) == 0
            ):
                lap_history["grid_position"] = grid_pos
                changed = True

        if changed:
            self._schedule_deliver()

    def _on_lap_history(self, lh: dict) -> None:
        """Apply pre-built lap history from replay initial state injection."""
        if not isinstance(lh, dict):
            return
        drivers = self._state.setdefault("drivers", {})
        changed = False
        for rn, history_data in lh.items():
            if not isinstance(history_data, dict):
                continue
            # Create driver entry if it doesn't exist (LapHistory may arrive before DriverList/TimingData)
            entry = drivers.setdefault(rn, {})
            entry.setdefault("identity", {})
            entry.setdefault("timing", {})
            entry.setdefault("tyres", {})
            entry.setdefault("laps", {})
            entry.setdefault(
                "tyre_history", {"stints": [], "current_stint_index": None}
            )
            if restore_tyre_boundaries(entry, history_data.get("tyre_boundaries")):
                changed = True
            lap_history = entry.setdefault(
                "lap_history",
                {
                    "laps": {},
                    "last_recorded_lap": 0,
                    "grid_position": None,
                    "completed_laps": 0,
                },
            )
            # Only apply if our lap_history is empty (initial load)
            if lap_history.get("last_recorded_lap", 0) == 0:
                laps = history_data.get("laps", {})
                grid_pos = history_data.get("grid_position")
                last_lap = history_data.get("last_recorded_lap", 0)
                completed_laps = history_data.get("completed_laps")
                if laps or grid_pos:
                    lap_history["laps"] = dict(laps)
                    metadata = history_data.get("lap_metadata")
                    lap_history["lap_metadata"] = (
                        deepcopy(metadata) if isinstance(metadata, dict) else {}
                    )
                    lap_history["grid_position"] = grid_pos
                    lap_history["last_recorded_lap"] = last_lap
                    if isinstance(completed_laps, int):
                        lap_history["completed_laps"] = completed_laps
                    else:
                        lap_history["completed_laps"] = last_lap
                    changed = True
        if changed:
            self._schedule_deliver()

    async def async_config_entry_first_refresh(self):
        await super().async_config_entry_first_refresh()
        self._session_fingerprint = self._current_session_fingerprint()
        self._minisectors.set_session(self._session_fingerprint)
        with suppress(Exception):
            self._session_unsub = self._session_coord.async_add_listener(
                self._on_session_index_update
            )
        # Subscribe to LiveBus streams
        try:
            bus = self._bus or self.hass.data.get(DOMAIN, {}).get("live_bus")  # type: ignore[assignment]
        except Exception:
            bus = None
        if bus is not None:
            self._unsubs.append(
                bus.subscribe(
                    "Heartbeat", _wrap_delayed_handler(self, self._on_push_lap_clock)
                )
            )
            self._unsubs.append(
                bus.subscribe(
                    "RaceControlMessages",
                    _wrap_delayed_handler(self, self._on_push_lap_race_control),
                )
            )
            with suppress(Exception):
                self._unsubs.append(
                    bus.subscribe(
                        "SessionInfo", _wrap_delayed_handler(self, self._on_sessioninfo)
                    )
                )
            with suppress(Exception):
                self._unsubs.append(
                    bus.subscribe(
                        "DriverList", _wrap_delayed_handler(self, self._on_driverlist)
                    )
                )
            with suppress(Exception):
                self._unsubs.append(
                    bus.subscribe(
                        "TimingData", _wrap_delayed_handler(self, self._on_timingdata)
                    )
                )
            with suppress(Exception):
                self._unsubs.append(
                    bus.subscribe(
                        "TimingAppData",
                        _wrap_delayed_handler(self, self._on_timingapp),
                    )
                )
            with suppress(Exception):
                self._unsubs.append(
                    bus.subscribe(
                        "LapCount", _wrap_delayed_handler(self, self._on_lapcount)
                    )
                )
            with suppress(Exception):
                self._unsubs.append(
                    bus.subscribe(
                        "SessionStatus",
                        _wrap_delayed_handler(self, self._on_sessionstatus),
                    )
                )
            with suppress(Exception):
                self._unsubs.append(
                    bus.subscribe(
                        "LapHistory", _wrap_delayed_handler(self, self._on_lap_history)
                    )
                )
            with suppress(Exception):
                self._unsubs.append(
                    bus.subscribe(
                        "DriverRaceInfo",
                        _wrap_delayed_handler(self, self._on_driver_race_info),
                    )
                )
            with suppress(Exception):
                self._unsubs.append(
                    bus.subscribe(
                        "TrackStatus", _wrap_delayed_handler(self, self._on_trackstatus)
                    )
                )


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if not unload_ok:
        _LOGGER.warning(
            "Skipping runtime cleanup because one or more platforms failed to unload for entry %s",
            entry.entry_id,
        )
        return False

    try:
        data_root = hass.data.get(DOMAIN)
        data = None
        if isinstance(data_root, dict):
            data = data_root.pop(entry.entry_id, None)
        if isinstance(data, dict):
            async_cancel_f1tv_auth_status_refresh(hass, entry.entry_id)
            await _async_close_runtime_mapping(data)
        unregister_entry_name_settings(entry.entry_id)
        entry.runtime_data = None
        # If this was the last entry, remove dev-only stats reporter.
        if isinstance(data_root, dict):
            with suppress(Exception):
                from .switch import _NO_SPOILER_SWITCH_ENTRY_KEY

                if data_root.get(_NO_SPOILER_SWITCH_ENTRY_KEY) == entry.entry_id:
                    data_root.pop(_NO_SPOILER_SWITCH_ENTRY_KEY, None)
            if not _has_runtime_entries(hass):
                await async_close_pit_stop_archive(hass)
                stats = data_root.get(_JOLPICA_STATS_KEY)
                unsub = stats.get("unsub") if isinstance(stats, dict) else None
                if callable(unsub):
                    with suppress(Exception):
                        unsub()
                data_root.pop(_JOLPICA_STATS_KEY, None)
                await _async_close_shared_client_if_unused(hass)
    except Exception as err:  # noqa: BLE001
        _LOGGER.debug("Error during entry data cleanup: %s", err)
    return unload_ok


async def async_remove_entry(hass: HomeAssistant, entry: F1ConfigEntry) -> None:
    """Remove storage owned by a deleted config entry."""
    async_dismiss_card_data_notice(hass, entry.entry_id)
    await async_remove_entry_storage(hass, entry.entry_id)
    if not any(
        other.entry_id != entry.entry_id
        for other in hass.config_entries.async_entries(DOMAIN)
    ):
        await async_remove_pit_stop_archive(hass)


def _build_replay_reset_callbacks(*coordinators: Any) -> list[Callable[[], None]]:
    """Build reset callbacks for coordinators that keep replay-sensitive state."""
    return [
        partial(_reset_replay_sensitive_coordinator_state, coordinator)
        for coordinator in coordinators
        if coordinator is not None
    ]


def _reset_replay_sensitive_coordinator_state(coordinator: Any) -> None:
    """Reset accumulated coordinator state before replay rebuild/rewind."""
    if coordinator is None:
        return

    reset_for_replay = getattr(coordinator, "reset_for_replay", None)
    if callable(reset_for_replay):
        reset_for_replay()
        return

    if isinstance(coordinator, WeatherDataCoordinator):
        _clear_delayed_ingest_state(coordinator)
        coordinator._live_session_key = None
        coordinator._last_message = None
        coordinator.data_list = []
        coordinator.async_set_updated_data(None)
        return

    if isinstance(coordinator, RaceControlCoordinator):
        for handle in list(coordinator._deliver_handles):
            with suppress(Exception):
                handle.cancel()
        coordinator._deliver_handles.clear()
        coordinator._live_session_key = None
        coordinator._delivered_session_key = None
        coordinator._seen_ids_set.clear()
        coordinator._seen_ids_order.clear()
        coordinator._startup_cutoff = None
        if coordinator._replay_mode and coordinator._log_store is not None:
            coordinator._log_store.reset_for_replay()
        coordinator.reset_history()
        return

    if isinstance(coordinator, IncidentCoordinator):
        coordinator.reset_for_replay()
        return

    if isinstance(coordinator, LiveModeCoordinator):
        coordinator.reset_for_replay()
        return

    if isinstance(coordinator, LapCountCoordinator):
        _clear_delayed_ingest_state(coordinator)
        coordinator._live_session_key = None
        coordinator._reset_store()
        return

    if isinstance(coordinator, PitStopCoordinator):
        _clear_delayed_ingest_state(coordinator)
        coordinator._live_session_key = None
        coordinator._reset_store()
        return

    if isinstance(coordinator, TeamRadioCoordinator):
        _clear_delayed_ingest_state(coordinator)
        coordinator._live_session_key = None
        coordinator._reset_store()
        return

    if isinstance(coordinator, ChampionshipPredictionCoordinator):
        _clear_delayed_ingest_state(coordinator)
        coordinator._reset_store()
        return

    if isinstance(coordinator, LiveDriversCoordinator):
        _clear_delayed_ingest_state(coordinator)
        coordinator._state = {
            "drivers": {},
            "leader_rn": None,
            "lap_current": None,
            "lap_total": None,
            "session_status": None,
            "track_status": None,
            "frozen": False,
            "tyre_statistics": {},
            "fastest_lap": coordinator._empty_fastest_lap(),
        }
        coordinator.async_set_updated_data(coordinator._state)
        return

    if isinstance(coordinator, TrackStatusCoordinator):
        if coordinator._deliver_handle is not None:
            with suppress(Exception):
                coordinator._deliver_handle.cancel()
            coordinator._deliver_handle = None
        for handle in list(coordinator._deliver_handles):
            with suppress(Exception):
                handle.cancel()
        coordinator._deliver_handles.clear()
        coordinator._live_session_key = None
        coordinator._last_message = None
        coordinator.data_list = []
        coordinator._startup_cutoff = None
        coordinator._last_untimestamped_fingerprint = None
        with suppress(Exception):
            coordinator.hass.data[LATEST_TRACK_STATUS] = None
        coordinator.async_set_updated_data(None)
        return

    if isinstance(coordinator, SessionStatusCoordinator):
        _clear_delayed_ingest_state(coordinator)
        coordinator._reset_status_context()
        coordinator._last_message = None
        coordinator.data_list = []
        coordinator.async_set_updated_data(None)
        return

    if isinstance(coordinator, TopThreeCoordinator):
        _clear_delayed_ingest_state(coordinator)
        coordinator._live_session_key = None
        coordinator._reset_store()
        return

    if isinstance(coordinator, SessionInfoCoordinator):
        _clear_delayed_ingest_state(coordinator)
        coordinator._last_message = None
        coordinator.data_list = []
        coordinator.async_set_updated_data(None)
        return

    if isinstance(coordinator, SessionClockCoordinator):
        _clear_delayed_ingest_state(coordinator)
        coordinator._reset_runtime()
        coordinator._state = coordinator._empty_state()
        coordinator.data_list = [coordinator._state]
        coordinator.async_set_updated_data(coordinator._state)


class F1DataCoordinator(DataUpdateCoordinator):
    """Handles updates from a given F1 endpoint."""

    observe_race_summary: Callable[[dict[str, Any]], Awaitable[None]] | None = None

    def __init__(
        self,
        hass: HomeAssistant,
        url: str,
        name: str,
        session=None,
        user_agent: str | None = None,
        cache=None,
        inflight=None,
        ttl_seconds: int = 30,
        persist_map=None,
        persist_save=None,
        provider_registry: ProviderRegistry | None = None,
        config_entry: ConfigEntry | None = None,
    ):
        super().__init__(
            hass,
            _LOGGER,
            name=name,
            update_interval=timedelta(hours=1),
            config_entry=config_entry,
        )
        self._session = session or async_get_clientsession(hass)
        self._headers = {"User-Agent": str(user_agent)} if user_agent else None
        self._url = url
        self._cache = cache
        self._inflight = inflight
        self._ttl = int(ttl_seconds or 30)
        self._persist = persist_map
        self._persist_save = persist_save
        self._provider_registry = provider_registry
        self._cached_current_seasons: set[str] = set()
        if self._url == API_URL and isinstance(self._persist, dict):
            # The schedule may have expired while dependent records survive,
            # or a previous version may have persisted a mix of two seasons.
            schedule_keys = {self._request_url, API_URL}
            for key, record in self._persist.items():
                if key in schedule_keys or "/ergast/f1/current/" in key:
                    if isinstance(record, dict) and (
                        season := self._extract_season(record.get("data"))
                    ):
                        self._cached_current_seasons.add(season)

    @property
    def _request_url(self) -> str:
        return str(URL(self._url).update_query({"limit": "100"}))

    _extract_season = staticmethod(jolpica_season)

    def _calendar_season(self) -> str | None:
        """Only use a calendar that this entry is actively requesting."""
        entry = getattr(self, "config_entry", None)
        if self._url == API_URL or entry is None:
            return None
        registry = entry_runtime_registry(self.hass, entry.entry_id)
        calendar = registry.get("race_coordinator")
        sources = registry.get("card_data_sources")
        if calendar is None or (
            sources is not None and not sources.is_needed(calendar)
        ):
            return None
        return jolpica_season(calendar.data)

    def _handle_season_rollover_if_needed(self, payload: Any) -> None:
        """If current season changed, invalidate cached /current/* endpoints and refresh dependents.

        This avoids keeping last year's 'current' data for weeks due to aggressive TTLs.
        """
        if self._url != API_URL:
            return
        season = self._extract_season(payload)
        if not season:
            return
        entry = getattr(self, "config_entry", None)
        registry = entry_runtime_registry(self.hass, entry.entry_id) if entry else {}
        dependents = (
            "driver_coordinator",
            "constructor_coordinator",
            "last_race_coordinator",
            "season_results_coordinator",
            "sprint_results_coordinator",
            "qualifying_results_coordinator",
            "lap_position_progression_coordinator",
        )
        # The first calendar can arrive after standings (late subscription
        # or recovery from a timeout). Include snapshots already in use.
        previous_seasons = self._cached_current_seasons - {season}
        for name in dependents:
            previous = jolpica_season(getattr(registry.get(name), "data", None))
            if previous and previous != season:
                previous_seasons.add(previous)
        self._cached_current_seasons = {season}
        if not previous_seasons:
            return
        _LOGGER.info(
            "Detected season rollover %s -> %s; invalidating Jolpica /current cache",
            ", ".join(sorted(previous_seasons)),
            season,
        )

        # Keep the new schedule as the baseline for the next restart.
        request_url = self._request_url
        with suppress(Exception):
            if isinstance(self._cache, dict):
                for k in list(self._cache.keys()):
                    ks = str(k)
                    if ks != request_url and "/ergast/f1/current" in ks:
                        self._cache.pop(k, None)
        # Invalidate persisted cache too, so restarts don't re-seed stale 'current' data
        with suppress(Exception):
            if isinstance(self._persist, dict):
                for k in list(self._persist.keys()):
                    ks = str(k)
                    if ks != request_url and "/ergast/f1/current" in ks:
                        self._persist.pop(k, None)
                if callable(self._persist_save):
                    self._persist_save()
        if entry is None:
            return
        sources = registry.get("card_data_sources")
        for name in dependents:
            coord = registry.get(name)
            if coord is None:
                continue
            # A failed refresh retains coordinator.data. Drop prior-year
            # snapshots first, including those held by a dormant card.
            if jolpica_season(getattr(coord, "data", None)) in previous_seasons:
                coord.async_set_updated_data(None)
            if sources is not None and (
                not sources.is_needed(coord) or sources.is_preparing(name)
            ):
                continue
            entry.async_create_background_task(
                self.hass,
                coord.async_refresh(),
                f"Refresh {name} after F1 season rollover",
                eager_start=False,
            )

    async def async_close(self, *_):
        """Placeholder for future cleanup."""
        return

    async def _async_update_data(self):
        """Fetch data from the F1 API."""
        try:
            request_url = self._request_url

            def _validate(payload: dict[str, Any]) -> None:
                if "/driverstandings.json" in request_url:
                    validate_single_page_jolpica(
                        payload,
                        lambda data: standings_leaf_keys(data, "DriverStandings"),
                    )
                elif "/constructorstandings.json" in request_url:
                    validate_single_page_jolpica(
                        payload,
                        lambda data: standings_leaf_keys(data, "ConstructorStandings"),
                    )
                elif "/results.json" in request_url:
                    validate_single_page_jolpica(
                        payload,
                        lambda data: result_leaf_keys(data, "Results"),
                    )
                else:
                    validate_single_page_jolpica(payload, race_leaf_keys)
                validate_jolpica_season(payload, self._calendar_season())

            data = await fetch_json(
                self.hass,
                self._session,
                request_url,
                headers=self._headers,
                ttl_seconds=self._ttl,
                cache=self._cache,
                inflight=self._inflight,
                persist_map=self._persist,
                persist_save=self._persist_save,
                validator=_validate,
            )
            if self.observe_race_summary is not None:
                await self.observe_race_summary(data)
                # The calendar can roll over while the summary is being saved.
                validate_jolpica_season(data, self._calendar_season())
            # No-spoiler: keep the cache warm but don't deliver new data to entities.
            if _is_no_spoiler_jolpica_blocked(self):
                return self.data
            if self._provider_registry is not None:
                data = self._provider_registry.normalize(
                    "jolpica",
                    self._url,
                    data,
                ).payload
            if self._url == API_URL:
                data = await self._async_add_scheduled_laps(data)
                # Dependent refreshes must see the season this update publishes.
                self._handle_season_rollover_if_needed(data)
            return data
        except Exception as err:
            raise UpdateFailed(
                f"Error fetching data: {_format_update_error(err)}"
            ) from err

    async def _async_add_scheduled_laps(self, data: dict) -> dict:
        """Best-effort enrichment of the season schedule from alpha sessions."""
        races = data.get("MRData", {}).get("RaceTable", {}).get("Races")
        if not isinstance(races, list) or not races:
            return data
        season = self._extract_season(data)
        if not season or not season.isdecimal() or len(season) != 4:
            return data

        pages = []
        session_types = ["R"]
        if any(isinstance(race, dict) and race.get("Sprint") for race in races):
            session_types.append("SR")
        for kind in session_types:
            url = scheduled_laps_query_url(season, kind)
            try:
                page = await fetch_json(
                    self.hass,
                    self._session,
                    url,
                    headers=self._headers,
                    ttl_seconds=24 * 3600,
                    cache=self._cache,
                    inflight=self._inflight,
                    persist_map=self._persist,
                    persist_save=self._persist_save,
                    validator=validate_session_page,
                )
                validate_session_page(page)
            except Exception as err:
                _LOGGER.debug("Could not load scheduled %s laps: %s", kind, err)
                continue
            pages.append(page)
        return add_scheduled_laps(data, pages)


class F1NextRaceHistoryCoordinator(DataUpdateCoordinator):
    """Fetch and compute historical facts for the next race circuit."""

    def __init__(
        self,
        hass: HomeAssistant,
        race_coordinator: DataUpdateCoordinator,
        name: str,
        session=None,
        user_agent: str | None = None,
        cache=None,
        inflight=None,
        ttl_seconds: int = 365 * 24 * 3600,
        persist_map=None,
        persist_save=None,
        config_entry: ConfigEntry | None = None,
        auto_start: bool = True,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=name,
            update_interval=timedelta(hours=1),
            config_entry=config_entry,
        )
        self._race_coordinator = race_coordinator
        self._session = session or async_get_clientsession(hass)
        self._headers = {"User-Agent": str(user_agent)} if user_agent else None
        self._cache = cache
        self._inflight = inflight
        self._ttl = int(ttl_seconds or 365 * 24 * 3600)
        self._persist = persist_map
        self._persist_save = persist_save
        self._target_key: tuple[str, str, str] | None = None
        self._source_unsub = None
        if auto_start:
            self.async_start()

    @ha_callback
    def async_start(self) -> None:
        """Follow schedule changes only while a consumer needs circuit history."""
        if self._source_unsub is None and hasattr(
            self._race_coordinator, "async_add_listener"
        ):
            self._source_unsub = self._race_coordinator.async_add_listener(
                self._handle_race_source_update
            )

    @ha_callback
    def async_stop(self) -> None:
        """Release schedule demand without shutting down the reusable source."""
        if callable(self._source_unsub):
            self._source_unsub()
        self._source_unsub = None

    async def async_close(self, *_):
        self.async_stop()

    @staticmethod
    def _empty_history() -> dict[str, Any]:
        return {
            "defending_winner": None,
            "defending_pole_sitter": None,
            "last_5_winners": [],
            "last_5_poles": [],
            "top_5_driver_wins_here": [],
            "top_5_constructor_wins_here": [],
            "first_f1_race_here": None,
            "races_held_here": 0,
            "last_year_podium": None,
            "dnf_rate_last_5": 0.0,
            "dnf_rate_last_5_stats": {
                "race_count": 0,
                "starter_count": 0,
                "finisher_count": 0,
                "dnf_count": 0,
                "dnf_rate_pct": 0.0,
                "per_race": [],
            },
            "pole_to_win_conversion_last_5": 0.0,
            "pole_to_win_conversion_last_5_stats": {
                "race_count": 0,
                "pole_to_win_count": 0,
                "conversion_rate_pct": 0.0,
                "per_race": [],
            },
        }

    @staticmethod
    def _season_int(value: Any) -> int:
        try:
            return int(str(value).strip())
        except Exception:
            return 0

    @staticmethod
    def _round_int(value: Any) -> int:
        try:
            return int(str(value).strip())
        except Exception:
            return 0

    @staticmethod
    def _race_date(value: dict[str, Any] | None) -> str | None:
        raw = value.get("date") if isinstance(value, dict) else None
        if raw is None:
            return None
        text = str(raw).strip()
        return text or None

    @staticmethod
    def _race_key(value: dict[str, Any] | None) -> tuple[str, str]:
        if not isinstance(value, dict):
            return ("", "")
        season = value.get("season")
        round_ = value.get("round")
        return (
            str(season).strip() if season is not None else "",
            str(round_).strip() if round_ is not None else "",
        )

    @classmethod
    def _history_sort_key(cls, race: dict[str, Any]) -> tuple[str, int, int]:
        return (
            cls._race_date(race) or "",
            cls._season_int(race.get("season")),
            cls._round_int(race.get("round")),
        )

    @staticmethod
    def _driver_name(driver: dict[str, Any] | None) -> str | None:
        if not isinstance(driver, dict):
            return None
        given = str(driver.get("givenName") or "").strip()
        family = str(driver.get("familyName") or "").strip()
        combined = " ".join(part for part in (given, family) if part)
        if combined:
            return combined
        code = str(driver.get("code") or "").strip()
        return code or None

    @staticmethod
    def _first_race(payload: dict[str, Any] | None) -> dict[str, Any] | None:
        races = (
            (payload or {}).get("MRData", {}).get("RaceTable", {}).get("Races", [])
            if isinstance(payload, dict)
            else []
        )
        if isinstance(races, list) and races:
            first = races[0]
            return first if isinstance(first, dict) else None
        return None

    @staticmethod
    def _find_result(
        results: list[dict[str, Any]], position: str
    ) -> dict[str, Any] | None:
        for result in results:
            if str(result.get("position") or "").strip() == position:
                return result
        if position == "1" and results:
            first = results[0]
            return first if isinstance(first, dict) else None
        return None

    @staticmethod
    def _is_finisher_status(status: Any) -> bool:
        text = str(status or "").strip()
        if not text:
            return False
        if text == "Finished":
            return True
        return bool(_FINISHING_PLUS_LAPS_RE.match(text))

    @classmethod
    def _normalize_winner(
        cls, race: dict[str, Any], result: dict[str, Any] | None
    ) -> dict[str, Any] | None:
        if not isinstance(result, dict):
            return None
        driver = result.get("Driver") if isinstance(result.get("Driver"), dict) else {}
        constructor = (
            result.get("Constructor")
            if isinstance(result.get("Constructor"), dict)
            else {}
        )
        return {
            "season": str(race.get("season") or ""),
            "round": str(race.get("round") or ""),
            "race_name": race.get("raceName"),
            "date": race.get("date"),
            "driver_id": driver.get("driverId"),
            "driver_code": driver.get("code"),
            "driver_name": cls._driver_name(driver),
            "constructor_id": constructor.get("constructorId"),
            "constructor_name": constructor.get("name"),
            "grid": result.get("grid"),
        }

    @classmethod
    def _normalize_pole(
        cls, race: dict[str, Any], qualifying_result: dict[str, Any] | None
    ) -> dict[str, Any] | None:
        if not isinstance(qualifying_result, dict):
            return None
        driver = (
            qualifying_result.get("Driver")
            if isinstance(qualifying_result.get("Driver"), dict)
            else {}
        )
        constructor = (
            qualifying_result.get("Constructor")
            if isinstance(qualifying_result.get("Constructor"), dict)
            else {}
        )
        return {
            "season": str(race.get("season") or ""),
            "round": str(race.get("round") or ""),
            "race_name": race.get("raceName"),
            "date": race.get("date"),
            "driver_id": driver.get("driverId"),
            "driver_code": driver.get("code"),
            "driver_name": cls._driver_name(driver),
            "constructor_id": constructor.get("constructorId"),
            "constructor_name": constructor.get("name"),
            "q1": qualifying_result.get("Q1"),
            "q2": qualifying_result.get("Q2"),
            "q3": qualifying_result.get("Q3"),
        }

    @classmethod
    def _normalize_podium(
        cls, race: dict[str, Any], results: list[dict[str, Any]]
    ) -> dict[str, Any] | None:
        podium_items: list[dict[str, Any]] = []
        ordered = sorted(
            [
                result
                for result in results
                if str(result.get("position") or "").strip() in {"1", "2", "3"}
            ],
            key=lambda result: cls._round_int(result.get("position")),
        )
        for result in ordered[:3]:
            driver = (
                result.get("Driver") if isinstance(result.get("Driver"), dict) else {}
            )
            constructor = (
                result.get("Constructor")
                if isinstance(result.get("Constructor"), dict)
                else {}
            )
            podium_items.append(
                {
                    "position": str(result.get("position") or ""),
                    "driver_id": driver.get("driverId"),
                    "driver_code": driver.get("code"),
                    "driver_name": cls._driver_name(driver),
                    "constructor_id": constructor.get("constructorId"),
                    "constructor_name": constructor.get("name"),
                    "grid": result.get("grid"),
                }
            )
        if not podium_items:
            return None
        return {
            "season": str(race.get("season") or ""),
            "round": str(race.get("round") or ""),
            "race_name": race.get("raceName"),
            "date": race.get("date"),
            "podium": podium_items,
        }

    @staticmethod
    def _normalize_first_race(race: dict[str, Any] | None) -> dict[str, Any] | None:
        if not isinstance(race, dict):
            return None
        return {
            "season": str(race.get("season") or ""),
            "round": str(race.get("round") or ""),
            "race_name": race.get("raceName"),
            "date": race.get("date"),
            "url": race.get("url"),
        }

    @staticmethod
    def _history_url(*parts: str) -> str:
        return "https://api.jolpi.ca/ergast/f1/" + "/".join(
            part.strip("/") for part in parts
        )

    async def _fetch_url(self, url: str) -> Any:
        from yarl import URL

        request_url = str(URL(url).update_query({"limit": "100"}))

        def _validate(payload: dict[str, Any]) -> None:
            if "/qualifying.json" in request_url:
                validate_single_page_jolpica(
                    payload,
                    lambda data: result_leaf_keys(data, "QualifyingResults"),
                )
            elif "/results" in request_url:
                validate_single_page_jolpica(
                    payload,
                    lambda data: result_leaf_keys(data, "Results"),
                )
            else:
                validate_single_page_jolpica(payload, race_leaf_keys)

        payload = await fetch_json(
            self.hass,
            self._session,
            request_url,
            headers=self._headers,
            ttl_seconds=self._ttl,
            cache=self._cache,
            inflight=self._inflight,
            persist_map=self._persist,
            persist_save=self._persist_save,
            validator=_validate,
        )
        return payload

    def _target_race(self) -> dict[str, Any] | None:
        payload = getattr(self._race_coordinator, "data", None) or {}
        races = payload.get("MRData", {}).get("RaceTable", {}).get("Races", [])
        _, race = get_next_race(
            races,
            grace=RACE_SWITCH_GRACE,
            default_time="00:00:00Z",
        )
        return race if isinstance(race, dict) else None

    @staticmethod
    def _target_key_from_race(
        race: dict[str, Any] | None,
    ) -> tuple[str, str, str] | None:
        if not isinstance(race, dict):
            return None
        circuit = race.get("Circuit") if isinstance(race.get("Circuit"), dict) else {}
        circuit_id = str(circuit.get("circuitId") or "").strip()
        date = str(race.get("date") or "").strip()
        round_ = str(race.get("round") or "").strip()
        if not circuit_id or not date:
            return None
        return (circuit_id, date, round_)

    @ha_callback
    def _handle_race_source_update(self) -> None:
        next_target = self._target_key_from_race(self._target_race())
        if next_target is None or next_target == self._target_key:
            return
        self.hass.async_create_task(self.async_request_refresh())

    async def _async_update_data(self):
        history = self._empty_history()
        try:
            target_race = self._target_race()
            target_key = self._target_key_from_race(target_race)
            self._target_key = target_key
            if target_race is None or target_key is None:
                return history

            circuit = (
                target_race.get("Circuit")
                if isinstance(target_race.get("Circuit"), dict)
                else {}
            )
            circuit_id = str(circuit.get("circuitId") or "").strip()
            target_date = self._race_date(target_race)
            if not circuit_id or not target_date:
                return history

            circuit_races_url = self._history_url(
                "circuits", circuit_id, "races.json?limit=100"
            )
            winners_url = self._history_url(
                "circuits", circuit_id, "results", "1.json?limit=100"
            )

            circuit_races_payload, winners_payload = await asyncio.gather(
                self._fetch_url(circuit_races_url),
                self._fetch_url(winners_url),
            )

            all_races = (
                (circuit_races_payload or {})
                .get("MRData", {})
                .get("RaceTable", {})
                .get("Races", [])
            )
            completed_races = [
                race
                for race in all_races
                if isinstance(race, dict)
                and (self._race_date(race) or "") < target_date
            ]
            completed_races.sort(key=self._history_sort_key)
            history["first_f1_race_here"] = self._normalize_first_race(
                completed_races[0] if completed_races else None
            )
            history["races_held_here"] = len(completed_races)
            if not completed_races:
                return history

            latest_five = list(reversed(completed_races[-5:]))

            winners_races = (
                (winners_payload or {})
                .get("MRData", {})
                .get("RaceTable", {})
                .get("Races", [])
            )
            driver_wins: dict[str, dict[str, Any]] = {}
            constructor_wins: dict[str, dict[str, Any]] = {}
            winners_by_race: dict[tuple[str, str], dict[str, Any]] = {}
            for race in winners_races:
                if not isinstance(race, dict):
                    continue
                if (self._race_date(race) or "") >= target_date:
                    continue
                winner = self._find_result(race.get("Results", []) or [], "1")
                normalized = self._normalize_winner(race, winner)
                if normalized is None:
                    continue
                winners_by_race[self._race_key(race)] = normalized

                driver_id = str(normalized.get("driver_id") or "").strip()
                if driver_id:
                    stats = driver_wins.setdefault(
                        driver_id,
                        {
                            "driver_id": normalized.get("driver_id"),
                            "driver_code": normalized.get("driver_code"),
                            "driver_name": normalized.get("driver_name"),
                            "wins": 0,
                            "first_win_season": normalized.get("season"),
                            "last_win_season": normalized.get("season"),
                        },
                    )
                    stats["wins"] += 1
                    if self._season_int(normalized.get("season")) < self._season_int(
                        stats.get("first_win_season")
                    ):
                        stats["first_win_season"] = normalized.get("season")
                    if self._season_int(normalized.get("season")) > self._season_int(
                        stats.get("last_win_season")
                    ):
                        stats["last_win_season"] = normalized.get("season")

                constructor_id = str(normalized.get("constructor_id") or "").strip()
                if constructor_id:
                    stats = constructor_wins.setdefault(
                        constructor_id,
                        {
                            "constructor_id": normalized.get("constructor_id"),
                            "constructor_name": normalized.get("constructor_name"),
                            "wins": 0,
                            "first_win_season": normalized.get("season"),
                            "last_win_season": normalized.get("season"),
                        },
                    )
                    stats["wins"] += 1
                    if self._season_int(normalized.get("season")) < self._season_int(
                        stats.get("first_win_season")
                    ):
                        stats["first_win_season"] = normalized.get("season")
                    if self._season_int(normalized.get("season")) > self._season_int(
                        stats.get("last_win_season")
                    ):
                        stats["last_win_season"] = normalized.get("season")

            result_urls = [
                self._history_url(
                    str(race.get("season") or ""),
                    str(race.get("round") or ""),
                    "results.json",
                )
                for race in latest_five
            ]
            qualifying_urls = [
                self._history_url(
                    str(race.get("season") or ""),
                    str(race.get("round") or ""),
                    "qualifying.json",
                )
                for race in latest_five
            ]
            result_payloads, qualifying_payloads = await asyncio.gather(
                asyncio.gather(*(self._fetch_url(url) for url in result_urls)),
                asyncio.gather(
                    *(self._fetch_url(url) for url in qualifying_urls),
                    return_exceptions=True,
                ),
            )

            briefing_details = []
            last_five_winners: list[dict[str, Any]] = []
            last_five_poles: list[dict[str, Any]] = []
            dnf_per_race: list[dict[str, Any]] = []
            pole_to_win_per_race: list[dict[str, Any]] = []
            starter_count = 0
            finisher_count = 0
            dnf_count = 0
            pole_to_win_count = 0
            last_year_podium = None
            defending_pole_sitter = None
            previous_season = self._season_int(target_race.get("season")) - 1

            for idx, race in enumerate(latest_five):
                race_key = self._race_key(race)
                result_race = self._first_race(result_payloads[idx]) or race
                results = result_race.get("Results", []) or []
                briefing_details.append((race, result_race))
                winner = winners_by_race.get(race_key)
                if winner is None:
                    winner = self._normalize_winner(
                        result_race,
                        self._find_result(results, "1"),
                    )
                if winner is not None:
                    last_five_winners.append(winner)

                starters = len(results)
                finishers = sum(
                    1
                    for result in results
                    if self._is_finisher_status(result.get("status"))
                )
                dnfs = max(0, starters - finishers)
                starter_count += starters
                finisher_count += finishers
                dnf_count += dnfs
                dnf_per_race.append(
                    {
                        "season": str(
                            result_race.get("season") or race.get("season") or ""
                        ),
                        "round": str(
                            result_race.get("round") or race.get("round") or ""
                        ),
                        "race_name": result_race.get("raceName")
                        or race.get("raceName"),
                        "starters": starters,
                        "finishers": finishers,
                        "dnfs": dnfs,
                    }
                )

                winner_result = self._find_result(results, "1")
                winner_name = None
                winner_grid = None
                converted = False
                if winner_result is not None:
                    winner_name = self._driver_name(winner_result.get("Driver"))
                    winner_grid = winner_result.get("grid")
                    converted = str(winner_grid or "").strip() == "1"
                    if converted:
                        pole_to_win_count += 1
                pole_to_win_per_race.append(
                    {
                        "season": str(
                            result_race.get("season") or race.get("season") or ""
                        ),
                        "round": str(
                            result_race.get("round") or race.get("round") or ""
                        ),
                        "race_name": result_race.get("raceName")
                        or race.get("raceName"),
                        "winner_name": winner_name,
                        "winner_grid": winner_grid,
                        "converted": converted,
                    }
                )

                if (
                    previous_season > 0
                    and self._season_int(result_race.get("season")) == previous_season
                    and last_year_podium is None
                ):
                    last_year_podium = self._normalize_podium(result_race, results)

                qualifying_payload = qualifying_payloads[idx]
                if not isinstance(qualifying_payload, Exception):
                    qualifying_race = self._first_race(qualifying_payload) or race
                    qualifying_results = (
                        qualifying_race.get("QualifyingResults", []) or []
                    )
                    pole_result = None
                    for result in qualifying_results:
                        if str(result.get("position") or "").strip() == "1":
                            pole_result = result
                            break
                    if pole_result is None and qualifying_results:
                        first = qualifying_results[0]
                        pole_result = first if isinstance(first, dict) else None
                    normalized_pole = self._normalize_pole(qualifying_race, pole_result)
                    if normalized_pole is not None:
                        if idx == 0:
                            defending_pole_sitter = normalized_pole
                        last_five_poles.append(normalized_pole)

            dnf_rate = (
                round((dnf_count / starter_count) * 100, 1) if starter_count else 0.0
            )
            conversion_rate = (
                round((pole_to_win_count / len(latest_five)) * 100, 1)
                if latest_five
                else 0.0
            )

            history["defending_winner"] = (
                last_five_winners[0] if last_five_winners else None
            )
            history["defending_pole_sitter"] = defending_pole_sitter
            if briefing := build_briefing(
                target_race, completed_races, winners_races, briefing_details
            ):
                history["race_briefing"] = briefing
            history["last_5_winners"] = last_five_winners
            history["last_5_poles"] = last_five_poles
            history["top_5_driver_wins_here"] = sorted(
                driver_wins.values(),
                key=lambda item: (
                    -int(item.get("wins") or 0),
                    -self._season_int(item.get("last_win_season")),
                    str(item.get("driver_name") or "").lower(),
                    str(item.get("driver_id") or "").lower(),
                ),
            )[:5]
            history["top_5_constructor_wins_here"] = sorted(
                constructor_wins.values(),
                key=lambda item: (
                    -int(item.get("wins") or 0),
                    -self._season_int(item.get("last_win_season")),
                    str(item.get("constructor_name") or "").lower(),
                    str(item.get("constructor_id") or "").lower(),
                ),
            )[:5]
            history["last_year_podium"] = last_year_podium
            history["dnf_rate_last_5"] = dnf_rate
            history["dnf_rate_last_5_stats"] = {
                "race_count": len(latest_five),
                "starter_count": starter_count,
                "finisher_count": finisher_count,
                "dnf_count": dnf_count,
                "dnf_rate_pct": dnf_rate,
                "per_race": dnf_per_race,
            }
            history["pole_to_win_conversion_last_5"] = conversion_rate
            history["pole_to_win_conversion_last_5_stats"] = {
                "race_count": len(latest_five),
                "pole_to_win_count": pole_to_win_count,
                "conversion_rate_pct": conversion_rate,
                "per_race": pole_to_win_per_race,
            }
            return history
        except Exception as err:
            raise UpdateFailed(
                f"Error fetching next race history: {_format_update_error(err)}"
            ) from err


class F1SeasonResultsCoordinator(DataUpdateCoordinator):
    """Fetch all season results across paginated Ergast responses."""

    def __init__(
        self,
        hass: HomeAssistant,
        url: str,
        name: str,
        session=None,
        user_agent: str | None = None,
        cache=None,
        inflight=None,
        ttl_seconds: int = 6 * 3600,
        *,
        ttl_stable: int | None = None,
        ttl_recent: int | None = None,
        ttl_latest: int | None = None,
        persist_map=None,
        persist_save=None,
        config_entry: ConfigEntry | None = None,
        season_source: DataUpdateCoordinator | None = None,
        collection: str = "Results",
    ):
        super().__init__(
            hass,
            _LOGGER,
            name=name,
            update_interval=timedelta(hours=1),
            config_entry=config_entry,
        )
        self._session = session or async_get_clientsession(hass)
        self._headers = {"User-Agent": str(user_agent)} if user_agent else None
        self._base_url = url
        self._cache = cache
        self._inflight = inflight
        # ttl_seconds acts as a backward-compatible default (treated as "latest").
        default_latest = int(ttl_seconds or 6 * 3600)
        self._ttl_latest = int(ttl_latest or default_latest)
        self._ttl_recent = int(ttl_recent or max(6 * 3600, 24 * 3600))
        self._ttl_stable = int(ttl_stable or 30 * 24 * 3600)
        self._persist = persist_map
        self._persist_save = persist_save
        self._season_source = season_source
        self._collection = collection

    async def async_close(self, *_):
        return

    _extract_season = staticmethod(jolpica_season)

    @property
    def requested_season(self) -> str | None:
        """Season selected by the shared calendar when it is available."""
        return self._extract_season(getattr(self._season_source, "data", None))

    @property
    def season_calendar(self) -> dict | None:
        """Expose current schedule metadata without starting another fetch."""
        source = self._season_source
        if source is None or not source.last_update_success:
            return None
        return source.data

    @property
    def needs_season_refresh(self) -> bool:
        """A card can reacquire cached results after the calendar has rolled over."""
        season = self.requested_season
        return season is not None and season != self._extract_season(self.data)

    def _effective_base_url(self) -> str:
        """Prefer a season-scoped URL (/f1/<year>/...) over /f1/current/... when possible.

        This avoids stale caches across season rollovers where /current endpoints keep the
        same URL, but the "meaning" changes.
        """
        base = str(self._base_url)
        season = self.requested_season
        if not season:
            return base
        # Only rewrite known /current/ Ergast paths.
        marker = "/ergast/f1/current/"
        if marker in base:
            return base.replace(marker, f"/ergast/f1/{season}/")
        return base

    async def _fetch_page(
        self,
        limit: int,
        offset: int,
        ttl_seconds: int,
        force_refresh: bool = False,
        validator: Callable[[dict[str, Any]], None] | None = None,
    ) -> dict[str, Any]:
        from yarl import URL

        if not 1 <= int(limit) <= 100:
            raise JolpicaPaginationError(
                f"Refusing Jolpica request with invalid limit {limit}"
            )

        def validate_page(payload: dict[str, Any]) -> None:
            if validator is not None:
                validator(payload)
            # Even a valid fallback page from /current can belong to another
            # year. Re-read the calendar after I/O in case it just rolled over.
            validate_jolpica_season(payload, self.requested_season)

        primary_base = self._effective_base_url()
        primary_url = str(
            URL(primary_base).with_query({"limit": str(limit), "offset": str(offset)})
        )
        try:
            return await fetch_json(
                self.hass,
                self._session,
                primary_url,
                headers=self._headers,
                ttl_seconds=ttl_seconds,
                cache=self._cache,
                inflight=self._inflight,
                persist_map=self._persist,
                persist_save=self._persist_save,
                force_refresh=force_refresh,
                validator=validate_page,
            )
        except JolpicaRouteNotFoundError:
            fallback_url = str(
                URL(str(self._base_url)).with_query(
                    {"limit": str(limit), "offset": str(offset)}
                )
            )
            if fallback_url == primary_url:
                raise
            return await fetch_json(
                self.hass,
                self._session,
                fallback_url,
                headers=self._headers,
                ttl_seconds=ttl_seconds,
                cache=self._cache,
                inflight=self._inflight,
                persist_map=self._persist,
                persist_save=self._persist_save,
                force_refresh=force_refresh,
                validator=validate_page,
            )

    @staticmethod
    def _empty_result() -> dict[str, Any]:
        return {"MRData": {"RaceTable": {"Races": []}}}

    async def _async_update_data(self):
        try:
            paginated = await async_paginate_jolpica(
                self._fetch_page,
                lambda payload: result_leaf_keys(payload, self._collection),
                ttl_stable=self._ttl_stable,
                ttl_recent=self._ttl_recent,
                ttl_latest=self._ttl_latest,
            )
            result = merge_result_pages(paginated, self._collection)
            # A missing calendar leaves individual pages without an expected
            # year. Validate the complete result before publishing any rows.
            validate_jolpica_season(result, self.requested_season)
            # No-spoiler: keep cache warm but don't deliver new data to entities.
            if _is_no_spoiler_jolpica_blocked(self):
                blocked_data = self.data
                if isinstance(blocked_data, dict) and isinstance(
                    blocked_data.get("MRData"), dict
                ):
                    return blocked_data
                return self._empty_result()
            return result
        except Exception as err:
            raise UpdateFailed(
                f"Error fetching {self._collection}: {_format_update_error(err)}"
            ) from err


class F1SprintResultsCoordinator(F1SeasonResultsCoordinator):
    """Fetch complete sprint results for the current season."""

    def __init__(
        self,
        hass: HomeAssistant,
        url: str,
        name: str,
        session=None,
        user_agent: str | None = None,
        cache=None,
        inflight=None,
        ttl_seconds: int = 60,
        persist_map=None,
        persist_save=None,
        config_entry: ConfigEntry | None = None,
        season_source: DataUpdateCoordinator | None = None,
    ):
        super().__init__(
            hass,
            url,
            name,
            session=session,
            user_agent=user_agent,
            cache=cache,
            inflight=inflight,
            ttl_seconds=ttl_seconds,
            ttl_stable=ttl_seconds,
            ttl_recent=ttl_seconds,
            ttl_latest=ttl_seconds,
            persist_map=persist_map,
            persist_save=persist_save,
            config_entry=config_entry,
            season_source=season_source,
            collection="SprintResults",
        )


class F1LapPositionProgressionCoordinator(DataUpdateCoordinator):
    """Build post-race lap position progression sessions from Jolpica lap data."""

    _LAPS_BASE_URL = "https://api.jolpi.ca/ergast/f1/{season}/{round}/laps.json"
    _SPRINT_UNSUPPORTED_REASON = (
        "Jolpica exposes sprint classification but not sprint lap-by-lap positions"
    )
    _PENDING_REASON = "Jolpica has not published lap-by-lap positions for this race yet"
    _CONSTRUCTOR_COLORS = {
        "alpine": "#0090ff",
        "aston_martin": "#229971",
        "ferrari": "#e80020",
        "haas": "#b6babd",
        "kick_sauber": "#52e252",
        "mclaren": "#ff8000",
        "mercedes": "#27f4d2",
        "racing_bulls": "#6692ff",
        "rb": "#6692ff",
        "red_bull": "#3671c6",
        "sauber": "#52e252",
        "williams": "#64c4ff",
    }
    _FALLBACK_COLORS = (
        "#e10600",
        "#00d2be",
        "#ff8700",
        "#1e5bc6",
        "#dc0000",
        "#006f62",
        "#2b4562",
        "#900000",
        "#005aff",
        "#ffffff",
    )

    def __init__(
        self,
        hass: HomeAssistant,
        race_coordinator: DataUpdateCoordinator | None,
        season_results_coordinator: DataUpdateCoordinator | None,
        sprint_results_coordinator: DataUpdateCoordinator | None,
        name: str,
        session=None,
        user_agent: str | None = None,
        cache=None,
        inflight=None,
        *,
        ttl_stable: int = 30 * 24 * 3600,
        ttl_latest: int = 6 * 3600,
        ttl_pending: int = 6 * 3600,
        persist_map=None,
        persist_save=None,
        config_entry: ConfigEntry | None = None,
    ):
        super().__init__(
            hass,
            _LOGGER,
            name=name,
            update_interval=timedelta(hours=6),
            config_entry=config_entry,
        )
        self._race_coordinator = race_coordinator
        self._season_results_coordinator = season_results_coordinator
        self._sprint_results_coordinator = sprint_results_coordinator
        self._session = session or async_get_clientsession(hass)
        self._headers = {"User-Agent": str(user_agent)} if user_agent else None
        self._cache = cache
        self._inflight = inflight
        self._ttl_stable = int(ttl_stable or 30 * 24 * 3600)
        self._ttl_latest = int(ttl_latest or 6 * 3600)
        self._ttl_pending = int(ttl_pending or 6 * 3600)
        self._persist = persist_map
        self._persist_save = persist_save
        self._session_payload_cache: dict[str, dict[str, Any]] = {}
        self._result_source_unsubs: list[Callable[[], None]] = []

    @ha_callback
    def async_start(self) -> None:
        """Follow result updates while lap position metadata is in use."""
        if self._result_source_unsubs:
            return
        if self._race_coordinator is not None:
            self._result_source_unsubs.append(
                self._race_coordinator.async_add_listener(self._handle_calendar_update)
            )
        for source in (
            self._season_results_coordinator,
            self._sprint_results_coordinator,
        ):
            if source is not None:
                self._result_source_unsubs.append(
                    source.async_add_listener(self._handle_results_update)
                )

    @ha_callback
    def async_stop(self) -> None:
        """Release result listeners once there are no consumers."""
        for unsubscribe in self._result_source_unsubs:
            unsubscribe()
        self._result_source_unsubs.clear()

    @ha_callback
    def _handle_calendar_update(self) -> None:
        # Rollover clears the results before the new calendar is published.
        if (
            isinstance(self.data, dict)
            and self.data.get("season") != self._effective_season()
        ):
            self._handle_results_update()

    @ha_callback
    def _handle_results_update(self) -> None:
        if _is_no_spoiler_jolpica_blocked(self):
            return
        # A rollover clears the two sources separately. Publish the empty
        # snapshot too, so a failed refresh cannot retain the previous sprint.
        self.async_set_updated_data(self._build_metadata(self._effective_season()))

    def _has_result_data(self) -> bool:
        return any(
            getattr(source, "data", None) is not None
            for source in (
                self._season_results_coordinator,
                self._sprint_results_coordinator,
            )
        )

    async def async_close(self, *_):
        self.async_stop()

    @staticmethod
    def _utc_now_iso() -> str:
        return datetime.now(UTC).isoformat()

    @classmethod
    def _empty_result(cls, season: str | None = None) -> dict[str, Any]:
        return {
            "season": str(season) if season else None,
            "source": "jolpica",
            "updated_at": cls._utc_now_iso(),
            "sessions": [],
        }

    @staticmethod
    def _race_table_races(data: Any) -> list[dict]:
        if not isinstance(data, dict):
            return []
        races = data.get("MRData", {}).get("RaceTable", {}).get("Races", [])
        return [race for race in races if isinstance(race, dict)]

    @staticmethod
    def _extract_season(data: Any) -> str | None:
        return F1SeasonResultsCoordinator._extract_season(data)

    def _effective_season(self) -> str:
        for coordinator in (
            self._race_coordinator,
            self._season_results_coordinator,
            self._sprint_results_coordinator,
        ):
            season = self._extract_season(getattr(coordinator, "data", None))
            if season:
                return season
        return str(datetime.now(UTC).year)

    @staticmethod
    def _round_number(race: dict) -> int | None:
        try:
            value = str(race.get("round") or "").strip()
            return int(value) if value else None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _to_int(value: Any) -> int | None:
        try:
            if value is None:
                return None
            text = str(value).strip()
            if not text:
                return None
            return int(float(text))
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _driver_name(driver: dict) -> str | None:
        given = str(driver.get("givenName") or "").strip()
        family = str(driver.get("familyName") or "").strip()
        full = " ".join(part for part in (given, family) if part)
        return full or family or given or None

    @staticmethod
    def _color_key(value: Any) -> str:
        return (
            str(value or "")
            .strip()
            .lower()
            .replace("&", "and")
            .replace(" ", "_")
            .replace("-", "_")
        )

    @classmethod
    def _constructor_color(cls, constructor: dict, fallback_index: int) -> str | None:
        keys = (
            constructor.get("constructorId"),
            constructor.get("name"),
        )
        for key in keys:
            color = cls._CONSTRUCTOR_COLORS.get(cls._color_key(key))
            if color:
                return color
        if fallback_index >= 0:
            return cls._FALLBACK_COLORS[fallback_index % len(cls._FALLBACK_COLORS)]
        return None

    @staticmethod
    def _sort_timing_key(timing: dict) -> tuple[int, str]:
        position = F1LapPositionProgressionCoordinator._to_int(timing.get("position"))
        return (
            position if position is not None else 999,
            str(timing.get("driverId") or ""),
        )

    def _page_ttl(self, race: dict, latest_round: int | None) -> int:
        round_number = self._round_number(race)
        if latest_round is not None and round_number == latest_round:
            return self._ttl_latest
        return self._ttl_stable

    async def _fetch_lap_page(
        self,
        season: str,
        round_number: str,
        limit: int,
        offset: int,
        ttl_seconds: int,
        force_refresh: bool = False,
        validator: Callable[[dict[str, Any]], None] | None = None,
    ) -> dict:
        from yarl import URL

        if not 1 <= int(limit) <= 100:
            raise JolpicaPaginationError(
                f"Refusing Jolpica request with invalid limit {limit}"
            )
        url = str(
            URL(
                self._LAPS_BASE_URL.format(
                    season=season,
                    round=round_number,
                )
            ).with_query({"limit": str(limit), "offset": str(offset)})
        )
        return await fetch_json(
            self.hass,
            self._session,
            url,
            headers=self._headers,
            ttl_seconds=ttl_seconds,
            cache=self._cache,
            inflight=self._inflight,
            persist_map=self._persist,
            persist_save=self._persist_save,
            force_refresh=force_refresh,
            validator=validator,
        )

    async def _fetch_laps_for_race(
        self, season: str, race: dict, latest_round: int | None
    ) -> tuple[dict | None, list[dict], bool]:
        round_number = str(race.get("round") or "").strip()
        if not season or not round_number:
            return None, [], False

        ttl_seconds = self._page_ttl(race, latest_round)
        lap_timings: dict[int, dict[str, dict]] = {}
        race_meta: dict | None = None

        async def _fetch_page(
            limit: int,
            offset: int,
            page_ttl: int,
            force_refresh: bool,
            validator: Callable[[dict[str, Any]], None],
        ) -> dict[str, Any]:
            return await self._fetch_lap_page(
                season,
                round_number,
                limit,
                offset,
                page_ttl,
                force_refresh,
                validator,
            )

        paginated = await async_paginate_jolpica(
            _fetch_page,
            lap_leaf_keys,
            ttl_stable=ttl_seconds,
            ttl_recent=ttl_seconds,
            ttl_latest=ttl_seconds,
            ttl_probe=self._ttl_pending,
        )

        for validated_page in paginated.pages:
            page_races = self._race_table_races(validated_page.payload)
            for page_race in page_races:
                if race_meta is None:
                    race_meta = {
                        key: page_race.get(key)
                        for key in (
                            "season",
                            "round",
                            "raceName",
                            "date",
                            "time",
                            "Circuit",
                        )
                    }
                for lap in page_race.get("Laps", []) or []:
                    lap_number = self._to_int(lap.get("number"))
                    if lap_number is None:
                        continue
                    timings_by_driver = lap_timings.setdefault(lap_number, {})
                    for timing in lap.get("Timings", []) or []:
                        if not isinstance(timing, dict):
                            continue
                        driver_id = str(timing.get("driverId") or "").strip()
                        if not driver_id:
                            continue
                        timings_by_driver[driver_id] = dict(timing)

        laps = []
        for lap_number in sorted(lap_timings):
            timings = sorted(
                lap_timings[lap_number].values(),
                key=self._sort_timing_key,
            )
            laps.append({"number": str(lap_number), "Timings": timings})
        return race_meta, laps, paginated.total > 0

    def _result_metadata(self, race: dict) -> dict[str, dict]:
        metadata = {}
        for index, result in enumerate(race.get("Results", []) or []):
            if not isinstance(result, dict):
                continue
            driver = result.get("Driver", {}) or {}
            driver_id = str(driver.get("driverId") or "").strip()
            if not driver_id:
                continue
            constructor = result.get("Constructor", {}) or {}
            metadata[driver_id] = {
                "result": result,
                "driver": driver,
                "constructor": constructor,
                "index": index,
            }
        return metadata

    def _build_driver_rows(
        self,
        race: dict,
        laps: list[dict],
    ) -> tuple[list[dict], list[str], list[dict]]:
        labels = [f"L{lap.get('number')}" for lap in laps]
        result_metadata = self._result_metadata(race)
        positions_by_driver: dict[str, dict[int, int]] = {}
        first_seen: dict[str, int] = {}

        for lap_index, lap in enumerate(laps):
            lap_number = self._to_int(lap.get("number"))
            if lap_number is None:
                continue
            for timing in lap.get("Timings", []) or []:
                if not isinstance(timing, dict):
                    continue
                driver_id = str(timing.get("driverId") or "").strip()
                position = self._to_int(timing.get("position"))
                if not driver_id or position is None:
                    continue
                positions_by_driver.setdefault(driver_id, {})[lap_number] = position
                first_seen.setdefault(driver_id, lap_index)

        ordered_driver_ids = sorted(
            set(result_metadata) | set(positions_by_driver),
            key=lambda driver_id: (
                self._to_int(
                    result_metadata.get(driver_id, {}).get("result", {}).get("position")
                )
                or 999,
                first_seen.get(driver_id, 999),
                driver_id,
            ),
        )

        lap_numbers = [self._to_int(lap.get("number")) for lap in laps]
        lap_numbers = [
            lap_number for lap_number in lap_numbers if lap_number is not None
        ]

        drivers = []
        series = []
        for fallback_index, driver_id in enumerate(ordered_driver_ids):
            meta = result_metadata.get(driver_id, {})
            result = meta.get("result", {}) or {}
            driver = meta.get("driver", {}) or {}
            constructor = meta.get("constructor", {}) or {}
            code = str(driver.get("code") or "").strip().upper() or None
            name = self._driver_name(driver) or code or driver_id
            positions = [
                positions_by_driver.get(driver_id, {}).get(lap_number)
                for lap_number in lap_numbers
            ]
            known_positions = [pos for pos in positions if pos is not None]
            finish_position = self._to_int(result.get("position"))
            if finish_position is None and known_positions:
                finish_position = known_positions[-1]
            grid = self._to_int(result.get("grid"))
            net_change = (
                grid - finish_position
                if grid is not None and grid > 0 and finish_position is not None
                else None
            )
            color = self._constructor_color(constructor, fallback_index)
            key = code or driver_id
            driver_row = {
                "driver_id": driver_id,
                "code": code,
                "number": result.get("number") or driver.get("permanentNumber") or None,
                "name": name,
                "constructor_id": constructor.get("constructorId"),
                "constructor_name": constructor.get("name"),
                "color": color,
                "grid": grid,
                "finish_position": finish_position,
                "status": result.get("status"),
                "positions": positions,
                "best_position": min(known_positions) if known_positions else None,
                "worst_position": max(known_positions) if known_positions else None,
                "net_position_change": net_change,
            }
            drivers.append(driver_row)
            series.append(
                {
                    "key": key,
                    "name": name,
                    "color": color,
                    "data": positions,
                }
            )

        return drivers, labels, series

    async def _build_race_session(
        self,
        race: dict,
        season: str,
        latest_round: int | None,
    ) -> dict:
        round_number = str(race.get("round") or "").strip()
        base = {
            "key": f"race:{season}:{round_number}",
            "type": "race",
            "source": "jolpica_laps",
            "season": season,
            "round": round_number,
            "race_name": race.get("raceName"),
            "date": race.get("date"),
            "total_laps": 0,
            "driver_count": len(race.get("Results", []) or []),
            "labels": [],
            "drivers": [],
            "series": {"labels": [], "series": []},
        }
        try:
            race_meta, laps, saw_lap_payload = await self._fetch_laps_for_race(
                season, race, latest_round
            )
        except Exception as err:  # noqa: BLE001
            return {
                **base,
                "status": "error",
                "reason": str(err),
            }

        if race_meta:
            base["race_name"] = race_meta.get("raceName") or base["race_name"]
            base["date"] = race_meta.get("date") or base["date"]

        if not saw_lap_payload or not laps:
            return {
                **base,
                "status": "pending",
                "reason": self._PENDING_REASON,
            }

        drivers, labels, series = self._build_driver_rows(race, laps)
        return {
            **base,
            "status": "available",
            "total_laps": len(labels),
            "driver_count": len(drivers),
            "labels": labels,
            "drivers": drivers,
            "series": {
                "labels": labels,
                "series": series,
            },
        }

    def _build_race_metadata_session(self, race: dict, season: str) -> dict:
        round_number = str(race.get("round") or "").strip()
        return {
            "key": f"race:{season}:{round_number}",
            "type": "race",
            "status": "available",
            "source": "jolpica_laps",
            "reason": None,
            "season": season,
            "round": round_number,
            "race_name": race.get("raceName"),
            "date": race.get("date"),
            "total_laps": None,
            "driver_count": len(race.get("Results", []) or []),
            "labels": [],
            "drivers": [],
            "series": {"labels": [], "series": []},
        }

    def _build_sprint_session(self, race: dict, season: str) -> dict:
        round_number = str(race.get("round") or "").strip()
        sprint_results = race.get("SprintResults") or race.get("Results") or []
        return {
            "key": f"sprint:{season}:{round_number}",
            "type": "sprint",
            "status": "unsupported",
            "source": "jolpica_sprint_results",
            "reason": self._SPRINT_UNSUPPORTED_REASON,
            "season": season,
            "round": round_number,
            "race_name": race.get("raceName"),
            "date": race.get("date"),
            "total_laps": None,
            "driver_count": len(sprint_results),
            "labels": [],
            "drivers": [],
            "series": {"labels": [], "series": []},
        }

    @staticmethod
    def _session_sort_key(session: dict) -> tuple[int, int, str]:
        try:
            round_number = int(str(session.get("round") or "0"))
        except (TypeError, ValueError):
            round_number = 0
        type_order = 0 if session.get("type") == "sprint" else 1
        return (round_number, type_order, str(session.get("key") or ""))

    def _result_races(self, source: DataUpdateCoordinator | None) -> list[dict]:
        data = getattr(source, "data", None)
        season = self._effective_season()
        if self._extract_season(data) not in (None, season):
            return []
        return [
            race
            for race in self._race_table_races(data)
            if str(race.get("season", season)) == season
        ]

    def _season_result_races(self) -> list[dict]:
        return [
            race
            for race in self._result_races(self._season_results_coordinator)
            if race.get("Results")
        ]

    def _sprint_result_races(self) -> list[dict]:
        return [
            race
            for race in self._result_races(self._sprint_results_coordinator)
            if race.get("SprintResults") or race.get("Results")
        ]

    def _latest_completed_round(self, races: list[dict]) -> int | None:
        return max(
            (
                round_number
                for race in races
                if (round_number := self._round_number(race)) is not None
            ),
            default=None,
        )

    def _metadata_sessions(self, season: str) -> list[dict]:
        race_sessions = [
            self._build_race_metadata_session(race, season)
            for race in self._season_result_races()
        ]
        sprint_sessions = [
            self._build_sprint_session(race, season)
            for race in self._sprint_result_races()
        ]
        return sorted(
            [*race_sessions, *sprint_sessions],
            key=self._session_sort_key,
        )

    def _find_race_for_session(self, session_key: str, season: str) -> dict | None:
        prefix = f"race:{season}:"
        if not session_key.startswith(prefix):
            return None
        round_number = session_key.removeprefix(prefix)
        return next(
            (
                race
                for race in self._season_result_races()
                if str(race.get("round") or "").strip() == round_number
            ),
            None,
        )

    async def async_get_session(self, session_key: str) -> dict[str, Any]:
        """Return chart-ready data for one selected lap position session."""
        season = self._effective_season()
        metadata_sessions = self._metadata_sessions(season)
        metadata_by_key = {
            str(session.get("key")): session for session in metadata_sessions
        }
        metadata = metadata_by_key.get(str(session_key))
        if metadata is None:
            return {
                "season": season,
                "source": "jolpica",
                "updated_at": self._utc_now_iso(),
                "status": "not_found",
                "session": None,
                "reason": "Session is not available in lap position metadata",
            }

        if metadata.get("type") == "sprint":
            return {
                "season": season,
                "source": "jolpica",
                "updated_at": self._utc_now_iso(),
                "status": metadata.get("status"),
                "session": metadata,
            }

        cached = self._session_payload_cache.get(str(session_key))
        if _is_no_spoiler_jolpica_blocked(self):
            if cached is not None:
                return {
                    "season": season,
                    "source": "jolpica",
                    "updated_at": self._utc_now_iso(),
                    "status": cached.get("status"),
                    "session": cached,
                    "cached": True,
                }
            blocked = {
                **metadata,
                "status": "blocked",
                "reason": "No Spoiler Mode is active",
            }
            return {
                "season": season,
                "source": "jolpica",
                "updated_at": self._utc_now_iso(),
                "status": "blocked",
                "session": blocked,
            }

        race = self._find_race_for_session(str(session_key), season)
        if race is None:
            return {
                "season": season,
                "source": "jolpica",
                "updated_at": self._utc_now_iso(),
                "status": "not_found",
                "session": None,
                "reason": "Race is not available in season results",
            }

        latest_round = self._latest_completed_round(self._season_result_races())
        session = await self._build_race_session(race, season, latest_round)
        if session.get("status") == "available":
            self._session_payload_cache[str(session_key)] = session
        elif session.get("status") == "error" and cached is not None:
            return {
                "season": season,
                "source": "jolpica",
                "updated_at": self._utc_now_iso(),
                "status": cached.get("status"),
                "session": cached,
                "cached": True,
                "warning": session.get("reason"),
            }

        return {
            "season": season,
            "source": "jolpica",
            "updated_at": self._utc_now_iso(),
            "status": session.get("status"),
            "session": session,
        }

    def _build_metadata(self, season: str) -> dict[str, Any]:
        return {
            "season": season,
            "source": "jolpica",
            "updated_at": self._utc_now_iso(),
            "sessions": self._metadata_sessions(season),
            "data_mode": "metadata",
            "session_data_api": "websocket",
            "session_data_type": "f1_sensor/lap_position/session",
        }

    async def _async_update_data(self):
        season = self._effective_season()
        if _is_no_spoiler_jolpica_blocked(self):
            if isinstance(self.data, dict):
                return self.data
            return self._empty_result(season)
        if not self._has_result_data():
            raise UpdateFailed("Race and sprint results are unavailable")
        return self._build_metadata(season)


class FiaDocumentsCoordinator(DataUpdateCoordinator):
    """Coordinator that scrapes FIA decision documents for the active race weekend."""

    def __init__(
        self,
        hass: HomeAssistant,
        race_coordinator: DataUpdateCoordinator,
        *,
        session=None,
        user_agent: str | None = None,
        cache=None,
        inflight=None,
        ttl_seconds: int = FIA_DOCS_POLL_INTERVAL,
        persist_map=None,
        persist_save=None,
        config_entry: ConfigEntry | None = None,
    ):
        super().__init__(
            hass,
            _LOGGER,
            name="FIA Documents Coordinator",
            update_interval=timedelta(
                seconds=max(60, int(ttl_seconds or FIA_DOCS_POLL_INTERVAL))
            ),
            config_entry=config_entry,
        )
        self._session = session or async_get_clientsession(hass)
        self._headers = {"User-Agent": str(user_agent)} if user_agent else None
        self._race_coordinator = race_coordinator
        self._cache = cache
        self._inflight = inflight
        self._ttl = max(60, int(ttl_seconds or FIA_DOCS_POLL_INTERVAL))
        self._persist = persist_map
        self._persist_save = persist_save
        self._season_url_cache: dict[str, str] = {}
        self._observed_race: dict[str, Any] = {}
        self._race_unsub: Callable[[], None] | None = None

    @ha_callback
    def async_start(self) -> None:
        """Follow schedule changes while documents are in use."""
        if self._race_unsub is None:
            self._race_unsub = self._race_coordinator.async_add_listener(
                self._handle_schedule_update
            )

    @ha_callback
    def async_stop(self) -> None:
        """Release the schedule listener when documents are no longer in use."""
        if self._race_unsub is not None:
            self._race_unsub()
            self._race_unsub = None

    async def async_close(self, *_):
        self.async_stop()
        await self.async_shutdown()

    @ha_callback
    def _handle_schedule_update(self) -> None:
        race = self._summarize_race(self._get_next_race())
        if race and race != self._observed_race:
            self._observed_race = race
            self.hass.async_create_task(self.async_request_refresh())

    async def _async_update_data(self):
        race = self._get_next_race()
        self._observed_race = self._summarize_race(race)
        if not race:
            return self.build_empty_result()

        season = str(race.get("season") or datetime.utcnow().year)

        season_url = await self._get_season_url(season)

        try:
            async with asyncio.timeout(FIA_DOCS_FETCH_TIMEOUT):
                html = await fetch_text(
                    self.hass,
                    self._session,
                    season_url,
                    headers=self._headers,
                    ttl_seconds=self._ttl,
                    cache=self._cache,
                    inflight=self._inflight,
                    persist_map=self._persist,
                    persist_save=self._persist_save,
                )
        except Exception as err:  # noqa: BLE001
            raise UpdateFailed(
                f"Error fetching FIA documents: {_format_update_error(err)}"
            ) from err

        try:
            docs = parse_fia_documents(html)
        except Exception as err:  # noqa: BLE001
            raise UpdateFailed(f"Error parsing FIA documents: {err}") from err

        result = self._build_result(race, docs)
        # No-spoiler: keep cache warm but don't deliver new data to entities.
        # On deactivation, the next refresh will deliver the full document list
        # including any documents published during the blackout period.
        if _is_no_spoiler_jolpica_blocked(self):
            return self.data
        return result

    def build_empty_result(self) -> dict[str, Any]:
        return self._build_result(self._get_next_race(), [])

    def _build_result(self, race: dict | None, docs: list[dict]) -> dict[str, Any]:
        if not race:
            return {"event_key": None, "race": None, "documents": []}

        season = str(race.get("season") or datetime.utcnow().year)
        round_ = str(race.get("round") or "")
        return {
            "event_key": f"{season}_{round_ or 'next'}",
            "race": self._summarize_race(race),
            "documents": docs,
        }

    async def _get_season_url(self, season: str) -> str:
        cached = self._season_url_cache.get(season)
        if cached:
            return cached
        slug = None
        try:
            async with asyncio.timeout(FIA_DOCS_FETCH_TIMEOUT):
                html = await fetch_text(
                    self.hass,
                    self._session,
                    FIA_SEASON_LIST_URL,
                    headers=self._headers,
                    ttl_seconds=self._ttl,
                    cache=self._cache,
                    inflight=self._inflight,
                    persist_map=self._persist,
                    persist_save=self._persist_save,
                )
            slug = self._extract_season_slug(html, season)
            if not slug:
                async with asyncio.timeout(FIA_DOCS_FETCH_TIMEOUT):
                    html = await fetch_text(
                        self.hass,
                        self._session,
                        FIA_DOCUMENTS_BASE_URL,
                        headers=self._headers,
                        ttl_seconds=self._ttl,
                        cache=self._cache,
                        inflight=self._inflight,
                        persist_map=self._persist,
                        persist_save=self._persist_save,
                    )
                slug = self._extract_season_slug(html, season)
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("Failed to resolve FIA season slug for %s: %s", season, err)
        if not slug:
            raise UpdateFailed(f"FIA season page for {season} is unavailable")
        url = urljoin(FIA_DOCUMENTS_BASE_URL + "/", slug)
        self._season_url_cache[season] = url
        return url

    @staticmethod
    def _extract_season_slug(html: str, season: str) -> str | None:
        if not isinstance(html, str) or not html:
            return None
        season_escaped = re.escape(str(season))
        pattern = re.compile(
            rf'(?:href|value)=(["\'])'
            rf'(?P<href>(?:https?://[^"\']+)?/documents[^"\']*season/season-{season_escaped}-\d+)'
            rf"\1",
            re.IGNORECASE,
        )
        match = pattern.search(html)
        if match:
            return match.group("href")
        return None

    def _summarize_race(self, race: dict | None) -> dict:
        if not isinstance(race, dict):
            return {}
        circuit = race.get("Circuit", {}) or {}
        location = circuit.get("Location", {}) or {}
        return {
            "season": race.get("season"),
            "round": race.get("round"),
            "race_name": race.get("raceName"),
            "race_date": race.get("date"),
            "race_time": race.get("time"),
            "circuit_id": circuit.get("circuitId"),
            "circuit_name": circuit.get("circuitName"),
            "circuit_url": circuit.get("url"),
            "locality": location.get("locality"),
            "country": location.get("country"),
        }

    def _get_next_race(self) -> dict | None:
        data = getattr(self._race_coordinator, "data", None) or {}
        races = (data.get("MRData") or {}).get("RaceTable", {}).get("Races", [])
        if not isinstance(races, list):
            return None
        _, race = get_next_race(
            races,
            grace=RACE_SWITCH_GRACE,
            fallback_last=True,
        )
        return race


class LiveSessionCoordinator(DataUpdateCoordinator):
    """Fetch current or next session from the LiveTiming index."""

    def __init__(
        self,
        hass: HomeAssistant,
        year: int,
        session=None,
        archive_client: F1ArchiveClient | None = None,
        config_entry: ConfigEntry | None = None,
    ):
        super().__init__(
            hass,
            _LOGGER,
            name="F1 Live Session Coordinator",
            update_interval=timedelta(hours=1),
            config_entry=config_entry,
        )
        self._session = session or async_get_clientsession(hass)
        self._archive_client = archive_client
        self.year = year
        self._last_good_index: dict | None = None
        self.last_index_fetch_succeeded = False
        # Expose last HTTP status so the live window supervisor can distinguish
        # "index not published yet" (403/404) from other failures.
        self.last_http_status: int | None = None
        self._log_throttle: dict[str, float] = {}

    def _log_throttled(
        self,
        level: int,
        key: str,
        msg: str,
        *args,
        interval_seconds: float = 3600,
    ) -> None:
        now = time.monotonic()
        last = self._log_throttle.get(key, 0.0)
        if now - last < interval_seconds:
            return
        self._log_throttle[key] = now
        _LOGGER.log(level, msg, *args)

    async def async_close(self, *_):
        return

    def set_archive_client(self, archive_client: F1ArchiveClient) -> None:
        """Use authenticated archive access for session discovery."""
        self._archive_client = archive_client

    async def _async_update_data(self):
        year = dt_util.utcnow().year
        if self.year != year:
            self.year = year
            self.data = None
            self._last_good_index = None
            self.last_http_status = None
        payload = await self._fetch_index()
        self.last_index_fetch_succeeded = bool(payload)
        if payload:
            self._last_good_index = payload
            return payload
        if self._last_good_index:
            # Avoid flooding logs if callers are forcing frequent refreshes.
            self._log_throttled(
                logging.DEBUG,
                "using_cached_index",
                "Using cached LiveTiming index (server returned empty response)",
                interval_seconds=3600,
            )
            return self._last_good_index
        return payload

    async def _fetch_index(self, *, cache_bust: bool = False):
        if self._archive_client is not None and not self._archive_client.authenticated:
            self.last_http_status = 401
            return None
        url = LIVETIMING_INDEX_URL.format(year=self.year)
        if cache_bust:
            url = f"{url}?t={int(time.time())}"
        try:
            async with asyncio.timeout(10):
                request_client = self._archive_client or self._session
                async with request_client.get(url) as response:
                    text = await response.text()
                    self.last_http_status = response.status
                    if response.status != 200:
                        preview = text[:200]
                        # 403/404 is common when a new season index isn't published yet.
                        if response.status in (403, 404):
                            self._log_throttled(
                                logging.INFO,
                                f"index_http_{response.status}_{self.year}",
                                "LiveTiming index not available for year %s yet (HTTP %s). Will retry later.",
                                self.year,
                                response.status,
                                interval_seconds=6 * 3600,
                            )
                            _LOGGER.debug(
                                "Index fetch failed (%s): %s", response.status, preview
                            )
                        else:
                            self._log_throttled(
                                logging.WARNING,
                                f"index_http_{response.status}_{self.year}",
                                "Index fetch failed (%s): %s",
                                response.status,
                                preview,
                                interval_seconds=3600,
                            )
                        return None
                    payload = json.loads(text.lstrip("\ufeff") or "null")
        except Exception as err:
            self._log_throttled(
                logging.WARNING,
                f"index_fetch_exception_{self.year}",
                "Error fetching index (%s): %s",
                "cache-bust" if cache_bust else "standard",
                err,
                interval_seconds=1800,
            )
            return None
        if self._has_sessions(payload):
            return payload
        if not cache_bust:
            _LOGGER.debug("Index response missing sessions; retrying with cache-buster")
            return await self._fetch_index(cache_bust=True)
        self._log_throttled(
            logging.WARNING,
            f"index_missing_sessions_{self.year}",
            "Index response still missing sessions after cache-bust",
            interval_seconds=3600,
        )
        return None

    @staticmethod
    def _has_sessions(payload: Any) -> bool:
        if not isinstance(payload, dict):
            return False
        meetings = payload.get("Meetings") or payload.get("meetings")
        sessions = payload.get("Sessions") or payload.get("sessions")
        if isinstance(meetings, list) and meetings:
            return True
        if isinstance(meetings, dict) and meetings:
            return True
        if isinstance(sessions, list) and sessions:
            return True
        if isinstance(sessions, dict) and sessions:
            return True
        return False


class TrackStatusCoordinator(DataUpdateCoordinator):
    """Coordinator for TrackStatus updates using SignalR."""

    def __init__(
        self,
        hass: HomeAssistant,
        session_coord: LiveSessionCoordinator,
        delay_seconds: int = 0,
        bus: LiveBus | None = None,
        config_entry: ConfigEntry | None = None,
        delay_controller: LiveDelayController | None = None,
        live_state: LiveAvailabilityTracker | None = None,
    ):
        super().__init__(
            hass,
            coordinator_logger("track_status", suppress_manual=True),
            name="F1 Track Status Coordinator",
            update_interval=None,
            config_entry=config_entry,
        )
        self._session = async_get_clientsession(hass)
        self._session_coord = session_coord
        self.available = True
        self._last_message = None
        self.delivery_revision = 0
        self.data_list: list[dict] = []
        self._deliver_handle: asyncio.Handle | None = None
        self._deliver_handles: list[asyncio.Handle] = []
        self._bus = bus
        self._unsub: Callable[[], None] | None = None
        self._session_info_unsub: Callable[[], None] | None = None
        self._live_session_key: str | None = None
        self._delay_listener: Callable[[], None] | None = None
        self._t0 = None
        self._startup_cutoff = None
        self._delay = max(0, int(delay_seconds or 0))
        self._replay_mode = False
        if delay_controller is not None:
            self._delay_listener = delay_controller.add_listener(self.set_delay)
        # Lightweight dedupe of untimestamped repeats
        self._last_untimestamped_fingerprint: str | None = None
        self._live_state_unsub: Callable[[], None] | None = None
        if live_state is not None:
            self._live_state_unsub = live_state.add_listener(self._handle_live_state)

    async def async_close(self, *_):
        self._session_info_unsub = _call_unsub(self._session_info_unsub)
        if self._unsub:
            with suppress(Exception):
                self._unsub()
            self._unsub = None
        if self._deliver_handle:
            with suppress(Exception):
                self._deliver_handle.cancel()
            self._deliver_handle = None
        # Cancel any queued delayed deliveries
        with suppress(Exception):
            _cancel_handles(self._deliver_handles)
        if self._delay_listener:
            with suppress(Exception):
                self._delay_listener()
            self._delay_listener = None
        if self._live_state_unsub:
            with suppress(Exception):
                self._live_state_unsub()
            self._live_state_unsub = None

    async def _async_update_data(self):
        return self._last_message

    def _reset_store(self) -> None:
        self._last_message = None
        self.data_list = []
        self.hass.data[LATEST_TRACK_STATUS] = None
        self.async_set_updated_data(None)

    def _on_sessioninfo(self, payload: dict) -> None:
        session_key = _stream_session_key(payload)
        if session_key is None or session_key == self._live_session_key:
            return
        changed = self._live_session_key is not None
        self._live_session_key = session_key
        if changed:
            # Dedupe runs at raw receipt, while visible state follows live delay.
            self._last_untimestamped_fingerprint = None
            delay = 0 if self._replay_mode else self._delay
            handle = (
                self.hass.loop.call_later(delay, self._reset_store)
                if delay > 0
                else self.hass.loop.call_soon(self._reset_store)
            )
            self._deliver_handles.append(handle)

    def _on_bus_message(self, msg: dict) -> None:
        if not isinstance(msg, dict):
            return
        # Drop old messages near startup
        utc_str = (
            msg.get("Utc")
            or msg.get("utc")
            or msg.get("processedAt")
            or msg.get("timestamp")
        )
        with suppress(Exception):
            if utc_str:
                ts = datetime.fromisoformat(str(utc_str).replace("Z", "+00:00"))
                if ts.tzinfo is None:
                    ts = ts.replace(tzinfo=UTC)
                if self._startup_cutoff and ts < self._startup_cutoff:
                    return
        # Dedupe untimestamped exact repeats to avoid flooding when delayed
        try:
            has_ts = any(k in msg for k in ("Utc", "utc", "processedAt", "timestamp"))
        except Exception:
            has_ts = False
        if not has_ts:
            with suppress(Exception):
                fp = json.dumps(
                    {
                        "Status": msg.get("Status"),
                        "Message": msg.get("Message") or msg.get("TrackStatus"),
                    },
                    sort_keys=True,
                    default=str,
                )
                if self._last_untimestamped_fingerprint == fp:
                    return
                self._last_untimestamped_fingerprint = fp
        delay = 0 if self._replay_mode else self._delay
        if delay > 0:
            # Queue each delivery independently so intermediate states (e.g. YELLOW) survive
            try:
                handle = self.hass.loop.call_later(
                    delay, lambda m=msg: self._deliver(m)
                )
                self._deliver_handles.append(handle)
            except Exception:
                # Fallback to immediate delivery
                with suppress(Exception):
                    self._deliver(msg)
        else:
            # Immediate delivery; keep legacy single-handle for symmetry
            with suppress(Exception):
                if self._deliver_handle:
                    self._deliver_handle.cancel()
            self._deliver_handle = self.hass.loop.call_soon(
                lambda m=msg: self._deliver(m)
            )

    @staticmethod
    def _parse_message(data):
        if not isinstance(data, dict):
            return None
        # Handle live feed entries
        messages = data.get("M")
        if isinstance(messages, list):
            for update in messages:
                args = update.get("A", [])
                if len(args) >= 2 and args[0] == "TrackStatus":
                    return args[1]
        # Handle RPC responses
        result = data.get("R")
        if isinstance(result, dict) and "TrackStatus" in result:
            return result.get("TrackStatus")
        return None

    def _deliver(self, msg: dict) -> None:
        if _is_no_spoiler_blocked(self):
            return
        self.available = True
        self._last_message = msg
        self.data_list = [msg]
        self.delivery_revision += 1
        self.async_set_updated_data(msg)
        with suppress(Exception):
            self.hass.data[LATEST_TRACK_STATUS] = msg
        if _LOGGER.isEnabledFor(logging.DEBUG):
            with suppress(Exception):
                _LOGGER.debug(
                    "TrackStatus delivered at %s status=%s message=%s",
                    dt_util.utcnow().isoformat(timespec="seconds"),
                    (msg or {}).get("Status"),
                    (msg or {}).get("Message"),
                )

    async def async_config_entry_first_refresh(self):
        await super().async_config_entry_first_refresh()
        # Capture connection time and startup window
        try:
            self._t0 = datetime.now(UTC)
            self._startup_cutoff = self._t0 - timedelta(seconds=30)
        except Exception:
            self._startup_cutoff = None
        # Subscribe to LiveBus
        try:
            self._session_info_unsub = (
                self._bus or self.hass.data.get(DOMAIN, {}).get("live_bus")
            ).subscribe("SessionInfo", self._on_sessioninfo)
        except Exception:
            self._session_info_unsub = None
        try:
            self._unsub = (
                self._bus or self.hass.data.get(DOMAIN, {}).get("live_bus")
            ).subscribe("TrackStatus", self._on_bus_message)  # type: ignore[attr-defined]
        except Exception:
            self._unsub = None

    def set_delay(self, seconds: int) -> None:
        _apply_delay_with_handles(self, seconds, self._deliver_handles)

    def _handle_live_state(self, is_live: bool, reason: str | None) -> None:
        if reason == "init":
            return
        self._replay_mode = _is_replay_delay_reason(reason)
        if self._replay_mode:
            if self._deliver_handle:
                with suppress(Exception):
                    self._deliver_handle.cancel()
                self._deliver_handle = None
            if self._deliver_handles:
                for handle in list(self._deliver_handles):
                    with suppress(Exception):
                        handle.cancel()
                self._deliver_handles.clear()
        if _is_no_spoiler_live_state(reason):
            self._deliver_handle = _cancel_handle(self._deliver_handle)
            _cancel_handles(self._deliver_handles)
            return
        self.available = is_live
        if not is_live:
            self._live_session_key = None
            self._last_untimestamped_fingerprint = None
            self._reset_store()
        # In replay mode, disable startup cutoff and clear dedup state
        if is_live and reason == "replay":
            self._startup_cutoff = None
            self._last_untimestamped_fingerprint = None
            _LOGGER.debug("TrackStatus: disabled startup cutoff for replay mode")


class SessionStatusCoordinator(DataUpdateCoordinator):
    """Coordinator for SessionStatus updates using SignalR."""

    def __init__(
        self,
        hass: HomeAssistant,
        session_coord: LiveSessionCoordinator,
        delay_seconds: int = 0,
        bus: LiveBus | None = None,
        config_entry: ConfigEntry | None = None,
        delay_controller: LiveDelayController | None = None,
        live_state: LiveAvailabilityTracker | None = None,
        live_supervisor: LiveSessionSupervisor | None = None,
    ):
        super().__init__(
            hass,
            coordinator_logger("session_status", suppress_manual=True),
            name="F1 Session Status Coordinator",
            update_interval=None,
            config_entry=config_entry,
        )
        _init_signalr_state(
            self,
            hass,
            session_coord,
            delay_seconds,
            bus=bus,
            delay_controller=delay_controller,
            live_state=live_state,
        )
        self._context_unsubs: list[Callable[[], None]] = []
        self._live_supervisor = live_supervisor
        self._reset_status_context()

    def _reset_status_context(self) -> None:
        self.is_qualifying_like_session = False
        self.is_testing_session = False
        self.qualifying_part: int | None = None
        self.status_qualifying_part: int | None = None
        self._pending_status_part: tuple[str, int] | None = None
        self._session_info: dict[str, Any] = {}
        self._race_start_utc: datetime | None = None
        self._dated_status: tuple[datetime, str] | None = None
        self._status_utc: datetime | None = None
        self._race_activity_utc: datetime | None = None
        self._interrupted = False

    @property
    def before_race_start(self) -> bool:
        """Recognize pre-race data using the feed's clock, including in replay."""
        if self._race_start_utc is None or self._status_utc is None:
            return False
        raw = self._last_message or {}
        status = raw.get("Status") or raw.get("Message")
        if status == "Inactive" and not self._interrupted:
            if self._status_utc >= self._race_start_utc:
                return False
            # A genuinely early race can already have started or been stopped.
            return not (
                self._race_activity_utc is not None
                and self._race_activity_utc <= self._status_utc
                and not race_start_is_stale(
                    self._race_activity_utc, self._race_start_utc
                )
            )
        # Some race archives open with a previous day's Started. Allow a genuine
        # early start inside the normal pre-session connection window.
        return status == "Started" and race_start_is_stale(
            self._status_utc, self._race_start_utc
        )

    async def async_close(self, *_):
        if self._context_unsubs:
            for unsub in self._context_unsubs:
                with suppress(Exception):
                    unsub()
            self._context_unsubs = []
        if self._unsub:
            with suppress(Exception):
                self._unsub()
            self._unsub = None
        if self._deliver_handle:
            with suppress(Exception):
                self._deliver_handle.cancel()
            self._deliver_handle = None
        if self._delay_listener:
            with suppress(Exception):
                self._delay_listener()
            self._delay_listener = None
        if self._live_state_unsub:
            with suppress(Exception):
                self._live_state_unsub()
            self._live_state_unsub = None

    async def _async_update_data(self):
        return self._last_message

    def _on_bus_message(self, msg: dict) -> None:
        if not isinstance(msg, dict):
            return
        window_qualifying, window_testing = self._window_context()
        self.is_qualifying_like_session |= window_qualifying
        self.is_testing_session |= window_testing
        self._deliver(msg)

    def _status_window(self):
        return (
            None
            if self._replay_mode
            else getattr(self._live_supervisor, "current_window", None)
        )

    def _window_context(self) -> tuple[bool, bool]:
        window = self._status_window()
        if window is None:
            return False, False
        session_name = str(getattr(window, "session_name", "") or "").casefold()
        meeting_name = str(getattr(window, "meeting_name", "") or "").casefold()
        return (
            "qualifying" in session_name or "shootout" in session_name,
            "testing" in meeting_name,
        )

    def _refresh_finished_context(self) -> None:
        if (
            isinstance(self._last_message, dict)
            and str(
                self._last_message.get("Status")
                or self._last_message.get("Message")
                or ""
            ).strip()
            == "Finished"
        ):
            self.async_set_updated_data(self._last_message)

    @staticmethod
    def _iter_series_items(value: Any) -> list[dict[str, Any]]:
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]
        if isinstance(value, dict):
            result: list[dict[str, Any]] = []
            try:
                keys = sorted(
                    value.keys(),
                    key=lambda k: int(k) if str(k).isdigit() else str(k),
                )
            except Exception:
                keys = list(value.keys())
            for key in keys:
                item = value.get(key)
                if isinstance(item, dict):
                    result.append(item)
            return result
        return []

    @staticmethod
    def _is_qualifying_like_session(payload: dict[str, Any]) -> bool:
        session_type = str(payload.get("Type") or "").strip().lower()
        session_name = str(payload.get("Name") or "").strip().lower()
        return (
            session_type == "qualifying"
            or "qualifying" in session_name
            or "shootout" in session_name
        )

    def _on_session_info_context(self, msg: dict) -> None:
        if not isinstance(msg, dict):
            return
        window = self._status_window()
        window_key = getattr(window, "session_key", None)
        if window_key is not None and "Key" in msg:
            if str(msg["Key"]) != str(window_key):
                return
        previous_pre = self.before_race_start
        old_key = self._session_info.get("Key")
        if (
            old_key is not None
            and msg.get("Key") is not None
            and str(old_key) != str(msg["Key"])
        ):
            self._reset_status_context()
            self._last_message = None
            self.data_list = []
            self.async_set_updated_data(None)
        self._session_info.update(
            (key, msg[key])
            for key in ("Key", "Type", "StartDate", "GmtOffset")
            if key in msg
        )
        start = self._session_info.get("StartDate")
        offset = self._session_info.get("GmtOffset")
        self._race_start_utc = None
        if self._session_info.get("Type") == "Race" and isinstance(start, str):
            # A partial SessionInfo can omit the offset from a circuit-local time.
            try:
                parsed = datetime.fromisoformat(start)
            except ValueError:
                parsed = None
            if parsed is not None and parsed.tzinfo is not None:
                self._race_start_utc = parsed
            elif isinstance(offset, str) and re.fullmatch(
                r"[+-]?(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d)?", offset
            ):
                self._race_start_utc = _to_utc(start, offset)
        previous = (self.is_qualifying_like_session, self.is_testing_session)
        window_qualifying, window_testing = self._window_context()
        if "Type" in msg or "Name" in msg:
            self.is_qualifying_like_session = (
                self._is_qualifying_like_session(msg) or window_qualifying
            )
        else:
            self.is_qualifying_like_session |= window_qualifying
        meeting = msg.get("Meeting")
        if isinstance(meeting, dict) and "Name" in meeting:
            self.is_testing_session = (
                "testing" in str(meeting.get("Name") or "").casefold() or window_testing
            )
        else:
            self.is_testing_session |= window_testing
        if self.before_race_start != previous_pre and self._last_message is not None:
            self.async_set_updated_data(self._last_message)
        elif previous != (self.is_qualifying_like_session, self.is_testing_session):
            self._refresh_finished_context()

    def _on_session_data_context(self, msg: dict) -> None:
        if not isinstance(msg, dict):
            return
        latest_part: int | None = None
        part_events: list[tuple[datetime, int]] = []
        complete_part_history = True
        for item in self._iter_series_items(msg.get("Series")):
            part_raw = item.get("QualifyingPart")
            if part_raw is None:
                continue
            try:
                latest_part = int(part_raw)
            except (TypeError, ValueError):
                complete_part_history = False
                continue
            utc = dt_util.parse_datetime(str(item.get("Utc") or ""))
            if utc is not None and utc.tzinfo is not None and latest_part in (1, 2, 3):
                part_events.append((utc, latest_part))
            else:
                complete_part_history = False
        previous_context = (self.qualifying_part, self.status_qualifying_part)
        if latest_part is not None:
            self.qualifying_part = latest_part
            # A reconnect can deliver the status before its segment context.
            if self.status_qualifying_part is None:
                self.status_qualifying_part = latest_part
        # Full reconnect snapshots can disambiguate identical Finished payloads
        # even when the intervening Started message was missed.
        payload = self._last_message or {}
        status = str(payload.get("Status") or payload.get("Message") or "").strip()
        status_events: list[tuple[datetime, str]] = []
        incomplete_statuses: set[str] = set()
        for item in self._iter_series_items(msg.get("StatusSeries")):
            event_status = item.get("SessionStatus")
            if not isinstance(event_status, str) or not event_status:
                continue
            utc = dt_util.parse_datetime(str(item.get("Utc") or ""))
            if utc is not None and utc.tzinfo is not None:
                status_events.append((utc, event_status))
            else:
                incomplete_statuses.add(event_status)
        if status_events:
            latest = max(status_events)
            if self._dated_status is None or latest[0] >= self._dated_status[0]:
                previous_pre = self.before_race_start
                self._dated_status = latest
                activity = (
                    utc for utc, kind in status_events if kind in {"Started", "Aborted"}
                )
                self._race_activity_utc = max(activity, default=self._race_activity_utc)
                if latest[1] == status and (
                    self._status_utc is None or latest[0] >= self._status_utc
                ):
                    self._status_utc = latest[0]
                if previous_pre != self.before_race_start:
                    self.async_set_updated_data(payload)
        if complete_part_history and part_events:
            status_parts = {}
            for event_status in {
                event[1] for event in status_events
            } - incomplete_statuses:
                latest_status_utc = max(
                    utc for utc, value in status_events if value == event_status
                )
                preceding_parts = [
                    event for event in part_events if event[0] <= latest_status_utc
                ]
                if preceding_parts:
                    status_parts[event_status] = max(preceding_parts)[1]
            if status in status_parts:
                self.status_qualifying_part = status_parts[status]
            if status_events and not incomplete_statuses:
                latest_status = max(status_events)[1]
                if latest_status != status and latest_status in status_parts:
                    # The full context may arrive before its SessionStatus snapshot.
                    self._pending_status_part = (
                        latest_status,
                        status_parts[latest_status],
                    )
                else:
                    self._pending_status_part = None
        if previous_context != (self.qualifying_part, self.status_qualifying_part):
            self._refresh_finished_context()

    @staticmethod
    def _parse_message(data):
        if not isinstance(data, dict):
            return None
        messages = data.get("M")
        if isinstance(messages, list):
            for update in messages:
                args = update.get("A", [])
                if len(args) >= 2 and args[0] == "SessionStatus":
                    return args[1]
        result = data.get("R")
        if isinstance(result, dict) and "SessionStatus" in result:
            return result.get("SessionStatus")
        return None

    def _deliver(self, msg: dict) -> None:
        if _is_no_spoiler_blocked(self):
            return
        previous = self._last_message or {}
        previous_status = str(
            previous.get("Status") or previous.get("Message") or ""
        ).strip()
        status = str(msg.get("Status") or msg.get("Message") or "").strip()
        # A live delta carries UTC. Archive offsets and un-timed snapshots need
        # the matching dated SessionData row, which can arrive in either order.
        utc = _to_utc(str(msg.get("_f1_source_utc") or ""), None)
        if (
            utc is None
            and self._dated_status is not None
            and self._dated_status[1] == status
        ):
            utc = self._dated_status[0]
        if utc is not None and self._status_utc is not None and utc < self._status_utc:
            return
        if utc is not None or status != previous_status:
            self._status_utc = utc
        if utc is not None and status in {"Started", "Aborted"}:
            self._race_activity_utc = utc
        if status != "Inactive" or msg.get("Started") != "Started":
            self._interrupted = status == "Aborted" and msg.get("Started") == "Started"
        if self._dated_status is not None and self._dated_status[1] != status:
            self._dated_status = None
        # Announcing Q3 must not turn Q2's Finished (or its reconnect copy)
        # into a final-session finish before Q3 has actually started.
        pending_status_part = self._pending_status_part
        self._pending_status_part = None
        if pending_status_part is not None and pending_status_part[0] == status:
            self.status_qualifying_part = pending_status_part[1]
        elif status != previous_status or self.status_qualifying_part is None:
            self.status_qualifying_part = self.qualifying_part
        self.available = True
        self._last_message = msg
        self.data_list = [msg]
        self.async_set_updated_data(msg)
        if _LOGGER.isEnabledFor(logging.DEBUG):
            with suppress(Exception):
                _LOGGER.debug(
                    "SessionStatus delivered at %s status=%s started=%s",
                    dt_util.utcnow().isoformat(timespec="seconds"),
                    (msg or {}).get("Status"),
                    (msg or {}).get("Started"),
                )

    async def async_config_entry_first_refresh(self):
        await super().async_config_entry_first_refresh()
        try:
            bus = self._bus or self.hass.data.get(DOMAIN, {}).get("live_bus")
            # subscribe() immediately replays its cached payload for each stream.
            for stream, handler in (
                ("SessionInfo", self._on_session_info_context),
                ("SessionData", self._on_session_data_context),
            ):
                self._context_unsubs.append(
                    bus.subscribe(stream, _wrap_delayed_handler(self, handler))
                )
            self._unsub = bus.subscribe(
                "SessionStatus", _wrap_delayed_handler(self, self._on_bus_message)
            )
        except Exception:
            self._unsub = None
            if self._context_unsubs:
                for unsub in self._context_unsubs:
                    with suppress(Exception):
                        unsub()
            self._context_unsubs = []

    def set_delay(self, seconds: int) -> None:
        _apply_delay_with_queue(self, seconds)

    def _handle_live_state(self, is_live: bool, reason: str | None) -> None:
        if reason == "init":
            return
        self._replay_mode = _is_replay_delay_reason(reason)
        if self._replay_mode:
            _clear_delayed_ingest_state(self)
        if _is_no_spoiler_live_state(reason):
            _clear_delayed_ingest_state(self)
            return
        self.available = is_live
        if not is_live:
            self._reset_status_context()
            _clear_delayed_ingest_state(self)
            self._last_message = None
            self.data_list = []
            # Notify entities to clear their state
            self.async_set_updated_data(self._last_message)


class TopThreeCoordinator(DataUpdateCoordinator):
    """Coordinator for TopThree updates using SignalR.

    Normaliserar TopThree-flödet till ett enkelt state:
        {
            "withheld": bool | None,
            "lines": [dict | None, dict | None, dict | None],
            "last_update_ts": str | None,
        }
    där varje line är direkt baserad på feedens rader (Position, Tla, DiffToLeader osv).
    """

    def __init__(
        self,
        hass: HomeAssistant,
        session_coord: LiveSessionCoordinator,
        delay_seconds: int = 0,
        bus: LiveBus | None = None,
        config_entry: ConfigEntry | None = None,
        delay_controller: LiveDelayController | None = None,
        live_state: LiveAvailabilityTracker | None = None,
    ):
        super().__init__(
            hass,
            coordinator_logger("top_three", suppress_manual=True),
            name="F1 Top Three Coordinator",
            update_interval=None,
            config_entry=config_entry,
        )
        self._session = async_get_clientsession(hass)
        self._session_coord = session_coord
        self.available = True
        self._state: dict[str, Any] = {
            "withheld": None,
            "lines": [None, None, None],
            "last_update_ts": None,
        }
        _init_stream_delay_state(
            self,
            delay_seconds,
            bus=bus,
            delay_controller=delay_controller,
            live_state=live_state,
        )
        self._session_info_unsub = None
        self._live_session_key = None

    async def async_close(self, *_):
        self._session_info_unsub = _call_unsub(self._session_info_unsub)
        _close_stream_delay_state(self)

    async def _async_update_data(self):
        return self._state

    def _handle_live_state(self, is_live: bool, reason: str | None) -> None:
        if reason == "init":
            return
        self._replay_mode = _is_replay_delay_reason(reason)
        if self._replay_mode:
            _clear_delayed_ingest_state(self)
        if _is_no_spoiler_live_state(reason):
            _clear_delayed_ingest_state(self)
            return
        self.available = is_live
        # Note: For replay mode, we don't schedule deliver here.
        # The inject_message call will handle delivery with the correct initial state.
        if is_live and reason == "replay":
            _LOGGER.debug(
                "TopThree: replay mode activated, waiting for initial state injection"
            )
        if not is_live:
            _clear_delayed_ingest_state(self)
            self._live_session_key = None
            self._reset_store()

    def set_delay(self, seconds: int) -> None:
        _apply_delay_with_queue(self, seconds)

    def _reset_store(self) -> None:
        self._state = {
            "withheld": None,
            "lines": [None, None, None],
            "last_update_ts": None,
        }
        self.async_set_updated_data(self._state)

    def _on_sessioninfo(self, payload: dict) -> None:
        session_key = _stream_session_key(payload)
        if session_key is None or session_key == self._live_session_key:
            return
        changed = self._live_session_key is not None
        self._live_session_key = session_key
        if changed:
            self._reset_store()

    def _schedule_deliver(self) -> None:
        self._deliver()

    def _merge_topthree(self, payload: dict) -> None:
        """Merge a TopThree payload (full snapshot or partial delta) into state."""
        if not isinstance(payload, dict):
            return

        state = self._state

        # Withheld flag (om F1 väljer att inte visa topp 3)
        with suppress(Exception):
            if "Withheld" in payload:
                state["withheld"] = bool(payload.get("Withheld"))
        lines = payload.get("Lines")
        cur_lines = state.get("lines") or [None, None, None]

        # Debug: Log what we received
        _LOGGER.debug(
            "TopThree _merge: Lines type=%s, Lines=%s",
            type(lines).__name__,
            str(lines)[:500] if lines else None,
        )

        # Full snapshot: Lines som lista [P1, P2, P3]
        if isinstance(lines, list):
            _LOGGER.debug("TopThree: processing as list with %d items", len(lines))
            new_lines: list[Any] = [None, None, None]
            for idx in range(3):
                try:
                    item = lines[idx]
                    _LOGGER.debug(
                        "TopThree: list[%d] type=%s, value=%s",
                        idx,
                        type(item).__name__,
                        str(item)[:200] if item else None,
                    )
                except Exception:
                    item = None
                new_lines[idx] = item if isinstance(item, dict) else None
            state["lines"] = new_lines
        # Delta: Lines som dict { "0": {...}, "1": {...}, "2": {...} }
        elif isinstance(lines, dict):
            for key, delta in lines.items():
                idx = None
                with suppress(Exception):
                    idx = int(key)
                if idx is None:
                    continue
                if idx < 0 or idx > 2:
                    continue
                if not isinstance(delta, dict):
                    continue
                base = cur_lines[idx]
                if not isinstance(base, dict):
                    base = {}
                try:
                    base.update(delta)
                except Exception:  # noqa: BLE001
                    _LOGGER.debug(
                        "TopThree: failed to merge delta for line %s",
                        key,
                        exc_info=True,
                    )
                cur_lines[idx] = base
            state["lines"] = cur_lines

        try:
            state["last_update_ts"] = dt_util.utcnow().isoformat()
        except Exception:
            state["last_update_ts"] = None

    def _on_bus_message(self, msg: dict) -> None:
        if not isinstance(msg, dict):
            return
        try:
            self._merge_topthree(msg)
        except Exception:
            _LOGGER.debug("TopThree: failed to merge message")
            return
        # Log what we got after merge
        lines = self._state.get("lines", [])
        line_summary = [
            (line.get("Tla") if isinstance(line, dict) else None) for line in lines
        ]
        _LOGGER.debug("TopThree: merged message, lines=%s", line_summary)
        self._schedule_deliver()

    def _deliver(self) -> None:
        if _is_no_spoiler_blocked(self):
            return
        # Pushar aktuellt state till sensorerna
        lines = self._state.get("lines", [])
        line_summary = [
            (line.get("Tla") if isinstance(line, dict) else None) for line in lines
        ]
        _LOGGER.debug("TopThree: delivering state, lines=%s", line_summary)
        self.async_set_updated_data(self._state)

    async def async_config_entry_first_refresh(self):
        await super().async_config_entry_first_refresh()
        # Prenumerera på TopThree från LiveBus
        try:
            bus = self._bus or self.hass.data.get(DOMAIN, {}).get("live_bus")  # type: ignore[assignment]
        except Exception:
            bus = None
        if bus is not None:
            try:
                self._session_info_unsub = bus.subscribe(
                    "SessionInfo", _wrap_delayed_handler(self, self._on_sessioninfo)
                )
            except Exception:
                self._session_info_unsub = None
            try:
                self._unsub = bus.subscribe(
                    "TopThree", _wrap_delayed_handler(self, self._on_bus_message)
                )
            except Exception:
                self._unsub = None


class SessionInfoCoordinator(DataUpdateCoordinator):
    """Coordinator for SessionInfo updates using SignalR."""

    def __init__(
        self,
        hass: HomeAssistant,
        session_coord: LiveSessionCoordinator,
        delay_seconds: int = 0,
        bus: LiveBus | None = None,
        config_entry: ConfigEntry | None = None,
        delay_controller: LiveDelayController | None = None,
        live_state: LiveAvailabilityTracker | None = None,
    ):
        super().__init__(
            hass,
            coordinator_logger("session_info", suppress_manual=True),
            name="F1 Session Info Coordinator",
            update_interval=None,
            config_entry=config_entry,
        )
        self._session = async_get_clientsession(hass)
        self._session_coord = session_coord
        self.available = True
        self._last_message = None
        self.data_list: list[dict] = []
        _init_stream_delay_state(
            self,
            delay_seconds,
            bus=bus,
            delay_controller=delay_controller,
            live_state=live_state,
        )

    async def async_close(self, *_):
        _close_stream_delay_state(self)

    async def _async_update_data(self):
        return self._last_message

    def _on_bus_message(self, msg: dict) -> None:
        if not isinstance(msg, dict):
            return
        self._deliver(msg)

    @staticmethod
    def _parse_message(data):
        if not isinstance(data, dict):
            return None
        messages = data.get("M")
        if isinstance(messages, list):
            for update in messages:
                args = update.get("A", [])
                if len(args) >= 2 and args[0] == "SessionInfo":
                    return args[1]
        result = data.get("R")
        if isinstance(result, dict) and "SessionInfo" in result:
            return result.get("SessionInfo")
        return None

    @staticmethod
    def _merge_message(previous: dict, delta: dict) -> dict:
        merged = deepcopy(previous)
        for key, value in delta.items():
            if isinstance(value, dict) and isinstance(merged.get(key), dict):
                merged[key] = SessionInfoCoordinator._merge_message(merged[key], value)
            else:
                merged[key] = deepcopy(value)
        return merged

    def _deliver(self, msg: dict) -> None:
        if _is_no_spoiler_blocked(self):
            return
        previous = self._last_message if isinstance(self._last_message, dict) else {}
        if "Key" in msg and str(msg["Key"]) != str(previous.get("Key")):
            previous = {}
        merged = self._merge_message(previous, msg)
        self.available = True
        self._last_message = merged
        self.data_list = [merged]
        self.async_set_updated_data(merged)
        if _LOGGER.isEnabledFor(logging.DEBUG):
            with suppress(Exception):
                name = (msg or {}).get("Name")
                t = (msg or {}).get("Type")
                _LOGGER.debug(
                    "SessionInfo delivered at %s type=%s name=%s",
                    dt_util.utcnow().isoformat(timespec="seconds"),
                    t,
                    name,
                )

    async def async_config_entry_first_refresh(self):
        await super().async_config_entry_first_refresh()
        try:
            self._unsub = (
                self._bus or self.hass.data.get(DOMAIN, {}).get("live_bus")
            ).subscribe(
                "SessionInfo", _wrap_delayed_handler(self, self._on_bus_message)
            )  # type: ignore[attr-defined]
        except Exception:
            self._unsub = None

    def set_delay(self, seconds: int) -> None:
        _apply_delay_with_queue(self, seconds)

    def _handle_live_state(self, is_live: bool, reason: str | None) -> None:
        if reason == "init":
            return
        self._replay_mode = _is_replay_delay_reason(reason)
        if self._replay_mode:
            _clear_delayed_ingest_state(self)
        if _is_no_spoiler_live_state(reason):
            _clear_delayed_ingest_state(self)
            return
        self.available = is_live
        if not is_live:
            _clear_delayed_ingest_state(self)
            self._last_message = None
            self.data_list = []
            # Notify entities to clear their state
            self.async_set_updated_data(self._last_message)


class SessionClockCoordinator(DataUpdateCoordinator):
    """Coordinator deriving official timer values from live timing clock streams."""

    _FINAL_STATES = frozenset({"Finalised", "Ends"})
    _CLOCK_FREEZE_STATES = frozenset({"Finished", "Finalised", "Ends"})
    _ACTIVE_OR_ENDED_STATES = frozenset(
        {"Started", "Resumed", "Inactive", "Aborted", "Finished", "Finalised", "Ends"}
    )
    _QUALI_TOTALS = {1: 18 * 60, 2: 15 * 60, 3: 12 * 60}
    _QUALI_TOTALS_2026 = {**_QUALI_TOTALS, 3: 13 * 60}
    _SPRINT_QUALI_TOTALS = {1: 12 * 60, 2: 10 * 60, 3: 8 * 60}
    _PUBLISH_FIELDS = (
        "clock_remaining_s",
        "clock_elapsed_s",
        "race_three_hour_remaining_s",
        "clock_total_s",
        "session_part",
        "session_type",
        "session_name",
        "session_status",
        "clock_running",
        "clock_phase",
        "source_quality",
    )
    _ANCHOR_FIELDS = (
        "session_start_utc",
        "race_start_utc",
        "race_three_hour_cap_utc",
    )

    def __init__(
        self,
        hass: HomeAssistant,
        session_coord: LiveSessionCoordinator,
        delay_seconds: int = 0,
        bus: LiveBus | None = None,
        config_entry: ConfigEntry | None = None,
        delay_controller: LiveDelayController | None = None,
        live_state: LiveAvailabilityTracker | None = None,
        live_supervisor: LiveSessionSupervisor | None = None,
        replay_controller: ReplayController | None = None,
    ) -> None:
        super().__init__(
            hass,
            coordinator_logger("session_clock", suppress_manual=True),
            name="F1 Session Clock Coordinator",
            update_interval=None,
            config_entry=config_entry,
        )
        self._session = async_get_clientsession(hass)
        self._session_coord = session_coord
        self.available = True
        self._state = self._empty_state()
        self.data_list: list[dict] = [self._state]
        self._live_supervisor = live_supervisor
        self.delivery_revision = 0
        self._last_published_state: dict[str, Any] | None = None
        self._replay_controller = replay_controller
        self._replay_state_unsub: Callable[[], None] | None = None
        self._tick_unsub: Callable[[], None] | None = None
        self._tick_enabled = False
        self._reset_runtime()
        _init_stream_delay_state(
            self,
            delay_seconds,
            bus=bus,
            delay_controller=delay_controller,
            live_state=live_state,
        )

    async def async_close(self, *_):
        self._tick_enabled = False
        self._stop_tick()
        if self._replay_state_unsub is not None:
            with suppress(Exception):
                self._replay_state_unsub()
            self._replay_state_unsub = None
        _close_stream_delay_state(self)

    async def _async_update_data(self):
        self._last_published_state = dict(self._state)
        return self._state

    @staticmethod
    def _empty_state() -> dict[str, Any]:
        return {
            "clock_remaining_s": None,
            "clock_elapsed_s": None,
            "clock_total_s": None,
            "race_start_utc": None,
            "race_three_hour_cap_utc": None,
            "race_three_hour_remaining_s": None,
            "session_part": None,
            "session_type": None,
            "session_name": None,
            "session_status": None,
            "session_start_utc": None,
            "clock_running": False,
            "clock_phase": "idle",
            "source_quality": "unavailable",
            "reference_utc": None,
            "last_server_utc": None,
        }

    def _reset_runtime(self) -> None:
        self._stop_tick()
        self._session_info: dict[str, Any] = {}
        self._session_status: dict[str, Any] = {}
        self._clock_anchor_utc: datetime | None = None
        self._clock_anchor_remaining_s: int | None = None
        self._clock_anchor_extrapolating = False
        self._clock_totals: dict[int, int] = {}
        self._session_part_events: list[tuple[datetime, int]] = []
        self._session_part_event_keys: set[tuple[str, int]] = set()
        self._session_status_events: list[tuple[datetime, str]] = []
        self._session_status_event_keys: set[tuple[str, str]] = set()
        self._segment_start_utc: dict[int, datetime] = {}
        self._segment_terminal_utc: dict[int, datetime] = {}
        self._session_start_utc: datetime | None = None
        self._race_start_utc: datetime | None = None
        self._scheduled_race_start_utc: datetime | None = None
        self._last_heartbeat_utc: datetime | None = None
        self._last_heartbeat_mono: float | None = None
        self._replay_now_anchor_utc: datetime | None = None
        self._replay_now_anchor_mono: float | None = None
        self._replay_frozen_now_utc: datetime | None = None
        self._last_replay_state: ReplayState | None = None
        self._clock_anchor_segment_id: int | None = None

    @staticmethod
    def _parse_utc(value: Any) -> datetime | None:
        if value is None:
            return None
        text = str(value).strip()
        if not text:
            return None
        try:
            dt_val = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            return None
        if dt_val.tzinfo is None:
            dt_val = dt_val.replace(tzinfo=UTC)
        return dt_val.astimezone(UTC)

    @staticmethod
    def _iso(value: datetime | None) -> str | None:
        if not isinstance(value, datetime):
            return None
        return value.isoformat(timespec="seconds")

    @staticmethod
    def _parse_remaining(value: Any) -> int | None:
        if value is None:
            return None
        text = str(value).strip()
        if not text:
            return None
        parts = text.split(":")
        if len(parts) != 3:
            return None
        try:
            hours = int(parts[0])
            minutes = int(parts[1])
            seconds = float(parts[2])
        except ValueError:
            return None
        total = int(hours * 3600 + minutes * 60 + seconds)
        return max(0, total)

    @staticmethod
    def _iter_series_items(value: Any) -> list[dict[str, Any]]:
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]
        if isinstance(value, dict):
            result: list[dict[str, Any]] = []
            try:
                keys = sorted(
                    value.keys(),
                    key=lambda k: int(k) if str(k).isdigit() else str(k),
                )
            except Exception:
                keys = list(value.keys())
            for key in keys:
                item = value.get(key)
                if isinstance(item, dict):
                    result.append(item)
            return result
        return []

    def _on_extrapolated_clock(self, msg: dict) -> None:
        if not isinstance(msg, dict):
            return
        remaining_s = self._parse_remaining(msg.get("Remaining"))
        anchor_utc = self._parse_utc(msg.get("Utc"))
        if self._stale_race_time(anchor_utc):
            return
        if anchor_utc is None and "Extrapolating" in msg:
            anchor_utc = self._server_now_utc()
        force_publish = False
        if (
            anchor_utc is not None
            and self._clock_anchor_remaining_s is not None
            and self._clock_anchor_utc is not None
        ):
            elapsed = max(0, int((anchor_utc - self._clock_anchor_utc).total_seconds()))
            expected = (
                max(0, self._clock_anchor_remaining_s - elapsed)
                if self._clock_anchor_extrapolating
                else self._clock_anchor_remaining_s
            )
            if remaining_s is None:
                # Sparse pause/resume updates move the anchor without repeating
                # Remaining. Rebase before applying the new running flag.
                remaining_s = expected
            else:
                force_publish = abs(remaining_s - expected) > 2
        previous_extrapolating = self._clock_anchor_extrapolating
        if remaining_s is not None:
            self._clock_anchor_remaining_s = remaining_s
        if anchor_utc is not None:
            self._clock_anchor_utc = anchor_utc
        if "Extrapolating" in msg:
            self._clock_anchor_extrapolating = bool(msg.get("Extrapolating"))
            force_publish = force_publish or (
                previous_extrapolating != self._clock_anchor_extrapolating
            )
        segment_id = self._segment_id(
            self._resolve_session_part_at(anchor_utc or self._server_now_utc())
        )
        self._clock_anchor_segment_id = segment_id
        self._update_clock_total(segment_id, remaining_s)
        self._deliver(force=force_publish)

    def _on_heartbeat(self, msg: dict) -> None:
        if not isinstance(msg, dict):
            return
        hb_utc = self._parse_utc(
            msg.get("Utc") or msg.get("utc") or msg.get("processedAt")
        )
        if hb_utc is None:
            return
        had_heartbeat = self._last_heartbeat_utc is not None
        mono_now = time.monotonic()
        self._last_heartbeat_utc = hb_utc
        self._last_heartbeat_mono = mono_now
        self._replay_now_anchor_utc = hb_utc
        self._replay_now_anchor_mono = mono_now
        self._deliver(force=not had_heartbeat and self._clock_anchor_utc is not None)

    def _on_session_status(self, msg: dict) -> None:
        if not isinstance(msg, dict):
            return
        self._session_status = msg
        status = str(msg.get("Status") or msg.get("Message") or "").strip()
        if status in self._CLOCK_FREEZE_STATES:
            # SessionData can arrive later than the status change. Freeze now
            # and let an earlier official terminal timestamp refine the result.
            self._record_segment_terminal(
                self._parse_utc(msg.get("Utc")) or self._server_now_utc()
            )
        self._schedule_deliver()

    def _on_session_info(self, msg: dict) -> None:
        if not isinstance(msg, dict):
            return
        info, changed = merge_analysis_session_info(self._session_info, msg)
        if changed:
            self._reset_runtime()
        for field in ("StartDate", "EndDate", "GmtOffset"):
            if msg.get(field):
                info[field] = msg[field]
        self._session_info = info
        if self._is_main_race():
            self._update_race_schedule()
        else:
            self._scheduled_race_start_utc = None
        self._schedule_deliver()

    def _stale_race_time(self, utc: datetime | None) -> bool:
        return (
            utc is not None
            and self._scheduled_race_start_utc is not None
            and race_start_is_stale(utc, self._scheduled_race_start_utc)
        )

    def _update_race_schedule(self) -> None:
        """Validate dated starts even when SessionInfo follows SessionData."""
        start = self._session_info.get("StartDate")
        offset = self._session_info.get("GmtOffset")
        if not isinstance(start, str):
            return
        try:
            parsed = datetime.fromisoformat(start)
        except ValueError:
            return
        if parsed.tzinfo is None and not (
            isinstance(offset, str)
            and re.fullmatch(r"[+-]?(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d)?", offset)
        ):
            # Circuit-local dates can arrive before their UTC offset.
            return
        self._scheduled_race_start_utc = _to_utc(start, offset)
        if self._stale_race_time(self._clock_anchor_utc):
            self._clock_anchor_utc = None
            self._clock_anchor_remaining_s = None
            self._clock_anchor_extrapolating = False
            self._clock_anchor_segment_id = None
            self._clock_totals.clear()
        if self._stale_race_time(self._race_start_utc):
            self._race_start_utc = None
        if self._session_status_events and self._stale_race_time(
            self._session_status_events[0][0]
        ):
            self._session_status_events = [
                event
                for event in self._session_status_events
                if not self._stale_race_time(event[0])
            ]
            self._segment_start_utc.pop(0, None)
            self._segment_terminal_utc.pop(0, None)
            self._session_start_utc = None
            for utc, status in self._session_status_events:
                if status == "Started":
                    self._record_segment_start(utc)
                elif status in self._CLOCK_FREEZE_STATES:
                    self._record_segment_terminal(utc)

    def _on_session_data(self, msg: dict) -> None:
        if not isinstance(msg, dict):
            return
        self._ingest_session_data(msg)
        self._schedule_deliver()

    def _ingest_session_data(self, payload: dict[str, Any]) -> None:
        for item in self._iter_series_items(payload.get("Series")):
            part_raw = item.get("QualifyingPart")
            if part_raw is None:
                continue
            utc = self._parse_utc(item.get("Utc"))
            if utc is None:
                continue
            try:
                part = int(part_raw)
            except (TypeError, ValueError):
                continue
            key = (utc.isoformat(), part)
            if key in self._session_part_event_keys:
                continue
            self._session_part_event_keys.add(key)
            self._session_part_events.append((utc, part))
            self._session_part_events.sort(key=lambda x: x[0])

        for item in self._iter_series_items(payload.get("StatusSeries")):
            status = str(item.get("SessionStatus") or "").strip()
            if not status:
                continue
            utc = self._parse_utc(item.get("Utc"))
            if utc is None or self._stale_race_time(utc):
                continue
            key = (utc.isoformat(), status)
            if key in self._session_status_event_keys:
                continue
            self._session_status_event_keys.add(key)
            self._session_status_events.append((utc, status))
            self._session_status_events.sort(key=lambda x: x[0])
            if status == "Started":
                self._record_segment_start(utc)
            elif status in self._CLOCK_FREEZE_STATES:
                self._record_segment_terminal(utc)

    def _schedule_deliver(self) -> None:
        self._deliver()

    def _replay_controller_state(self) -> ReplayState | None:
        """Return the current replay controller state when available."""
        entry_id = getattr(getattr(self, "config_entry", None), "entry_id", None)
        reg = (
            self.hass.data.get(DOMAIN, {}).get(entry_id, {})
            if entry_id is not None
            else {}
        )
        replay_controller = reg.get("replay_controller")
        with suppress(Exception):
            if replay_controller is not None:
                return replay_controller.state
        return None

    def _is_replay_temporarily_frozen(self) -> bool:
        """Return True when replay should freeze the clock reference."""
        return self._replay_controller_state() in (
            ReplayState.PAUSED,
            ReplayState.SEEKING,
        )

    def _is_replay_paused(self) -> bool:
        """Return True when replay is explicitly paused."""
        return self._replay_controller_state() == ReplayState.PAUSED

    def _replay_now_utc(self) -> datetime:
        """Return the current logical replay time without applying freeze logic."""
        if (
            isinstance(self._replay_now_anchor_utc, datetime)
            and self._replay_now_anchor_mono is not None
        ):
            elapsed = max(0.0, time.monotonic() - self._replay_now_anchor_mono)
            return self._replay_now_anchor_utc + timedelta(seconds=elapsed)
        if (
            isinstance(self._last_heartbeat_utc, datetime)
            and self._last_heartbeat_mono is not None
        ):
            elapsed = max(0.0, time.monotonic() - self._last_heartbeat_mono)
            return self._last_heartbeat_utc + timedelta(seconds=elapsed)
        return dt_util.utcnow()

    def _on_replay_state_change(self, snapshot: dict) -> None:
        """Handle replay controller state changes (pause/resume/seek)."""
        state_str = snapshot.get("state", "")
        try:
            state = ReplayState(state_str)
        except ValueError:
            return

        was_frozen = self._last_replay_state in (
            ReplayState.PAUSED,
            ReplayState.SEEKING,
        )
        is_frozen = state in (ReplayState.PAUSED, ReplayState.SEEKING)

        if is_frozen and not was_frozen:
            self._replay_frozen_now_utc = self._replay_now_utc()
        elif (
            self._last_replay_state == ReplayState.SEEKING
            and state == ReplayState.PAUSED
            and self._last_heartbeat_utc is not None
            and self._replay_frozen_now_utc is not None
            and self._last_heartbeat_utc > self._replay_frozen_now_utc
        ):
            # A short forward seek reuses the paused coordinator. Commit the
            # newer recorded time only after seeking, excluding wall time.
            self._replay_frozen_now_utc = self._last_heartbeat_utc
        elif was_frozen and not is_frozen:
            frozen_now = self._replay_frozen_now_utc
            anchor_utc = self._replay_now_anchor_utc
            if isinstance(frozen_now, datetime) and not (
                isinstance(anchor_utc, datetime) and anchor_utc > frozen_now
            ):
                mono_now = time.monotonic()
                self._replay_now_anchor_utc = frozen_now
                self._replay_now_anchor_mono = mono_now
            self._replay_frozen_now_utc = None

        self._last_replay_state = state

        if state in (
            ReplayState.PAUSED,
            ReplayState.PLAYING,
            ReplayState.SEEKING,
        ):
            self._deliver(force=True)

    def _race_replay_time_fallback(self) -> datetime | None:
        """Use recorded race progress when a replay heartbeat is from another day."""
        controller = self._replay_controller
        start = self._segment_start(0)
        if (
            controller is None
            or start is None
            or not self._is_main_race()
            or self._replay_controller_state()
            not in (ReplayState.PLAYING, ReplayState.PAUSED)
        ):
            return None
        playback = controller.get_playback_status()
        position = playback.get("position_ms")
        session_start = playback.get("session_start_ms")
        if not isinstance(position, int) or not isinstance(session_start, int):
            return None
        # The replay may start at formation. Only the session offset corresponds
        # to the dated Started event, including after a red flag or a seek.
        logical = start + timedelta(milliseconds=position - session_start)
        heartbeat = self._last_heartbeat_utc
        if heartbeat is None or abs(heartbeat - logical) > timedelta(hours=1):
            return logical
        return None

    def _server_now_utc(self) -> datetime:
        fallback = self._race_replay_time_fallback()
        if fallback is not None:
            return fallback
        if self._is_replay_temporarily_frozen():
            if isinstance(self._replay_frozen_now_utc, datetime):
                return self._replay_frozen_now_utc
            if isinstance(self._last_heartbeat_utc, datetime):
                return self._last_heartbeat_utc
            if isinstance(self._clock_anchor_utc, datetime):
                return self._clock_anchor_utc
        return self._replay_now_utc()

    def _current_live_window(self):
        live_supervisor = self._live_supervisor
        if live_supervisor is None:
            entry_id = getattr(getattr(self, "config_entry", None), "entry_id", None)
            reg = (
                self.hass.data.get(DOMAIN, {}).get(entry_id, {})
                if entry_id is not None
                else {}
            )
            live_supervisor = reg.get("live_supervisor")
        if live_supervisor is None:
            return None
        return getattr(live_supervisor, "current_window", None)

    def _resolve_session_type_and_name(self) -> tuple[str | None, str | None]:
        info = self._session_info if isinstance(self._session_info, dict) else {}
        session_type = str(info.get("Type") or "").strip() or None
        session_name = str(info.get("Name") or "").strip() or None
        if session_type and session_name:
            return session_type, session_name

        # Fallback: infer from current live window when SessionInfo has not arrived yet.
        try:
            window = self._current_live_window()
            inferred_name = (
                str(getattr(window, "session_name", "")).strip()
                if window is not None
                else ""
            )
            if inferred_name:
                if not session_name:
                    session_name = inferred_name
                if not session_type:
                    lower = inferred_name.lower()
                    if "qualifying" in lower or "shootout" in lower:
                        session_type = "Qualifying"
                    elif "practice" in lower:
                        session_type = "Practice"
                    elif "sprint" in lower:
                        # Sprint is usually emitted under Type "Race".
                        session_type = "Race"
                    elif "race" in lower:
                        session_type = "Race"
        except Exception:
            pass
        return session_type, session_name

    def _session_duration_from_live_window(self) -> int | None:
        window = self._current_live_window()
        if window is None:
            return None
        start = getattr(window, "start_utc", None)
        end = getattr(window, "end_utc", None)
        if not (isinstance(start, datetime) and isinstance(end, datetime)):
            return None
        if start.tzinfo is None:
            start = start.replace(tzinfo=UTC)
        if end.tzinfo is None:
            end = end.replace(tzinfo=UTC)
        duration = int((end.astimezone(UTC) - start.astimezone(UTC)).total_seconds())
        if duration <= 0:
            return None
        if duration > (4 * 3600):
            return None
        return duration

    def _session_start_from_live_window(self) -> datetime | None:
        window = self._current_live_window()
        if window is None:
            return None
        start = getattr(window, "start_utc", None)
        if not isinstance(start, datetime):
            return None
        if start.tzinfo is None:
            start = start.replace(tzinfo=UTC)
        return start.astimezone(UTC)

    def _is_qualifying_like(self) -> bool:
        session_type, session_name = self._resolve_session_type_and_name()
        type_l = str(session_type or "").lower()
        name_l = str(session_name or "").lower()
        return type_l == "qualifying" or "qualifying" in name_l or "shootout" in name_l

    def _is_main_race(self) -> bool:
        session_type, session_name = self._resolve_session_type_and_name()
        type_l = str(session_type or "").lower()
        if type_l != "race":
            return False
        name_l = str(session_name or "").lower()
        return "sprint" not in name_l

    def _status_is_terminal(self, status: str | None) -> bool:
        if not status:
            return False
        if status in self._FINAL_STATES:
            return True
        if status == "Finished":
            return not self._is_qualifying_like()
        return False

    def _status_from_events(self, now_utc: datetime) -> str | None:
        latest: str | None = None
        for ts, status in self._session_status_events:
            if ts <= now_utc:
                latest = status
            else:
                break
        if latest is not None:
            return latest
        if self._session_status_events:
            return self._session_status_events[-1][1]
        return None

    def _current_status(self, now_utc: datetime) -> str | None:
        if isinstance(self._session_status, dict):
            status = str(
                self._session_status.get("Status")
                or self._session_status.get("Message")
                or ""
            ).strip()
            if status:
                return status
        return self._status_from_events(now_utc)

    def _resolve_session_part(self, now_utc: datetime) -> int | None:
        if not self._session_part_events:
            return None
        current: int | None = None
        for ts, part in self._session_part_events:
            if ts <= now_utc:
                current = part
            else:
                break
        if current is not None:
            return current
        return self._session_part_events[-1][1]

    def _resolve_session_part_at(self, at_utc: datetime) -> int | None:
        return self._resolve_session_part(at_utc)

    def _segment_id(self, part: int | None) -> int:
        if self._is_qualifying_like() and isinstance(part, int) and part > 0:
            return part
        return 0

    def _record_segment_start(self, utc: datetime) -> None:
        segment_id = self._segment_id(self._resolve_session_part_at(utc))
        current = self._segment_start_utc.get(segment_id)
        if current is None or utc < current:
            self._segment_start_utc[segment_id] = utc
        terminal_utc = self._segment_terminal_utc.get(segment_id)
        if terminal_utc is not None and utc > terminal_utc:
            self._segment_terminal_utc.pop(segment_id, None)
        if segment_id == 0 and (
            self._session_start_utc is None or utc < self._session_start_utc
        ):
            self._session_start_utc = utc
        if self._is_main_race() and (
            self._race_start_utc is None or utc < self._race_start_utc
        ):
            self._race_start_utc = utc

    def _record_segment_terminal(self, utc: datetime) -> None:
        segment_id = self._segment_id(self._resolve_session_part_at(utc))
        current = self._segment_terminal_utc.get(segment_id)
        if current is None or utc < current:
            self._segment_terminal_utc[segment_id] = utc

    def _segment_start(self, segment_id: int) -> datetime | None:
        if segment_id in self._segment_start_utc:
            return self._segment_start_utc[segment_id]
        if segment_id == 0 and isinstance(self._session_start_utc, datetime):
            return self._session_start_utc
        return None

    def _segment_terminal(self, segment_id: int) -> datetime | None:
        return self._segment_terminal_utc.get(segment_id)

    def _session_duration_from_info(self) -> int | None:
        info = self._session_info if isinstance(self._session_info, dict) else {}
        start = self._parse_utc(info.get("StartDate"))
        end = self._parse_utc(info.get("EndDate"))
        if not (isinstance(start, datetime) and isinstance(end, datetime)):
            return None
        duration = int((end - start).total_seconds())
        if duration <= 0:
            return None
        # Keep this conservative to avoid accidentally treating weekends as one session.
        if duration > (4 * 3600):
            return None
        return duration

    def _default_clock_total(
        self, segment_id: int, remaining_s: int | None = None
    ) -> int | None:
        if self._is_main_race():
            return 2 * 3600
        if self._is_qualifying_like():
            _session_type, session_name = self._resolve_session_type_and_name()
            name_l = str(session_name or "").lower()
            if "sprint" in name_l or "shootout" in name_l:
                table = self._SPRINT_QUALI_TOTALS
            else:
                # Replay may resume after a red flag with only a partial clock.
                # Use the session's date, never the current calendar year.
                if self._session_part_events:
                    session_date = self._session_part_events[-1][0]
                else:
                    session_date = (
                        self._parse_utc(self._session_info.get("StartDate"))
                        or self._clock_anchor_utc
                    )
                table = (
                    self._QUALI_TOTALS_2026
                    if session_date and session_date.year >= 2026
                    else self._QUALI_TOTALS
                )
            if segment_id in table:
                return table[segment_id]
            if isinstance(remaining_s, int) and remaining_s > 0:
                ordered = sorted(table.values())
                for candidate in ordered:
                    if remaining_s <= candidate:
                        return candidate
            return max(table.values())
        session_duration = self._session_duration_from_info()
        if isinstance(session_duration, int):
            return session_duration
        session_duration = self._session_duration_from_live_window()
        if isinstance(session_duration, int):
            return session_duration
        session_type, _session_name = self._resolve_session_type_and_name()
        if str(session_type or "").lower() == "practice":
            return 3600

        # Last-resort inference when metadata has not arrived yet.
        if isinstance(remaining_s, int) and remaining_s > 0:
            if remaining_s > 3600:
                # Only races normally run on a 2h session clock.
                return 2 * 3600
            if remaining_s > 3000:
                # Practice-like 1h clock.
                return 3600
        return None

    def _set_clock_total_floor(self, segment_id: int, total_s: int | None) -> None:
        if total_s is None or total_s <= 0:
            return
        prev = self._clock_totals.get(segment_id)
        if prev is None or total_s > prev:
            self._clock_totals[segment_id] = int(total_s)

    def _update_clock_total(self, segment_id: int, remaining_s: int | None) -> None:
        if remaining_s is None or remaining_s <= 0:
            return
        self._set_clock_total_floor(
            segment_id,
            self._default_clock_total(segment_id, remaining_s),
        )

    def _clock_remaining_seconds(self, now_utc: datetime) -> int | None:
        if self._clock_anchor_remaining_s is None:
            return None
        remaining = int(self._clock_anchor_remaining_s)
        if self._clock_anchor_extrapolating and isinstance(
            self._clock_anchor_utc, datetime
        ):
            delta = int((now_utc - self._clock_anchor_utc).total_seconds())
            remaining = remaining - max(0, delta)
        return max(0, remaining)

    def _infer_race_start_from_clock(self) -> datetime | None:
        if not self._is_main_race():
            return None
        if not self._clock_anchor_extrapolating:
            return None
        if not isinstance(self._clock_anchor_utc, datetime):
            return None
        remaining = self._clock_anchor_remaining_s
        if remaining is None:
            return None
        if not (7190 <= remaining <= 7200):
            return None
        offset = max(0, 7200 - remaining)
        return self._clock_anchor_utc - timedelta(seconds=offset)

    def _resolve_race_start(self) -> datetime | None:
        if not self._is_main_race():
            return None
        start_utc = self._segment_start(0)
        if isinstance(start_utc, datetime):
            self._race_start_utc = start_utc
            return start_utc
        if isinstance(self._race_start_utc, datetime):
            return self._race_start_utc
        for ts, status in self._session_status_events:
            if status == "Started":
                self._race_start_utc = ts
                return ts
        inferred = self._infer_race_start_from_clock()
        if self._stale_race_time(inferred):
            return None
        if isinstance(inferred, datetime):
            self._race_start_utc = inferred
        return inferred

    def _resolve_session_start(
        self, segment_id: int, clock_total: int | None, clock_remaining: int | None
    ) -> tuple[datetime | None, str | None]:
        segment_start = self._segment_start(segment_id)
        if isinstance(segment_start, datetime):
            source = "sessiondata_segment" if segment_id != 0 else "sessiondata"
            return segment_start, source

        if (
            self._clock_anchor_extrapolating
            and isinstance(self._clock_anchor_utc, datetime)
            and isinstance(clock_total, int)
            and isinstance(self._clock_anchor_remaining_s, int)
        ):
            # Use values from the same clock anchor. Subtracting the current
            # remaining time from the old anchor moves the inferred start.
            offset = max(0, clock_total - self._clock_anchor_remaining_s)
            return self._clock_anchor_utc - timedelta(seconds=offset), "clock_inferred"

        if clock_total is not None:
            return None, None

        info = self._session_info if isinstance(self._session_info, dict) else {}
        info_start = self._parse_utc(info.get("StartDate"))
        if isinstance(info_start, datetime):
            return info_start, "sessioninfo"

        window_start = self._session_start_from_live_window()
        if isinstance(window_start, datetime):
            return window_start, "live_window"

        return None, None

    def _source_quality(
        self, has_clock: bool, has_elapsed: bool, has_race_cap: bool
    ) -> str:
        if has_clock:
            return (
                "official"
                if self._last_heartbeat_utc is not None
                else "official_no_heartbeat"
            )
        if has_elapsed:
            return "sessiondata_fallback"
        if has_race_cap:
            return "sessiondata_fallback"
        return "unavailable"

    def _build_state(self) -> dict[str, Any]:
        now_utc = self._server_now_utc()
        session_type, session_name = self._resolve_session_type_and_name()
        status = self._current_status(now_utc)
        session_part = self._resolve_session_part(now_utc)
        segment_id = self._segment_id(session_part)
        freeze_utc = self._segment_terminal(segment_id)
        clock_now_utc = (
            min(now_utc, freeze_utc) if isinstance(freeze_utc, datetime) else now_utc
        )
        if (
            session_type == "Race"
            and status in self._CLOCK_FREEZE_STATES
            and self._replay_controller_state()
            in (ReplayState.SEEKING, ReplayState.PAUSED, ReplayState.PLAYING)
            and (start := self._segment_start(0)) is not None
        ):
            # A seek may restore undated Finished before the current heartbeat.
            # The first dated finish in the replay is authoritative for both
            # race clocks, even when the previous heartbeat predates the flag.
            for utc, event in self._session_status_events:
                if utc >= start and event in self._CLOCK_FREEZE_STATES:
                    clock_now_utc = utc
                    break

        clock_remaining = self._clock_remaining_seconds(clock_now_utc)
        # During qualifying breaks the segment advances before new clock data
        # arrives.  Discard the stale anchor from the previous segment so we
        # don't produce misleading elapsed / remaining values.
        if (
            self._is_qualifying_like()
            and segment_id > 0
            and self._clock_anchor_segment_id is not None
            and self._clock_anchor_segment_id != segment_id
        ):
            clock_remaining = None
        self._set_clock_total_floor(
            segment_id,
            self._default_clock_total(segment_id, clock_remaining),
        )
        self._update_clock_total(segment_id, clock_remaining)
        clock_total = self._clock_totals.get(segment_id)
        if clock_total is None and segment_id != 0:
            clock_total = self._clock_totals.get(0)
        clock_elapsed_from_clock = (
            max(0, int(clock_total) - int(clock_remaining))
            if clock_total is not None and clock_remaining is not None
            else None
        )

        session_start_utc, session_start_source = self._resolve_session_start(
            segment_id,
            clock_total,
            clock_remaining,
        )
        clock_elapsed_from_start: int | None = None
        if isinstance(session_start_utc, datetime):
            allow_start_fallback = (
                session_start_source
                in {"sessiondata", "sessiondata_segment", "clock_inferred"}
                or clock_total is None
            )
            if allow_start_fallback and clock_now_utc >= session_start_utc:
                clock_elapsed_from_start = max(
                    0,
                    int((clock_now_utc - session_start_utc).total_seconds()),
                )

        clock_elapsed = clock_elapsed_from_clock
        if clock_elapsed is None and isinstance(clock_elapsed_from_start, int):
            clock_elapsed = clock_elapsed_from_start

        # The next countdown can precede both QualifyingPart and the heartbeat.
        # Ignore it and the elapsed fallback for a completed part. Before a
        # part has started, an undated Finished can refer to the prior part.
        if (
            segment_id in (1, 2)
            and freeze_utc is not None
            and self._segment_start(segment_id) is not None
            and self._clock_anchor_utc is not None
            and self._clock_anchor_utc > freeze_utc
            and self._clock_anchor_remaining_s
        ):
            clock_remaining = clock_elapsed = None

        terminal = self._status_is_terminal(status)
        replay_paused = self._is_replay_temporarily_frozen()
        clock_running = bool(
            self._clock_anchor_extrapolating
            and clock_remaining is not None
            and clock_remaining > 0
            and not terminal
            and not replay_paused
        )
        if terminal or (
            clock_remaining == 0 and status in {"Finished", "Finalised", "Ends"}
        ):
            clock_phase = "finished"
        elif clock_running:
            clock_phase = "running"
        elif (
            clock_remaining is not None
            and clock_remaining == 0
            and status in self._ACTIVE_OR_ENDED_STATES
            and not terminal
        ):
            clock_phase = "overtime"
        elif (
            clock_remaining is not None
            and clock_remaining > 0
            and (
                replay_paused
                or status
                in {
                    "Started",
                    "Resumed",
                    "Inactive",
                    "Aborted",
                }
            )
        ):
            clock_phase = "paused"
        else:
            clock_phase = "idle"

        race_start_utc = self._resolve_race_start()
        race_cap_utc = (
            race_start_utc + timedelta(hours=3)
            if isinstance(race_start_utc, datetime)
            else None
        )
        race_remaining = (
            max(0, int((race_cap_utc - clock_now_utc).total_seconds()))
            if isinstance(race_cap_utc, datetime)
            else None
        )

        has_clock = clock_remaining is not None
        has_elapsed = clock_elapsed is not None
        has_race_cap = race_remaining is not None

        return {
            "clock_remaining_s": clock_remaining,
            "clock_elapsed_s": clock_elapsed,
            "clock_total_s": clock_total,
            "session_start_utc": self._iso(session_start_utc),
            "race_start_utc": self._iso(race_start_utc),
            "race_three_hour_cap_utc": self._iso(race_cap_utc),
            "race_three_hour_remaining_s": race_remaining,
            "session_part": session_part,
            "session_type": session_type,
            "session_name": session_name,
            "session_status": status,
            "clock_running": clock_running,
            "clock_phase": clock_phase,
            "source_quality": self._source_quality(
                has_clock, has_elapsed, has_race_cap
            ),
            "reference_utc": self._iso(self._clock_anchor_utc),
            "last_server_utc": self._iso(now_utc),
        }

    def _should_publish_state(self, state: dict[str, Any]) -> bool:
        previous = self._last_published_state
        if not isinstance(previous, dict):
            return True
        if any(previous.get(key) != state.get(key) for key in self._PUBLISH_FIELDS):
            return True
        for key in self._ANCHOR_FIELDS:
            previous_value = self._parse_utc(previous.get(key))
            current_value = self._parse_utc(state.get(key))
            if previous_value is None or current_value is None:
                if previous_value != current_value:
                    return True
                continue
            if abs((current_value - previous_value).total_seconds()) > 2:
                return True
        return False

    def _stop_tick(self) -> None:
        """Release the shared local clock timer on pause, reset or unload."""
        self._tick_unsub = _call_unsub(self._tick_unsub)

    def _update_tick(self) -> None:
        """Run one local timer only while a published clock can advance."""
        state = self._state
        should_tick = (
            self._tick_enabled
            and self.available
            and not _is_no_spoiler_blocked(self)
            and not self._is_replay_temporarily_frozen()
            and state.get("session_status") not in self._CLOCK_FREEZE_STATES
            and (
                state.get("clock_running")
                or (state.get("race_three_hour_remaining_s") or 0) > 0
                or (
                    state.get("clock_remaining_s") is None
                    and state.get("clock_elapsed_s") is not None
                    and state.get("session_status") in {"Started", "Resumed"}
                )
            )
        )
        if not should_tick:
            self._stop_tick()
        elif self._tick_unsub is None:
            self._tick_unsub = async_track_time_interval(
                self.hass, self._tick, timedelta(seconds=1)
            )

    @ha_callback
    def _tick(self, _now: datetime) -> None:
        """Advance from the delayed/replay clock anchor without network I/O."""
        self._deliver()

    def _deliver(self, *, force: bool = False) -> None:
        if _is_no_spoiler_blocked(self):
            self._stop_tick()
            return
        self.available = True
        self._state = self._build_state()
        self.data_list = [self._state]
        self._update_tick()
        if force or self._should_publish_state(self._state):
            self._last_published_state = dict(self._state)
            if self._state["source_quality"] != "unavailable":
                self.delivery_revision += 1
            self.async_set_updated_data(self._state)

    async def async_config_entry_first_refresh(self):
        await super().async_config_entry_first_refresh()
        self._tick_enabled = True
        self._update_tick()
        if self._replay_controller is not None:
            with suppress(Exception):
                self._replay_state_unsub = (
                    self._replay_controller.session_manager.add_listener(
                        self._on_replay_state_change
                    )
                )
        try:
            bus = self._bus or self.hass.data.get(DOMAIN, {}).get("live_bus")
        except Exception:
            bus = None
        if bus is None:
            self._unsub = None
            return
        unsubs: list[Callable[[], None]] = []
        for stream, callback in (
            ("ExtrapolatedClock", self._on_extrapolated_clock),
            ("Heartbeat", self._on_heartbeat),
            ("SessionStatus", self._on_session_status),
            ("SessionInfo", self._on_session_info),
            ("SessionData", self._on_session_data),
        ):
            with suppress(Exception):
                unsubs.append(
                    bus.subscribe(stream, _wrap_delayed_handler(self, callback))
                )
        if not unsubs:
            self._unsub = None
            return

        def _unsub_all() -> None:
            for unsub in list(unsubs):
                with suppress(Exception):
                    unsub()
            unsubs.clear()

        self._unsub = _unsub_all

    def set_delay(self, seconds: int) -> None:
        _apply_delay_with_queue(self, seconds)

    def _handle_live_state(self, is_live: bool, reason: str | None) -> None:
        if reason == "init":
            return
        self._replay_mode = _is_replay_delay_reason(reason)
        if self._replay_mode:
            _clear_delayed_ingest_state(self)
        if _is_no_spoiler_live_state(reason):
            self._stop_tick()
            _clear_delayed_ingest_state(self)
            return
        self.available = is_live
        if not is_live:
            _clear_delayed_ingest_state(self)
            self._reset_runtime()
            self._state = self._empty_state()
            self.data_list = [self._state]
            self.async_set_updated_data(self._state)
