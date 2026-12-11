"""Diagnostics support for F1 Sensor."""

from __future__ import annotations

from contextlib import suppress
from pathlib import Path
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from .alpha_archive import alpha_archive_diagnostics
from .auth import (
    AUTH_RUNTIME_STATUS,
    F1TvAuthStatus,
    evaluate_f1tv_auth_header,
    is_auth_health_visible,
    is_auth_transport_enabled,
)
from .auth_http import AUTH_CALLBACK_METRICS
from .const import (
    CONF_LIVE_TIMING_AUTH_HEADER,
    CONF_OPERATION_MODE,
    CONF_REPLAY_FILE,
    DOMAIN,
)
from .entity import entry_runtime_registry
from .runtime import F1ConfigEntry, entry_value

TO_REDACT = {
    CONF_LIVE_TIMING_AUTH_HEADER,
    "Authorization",
    "authorization",
    "cookie",
    "cookies",
    "login-session",
    "nonce",
    "token",
    "subscription_token",
    "session_id",
    "callback_url",
    "helper_url",
    "api_key",
    "apiKey",
    "callback_body",
}
_TRACKED_STREAMS = (
    "SessionStatus",
    "TrackStatus",
    "RaceControlMessages",
    "TimingData",
    "DriverList",
    "TopThree",
    "TimingAppData",
    "ChampionshipPrediction",
    "DriverRaceInfo",
    "CarData.z",
    "Position.z",
    "PitStopSeries",
    "PitLaneTimeCollection",
)
_JOLPICA_DIAGNOSTIC_KEYS = frozenset(
    {
        "blocked_requests",
        "cache_entries",
        "cooldown_remaining_seconds",
        "hour_limit",
        "inflight_requests",
        "latest_429",
        "max_queue_wait_seconds",
        "queue_length",
        "requests_last_hour",
        "requests_last_second",
        "second_limit",
        "user_agent_configured",
    }
)
_DIAGNOSTIC_SCALAR_TYPES = (bool, float, int, str)


def _sorted_strings(value: object) -> list[str] | None:
    if not isinstance(value, (set, frozenset, tuple, list)):
        return None
    return sorted(str(item) for item in value)


def _serialize_signalr_stream_capabilities(
    capabilities: object, *, include_auth: bool
) -> dict[str, Any]:
    if not isinstance(capabilities, dict):
        return {}

    serialized: dict[str, Any] = {}
    if include_auth:
        serialized["auth_enabled"] = bool(capabilities.get("auth_enabled"))

    public_streams = _sorted_strings(capabilities.get("public_live_streams")) or []
    if public_streams:
        serialized["public_live_streams"] = public_streams

    replay_only_streams = _sorted_strings(capabilities.get("replay_only_streams")) or []
    if replay_only_streams:
        serialized["replay_only_streams"] = replay_only_streams

    if include_auth:
        if values := _sorted_strings(capabilities.get("auth_gated_live_streams")):
            serialized["auth_gated_live_streams"] = values

    for key in ("requested_streams", "active_live_streams"):
        if values := _sorted_strings(capabilities.get(key)):
            if not include_auth:
                allowed = set(public_streams) | set(replay_only_streams)
                values = [stream for stream in values if stream in allowed]
                if not values:
                    continue
            serialized[key] = values
    reasons = capabilities.get("stream_reasons")
    if isinstance(reasons, dict):
        serialized["stream_reasons"] = {
            str(stream): sorted(str(reason) for reason in stream_reasons)
            for stream, stream_reasons in sorted(reasons.items())
            if isinstance(stream_reasons, (set, frozenset, tuple, list))
        }
    return serialized


def _serialize_live_timing_runtime(live_bus: object) -> dict[str, Any]:
    runtime: dict[str, Any] = {}

    with suppress(Exception):
        runtime["heartbeat_age_s"] = live_bus.last_heartbeat_age()
    with suppress(Exception):
        runtime["activity_age_s"] = live_bus.last_stream_activity_age()
    with suppress(Exception):
        runtime["streams"] = live_bus.stream_diagnostics(_TRACKED_STREAMS)

    return runtime


def _serialize_incident_runtime(coordinator: object) -> dict[str, Any]:
    """Return a small incident detection diagnostics summary."""
    data = getattr(coordinator, "data", None)
    if not isinstance(data, dict):
        return {}

    return {
        "active_count": data.get("active_count"),
        "highest_confidence": data.get("highest_confidence"),
        "latest_incident_id": data.get("latest_incident_id"),
        "latest_driver_number": data.get("latest_driver_number"),
        "latest_driver_tla": data.get("latest_driver_tla"),
        "latest_reason": data.get("latest_reason"),
        "latest_phase": data.get("latest_phase"),
        "session_type": data.get("session_type"),
        "session_name": data.get("session_name"),
        "data_quality": data.get("data_quality"),
        "latest_location": data.get("latest_location"),
        "available": bool(getattr(coordinator, "available", False)),
    }


def _serialize_track_map_runtime(track_map_store: object) -> dict[str, Any]:
    """Return a compact track map diagnostics summary."""
    diagnostics = getattr(track_map_store, "diagnostics", None)
    if not callable(diagnostics):
        return {}
    payload: object = {}
    with suppress(Exception):
        payload = diagnostics()
    if not isinstance(payload, dict):
        return {}
    return payload


def _serialize_jolpica_runtime(client: object) -> dict[str, Any]:
    """Return only safe, documented Jolpica transport counters."""
    diagnostics = getattr(client, "diagnostics", None)
    if not callable(diagnostics):
        return {}

    payload: object = {}
    with suppress(Exception):
        payload = diagnostics()
    if not isinstance(payload, dict):
        return {}

    return {
        key: value
        for key, value in payload.items()
        if key in _JOLPICA_DIAGNOSTIC_KEYS
        and (value is None or isinstance(value, _DIAGNOSTIC_SCALAR_TYPES))
    }


def _safe_diagnostics(source: object) -> dict[str, Any]:
    """Return one component's already-bounded diagnostics mapping."""
    diagnostics = getattr(source, "diagnostics", None)
    if not callable(diagnostics):
        return {}
    with suppress(Exception):
        payload = diagnostics()
        if isinstance(payload, dict):
            return payload
    return {}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,
    entry: F1ConfigEntry,
) -> dict[str, Any]:
    """Return diagnostics for one config entry."""
    runtime_data = getattr(entry, "runtime_data", None)
    entry_runtime = entry_runtime_registry(hass, entry.entry_id)
    runtime_auth_status = entry_runtime.get(AUTH_RUNTIME_STATUS)
    include_auth_transport = is_auth_transport_enabled()
    auth_status = (
        runtime_auth_status
        if include_auth_transport and isinstance(runtime_auth_status, F1TvAuthStatus)
        else evaluate_f1tv_auth_header(entry.data.get(CONF_LIVE_TIMING_AUTH_HEADER, ""))
        if include_auth_transport
        else evaluate_f1tv_auth_header("")
    )
    include_auth_health = is_auth_health_visible(auth_status)
    capabilities = _serialize_signalr_stream_capabilities(
        entry_runtime.get("signalr_stream_capabilities"),
        include_auth=include_auth_transport,
    )
    runtime: dict[str, Any] = {
        "operation_mode": entry_runtime.get(
            "operation_mode", entry_value(entry, CONF_OPERATION_MODE)
        ),
        "signalr_stream_capabilities": capabilities,
    }

    if include_auth_health:
        runtime["auth_configured"] = auth_status.configured
        runtime["f1tv_token"] = auth_status.as_safe_dict()
    if include_auth_transport:
        runtime["auth_enabled"] = bool(capabilities.get("auth_enabled"))
    auth_callback_metrics = hass.data.get(DOMAIN, {}).get(AUTH_CALLBACK_METRICS)
    if isinstance(auth_callback_metrics, dict):
        failure_codes = auth_callback_metrics.get("failure_codes")
        runtime["auth_pairing"] = {
            "failures_total": int(auth_callback_metrics.get("failures_total", 0)),
            "failure_codes": {
                str(code): int(count)
                for code, count in sorted(failure_codes.items())
                if isinstance(count, int)
            }
            if isinstance(failure_codes, dict)
            else {},
        }

    live_bus = entry_runtime.get("live_bus")
    if live_bus is not None:
        runtime["live_timing"] = _serialize_live_timing_runtime(live_bus)

    incident_coordinator = entry_runtime.get("incident_coordinator")
    if incident_coordinator is not None:
        runtime["incident_detection"] = _serialize_incident_runtime(
            incident_coordinator
        )

    track_map_store = entry_runtime.get("track_map_store")
    if track_map_store is not None:
        runtime["track_map"] = _serialize_track_map_runtime(track_map_store)

    jolpica_client = entry_runtime.get("jolpica_client")
    if jolpica_client is not None:
        jolpica_runtime = _serialize_jolpica_runtime(jolpica_client)
        http_cache = entry_runtime.get("http_cache")
        if http_cache is not None:
            with suppress(Exception):
                jolpica_runtime["cache_entries"] = len(http_cache)
        runtime["jolpica"] = jolpica_runtime

    if alpha_archive := alpha_archive_diagnostics(hass):
        runtime["alpha_archive"] = alpha_archive

    persistent_cache = entry_runtime.get("http_persistent_cache")
    cache_diagnostics = getattr(persistent_cache, "diagnostics", None)
    if callable(cache_diagnostics):
        with suppress(Exception):
            runtime["persistent_cache"] = cache_diagnostics()

    if runtime_data is not None:
        runtime["providers"] = runtime_data.providers.registry.diagnostics()
        history_runtime = getattr(runtime_data, "history", None)
        history_service = getattr(history_runtime, "service", None)
        history_diagnostics = _safe_diagnostics(history_service)
        lap_analysis = getattr(history_runtime, "lap_analysis", None)
        if lap_analysis is not None:
            history_diagnostics["live_replay_laps"] = _safe_diagnostics(lap_analysis)
        if history_diagnostics:
            runtime["history"] = history_diagnostics
        analysis_runtime = getattr(runtime_data, "analysis", None)
        if analysis_runtime is not None:
            analysis_diagnostics = _safe_diagnostics(
                getattr(analysis_runtime, "store", None)
            )
            telemetry_diagnostics = _safe_diagnostics(
                getattr(analysis_runtime, "telemetry", None)
            )
            if telemetry_diagnostics:
                analysis_diagnostics["replay_telemetry"] = telemetry_diagnostics
            if analysis_diagnostics:
                runtime["analysis"] = analysis_diagnostics
        replay_runtime = getattr(runtime_data, "replay", None)
        replay_controller = getattr(replay_runtime, "controller", None)
        replay_manager = getattr(replay_controller, "session_manager", None)
        replay_cache = getattr(replay_manager, "cache_diagnostics", None)
        if isinstance(replay_cache, dict):
            runtime["replay_cache"] = replay_cache

    entry_data = dict(entry.data)
    if replay_file := str(entry_data.get(CONF_REPLAY_FILE, "") or "").strip():
        entry_data[CONF_REPLAY_FILE] = Path(replay_file).name
    if not include_auth_transport:
        entry_data.pop(CONF_LIVE_TIMING_AUTH_HEADER, None)

    payload: dict[str, Any] = {
        "entry": {
            "entry_id": entry.entry_id,
            "title": entry.title,
            "data": entry_data,
            "options": dict(entry.options),
        },
        "runtime": runtime,
    }

    return async_redact_data(payload, TO_REDACT)
