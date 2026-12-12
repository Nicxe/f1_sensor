"""Provider-neutral session archive and historical lap analysis."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from contextlib import suppress
from copy import deepcopy
from datetime import UTC, datetime, time, timedelta
import math
import re
from time import monotonic
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from homeassistant.core import HomeAssistant

from .alpha_archive import alpha_results_response, async_get_alpha_archive
from .data_helpers import _published_date, _published_session_start
from .helpers import fetch_json, get_circuit_timezone
from .jolpica import JolpicaError, JolpicaRateLimitError
from .jolpica_pagination import (
    JolpicaPaginationError,
    async_paginate_jolpica,
    lap_leaf_keys,
    race_leaf_keys,
    result_leaf_keys,
    validate_single_page_jolpica,
)
from .models import HistoricalLapTiming, LapRecord, normalize_lap_record
from .providers import ProviderRegistry
from .schedule_laps import scheduled_laps_query_url, validate_session_page

JOLPICA_BASE_URL = "https://api.jolpi.ca/ergast/f1"
JOLPICA_ATTRIBUTION = "Data provided by Jolpica (jolpi.ca)"
_ALPHA_SESSION_CODES = {
    "practice": {"Practice 1": "FP1", "Practice 2": "FP2", "Practice 3": "FP3"},
    "sprint_qualifying": {"Sprint Qualifying": "SQ"},
}
LAP_ANALYSIS_STREAMS = frozenset(
    {"RaceControlMessages", "SessionInfo", "TimingData", "TrackStatus"}
)
DISRUPTED_TRACK_STATUSES = frozenset({"4", "5", "6", "7"})
# The driver fields read by normalize_lap_record. Identity and observed track
# and Race Control context are added by the store for each completed lap.
_LAP_TIMING_FIELDS = frozenset(
    {
        "NumberOfLaps",
        "LapNumber",
        "LastLapTime",
        "LapTime",
        "Sectors",
        "Speeds",
        "IsPitOutLap",
        "is_pit_out_lap",
        "IsPitInLap",
        "is_pit_in_lap",
        "track_status",
        "deleted",
        "Deleted",
        "deletion_reason",
        "DeletedReason",
        "reinstated",
        "Reinstated",
        "inferred",
        "Inferred",
    }
)


def _as_int(value: object) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    with suppress(TypeError, ValueError):
        return int(str(value).strip())
    return None


def _as_float(value: object) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    with suppress(TypeError, ValueError):
        parts = text.split(":")
        seconds = float(parts[-1])
        multiplier = 60.0
        for part in reversed(parts[:-1]):
            seconds += float(part) * multiplier
            multiplier *= 60.0
        return seconds
    return None


def _text(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _mapping(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _sequence(value: object) -> list[Mapping[str, Any]]:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)):
        return []
    return [item for item in value if isinstance(item, Mapping)]


def _parse_utc(value: object) -> datetime | None:
    text = _text(value)
    if text is None:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _session_kind(name: object, session_type: object) -> str:
    text = f"{name or ''} {session_type or ''}".lower()
    if "sprint" in text and any(
        marker in text for marker in ("qualifying", "shootout")
    ):
        return "sprint_qualifying"
    if "practice" in text:
        return "practice"
    if "sprint" in text and not any(
        marker in text for marker in ("qualifying", "shootout")
    ):
        return "sprint"
    if any(marker in text for marker in ("qualifying", "shootout")):
        return "qualifying"
    if "race" in text:
        return "race"
    return "other"


def _combine_date_time(date_value: object, time_value: object) -> str | None:
    if _published_session_start(date_value, time_value) is None:
        return None
    return f"{date_value}T{time_value}"


class HistoryService:
    """Expose a cached historical archive backed only by Jolpica."""

    def __init__(
        self,
        hass: HomeAssistant,
        session: Any,
        *,
        cache: dict[str, tuple[float, Any]],
        inflight: dict[str, Any],
        persisted: dict[str, Any],
        persist_save: Callable[[], None],
        registry: ProviderRegistry,
    ) -> None:
        self._hass = hass
        self._session = session
        self._cache = cache
        self._inflight = inflight
        self._persisted = persisted
        self._persist_save = persist_save
        self._registry = registry
        self._catalog_requests = 0
        self._result_requests = 0
        self._lap_requests = 0

    async def async_get_catalog(
        self,
        year: int,
        *,
        force_refresh: bool = False,
    ) -> dict[str, Any]:
        """Return year -> meeting -> session from the sole history provider."""
        self._catalog_requests += 1
        year = int(year)
        payload = await self._async_fetch_json(
            f"{JOLPICA_BASE_URL}/{year}.json",
            year=year,
            params={"limit": 100, "offset": 0},
            force_refresh=force_refresh,
            validator=lambda data: validate_single_page_jolpica(data, race_leaf_keys),
        )
        return self._normalize_catalog(year, payload)

    async def async_get_session_results(
        self,
        *,
        year: int,
        session_key: int | str,
        round_number: int,
        session_type: str,
        force_refresh: bool = False,
    ) -> dict[str, Any]:
        """Return the classification Jolpica publishes for a session."""
        del session_key
        self._result_requests += 1
        kind = _session_kind(session_type, session_type)
        endpoint = {
            "qualifying": ("qualifying", "QualifyingResults"),
            "sprint": ("sprint", "SprintResults"),
            "race": ("results", "Results"),
        }.get(kind)
        if endpoint is None:
            return self._unsupported_results()

        endpoint_name, source_key = endpoint
        payload = await self._async_fetch_json(
            f"{JOLPICA_BASE_URL}/{year}/{int(round_number)}/{endpoint_name}.json",
            year=year,
            params={"limit": 100, "offset": 0},
            force_refresh=force_refresh,
            validator=lambda data: validate_single_page_jolpica(
                data, lambda value: result_leaf_keys(value, source_key)
            ),
        )
        return self._normalize_results(payload, source_key)

    async def async_get_archive_results(
        self,
        *,
        year: int,
        session_key: int | str,
        round_number: int,
        session_type: str,
        force_refresh: bool = False,
    ) -> dict[str, Any]:
        """Resolve an explicitly selected Archive classification."""
        kind = _session_kind(session_type, session_type)
        if kind not in _ALPHA_SESSION_CODES:
            return await self.async_get_session_results(
                year=year,
                session_key=session_key,
                round_number=round_number,
                session_type=session_type,
                force_refresh=force_refresh,
            )

        self._result_requests += 1

        def unavailable(
            state: str, reason: str, retry_at: float | None = None
        ) -> dict[str, Any]:
            return alpha_results_response(
                year=year,
                round_number=round_number,
                session_key=session_key,
                session_type=session_type,
                state=state,
                reason=reason,
                retry_at=retry_at,
            )

        prefix = f"jolpica:{year}:{round_number}:{kind}:"
        code = (
            _ALPHA_SESSION_CODES[kind].get(session_key.removeprefix(prefix))
            if isinstance(session_key, str)
            and session_key.startswith(prefix)
            and session_type == kind
            else None
        )
        if code is None:
            return unavailable("not_available", "session_unverified")

        try:
            catalog = await self.async_get_catalog(year)
        except JolpicaRateLimitError as err:
            return unavailable(
                "provider_unavailable",
                "rate_limited",
                datetime.now(UTC).timestamp() + max(300, err.retry_after or 0),
            )
        except (JolpicaError, JolpicaPaginationError, ValueError):
            return unavailable(
                "provider_unavailable",
                "catalog_unavailable",
                datetime.now(UTC).timestamp() + 300,
            )

        meetings = [
            meeting
            for meeting in catalog["meetings"]
            if meeting["round"] == round_number
        ]
        if len(meetings) != 1:
            return unavailable("not_available", "session_unverified")
        meeting = meetings[0]
        selected = next(
            (
                session
                for session in meeting["sessions"]
                if session["session_key"] == session_key
            ),
            None,
        )
        if selected and selected["cancelled"]:
            return unavailable("not_available", "session_cancelled")
        if not selected or selected["coverage"]["results"] != "on_demand":
            return unavailable("not_available", "session_unverified")

        start = _parse_utc(selected["start"])
        zone_name = meeting["circuit_timezone"]
        if start is None or zone_name is None:
            return unavailable("not_available", "session_unverified")
        try:
            zone = ZoneInfo(zone_name)
        except ZoneInfoNotFoundError:
            return unavailable("not_available", "session_unverified")
        session_date = start.astimezone(zone).date()
        eligible_at = datetime.combine(
            session_date + timedelta(days=1), time.min, tzinfo=zone
        ).astimezone(UTC)
        if datetime.now(UTC) < eligible_at:
            return unavailable(
                "not_yet_available", "session_not_eligible", eligible_at.timestamp()
            )

        engine = await async_get_alpha_archive(self._hass)
        return await engine.async_get_results(
            year=year,
            round_number=round_number,
            session_key=session_key,
            session_type=session_type,
            code=code,
            session_date=session_date,
            round_id=self._get_cached_alpha_round_id(year, meeting),
        )

    def _get_cached_alpha_round_id(
        self, year: int, meeting: Mapping[str, Any]
    ) -> str | None:
        """Reuse a fresh race or sprint schedule entry with the same round and start."""
        ids = set()
        now = monotonic()
        for kind, code in (("race", "R"), ("sprint", "SR")):
            anchor = next(
                (session for session in meeting["sessions"] if session["kind"] == kind),
                None,
            )
            if (
                not anchor
                or anchor["cancelled"]
                or not (start := _parse_utc(anchor["start"]))
            ):
                continue
            expires, payload = self._cache.get(
                scheduled_laps_query_url(year, code), (0, None)
            )
            if expires <= now:
                continue
            try:
                validate_session_page(payload)
            except ValueError:
                continue
            for record in _sequence(payload["data"]):
                round_data = _mapping(record.get("round"))
                round_id = round_data.get("id")
                if (
                    record.get("type") == code
                    and not record.get("is_cancelled")
                    and not record.get("missing_time_data")
                    and not round_data.get("is_cancelled")
                    and _as_int(round_data.get("number")) == meeting["round"]
                    and _parse_utc(record.get("timestamp")) == start
                    and isinstance(round_id, str)
                    and re.fullmatch(r"round_[A-Za-z0-9]{1,64}", round_id)
                ):
                    ids.add(round_id)
        return ids.pop() if len(ids) == 1 else None

    async def async_get_laps(
        self,
        *,
        year: int,
        round_number: int,
        session_type: str,
        force_refresh: bool = False,
    ) -> dict[str, Any]:
        """Return complete race-lap timing rows with explicit data limitations."""
        self._lap_requests += 1
        kind = _session_kind(session_type, session_type)
        if kind != "race":
            return self._unsupported_laps(kind)

        ttl = self._ttl_for_year(year)

        async def _fetch_page(
            limit: int,
            offset: int,
            ttl_seconds: int,
            refresh_page: bool,
            validator: Callable[[dict[str, Any]], None],
        ) -> dict[str, Any]:
            return await self._async_fetch_json(
                f"{JOLPICA_BASE_URL}/{year}/{int(round_number)}/laps.json",
                year=year,
                params={"limit": limit, "offset": offset},
                force_refresh=force_refresh or refresh_page,
                validator=validator,
                ttl_seconds=ttl_seconds,
            )

        paginated = await async_paginate_jolpica(
            _fetch_page,
            lap_leaf_keys,
            ttl_stable=ttl,
            ttl_recent=ttl,
            ttl_latest=ttl,
            ttl_probe=ttl,
        )
        timings: dict[tuple[int, str], HistoricalLapTiming] = {}
        for page in paginated.pages:
            race_table = _mapping(_mapping(page.payload).get("MRData")).get("RaceTable")
            for race in _sequence(_mapping(race_table).get("Races")):
                for lap in _sequence(race.get("Laps")):
                    lap_number = _as_int(lap.get("number"))
                    if lap_number is None:
                        continue
                    for timing in _sequence(lap.get("Timings")):
                        driver_id = _text(timing.get("driverId"))
                        if driver_id is None:
                            continue
                        timings[(lap_number, driver_id)] = HistoricalLapTiming(
                            provider="jolpica",
                            driver_id=driver_id,
                            lap_number=lap_number,
                            position=_as_int(timing.get("position")),
                            lap_duration=_as_float(timing.get("time")),
                        )

        ordered = sorted(
            timings.values(),
            key=lambda item: (item.lap_number, item.position or 10_000, item.driver_id),
        )
        lap_numbers = [item.lap_number for item in ordered]
        self._registry.normalize(
            "jolpica",
            "historical_laps",
            {"year": year, "round": round_number, "count": len(ordered)},
            final=True,
            coverage_reason="race_lap_timing_only",
        )
        return {
            "year": int(year),
            "round": int(round_number),
            "session_type": session_type,
            "laps": [item.as_dict() for item in ordered],
            "lap_summary": {
                "total": len(ordered),
                "timed": sum(item.lap_duration is not None for item in ordered),
                "drivers": len({item.driver_id for item in ordered}),
                "first_lap": min(lap_numbers, default=None),
                "last_lap": max(lap_numbers, default=None),
            },
            "coverage": self._lap_coverage(
                lap_times="available" if ordered else "no_data",
                positions=(
                    "available"
                    if any(item.position is not None for item in ordered)
                    else "no_data"
                ),
                final=True,
            ),
            "attribution": JOLPICA_ATTRIBUTION,
        }

    def _normalize_catalog(self, year: int, payload: Any) -> dict[str, Any]:
        race_table = _mapping(_mapping(payload).get("MRData")).get("RaceTable")
        races = _sequence(_mapping(race_table).get("Races"))
        round_counts = Counter(_as_int(race.get("round")) for race in races)
        meetings: list[dict[str, Any]] = []
        for race in races:
            published_round = _as_int(race.get("round"))
            round_number = published_round or len(meetings) + 1
            circuit = _mapping(race.get("Circuit"))
            location = _mapping(circuit.get("Location"))
            circuit_timezone = get_circuit_timezone(circuit.get("circuitId"))
            authoritative_round = (
                published_round is not None
                and 1 <= published_round <= 99
                and round_counts[published_round] == 1
                and _as_int(race.get("season")) == year
                and _as_int(_mapping(race_table).get("season", year)) == year
            )
            round_cancelled = any(
                race.get(key) is True for key in ("cancelled", "is_cancelled")
            )
            session_specs = (
                ("FirstPractice", "Practice 1", "practice"),
                ("SecondPractice", "Practice 2", "practice"),
                ("ThirdPractice", "Practice 3", "practice"),
                (
                    "SprintQualifying",
                    "Sprint Qualifying",
                    "sprint_qualifying",
                ),
                ("Sprint", "Sprint", "sprint"),
                ("Qualifying", "Qualifying", "qualifying"),
            )
            sessions: list[dict[str, Any]] = []
            for key, name, kind in session_specs:
                value = _mapping(race.get(key))
                if key == "SprintQualifying" and not value:
                    value = _mapping(race.get("SprintShootout"))
                if not value:
                    continue
                session = self._jolpica_session(
                    year,
                    round_number,
                    name,
                    kind,
                    value.get("date"),
                    value.get("time"),
                )
                if kind in _ALPHA_SESSION_CODES:
                    session["cancelled"] = round_cancelled or any(
                        value.get(flag) is True
                        for flag in ("cancelled", "is_cancelled")
                    )
                    if (
                        authoritative_round
                        and circuit_timezone
                        and session["start"]
                        and not session["cancelled"]
                    ):
                        session["coverage"]["results"] = "on_demand"
                        session["final"] = False
                sessions.append(session)
            sessions.append(
                self._jolpica_session(
                    year,
                    round_number,
                    "Race",
                    "race",
                    race.get("date"),
                    race.get("time"),
                )
            )
            sessions.sort(key=lambda item: (item["date"] or "", item["start"] or ""))
            meetings.append(
                {
                    "meeting_key": f"jolpica:{year}:{round_number}",
                    "round": round_number,
                    "name": _text(race.get("raceName")) or f"Round {round_number}",
                    "circuit": _text(circuit.get("circuitName")),
                    "country": _text(location.get("country")),
                    "location": _text(location.get("locality")),
                    "circuit_timezone": circuit_timezone,
                    "sessions": sessions,
                }
            )
        self._registry.normalize(
            "jolpica",
            "session_catalog",
            payload,
            final=year < datetime.now(UTC).year,
            coverage_reason="jolpica_only",
        )
        return {
            "year": year,
            "meetings": meetings,
            "coverage": {
                "provider": "jolpica",
                "historical_source": "jolpica_only",
                "results": "session_dependent",
                "lap_times": "race_only",
                "speed_traps": "not_available_from_jolpica",
                "minisectors": "not_available_from_jolpica",
                "final": year < datetime.now(UTC).year,
            },
            "attribution": JOLPICA_ATTRIBUTION,
        }

    @staticmethod
    def _jolpica_session(
        year: int,
        round_number: int,
        name: str,
        kind: str,
        date_value: object,
        time_value: object,
    ) -> dict[str, Any]:
        start = _combine_date_time(date_value, time_value)
        date = _published_date(date_value)
        results_coverage = (
            "available"
            if kind in {"qualifying", "sprint", "race"}
            else "not_available_from_jolpica"
        )
        return {
            "session_key": f"jolpica:{year}:{round_number}:{kind}:{name}",
            "canonical_session_id": f"{year}:{round_number}:{kind}:{name}",
            "name": name,
            "kind": kind,
            "date": date,
            "start": start,
            "start_precision": "datetime" if start else "date" if date else "unknown",
            "end": None,
            "cancelled": False,
            "provider": "jolpica",
            "final": bool((parsed := _parse_utc(start)) and parsed < datetime.now(UTC)),
            "coverage": {
                "results": results_coverage,
                "lap_times": "available"
                if kind == "race"
                else "not_available_for_session",
                "speed_traps": "not_available_from_jolpica",
                "minisectors": "not_available_from_jolpica",
            },
        }

    def _normalize_results(self, payload: Any, source_key: str) -> dict[str, Any]:
        race_table = _mapping(_mapping(payload).get("MRData")).get("RaceTable")
        race = next(iter(_sequence(_mapping(race_table).get("Races"))), {})
        normalized: list[dict[str, Any]] = []
        for item in _sequence(_mapping(race).get(source_key)):
            driver = _mapping(item.get("Driver"))
            constructor = _mapping(item.get("Constructor"))
            fastest_lap = (
                _mapping(item.get("FastestLap")) if source_key == "Results" else {}
            )
            status_text = (_text(item.get("status")) or "classified").lower()
            status = (
                "disqualified"
                if "disqual" in status_text
                else "did_not_start"
                if "not start" in status_text
                else "did_not_finish"
                if status_text not in {"finished", "classified"}
                and not status_text.startswith("+")
                else "classified"
            )
            normalized.append(
                {
                    "driver_id": _text(driver.get("driverId")),
                    "driver_number": _as_int(item.get("number")),
                    "driver_name": " ".join(
                        part
                        for part in (
                            _text(driver.get("givenName")),
                            _text(driver.get("familyName")),
                        )
                        if part
                    )
                    or None,
                    "driver_acronym": _text(driver.get("code")),
                    "constructor_id": _text(constructor.get("constructorId")),
                    "constructor_name": _text(constructor.get("name")),
                    "position": _as_int(item.get("position")),
                    "grid": _as_int(item.get("grid")),
                    "points": _as_float(item.get("points")),
                    "status": status,
                    "status_detail": _text(item.get("status")),
                    "laps": _as_int(item.get("laps")),
                    "duration": _mapping(item.get("Time")).get("time"),
                    "gap_to_leader": _mapping(item.get("Time")).get("time"),
                    "q1": item.get("Q1"),
                    "q2": item.get("Q2"),
                    "q3": item.get("Q3"),
                    "fastest_lap_time": _text(
                        _mapping(fastest_lap.get("Time")).get("time")
                    ),
                    "fastest_lap_number": _as_int(fastest_lap.get("lap")),
                    "fastest_lap_rank": _as_int(fastest_lap.get("rank")),
                }
            )
        self._registry.normalize(
            "jolpica",
            "session_results",
            payload,
            final=True,
            coverage_reason="jolpica_only",
        )
        return {
            "results": normalized,
            "coverage": {
                "provider": "jolpica",
                "historical_source": "jolpica_only",
                "results": "available" if normalized else "no_data",
                "final": True,
            },
            "attribution": JOLPICA_ATTRIBUTION,
        }

    @staticmethod
    def _unsupported_results() -> dict[str, Any]:
        return {
            "results": [],
            "coverage": {
                "provider": "jolpica",
                "historical_source": "jolpica_only",
                "results": "not_available",
                "reason": "session_results_not_available_from_jolpica",
                "final": True,
            },
            "attribution": JOLPICA_ATTRIBUTION,
        }

    @classmethod
    def _unsupported_laps(cls, kind: str) -> dict[str, Any]:
        return {
            "session_type": kind,
            "laps": [],
            "lap_summary": {
                "total": 0,
                "timed": 0,
                "drivers": 0,
                "first_lap": None,
                "last_lap": None,
            },
            "coverage": cls._lap_coverage(
                lap_times="not_available_for_session",
                positions="not_available_for_session",
                final=True,
            ),
            "attribution": JOLPICA_ATTRIBUTION,
        }

    @staticmethod
    def _lap_coverage(*, lap_times: str, positions: str, final: bool) -> dict[str, Any]:
        return {
            "provider": "jolpica",
            "lap_times": lap_times,
            "positions": positions,
            "speed_traps": "not_available_from_jolpica",
            "sectors": "not_available_from_jolpica",
            "minisectors": "not_available_from_jolpica",
            "lap_quality": "timing_only",
            "final": final,
        }

    async def _async_fetch_json(
        self,
        url: str,
        *,
        year: int,
        params: dict[str, Any],
        force_refresh: bool,
        validator: Callable[[dict[str, Any]], None],
        ttl_seconds: int | None = None,
    ) -> dict[str, Any]:
        payload = await fetch_json(
            self._hass,
            self._session,
            url,
            params=params,
            ttl_seconds=ttl_seconds or self._ttl_for_year(year),
            cache=self._cache,
            inflight=self._inflight,
            persist_map=self._persisted,
            persist_save=self._persist_save,
            force_refresh=force_refresh,
            validator=validator,
        )
        if not isinstance(payload, dict):
            raise ValueError("Jolpica historical response must be an object")
        return payload

    @staticmethod
    def _ttl_for_year(year: int) -> int:
        return 6 * 3600 if year >= datetime.now(UTC).year else 30 * 24 * 3600

    def diagnostics(self) -> dict[str, Any]:
        """Return compact provider coverage and request counters."""
        return {
            "provider": "jolpica",
            "catalog_requests": self._catalog_requests,
            "result_requests": self._result_requests,
            "lap_requests": self._lap_requests,
        }


_DELETED_LAP_RE = re.compile(
    r"CAR\s+(?P<driver>\d{1,2}).*?TIME\s+(?P<time>\d+:\d{2}\.\d{3})\s+DELETED(?:\s*-\s*(?P<reason>.*))?",
    re.IGNORECASE,
)
_REINSTATED_LAP_RE = re.compile(
    r"CAR\s+(?P<driver>\d{1,2}).*?TIME\s+(?P<time>\d+:\d{2}\.\d{3}).*?REINSTATED",
    re.IGNORECASE,
)


def merge_analysis_session_info(
    previous: Mapping[str, Any], delta: Mapping[str, Any]
) -> tuple[dict[str, Any], bool]:
    """Merge sparse analysis metadata, resetting only on a known identity change."""

    def identity(info):
        meeting = _mapping(info.get("Meeting"))
        return (
            _text(meeting.get("Key") or meeting.get("Id")),
            _text(info.get("Key") or info.get("SessionKey")),
            _text(info.get("Path")),
            _text(info.get("Name")),
        )

    before, incoming = identity(previous), identity(delta)
    changed = any(
        old and new and old != new
        for old, new in zip(before[:2], incoming[:2], strict=True)
    )
    if not before[1] and not incoming[1]:
        changed |= bool(before[2] and incoming[2] and before[2] != incoming[2])
        if not before[2] and not incoming[2]:
            changed |= bool(before[3] and incoming[3] and before[3] != incoming[3])
    merged = {} if changed else deepcopy(dict(previous))
    for field in ("Name", "Type", "SessionType", "Path", "SessionStatus"):
        if (value := _text(delta.get(field))) is not None:
            merged[field] = value
    if incoming[1]:
        merged["Key"] = incoming[1]
    meeting = {**_mapping(merged.get("Meeting")), **_mapping(delta.get("Meeting"))}
    if incoming[0]:
        meeting["Key"] = incoming[0]
    if meeting:
        merged["Meeting"] = meeting
    return merged, bool(changed)


class LapAnalysisStore:
    """Accumulate the same lap contract from live or replay TimingData."""

    def __init__(
        self,
        bus: Any,
        *,
        source_provider: Callable[[], str],
        session_type: Callable[[], str | None] | None = None,
        max_laps: int = 500,
    ) -> None:
        self._bus = bus
        self._source_provider = source_provider
        self._session_type = session_type or (lambda: None)
        self._max_laps = max(20, int(max_laps))
        self._driver_state: dict[str, dict[str, Any]] = {}
        self._laps: dict[tuple[int, int], LapRecord] = {}
        self._order: list[tuple[int, int]] = []
        self._track_status: str | None = None
        self._race_control_observed = False
        self._unresolved_lap_controls = 0
        self._unresolved_lap_control_signatures: dict[int, None] = {}
        self._previous_track_status: str | None = None
        self._post_disruption_baselines: dict[int, int | None] = {}
        self._post_disruption_laps: dict[int, int] = {}
        self._lap_track_context: dict[
            tuple[int, int], tuple[str | None, str | None]
        ] = {}
        self._active_session_id: str | None = None
        self._active_session_type: str | None = None
        self._session_info: dict[str, Any] = {}
        self._unsubs: list[Callable[[], None]] = []
        self._updates = 0
        self._attach()

    def _attach(self) -> None:
        for stream, callback in (
            ("SessionInfo", self._on_session_info),
            ("TimingData", self._on_timing_data),
            ("TrackStatus", self._on_track_status),
            ("RaceControlMessages", self._on_race_control),
        ):
            with suppress(Exception):
                self._unsubs.append(self._bus.subscribe(stream, callback))

    def _on_session_info(self, payload: Any) -> None:
        if not isinstance(payload, Mapping):
            return
        payload, changed = merge_analysis_session_info(self._session_info, payload)
        if changed:
            self._reset_session()
        self._session_info = payload
        meeting = _mapping(payload.get("Meeting"))
        session_id_parts = (
            _text(meeting.get("Key") or meeting.get("Id")),
            _text(
                payload.get("Key") or payload.get("SessionKey") or payload.get("Path")
            ),
            _text(payload.get("Name")),
        )
        session_id = ":".join(part for part in session_id_parts if part)
        if session_id:
            self._active_session_id = session_id
        self._active_session_type = _text(
            payload.get("Type") or payload.get("SessionType") or payload.get("Name")
        )

    def _reset_session(self) -> None:
        self._driver_state.clear()
        self._laps.clear()
        self._order.clear()
        self._track_status = None
        self._race_control_observed = False
        self._unresolved_lap_controls = 0
        self._unresolved_lap_control_signatures.clear()
        self._previous_track_status = None
        self._post_disruption_baselines.clear()
        self._post_disruption_laps.clear()
        self._lap_track_context.clear()

    def reset_session(self) -> None:
        """Reset replay lap state when the same session starts again."""
        self._reset_session()

    def reset_for_replay(self) -> None:
        """Reset all accumulated state before replay playback is rebuilt."""
        self._reset_session()
        self._active_session_id = None
        self._active_session_type = None
        self._session_info = {}

    def _effective_session_type(self) -> str | None:
        return self._active_session_type or self._session_type()

    def _on_track_status(self, payload: Any) -> None:
        if not isinstance(payload, Mapping):
            return
        status = _text(payload.get("Status") or payload.get("status"))
        if status is None or status == self._track_status:
            return
        previous = self._track_status
        self._previous_track_status = previous
        self._track_status = status
        self._post_disruption_baselines.clear()
        self._post_disruption_laps.clear()
        if (
            previous in DISRUPTED_TRACK_STATUSES
            and status not in DISRUPTED_TRACK_STATUSES
        ):
            self._post_disruption_baselines = {
                driver: _as_int(state.get("NumberOfLaps"))
                for driver_key, state in self._driver_state.items()
                if (driver := _as_int(driver_key)) is not None
            }

    def _previous_status_for_lap(self, driver: int, lap_number: int) -> str | None:
        if (
            self._previous_track_status not in DISRUPTED_TRACK_STATUSES
            or self._track_status in DISRUPTED_TRACK_STATUSES
        ):
            return None
        first_post_disruption_lap = self._post_disruption_laps.get(driver)
        if first_post_disruption_lap is None:
            baseline = self._post_disruption_baselines.get(driver)
            if baseline is not None and lap_number <= baseline:
                return None
            first_post_disruption_lap = lap_number
            self._post_disruption_laps[driver] = lap_number
        if lap_number == first_post_disruption_lap:
            return self._previous_track_status
        return None

    def _on_timing_data(self, payload: Any) -> None:
        if not isinstance(payload, Mapping):
            return
        lines = payload.get("Lines")
        if not isinstance(lines, Mapping):
            return
        for driver_key, delta in lines.items():
            if not isinstance(delta, Mapping):
                continue
            driver = _as_int(driver_key)
            if driver is None:
                continue
            state = self._driver_state.setdefault(str(driver), {})
            self._deep_merge(state, delta)
            lap_number = _as_int(state.get("NumberOfLaps"))
            lap_time = state.get("LastLapTime")
            if lap_number is None or lap_number <= 0 or lap_time is None:
                continue
            key = (driver, lap_number)
            if key not in self._lap_track_context:
                self._lap_track_context[key] = (
                    self._track_status,
                    self._previous_status_for_lap(driver, lap_number),
                )
            track_status, previous_track_status = self._lap_track_context[key]
            current_lap = self._laps.get(key)
            provider = self._source_provider()
            normalized_payload = {
                field: state[field] for field in _LAP_TIMING_FIELDS if field in state
            }
            normalized_payload["RacingNumber"] = str(driver)
            normalized_payload["TrackStatus"] = track_status
            normalized_payload["RaceControlObserved"] = (
                current_lap.quality.race_control_observed
                if current_lap is not None
                else self._race_control_observed
            )
            if current_lap is not None:
                # A timing revision can improve the recorded time without
                # undoing the explicit legal status of this particular lap.
                for field in ("deleted", "deletion_reason", "reinstated"):
                    if field in current_lap.source_payload:
                        normalized_payload[field] = current_lap.source_payload[field]
                if (
                    provider == current_lap.provider
                    and _LAP_TIMING_FIELDS.isdisjoint(delta)
                    and normalized_payload == current_lap.source_payload
                ):
                    continue
            lap = normalize_lap_record(
                deepcopy(normalized_payload),
                provider=provider,
                session_type=self._effective_session_type(),
                previous_track_status=previous_track_status,
            )
            supplied_time = delta.get("LastLapTime")
            if isinstance(supplied_time, Mapping):
                supplied_time = supplied_time.get("Value")
            time_revision = (
                current_lap is not None
                and supplied_time not in (None, "")
                and lap.lap_duration != current_lap.lap_duration
            )
            # A source correction can reduce timing consistency until its sectors
            # arrive. Completeness must not keep the superseded eligible time.
            if (
                current_lap is not None
                and not time_revision
                and not self._prefer_lap_candidate(current_lap, lap)
            ):
                continue
            if current_lap == lap:
                continue
            if key not in self._laps:
                self._order.append(key)
            self._laps[key] = lap
            self._updates += 1
            self._prune()

    @staticmethod
    def _prefer_lap_candidate(current: LapRecord, candidate: LapRecord) -> bool:
        """Keep the most complete revision when the next lap clears sectors."""
        if current.quality.deleted is not candidate.quality.deleted:
            return candidate.quality.deleted is True

        def _completeness(lap: LapRecord) -> tuple[int, int, int, float, int]:
            return (
                sum(value is not None for value in lap.sector_durations),
                sum(value is not None for value in lap.speed_traps.as_dict().values()),
                len(lap.minisectors),
                lap.quality.confidence,
                -len(lap.quality.reasons),
            )

        return _completeness(candidate) >= _completeness(current)

    def _on_race_control(self, payload: Any) -> None:
        if not isinstance(payload, Mapping):
            return
        self._race_control_observed = True
        messages = payload.get("Messages")
        if isinstance(messages, Mapping):
            items = [item for item in messages.values() if isinstance(item, Mapping)]
        elif isinstance(messages, Sequence) and not isinstance(messages, (str, bytes)):
            items = [item for item in messages if isinstance(item, Mapping)]
        else:
            items = [payload]
        for item in items:
            message = _text(item.get("Message") or item.get("message"))
            if message is None:
                continue
            reinstated = _REINSTATED_LAP_RE.search(message)
            deleted = _DELETED_LAP_RE.search(message)
            match = reinstated or deleted
            if match is None:
                continue
            driver = int(match.group("driver"))
            duration = self._duration_seconds(match.group("time"))
            # The general message Lap field can describe the leader's current
            # lap. Only an explicit lap number in the deletion text identifies
            # this driver's affected lap.
            lap_match = re.search(r"\bLAP\s+(\d+)\b", message, re.IGNORECASE)
            lap_number = int(lap_match.group(1)) if lap_match else None
            target = self._matching_lap(driver, duration, lap_number)
            if target is None:
                signature = hash(
                    (
                        message,
                        _text(item.get("Utc") or item.get("Timestamp")),
                        _text(item.get("Id") or item.get("id")),
                    )
                )
                if signature not in self._unresolved_lap_control_signatures:
                    self._unresolved_lap_controls += 1
                    self._unresolved_lap_control_signatures[signature] = None
                    if len(self._unresolved_lap_control_signatures) > self._max_laps:
                        self._unresolved_lap_control_signatures.pop(
                            next(iter(self._unresolved_lap_control_signatures))
                        )
                continue
            source = dict(target.source_payload)
            source["RaceControlObserved"] = True
            if reinstated is not None:
                source["reinstated"] = True
                source["deleted"] = False
                source.pop("deletion_reason", None)
            else:
                source.pop("reinstated", None)
                source.pop("Reinstated", None)
                source["deleted"] = True
                source["deletion_reason"] = deleted.group("reason") or "Lap deleted"
            key = (driver, target.lap_number or 0)
            track_status, previous_track_status = self._lap_track_context.get(
                key, (source.get("TrackStatus"), None)
            )
            source["TrackStatus"] = track_status
            updated = normalize_lap_record(
                source,
                provider=target.provider,
                session_type=self._effective_session_type(),
                previous_track_status=previous_track_status,
            )
            if updated != target:
                self._laps[key] = updated
                self._updates += 1

    @staticmethod
    def _duration_seconds(value: str) -> float | None:
        minutes, _, seconds = value.partition(":")
        with suppress(ValueError):
            return int(minutes) * 60 + float(seconds)
        return None

    def _matching_lap(
        self, driver: int, duration: float | None, lap_number: int | None = None
    ) -> LapRecord | None:
        if duration is None or not math.isfinite(duration) or duration <= 0:
            return None
        duration_ms = round(duration * 1000)
        candidates = [
            lap
            for (lap_driver, _), lap in self._laps.items()
            if lap_driver == driver
            and (lap_number is None or lap.lap_number == lap_number)
            and lap.lap_duration is not None
            and math.isfinite(lap.lap_duration)
            and round(lap.lap_duration * 1000) == duration_ms
        ]
        return candidates[0] if len(candidates) == 1 else None

    @classmethod
    def _deep_merge(cls, target: dict[str, Any], delta: Mapping[str, Any]) -> None:
        for key, value in delta.items():
            current = target.get(str(key))
            if isinstance(current, dict) and isinstance(value, Mapping):
                cls._deep_merge(current, value)
            else:
                target[str(key)] = deepcopy(value)

    def _prune(self) -> None:
        while len(self._order) > self._max_laps:
            key = self._order.pop(0)
            self._laps.pop(key, None)
            self._lap_track_context.pop(key, None)

    def get_lap(self, driver: int, lap_number: int) -> dict[str, Any] | None:
        """Return one normalized lap without materializing the full lap store."""
        lap = self._laps.get((driver, lap_number))
        return lap.as_dict() if lap is not None else None

    def snapshot(self) -> dict[str, Any]:
        """Return bounded live/replay lap analytics for a WebSocket consumer."""
        laps = [self._laps[key] for key in self._order if key in self._laps]
        bests: dict[str, float | None] = {
            "i1": None,
            "i2": None,
            "finish": None,
            "straight": None,
        }
        for lap in laps:
            for name, value in lap.speed_traps.as_dict().items():
                if value is not None and (bests[name] is None or value > bests[name]):
                    bests[name] = value
        return {
            "provider": self._source_provider(),
            "session_id": self._active_session_id,
            "laps": [lap.as_dict() for lap in laps],
            "speed_traps": {"session_best": bests},
            "lap_quality": {
                "total": len(laps),
                "clean": sum(lap.quality.clean for lap in laps),
                "deleted": sum(lap.quality.deleted is True for lap in laps),
                "inferred": sum(lap.quality.inferred for lap in laps),
            },
            "coverage": {
                "speed_traps": "available"
                if any(value is not None for value in bests.values())
                else "no_data",
                "minisectors": "available"
                if any(lap.minisectors for lap in laps)
                else "no_data",
            },
        }

    def diagnostics(self) -> dict[str, Any]:
        """Return safe counts without lap payloads."""
        return {
            "provider": self._source_provider(),
            "session_id": self._active_session_id,
            "laps": len(self._laps),
            "drivers": len({driver for driver, _ in self._laps}),
            "updates": self._updates,
            "max_laps": self._max_laps,
            "unresolved_lap_controls": self._unresolved_lap_controls,
        }

    async def async_close(self) -> None:
        """Detach live/replay stream listeners."""
        for unsub in self._unsubs:
            with suppress(Exception):
                unsub()
        self._unsubs.clear()
