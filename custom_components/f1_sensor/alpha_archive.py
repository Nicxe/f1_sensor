"""On-demand Jolpica alpha classifications with a shared archive cache."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime
import math
import re
import time
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import Event, HomeAssistant

from .const import DOMAIN
from .helpers import PersistentCache
from .jolpica import (
    JOLPICA_CLIENT_KEY,
    JOLPICA_ORIGIN,
    JolpicaError,
    JolpicaRateLimitError,
    JolpicaRouteNotFoundError,
    is_matching_archive_url,
)

_ARCHIVE_KEY = "__jolpica_alpha_archive__"
_BASE_URL = f"{JOLPICA_ORIGIN}/f1/alpha"
_CODES = {"FP1", "FP2", "FP3", "SQ"}
_SQ_PARTS = ("SQ1", "SQ2", "SQ3")
_ROUND_ID = re.compile(r"round_[A-Za-z0-9]{1,64}")
_SOURCE_ID = re.compile(r"[A-Za-z0-9_-]{1,80}")
_HOUR = 3600
_DAY = 24 * _HOUR
_ERROR_RETRY = 5 * 60
_STALE_TTL = 90 * _DAY
_MAX_ENTRIES = 128
_MAX_BYTES = 2 * 1024 * 1024
_MAX_ROWS = 64


def _iso_timestamp(stamp: float | None) -> str | None:
    if stamp is None:
        return None
    # Keep the delay in the cache if an extreme Retry-After cannot be formatted.
    try:
        return datetime.fromtimestamp(stamp, UTC).isoformat()
    except (OverflowError, OSError, ValueError):
        return None


def alpha_results_response(
    *,
    year: int,
    round_number: int,
    session_key: str,
    session_type: str,
    state: str,
    results: list[dict[str, Any]] | None = None,
    reason: str | None = None,
    stale: bool = False,
    fetched_at: float | None = None,
    retry_at: float | None = None,
) -> dict[str, Any]:
    """Return the archive result contract for one exact alpha session."""
    coverage = {
        "provider": "jolpica",
        "source": "jolpica_alpha",
        "results": state,
        "stale": stale,
    }
    if reason is not None:
        coverage["reason"] = reason
    return {
        "year": year,
        "round": round_number,
        "session_key": session_key,
        "session_type": session_type,
        "results": [row.copy() for row in results] if results else [],
        "fetched_at": _iso_timestamp(fetched_at),
        "retry_at": _iso_timestamp(retry_at),
        "coverage": coverage,
        "attribution": "Data provided by Jolpica (jolpi.ca)",
    }


class _InvalidAlphaResponse(ValueError):
    """The provider response cannot safely identify or classify the session."""


@dataclass(frozen=True, slots=True)
class _Lookup:
    year: int
    round: int
    code: str
    date: date

    @property
    def key(self) -> str:
        return f"results:{self.year}:{self.round}:{self.code}:{self.date.isoformat()}"


def _object(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise _InvalidAlphaResponse("Expected an object")
    return value


def _items(value: Any, limit: int) -> list[Any]:
    if not isinstance(value, list) or len(value) > limit:
        raise _InvalidAlphaResponse("Expected a bounded list")
    return value


def _alpha_data(payload: Any) -> dict[str, Any]:
    envelope = _object(payload)
    if not isinstance(_object(envelope.get("metadata")).get("timestamp"), str):
        raise _InvalidAlphaResponse("Missing alpha response metadata")
    return _object(envelope.get("data"))


def _identifier(value: Any, pattern: re.Pattern[str] = _SOURCE_ID) -> str:
    if not isinstance(value, str) or pattern.fullmatch(value) is None:
        raise _InvalidAlphaResponse("Invalid provider identifier")
    return value


def _result_url(round_id: str, code: str) -> str:
    return f"{_BASE_URL}/results/{round_id}/{code}/"


def _text(value: Any, limit: int = 120) -> str | None:
    return value.strip()[:limit] or None if isinstance(value, str) else None


def _integer(value: Any, minimum: int, maximum: int) -> int | None:
    if type(value) is int and minimum <= value <= maximum:
        return value
    return None


def _is_cancelled(data: dict[str, Any]) -> bool:
    cancelled = data.get("is_cancelled", False)
    if not isinstance(cancelled, bool):
        raise _InvalidAlphaResponse("Invalid cancellation flag")
    return cancelled


def _local_date(data: dict[str, Any]) -> str | None:
    value = data.get("local_timestamp")
    if value is None:
        stamp = data.get("timestamp")
        zone_name = data.get("timezone")
        if not isinstance(stamp, str) or not isinstance(zone_name, str):
            return None
        try:
            start = datetime.fromisoformat(stamp)
            return (
                start.astimezone(ZoneInfo(zone_name)).date().isoformat()
                if start.tzinfo is not None
                else None
            )
        except (ValueError, ZoneInfoNotFoundError) as err:
            raise _InvalidAlphaResponse("Invalid provider session timestamp") from err
    if not isinstance(value, str):
        raise _InvalidAlphaResponse("Invalid local session timestamp")
    try:
        return date.fromisoformat(value[:10]).isoformat()
    except ValueError as err:
        raise _InvalidAlphaResponse("Invalid local session date") from err


def _session_cancelled(data: dict[str, Any], code: str) -> bool:
    components = [
        _object(item) for item in _items(data.get("sessions"), len(_SQ_PARTS))
    ]
    expected_types = set(_SQ_PARTS) if code == "SQ" else {code}
    if not components:
        raise _InvalidAlphaResponse("Missing session components")
    types = {
        part.get("type") for part in components if isinstance(part.get("type"), str)
    }
    if len(components) != len(types) or not types <= expected_types:
        raise _InvalidAlphaResponse("Unexpected session components")
    if len({_identifier(part.get("id")) for part in components}) != len(components):
        raise _InvalidAlphaResponse("Ambiguous session component identity")
    return {_is_cancelled(part) for part in components} == {True}


def _normalize_schedule(payload: Any, year: int) -> dict[str, Any]:
    data = _alpha_data(payload)
    if type(data.get("year")) is not int or data["year"] != year:
        raise _InvalidAlphaResponse("The alpha schedule has a different season")
    rounds: dict[str, Any] = {}
    round_ids: set[str] = set()
    for item in _items(data.get("events"), 100):
        event = _object(item)
        info = _object(event.get("round"))
        cancelled = _is_cancelled(info)
        number = info.get("number")
        if number is None:
            continue
        if _integer(number, 1, 99) is None:
            raise _InvalidAlphaResponse("Invalid round number in the alpha schedule")
        round_id = _identifier(info.get("id"), _ROUND_ID)
        if str(number) in rounds or round_id in round_ids:
            raise _InvalidAlphaResponse("Ambiguous round in the alpha schedule")
        round_ids.add(round_id)
        sessions: dict[str, Any] = {}
        for item_session in _items(event.get("schedule"), 32):
            session = _object(item_session)
            code = session.get("code")
            if not isinstance(code, str):
                raise _InvalidAlphaResponse("Invalid code in the alpha schedule")
            if code not in _CODES:
                continue
            if code in sessions or not is_matching_archive_url(
                _result_url(round_id, code), session.get("results_url")
            ):
                raise _InvalidAlphaResponse("Unverified alpha result route")
            sessions[code] = {
                "date": _local_date(session),
                "cancelled": _session_cancelled(session, code),
            }
        rounds[str(number)] = {
            "id": round_id,
            "cancelled": cancelled,
            "sessions": sessions,
        }
    return rounds


def _normalize_rows(data: dict[str, Any], code: str) -> list[dict[str, Any]]:
    rows = []
    entries: set[tuple[str, int | None]] = set()
    for raw_row in _items(data.get("results"), _MAX_ROWS):
        row = _object(raw_row)
        driver = _object(row.get("driver"))
        team = _object(row.get("team"))
        driver_id = _identifier(driver.get("id"))
        constructor_id = _identifier(team.get("id"))
        driver_number = _integer(row.get("car_number"), 0, 999)
        if (driver_id, driver_number) in entries:
            raise _InvalidAlphaResponse("Duplicate provider result entry")
        entries.add((driver_id, driver_number))

        status = _text(row.get("status"), 30)
        classified = row.get("is_classified")
        classified = classified if isinstance(classified, bool) else None
        name = " ".join(
            part
            for key in ("given_name", "family_name")
            if (part := _text(driver.get(key)))
        )
        parts: dict[str, str | None] = {}
        if code == "SQ":
            components = row.get("components")
            if components is not None:
                components = _object(components)
                for part in _SQ_PARTS:
                    component = components.get(part)
                    if component is not None:
                        component = _object(component)
                        if component.get("key") != part:
                            raise _InvalidAlphaResponse(
                                "Mismatched sprint qualifying part"
                            )
                        parts[part] = _text(component.get("time"), 30)

        rows.append(
            {
                "driver_id": f"jolpica-alpha:{driver_id}",
                "driver_number": driver_number,
                "driver_name": name or None,
                "driver_acronym": _text(driver.get("abbreviation"), 10),
                "constructor_id": f"jolpica-alpha:{constructor_id}",
                "constructor_name": _text(team.get("name")),
                "position": _integer(row.get("position"), 1, 999),
                "position_text": _text(row.get("position_text"), 20),
                "status": status,
                "status_detail": status,
                "is_classified": classified,
                "laps": _integer(row.get("laps"), 0, 999),
                "fastest_lap_time": _text(row.get("time"), 30)
                if code != "SQ"
                else None,
                "q1": parts.get("SQ1"),
                "q2": parts.get("SQ2"),
                "q3": parts.get("SQ3"),
            }
        )
    return rows


def _normalize_results(
    payload: Any, lookup: _Lookup, round_id: str, *, dated_mapping: bool
) -> dict[str, Any]:
    data = _alpha_data(payload)
    season = _object(data.get("season"))
    info = _object(data.get("round"))
    stamp = _local_date(data)
    if (
        _integer(season.get("year"), 1950, 2200) != lookup.year
        or _integer(info.get("number"), 1, 99) != lookup.round
        or info.get("id") != round_id
        or data.get("code") != lookup.code
        or stamp != lookup.date.isoformat()
        and (stamp is not None or not dated_mapping)
    ):
        raise _InvalidAlphaResponse("Alpha result identity differs from the selection")
    if _is_cancelled(info) or _session_cancelled(data, lookup.code):
        return {"state": "not_available", "reason": "session_cancelled"}
    rows = _normalize_rows(data, lookup.code)
    if rows:
        return {"state": "available", "results": rows}
    return {"state": "no_data", "reason": "no_published_results"}


def _failure(error: Exception, now: float) -> dict[str, Any]:
    delay = _ERROR_RETRY
    if isinstance(error, JolpicaRateLimitError):
        reason = "rate_limited"
        if error.retry_after is not None and math.isfinite(error.retry_after):
            delay = max(delay, error.retry_after)
    elif isinstance(error, _InvalidAlphaResponse):
        reason = "invalid_provider_response"
    else:
        reason = "provider_unavailable"
    return {
        "state": "provider_unavailable",
        "reason": reason,
        "next_check": now + delay,
    }


def _schedule_selection(
    schedule: dict[str, Any], lookup: _Lookup
) -> tuple[str | None, str | None]:
    if schedule.get("state") != "available":
        return None, None
    event = schedule["rounds"].get(str(lookup.round), {})
    session = event.get("sessions", {}).get(lookup.code)
    if not session or session["date"] != lookup.date.isoformat():
        return None, "session_unverified"
    if event.get("cancelled") or session["cancelled"]:
        return None, "session_cancelled"
    return event["id"], None


class AlphaArchive:
    """Share validated schedules and results across archive cards and entries."""

    def __init__(
        self, hass: HomeAssistant, *, clock: Callable[[], float] = time.time
    ) -> None:
        self._hass = hass
        self._clock = clock
        self._store = PersistentCache(
            hass, "alpha_archive", max_entries=_MAX_ENTRIES, max_bytes=_MAX_BYTES
        )
        self._records: dict[str, Any] = {}
        self._loading: asyncio.Task[dict[str, Any]] | None = None
        self._pending: dict[str, asyncio.Task[dict[str, Any]]] = {}
        self._counts = {
            "schedule_lookups": 0,
            "result_lookups": 0,
            "result_cache_hits": 0,
            "coalesced": 0,
            "provider_failures": 0,
            "stale_responses": 0,
        }
        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, self._async_close)

    async def async_initialize(self) -> None:
        """Load persisted lookup state once on first use."""
        if self._loading is None:
            self._loading = self._hass.async_create_task(
                self._store.load(), "Load F1 Sensor alpha archive cache"
            )
        self._records = await asyncio.shield(self._loading)

    async def _async_close(self, _event: Event) -> None:
        """Cancel outstanding archive work and persist valid data on shutdown."""
        tasks = tuple(task for task in self._pending.values() if not task.done())
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        if self._loading is not None:
            await asyncio.shield(self._loading)
            await self._store.async_close()

    async def _async_shared(
        self,
        key: str,
        operation: Callable[[], Awaitable[dict[str, Any]]],
    ) -> dict[str, Any]:
        task = self._pending.get(key)
        if task is None or task.done():
            task = self._hass.async_create_task(
                operation(), "Fetch F1 Sensor alpha archive"
            )
            self._pending[key] = task

            def cleanup(completed: asyncio.Task[dict[str, Any]]) -> None:
                if self._pending.get(key) is completed:
                    self._pending.pop(key)

            task.add_done_callback(cleanup)
        else:
            self._counts["coalesced"] += 1
        return await asyncio.shield(task)

    def _record(self, key: str) -> dict[str, Any]:
        envelope = self._records.get(key)
        if not isinstance(envelope, dict) or not isinstance(envelope.get("data"), dict):
            return {}
        record = envelope["data"]
        next_check = record.get("next_check")
        if (
            not isinstance(next_check, (int, float))
            or not math.isfinite(next_check)
            or record.get("state")
            not in {
                "available",
                "no_data",
                "not_available",
                "provider_unavailable",
            }
        ):
            return {}
        if record["state"] == "available":
            if key.startswith("schedule:"):
                return record if isinstance(record.get("rounds"), dict) else {}
            fetched = record.get("fetched_at")
            rows = record.get("results")
            if (
                not isinstance(fetched, (int, float))
                or not math.isfinite(fetched)
                or not isinstance(rows, list)
                or any(not isinstance(row, dict) for row in rows)
            ):
                return {}
        return record

    def _remember(self, key: str, data: dict[str, Any], retained_until: float) -> None:
        now = self._clock()
        self._records.pop(key, None)
        self._records[key] = {
            "data": data,
            "saved_at": now,
            "ttl_seconds": max(1, retained_until - now),
        }
        # PersistentCache also enforces the byte budget at save and load.
        if len(self._records) > _MAX_ENTRIES:
            self._records.pop(next(iter(self._records)))
        self._store.schedule_save()

    async def _async_get_json(self, url: str, counter: str) -> Any:
        client = self._hass.data.get(DOMAIN, {}).get(JOLPICA_CLIENT_KEY)
        if client is None:
            raise JolpicaError("The shared Jolpica client is unavailable")
        self._counts[counter] += 1
        return await client.async_get_json(url, retry_on_rate_limit=False)

    def _fresh_schedule(self, year: int) -> dict[str, Any]:
        cached = self._record(f"schedule:{year}")
        return cached if cached and cached["next_check"] > self._clock() else {}

    async def _async_schedule(
        self, lookup: _Lookup, failed_round_id: str | None
    ) -> dict[str, Any]:
        year = lookup.year
        key = f"schedule:{year}"
        cached = self._fresh_schedule(year)
        mapped_id, _ = _schedule_selection(cached, lookup)
        if cached and not (
            failed_round_id
            and mapped_id == failed_round_id
            and not cached.get("revalidated")
        ):
            return cached

        async def fetch() -> dict[str, Any]:
            try:
                payload = await self._async_get_json(
                    f"{_BASE_URL}/schedules/{year}/", "schedule_lookups"
                )
                rounds = _normalize_schedule(payload, year)
            except (JolpicaError, _InvalidAlphaResponse) as err:
                record = _failure(err, self._clock())
                self._counts["provider_failures"] += 1
            else:
                now = self._clock()
                ttl = (
                    _DAY if year >= datetime.fromtimestamp(now, UTC).year else 30 * _DAY
                )
                record = {
                    "state": "available",
                    "rounds": rounds,
                    "next_check": now + ttl,
                    "revalidated": failed_round_id is not None,
                }
            self._remember(key, record, record["next_check"])
            return record

        return await self._async_shared(key, fetch)

    async def _async_fetch_result(
        self, lookup: _Lookup, round_id: str | None, old: dict[str, Any]
    ) -> dict[str, Any]:
        failed_round_id = old.get("failed_round_id")
        schedule = self._fresh_schedule(lookup.year)
        if round_id is None or failed_round_id is not None:
            schedule = await self._async_schedule(lookup, failed_round_id)
            if schedule["state"] == "provider_unavailable":
                return dict(
                    schedule, round_id=round_id, failed_round_id=failed_round_id
                )
        mapped_id, unavailable = _schedule_selection(schedule, lookup)
        if mapped_id is not None:
            round_id = mapped_id
        elif (
            unavailable == "session_cancelled"
            or round_id is None
            or failed_round_id is not None
        ):
            return {"state": "not_available", "reason": unavailable}

        try:
            payload = await self._async_get_json(
                _result_url(round_id, lookup.code), "result_lookups"
            )
            result = _normalize_results(
                payload, lookup, round_id, dated_mapping=mapped_id is not None
            )
        except (JolpicaError, _InvalidAlphaResponse) as err:
            self._counts["provider_failures"] += 1
            result = _failure(err, self._clock())
            # A route can be invalidated upstream. Consult the schedule on
            # the next eligible request instead of issuing a third request now.
            if isinstance(err, (JolpicaRouteNotFoundError, _InvalidAlphaResponse)):
                result["failed_round_id"] = round_id
        return dict(result, round_id=round_id)

    async def _async_update_result(
        self, lookup: _Lookup, round_id: str | None, old: dict[str, Any]
    ) -> dict[str, Any]:
        result = await self._async_fetch_result(lookup, round_id, old)
        now = self._clock()
        state = result["state"]
        recent = (datetime.fromtimestamp(now, UTC).date() - lookup.date).days < 7
        if state != "provider_unavailable":
            ttl = 6 * _HOUR if recent else (30 if state == "available" else 7) * _DAY
            result["next_check"] = now + ttl
        if state in {"available", "no_data"}:
            result["fetched_at"] = now
        retained_until = result["next_check"]
        if state == "available":
            retained_until = now + _STALE_TTL
        elif (
            state in {"no_data", "provider_unavailable"}
            and old.get("state") == "available"
            and result.get("round_id") in (None, old.get("round_id"))
            and old["fetched_at"] + _STALE_TTL > now
        ):
            retained_until = old["fetched_at"] + _STALE_TTL
            result.update(
                state="available",
                results=old["results"],
                fetched_at=old["fetched_at"],
                round_id=old["round_id"],
                stale=True,
            )
        self._remember(lookup.key, result, retained_until)
        return result

    async def async_get_results(
        self,
        *,
        year: int,
        round_number: int,
        session_key: str,
        session_type: str,
        code: str,
        session_date: date,
        round_id: str | None = None,
    ) -> dict[str, Any]:
        """Read one verified archive selection, reusing cached work when possible."""
        if (
            code not in _CODES
            or round_id is not None
            and not _ROUND_ID.fullmatch(round_id)
        ):
            raise ValueError("Invalid alpha archive session identity")
        await self.async_initialize()
        lookup = _Lookup(year, round_number, code, session_date)
        now = self._clock()
        schedule = self._fresh_schedule(year)
        result = self._record(lookup.key)
        mapped_id, unavailable = _schedule_selection(schedule, lookup)
        expected_id = mapped_id or round_id
        if expected_id is not None and result.get("round_id") not in (
            None,
            expected_id,
        ):
            result = {}
        if (
            result.get("state") == "available"
            and result["fetched_at"] + _STALE_TTL <= now
        ):
            result = {}
        if unavailable != "session_cancelled":
            if not result or result["next_check"] <= now:
                result = await self._async_shared(
                    lookup.key,
                    lambda: self._async_update_result(lookup, round_id, result),
                )
                schedule = self._fresh_schedule(year)
                mapped_id, unavailable = _schedule_selection(schedule, lookup)
                expected_id = mapped_id or round_id
                if expected_id is not None and result.get("round_id") not in (
                    None,
                    expected_id,
                ):
                    result = _failure(
                        _InvalidAlphaResponse("Conflicting round ID"), now
                    )
            else:
                self._counts["result_cache_hits"] += 1
        if unavailable == "session_cancelled":
            result = {
                "state": "not_available",
                "reason": unavailable,
                "next_check": schedule["next_check"],
            }
        stale = result.get("stale", False)
        self._counts["stale_responses"] += int(stale)
        return alpha_results_response(
            year=year,
            round_number=round_number,
            session_key=session_key,
            session_type=session_type,
            state=result["state"],
            results=result.get("results"),
            fetched_at=result.get("fetched_at"),
            reason=result.get("reason"),
            stale=stale,
            retry_at=result["next_check"]
            if stale or result["state"] != "available"
            else None,
        )

    def diagnostics(self) -> dict[str, int]:
        """Expose request and cache counts without retaining provider identities."""
        return {**self._counts, "cache_entries": len(self._records)}


async def async_get_alpha_archive(hass: HomeAssistant) -> AlphaArchive:
    """Return the shared lazy archive service for this Home Assistant instance."""
    domain = hass.data.setdefault(DOMAIN, {})
    archive = domain.get(_ARCHIVE_KEY)
    if archive is None:
        archive = domain[_ARCHIVE_KEY] = AlphaArchive(hass)
    await archive.async_initialize()
    return archive


def alpha_archive_diagnostics(hass: HomeAssistant) -> dict[str, int] | None:
    """Return diagnostics for an archive already used in this installation."""
    archive = hass.data.get(DOMAIN, {}).get(_ARCHIVE_KEY)
    return archive.diagnostics() if archive is not None else None
