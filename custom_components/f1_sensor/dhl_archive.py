"""On-demand stationary pit stop statistics from DHL InMotion race tables."""

from __future__ import annotations

import asyncio
from collections import Counter, defaultdict
from collections.abc import Callable
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
import json
import logging
from math import ceil
from statistics import median
import time
from typing import Any

from aiohttp import ClientError, ClientResponseError
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import Event, HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util.hass_dict import HassKey

from .const import DOMAIN
from .dhl_comparison import comparison
from .dhl_tables import (
    parse_average_id,
    parse_dates,
    parse_race,
    parse_season,
    service_day,
)
from .helpers import PersistentCache, build_user_agent, fetch_text

_LOGGER = logging.getLogger(__name__)
_CACHE_NAME = "dhl_archive"
_KEY: HassKey[PitStopArchive] = HassKey(f"{DOMAIN}_{_CACHE_NAME}")
_PAGE = "https://inmotion.dhl/en/formula-1/fastest-pit-stop-award"
_API = "https://inmotion.dhl/api/f1-award-element-data"
_DAY = 86400
_RETRY = 15 * 60
_RETENTION = 180 * _DAY
_REQUEST_SPACING = 0.5
_BATCH_TIMEOUT = 60
_MAX_INVALID_TABLES = 3
_MAX_EVENTS = 32


def _summary(year: int, status: str, *, races: list[dict] | None = None) -> dict:
    """Weight each published stop equally, including zero-point stops."""
    times = defaultdict(list)
    coverage = Counter()
    states = Counter()
    for race in races or ():
        states[race["state"]] += 1
        rows = race.get("rows", ())
        coverage.update({row["team"] for row in rows})
        for row in rows:
            times[row["team"]].append(row["time_ms"])
    teams = [
        {
            "team": name,
            "stops": len(values),
            "races": coverage[name],
            "median": median(values) / 1000,
            "fastest": min(values) / 1000,
            "under_three": sum(value < 3000 for value in values),
            "five_or_more": sum(value >= 5000 for value in values),
        }
        for name, values in times.items()
    ]
    if teams:
        if states["failed"] or states["pending"]:
            status = "partial"
        elif states["stale"]:
            status = "stale"
        else:
            status = "ready"
    elif states["failed"]:
        status = "unavailable"
    return {
        "provider": "dhl",
        "year": year,
        "status": status,
        "completed_races": sum(states.values()),
        "published_races": states["ready"] + states["stale"],
        "stale_races": states["stale"],
        "pending_races": states["pending"],
        "failed_races": states["failed"],
        "teams": sorted(teams, key=lambda row: (row["median"], row["team"])),
        "attribution": "DHL InMotion · Copyright © DHL International GmbH. All Rights Reserved.",
    }


def _retry_delay(error: Exception, now: float) -> float:
    """Observe Retry-After in seconds or HTTP-date form."""
    if not isinstance(error, ClientResponseError):
        return _RETRY
    value = (error.headers or {}).get("Retry-After")
    if value:
        try:
            if value.isascii() and value.isdigit():
                return max(_RETRY, float(int(value)))
            return max(_RETRY, parsedate_to_datetime(value).timestamp() - now)
        except (ValueError, TypeError, OverflowError, OSError):
            pass
    return _RETRY


def _valid_rows(rows: Any) -> bool:
    """Only reuse well-formed, normalized records from local storage."""
    return isinstance(rows, list) and all(
        isinstance(row, dict)
        and isinstance(row.get("team"), str)
        and row["team"].strip()
        and isinstance(row.get("driver"), str)
        and row["driver"].strip()
        and (row.get("lap") is None or (type(row["lap"]) is int and row["lap"] > 0))
        and (
            row.get("points") is None
            or (type(row["points"]) is int and row["points"] >= 0)
        )
        and type(row.get("time_ms")) is int
        and row["time_ms"] > 0
        for row in rows
    )


class _PendingConfirmation(ValueError):
    """A plausible correction needs one more paced read."""


class PitStopArchive:
    """Serialize seasons per installation and persist only normalized results."""

    def __init__(
        self, hass: HomeAssistant, *, clock: Callable[[], float] = time.time
    ) -> None:
        self._hass = hass
        self._clock = clock
        self._store = PersistentCache(
            hass,
            _CACHE_NAME,
            max_entries=512,
            max_bytes=4 * 1024 * 1024,
            finish_writes=True,
        )
        self._lock = asyncio.Lock()
        self._close_lock = asyncio.Lock()
        self._pending: dict[int, asyncio.Task] = {}
        self._inflight: dict[str, asyncio.Future] = {}
        self._headers: dict[str, str] = {}
        self._next_request = 0.0
        self._dirty = False
        self._invalid_tables = 0
        self._unconfirmed: dict[str, list[dict]] = {}
        self._closed = False
        self._unsubscribe = hass.bus.async_listen_once(
            EVENT_HOMEASSISTANT_STOP, self._async_close
        )

    async def _async_close(self, _event: Event) -> None:
        # A second unload must also wait for the first caller's final save.
        async with self._close_lock:
            if self._closed:
                return
            self._closed = True
            if _event is None:
                self._unsubscribe()
            tasks = list(self._pending.values())
            for task in tasks:
                task.cancel()
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)
            if self._headers:
                await self._store.async_close()

    def _read(self, key: str) -> dict:
        item = self._store.map().get(key)
        if not isinstance(item, dict) or not isinstance(item.get("data"), dict):
            return {}
        saved = item.get("saved_at")
        if (
            not isinstance(saved, (int, float))
            or not 0 <= self._clock() - saved < _RETENTION
        ):
            return {}
        return item["data"]

    def _save(self, key: str, data: dict) -> None:
        self._store.map()[key] = {
            "data": data,
            "saved_at": self._clock(),
            "ttl_seconds": _RETENTION,
        }
        self._dirty = True

    def _cooling_down(self, key: str = "retry") -> bool:
        until = self._read(key).get("until")
        return isinstance(until, (float, int)) and self._clock() < until

    def _confirm_reduction(self, key: str, items: list[dict], *, reduced: bool) -> None:
        """Require the same plausible correction on a later, paced read."""
        previous = self._unconfirmed.pop(key, None)
        if reduced and items != previous:
            self._unconfirmed[key] = items
            raise _PendingConfirmation("Archive change needs confirmation")

    def _backoff(self, key: str, err: Exception) -> None:
        """Stop the batch for transport failures, isolate a single bad table."""
        now = self._clock()
        delay = _retry_delay(err, now)
        target = "retry"
        missing = (
            isinstance(err, ClientResponseError)
            and err.status == 404
            and not (err.headers or {}).get("Retry-After")
        )
        if missing or isinstance(err, (ValueError, RecursionError)):
            target = f"retry:{key}"
            if key.startswith("race:"):
                # Give other races a turn after a batch pause, even if the
                # same season is always requested first.
                previous = self._read(target).get("delay")
                if isinstance(previous, int) and not isinstance(
                    err, _PendingConfirmation
                ):
                    delay = min(_DAY // 4, max(_RETRY, previous * 2))
                self._invalid_tables += 1
                if self._invalid_tables >= _MAX_INVALID_TABLES:
                    self._save("retry", {"until": now + _RETRY})
                    _LOGGER.debug(
                        "Pausing pit stop requests after repeated invalid tables"
                    )
                    self._invalid_tables = 0
        self._save(target, {"until": now + delay, "delay": delay})
        _LOGGER.debug(
            "Pit stop archive %s failed (%s), pausing %s for %.0f seconds",
            key,
            err.status if isinstance(err, ClientResponseError) else type(err).__name__,
            "all requests" if target == "retry" else "this request",
            delay,
        )

    async def _text(self, url: str) -> str:
        # Keep a single, paced queue even when cards ask for different years.
        wait = self._next_request - time.monotonic()
        if wait > 0:
            await asyncio.sleep(wait)
        self._next_request = time.monotonic() + _REQUEST_SPACING
        return await fetch_text(
            self._hass,
            async_get_clientsession(self._hass),
            url,
            headers=self._headers,
            inflight=self._inflight,
            max_bytes=3 * 1024 * 1024,
        )

    async def _calendar(self, year: int, current: bool) -> dict:
        html = await self._text(_PAGE if current else f"{_PAGE}/overview")
        element, events = await self._hass.async_add_executor_job(
            parse_season, html, year
        )
        if not 1 <= len(events) <= _MAX_EVENTS:
            raise ValueError("Unexpected season size")
        dates = {}
        if current:
            average = await self._hass.async_add_executor_job(
                parse_average_id, html, year
            )
            data = await self._text(f"{_API}/{average}")
            dates = await self._hass.async_add_executor_job(_event_dates, data, year)
            if set(dates) != {event for event, _ in events}:
                raise ValueError("Unverified season dates")
        return {
            "element": element,
            "events": [
                {"id": event, "venue": venue, "date": dates.get(event)}
                for event, venue in events
            ],
            "next_check": self._clock() + (_DAY if current else 30 * _DAY),
        }

    async def _race(
        self, year: int, element: int, event: dict, stale: bool, cache_only: bool
    ) -> dict:
        key = f"race:{year}:{event['id']}"
        record = self._read(key)
        rows = record.get("rows")
        if not _valid_rows(rows) or record.get("venue") != event["venue"]:
            # An unusable record must not defer repair to its old expiry.
            if record and not cache_only:
                self._store.map().pop(key, None)
                self._dirty = True
            rows = []
            record = {}
        saved = {"rows": rows, "service_day": record.get("service_day")}
        due = record.get("next_check")
        if isinstance(due, (int, float)) and due > self._clock():
            if rows:
                return {"state": "stale" if stale else "ready", **saved}
            return {"state": "failed" if stale else "pending"}
        if (
            not cache_only
            and not stale
            and not self._cooling_down()
            and not self._cooling_down(f"retry:{key}")
        ):
            try:
                raw = await self._text(f"{_API}/{element}?event={event['id']}")
                result, day = await self._hass.async_add_executor_job(
                    _race_table, raw, event["id"]
                )
                # The calendar may identify Friday instead of the GP day.
                # Retain the previous weekend match on a single conflicting
                # refresh. A plausible new day can itself be a correction.
                changed_day = False
                if (
                    event["date"]
                    and saved["service_day"]
                    and saved["service_day"] != event["date"]
                    and saved["service_day"] != day
                ):
                    if not day:
                        raise ValueError("Missing service day")
                    offset = datetime.fromisoformat(day) - datetime.fromisoformat(
                        event["date"]
                    )
                    if offset.days not in (0, 1, 2):
                        raise ValueError("Conflicting service day")
                    changed_day = True
                self._confirm_reduction(
                    key,
                    [*result, {"service_day": day}],
                    reduced=changed_day or 0 < len(result) < len(rows),
                )
            except (ClientError, TimeoutError, ValueError, RecursionError) as err:
                self._backoff(key, err)
            else:
                if result or not rows:
                    self._invalid_tables = 0
                    self._store.map().pop(f"retry:{key}", None)
                    ttl = 30 * _DAY if result else _DAY // 4
                    if event["date"]:
                        start = datetime.fromisoformat(event["date"]).replace(
                            tzinfo=UTC
                        )
                        if self._clock() - start.timestamp() < 7 * _DAY:
                            ttl = _DAY // 4 if result else _RETRY
                    published = {"rows": result, "service_day": day}
                    self._save(
                        key,
                        {
                            **published,
                            "venue": event["venue"],
                            "next_check": self._clock() + ttl,
                        },
                    )
                    return {"state": "ready" if result else "pending", **published}
                # A formerly published table unexpectedly came back empty.
                self._backoff(key, ValueError("Previously populated table is empty"))
        return {"state": "stale", **saved} if rows else {"state": "failed"}

    async def _season(self, year: int) -> tuple[dict, list[dict]]:
        """Bound both queue time and network time, saving once per batch."""
        try:
            async with asyncio.timeout(_BATCH_TIMEOUT):
                async with self._lock:
                    if not self._headers:
                        await self._store.load()
                        self._headers = {
                            "User-Agent": await build_user_agent(self._hass)
                        }
                    try:
                        return await self._read_season(year)
                    finally:
                        if self._dirty and not self._closed:
                            self._store.schedule_save()
                            self._dirty = False
        except TimeoutError:
            _LOGGER.debug("Pit stop archive timed out for season %s", year)
            # Do not throw away completed races or restart the request queue.
            return await self._read_season(year, cache_only=True)

    async def _read_season(
        self, year: int, *, cache_only: bool = False
    ) -> tuple[dict, list[dict]]:
        now = datetime.fromtimestamp(self._clock(), UTC)
        current = year == now.year
        key = f"calendar:{year}:{'current' if current else 'archive'}"
        calendar = self._read(key)
        if not _valid_calendar(calendar, year, current):
            calendar = {}
        stale = not calendar or calendar["next_check"] <= self._clock()
        if not calendar and not current:
            # At rollover the last verified calendar can still be the current one.
            prior = self._read(f"calendar:{year}:current")
            if _valid_calendar(prior, year, True):
                calendar = prior
        if (
            not cache_only
            and stale
            and not self._cooling_down()
            and not self._cooling_down(f"retry:{key}")
        ):
            try:
                updated = await self._calendar(year, current)
                eligible = {
                    (event["id"], event["venue"])
                    for event in updated["events"]
                    if not current or event["date"] <= now.date().isoformat()
                }
                missing_elapsed = False
                for event in calendar.get("events", ()):
                    if (event["id"], event["venue"]) in eligible:
                        continue
                    # Preserve archive coverage even at rollover, when the
                    # prior current-season calendar still contains dates.
                    if not current:
                        raise ValueError("Archived race missing from calendar")
                    if event["date"] <= now.date().isoformat():
                        missing_elapsed = True
                    cached = self._read(f"race:{year}:{event['id']}")
                    if cached.get("rows") and _valid_rows(cached["rows"]):
                        raise ValueError("Calendar omits a published race")
                self._confirm_reduction(key, updated["events"], reduced=missing_elapsed)
            except (ClientError, TimeoutError, ValueError, RecursionError) as err:
                self._backoff(key, err)
            else:
                calendar = updated
                self._save(key, calendar)
                stale = False
        if not calendar:
            return _summary(year, "unavailable"), []
        # A published table can be used on race day. Keep future selectors
        # for identity checks without requesting or counting those tables.
        events = []
        races = []
        for event in calendar["events"]:
            if current and event["date"] > now.date().isoformat():
                events.append({**event, "state": "pending"})
                continue
            race = await self._race(year, calendar["element"], event, stale, cache_only)
            events.append({**event, **race})
            races.append(race)
        return _summary(
            year, "unavailable" if stale else "pending", races=races
        ), events

    def refresh_after(self, year: int) -> int:
        """Wake a visible card at the next cache expiry or race day."""
        now = self._clock()
        current = year == datetime.fromtimestamp(now, UTC).year
        key = f"calendar:{year}:{'current' if current else 'archive'}"
        calendar = self._read(key)

        def retry_at(name: str) -> float:
            until = self._read(name).get("until")
            if isinstance(until, (int, float)) and until > now:
                return until
            return now + _RETRY

        if self._cooling_down():
            return ceil(retry_at("retry") - now)
        if (
            not _valid_calendar(calendar, year, current)
            or calendar["next_check"] <= now
        ):
            return ceil(retry_at(f"retry:{key}") - now)
        due = calendar["next_check"]
        for event in calendar["events"]:
            if current:
                start = datetime.fromisoformat(event["date"]).replace(tzinfo=UTC)
                if start.timestamp() > now:
                    due = min(due, start.timestamp())
                    continue
            race_key = f"race:{year}:{event['id']}"
            check = self._read(race_key).get("next_check")
            if not isinstance(check, (int, float)) or check <= now:
                check = retry_at(f"retry:{race_key}")
            due = min(due, check)
        return ceil(due - now)

    async def async_get(
        self, year: int, *, results: dict[int, dict] | None = None
    ) -> dict:
        """Share a whole season read, including the first load after restart."""
        if not 2018 <= year <= datetime.fromtimestamp(self._clock(), UTC).year:
            return _summary(year, "unsupported")
        if self._closed:
            return _summary(year, "unavailable")
        task = self._pending.get(year)
        if task is None or task.done():
            # Shared by all entries. A dashboard read must not delay HA startup.
            task = self._hass.async_create_background_task(
                self._season(year), f"F1 Sensor pit stop statistics {year}"
            )
            self._pending[year] = task

            def cleanup(done: asyncio.Task) -> None:
                if self._pending.get(year) is done:
                    self._pending.pop(year)

            task.add_done_callback(cleanup)
        summary, events = await asyncio.shield(task)
        if results is None:
            return summary
        # A caller's entry-specific lineup never enters the shared cache.
        return await self._hass.async_add_executor_job(
            comparison, summary, events, results
        )


def _valid_calendar(data: dict, year: int, current: bool) -> bool:
    events = data.get("events")
    if (
        type(data.get("element")) is not int
        or data["element"] <= 0
        or not isinstance(data.get("next_check"), (int, float))
        or not isinstance(events, list)
        or not 1 <= len(events) <= _MAX_EVENTS
    ):
        return False
    seen = set()
    for event in events:
        if (
            not isinstance(event, dict)
            or type(event.get("id")) is not int
            or event["id"] <= 0
            or event["id"] in seen
            or not isinstance(event.get("venue"), str)
            or "date" not in event
        ):
            return False
        if current:
            try:
                day = datetime.fromisoformat(event["date"]).date()
            except (ValueError, TypeError):
                return False
            if day.year != year or event["date"] != day.isoformat():
                return False
        elif event["date"] is not None:
            return False
        seen.add(event["id"])
    return True


def _event_dates(raw: str, year: int) -> dict[int, str]:
    return parse_dates(json.loads(raw), year)


def _race_table(raw: str, event_id: int) -> tuple[list[dict], str | None]:
    payload = json.loads(raw)
    return parse_race(payload, event_id), service_day(payload)


async def async_pit_stop_statistics(
    hass: HomeAssistant, year: int, *, results: dict[int, dict] | None = None
) -> dict:
    """Initialize the cache lazily, independently of live timing and replay."""
    archive = hass.data.get(_KEY)
    if archive is None:
        archive = hass.data[_KEY] = PitStopArchive(hass)
    try:
        result = await archive.async_get(year, results=results)
        if result["status"] == "unsupported":
            return result
        return {**result, "refresh_after": archive.refresh_after(year)}
    except asyncio.CancelledError:
        # A reload cancels the shared fetch, but the WebSocket readers still
        # need a reply. Never swallow cancellation of the reader itself.
        task = asyncio.current_task()
        if not archive._closed or task is None or task.cancelling():
            raise
        return _summary(year, "unavailable")


async def async_close_pit_stop_archive(hass: HomeAssistant) -> None:
    """Cancel any remaining batch when the last integration entry unloads."""
    # Keep the closed archive visible until Retry-After is on disk. A new
    # reader gets unavailable instead of starting from an older cache.
    if (archive := hass.data.get(_KEY)) is not None:
        await archive._async_close(None)
        if hass.data.get(_KEY) is archive:
            del hass.data[_KEY]


async def async_remove_pit_stop_archive(hass: HomeAssistant) -> None:
    """Remove shared history only after the last config entry is deleted."""
    await async_close_pit_stop_archive(hass)
    await PersistentCache(hass, _CACHE_NAME).async_remove()
