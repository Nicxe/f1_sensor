"""Publish confirmed Grand Prix podiums from existing Jolpica coordinator updates."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.core import CoreState, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .data_helpers import _published_date, _published_session_start

_LOGGER = logging.getLogger(__name__)
RACE_SUMMARY_EVENT = f"{DOMAIN}_race_summary"


def _races(data: Any) -> list[dict]:
    for key in ("MRData", "RaceTable", "Races"):
        if not isinstance(data, dict):
            return []
        data = data.get(key)
    return (
        [race for race in data if isinstance(race, dict)]
        if isinstance(data, list)
        else []
    )


def _race_key(race: dict) -> tuple[int, int] | None:
    season, number = str(race.get("season")), str(race.get("round"))
    if not (season.isascii() and len(season) == 4 and season.isdigit()):
        return None
    if not (
        number.isascii() and number.isdigit() and len(number) <= 2 and int(number) > 0
    ):
        return None
    return int(season), int(number)


def _latest_started(
    races: list[dict], now: datetime
) -> tuple[tuple[int, int], datetime] | None:
    latest = None
    unknown_start_date = ""
    for race in races:
        key = _race_key(race)
        if key is None or key[0] != now.year:
            continue
        start = _published_session_start(race.get("date"), race.get("time"))
        if start is None:
            date = _published_date(race.get("date"))
            if date and date <= now.date().isoformat():
                unknown_start_date = max(unknown_start_date, date)
        if start is not None and start <= now and (latest is None or start > latest[1]):
            latest = (key, start)
    if latest and unknown_start_date >= latest[1].date().isoformat():
        return None
    return latest


def _text(value: object) -> str | None:
    if isinstance(value, str):
        return value.strip() or None
    return None


def _saved_key(value: Any) -> bool:
    return (
        isinstance(value, list)
        and len(value) == 2
        and all(type(part) is int for part in value)
        and 1950 <= value[0] <= 9999
        and 1 <= value[1] <= 99
    )


def _saved_time(value: object) -> datetime | None:
    parsed = dt_util.parse_datetime(value) if isinstance(value, str) else None
    return parsed if parsed is not None and parsed.tzinfo is not None else None


def _podium(race: dict) -> list[dict] | None:
    positions = {}
    rows = race.get("Results")
    if not isinstance(rows, list):
        return None
    for row in rows:
        if not isinstance(row, dict):
            return None
        place = str(row.get("position"))
        if place not in {"1", "2", "3"}:
            continue
        # A nonnumeric positionText marks a nonclassified driver even when the
        # provider has assigned them an ordinal result row.
        if place in positions or str(row.get("positionText", place)) != place:
            return None
        driver = row.get("Driver")
        if not isinstance(driver, dict) or not (
            driver_id := _text(driver.get("driverId"))
        ):
            return None
        name = " ".join(
            filter(
                None, (_text(driver.get("givenName")), _text(driver.get("familyName")))
            )
        )
        if not name:
            return None
        constructor = row.get("Constructor")
        positions[place] = {
            "position": int(place),
            "driver_id": driver_id,
            "driver_name": name,
            "driver_code": _text(driver.get("code")),
            "constructor_name": _text(constructor.get("name"))
            if isinstance(constructor, dict)
            else None,
        }
    if len({row["driver_id"] for row in positions.values()}) != len(positions):
        return None
    return [positions[key] for key in sorted(positions)]


@dataclass(slots=True)
class _Candidate:
    key: tuple[int, int]
    observed_at: datetime
    event: dict


class RaceSummaryTracker:
    """Track one pending classification and one durable high-water mark per entry."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
        *,
        is_blocked: Callable[[], bool],
        get_delay: Callable[[], float],
    ) -> None:
        self._hass = hass
        self._entry_id = entry_id
        self._is_blocked = is_blocked
        self._get_delay = get_delay
        self._store = Store(
            hass, 1, f"{DOMAIN}_{entry_id}_race_summary_v1", atomic_writes=True
        )
        self._lock = asyncio.Lock()
        self._state: dict = {}
        self._activated_at: datetime | None = None
        self._calendar: Any = None
        self._candidate: _Candidate | None = None
        self._cancel_timer: Callable[[], None] | None = None
        self._suppressed: tuple[int, int] | None = None
        self._closed = False
        self._storage_failed = False

    async def async_start(self) -> None:
        """Restore the entry baseline before any coordinator can deliver results."""
        async with self._lock:
            await self._restore()

    @staticmethod
    async def async_deactivate(hass: HomeAssistant, entry_id: str) -> None:
        """Retire outstanding results on explicit opt-out, preserving the delivery mark."""
        store = Store(
            hass, 1, f"{DOMAIN}_{entry_id}_race_summary_v1", atomic_writes=True
        )
        saved = await store.async_load()
        if isinstance(saved, dict) and saved.get("enabled", True):
            saved = {**saved, "enabled": False}
            await store.async_save(saved)

    async def _restore(self) -> None:
        if self._activated_at is not None:
            return
        try:
            saved = await self._store.async_load()
        except (HomeAssistantError, OSError):
            self._storage_error()
            return
        if saved is None or (isinstance(saved, dict) and saved.get("enabled") is False):
            activated = dt_util.utcnow()
            state = {"activated_at": activated.isoformat()}
            if isinstance(saved, dict) and _saved_key(saved.get("handled")):
                state["handled"] = saved["handled"]
            if not await self._save(state):
                return
        else:
            activated = (
                _saved_time(saved.get("activated_at"))
                if isinstance(saved, dict)
                else None
            )
            if (
                activated is None
                or any(
                    not _saved_key(saved[key])
                    for key in ("handled", "armed", "pending")
                    if key in saved
                )
                or (
                    "pending" in saved and _saved_time(saved.get("observed_at")) is None
                )
            ):
                self._storage_error()
                return
            self._state = saved
        self._activated_at = activated
        if self._state.get("pending") and self._is_blocked():
            self._suppressed = tuple(self._state["pending"])
            await self._consume(self._suppressed)

    def _storage_error(self) -> None:
        if not self._storage_failed:
            _LOGGER.warning(
                "Unable to verify the race summary checkpoint; waiting for a later update"
            )
        self._storage_failed = True

    async def _save(self, state: dict) -> bool:
        """Read back the checkpoint because Store can log and swallow a write error."""
        try:
            await self._store.async_save(state)
            if await self._store.async_load() == state:
                self._state = state
                self._storage_failed = False
                return True
        except (HomeAssistantError, OSError):
            pass
        self._storage_error()
        return False

    async def async_observe(self, calendar_data: Any, results_data: Any) -> None:
        """Consume a calendar and a race classification already read by the integration."""
        async with self._lock:
            if self._closed:
                return
            await self._restore()
            if self._activated_at is None:
                return
            now = dt_util.utcnow()
            races = _races(results_data)
            self._calendar = calendar_data
            current = _latest_started(
                _races(calendar_data) if calendar_data is not None else races, now
            )
            # A newer calendar, a withdrawn classification or an empty result
            # must invalidate the previously scheduled event until reconfirmed.
            if self._candidate:
                self._cancel()
                self._candidate = None
            if not current:
                return
            key, start = current
            if list(key) <= self._state.get("handled", [0, 0]):
                return
            matching = [race for race in races if _race_key(race) == key]
            if len(matching) != 1:
                return
            race = matching[0]
            if race.get("date") != start.date().isoformat() or not _text(
                race.get("raceName")
            ):
                return
            podium = _podium(race)
            if podium is None:
                return
            if len(podium) != 3:
                if (
                    start < self._activated_at
                    and self._state.get("armed") != list(key)
                    and not self._is_blocked()
                ):
                    await self._save({**self._state, "armed": list(key)})
                return
            if (
                self._is_blocked()
                or self._suppressed == key
                or (
                    start < self._activated_at and self._state.get("armed") != list(key)
                )
            ):
                self._suppressed = key
                await self._consume(key)
                return
            received = None
            if self._state.get("pending") == list(key):
                received = _saved_time(self._state.get("observed_at"))
            event = {
                "entry_id": self._entry_id,
                "race_id": f"{key[0]}-{key[1]}",
                "season": key[0],
                "round": key[1],
                "race_name": race["raceName"].strip(),
                "winner": podium[0],
                "podium": podium,
            }
            self._candidate = _Candidate(key, received or now, event)
            await self._advance()

    def _cancel(self) -> None:
        if self._cancel_timer:
            self._cancel_timer()
            self._cancel_timer = None

    async def _consume(self, key: tuple[int, int]) -> bool:
        state = {"activated_at": self._activated_at.isoformat(), "handled": list(key)}
        if not await self._save(state):
            return False
        self._cancel()
        self._candidate = None
        return True

    async def _advance(self) -> None:
        candidate = self._candidate
        if not candidate or self._closed:
            return
        self._cancel()
        now = dt_util.utcnow()
        key = candidate.key
        if self._calendar is not None:
            current = _latest_started(_races(self._calendar), now)
            if current is None or current[0] != key:
                self._candidate = None
                return
        if key[0] != now.year or self._suppressed == key or self._is_blocked():
            await self._consume(key)
            return
        remaining = self._remaining(candidate)
        if remaining > 0:
            if self._state.get("pending") != list(key):
                if not await self._save(
                    {
                        **self._state,
                        "pending": list(key),
                        "observed_at": candidate.observed_at.isoformat(),
                    }
                ):
                    return
            if not self._closed:
                self._cancel_timer = async_call_later(
                    self._hass, max(0, self._remaining(candidate)), self._timer_fired
                )
            return
        # Reserve durably before firing. A crash in this narrow gap can lose
        # one notification, but restarting must never repeat an automation.
        prior = self._state
        if not await self._consume(key):
            return
        if self._is_blocked() or self._suppressed == key:
            return
        if (
            self._closed
            or self._hass.state is CoreState.stopping
            or self._remaining(candidate) > 0
        ):
            # A normal unload or an extended delay during reservation can still
            # resume later because this process knows it has not fired the event.
            self._candidate = candidate
            if await self._save(
                {
                    **prior,
                    "pending": list(key),
                    "observed_at": candidate.observed_at.isoformat(),
                }
            ):
                if self._hass.state is not CoreState.stopping:
                    await self._advance()
            else:
                self._candidate = None
            return
        self._hass.bus.async_fire(RACE_SUMMARY_EVENT, candidate.event)

    def _remaining(self, candidate: _Candidate) -> float:
        due = candidate.observed_at + timedelta(seconds=max(0, self._get_delay()))
        return (due - dt_util.utcnow()).total_seconds()

    async def _timer_fired(self, _now: datetime) -> None:
        async with self._lock:
            if (
                not self._closed
                and self._candidate is None
                and self._suppressed
                and list(self._suppressed) == self._state.get("pending")
            ):
                await self._consume(self._suppressed)
            else:
                await self._advance()

    @callback
    def context_changed(self) -> None:
        """Invalidate a pending disclosure immediately, even across a quick on/off toggle."""
        if self._closed:
            return
        key = self._candidate.key if self._candidate else self._state.get("pending")
        if not key:
            return
        if self._is_blocked():
            self._suppressed = tuple(key)
        self._cancel()
        self._hass.async_create_task(self._timer_fired(dt_util.utcnow()))

    async def async_close(self) -> None:
        """Stop delayed work and wait for an in-flight storage write before unload."""
        self._closed = True
        self._cancel()
        async with self._lock:
            if self._suppressed and list(self._suppressed) == self._state.get(
                "pending"
            ):
                await self._consume(self._suppressed)
            self._candidate = None
