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

from .const import DOMAIN, LAST_RACE_RESULTS_URL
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


def _unpublished_opener(data: Any, year: int) -> tuple[int, int] | None:
    """Recognize Jolpica's explicit empty result for round one of this season."""
    meta = data.get("MRData") if isinstance(data, dict) else None
    endpoint = LAST_RACE_RESULTS_URL.partition("?")[0]
    if not (
        isinstance(meta, dict)
        and meta.get("series") == "f1"
        and meta.get("url") in (endpoint, endpoint.removesuffix(".json") + "/")
        and meta.get("total") == "0"
        and meta.get("offset") == "0"
    ):
        return None
    table = meta.get("RaceTable")
    if not isinstance(table, dict) or table.get("Races") != []:
        return None
    key = _race_key(table)
    return key if key == (year, 1) else None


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


def _result_start(
    race: dict, now: datetime, scheduled_start: datetime | None = None
) -> datetime | None:
    if not _text(race.get("raceName")) or not isinstance(race.get("Results"), list):
        return None
    start = scheduled_start or _published_session_start(
        race.get("date"), race.get("time")
    )
    return start if start is not None and start <= now else None


def podium_result_key(data: Any) -> tuple[int, int] | None:
    """Identify a started GP result, including a partial or older classification."""
    races = _races(data)
    if len(races) != 1:
        return None
    race = races[0]
    key = _race_key(race)
    start = _result_start(race, dt_util.utcnow())
    return (
        key if key is not None and start is not None and start.year == key[0] else None
    )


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


def _last_complete(state: Any) -> list[int]:
    if not isinstance(state, dict):
        return []
    return max(
        filter(_saved_key, (state.get("handled"), state.get("pending"))), default=[]
    )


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
    race_date: str
    observed_at: datetime
    event: dict
    revision: int


class RaceSummaryTracker:
    """Track one pending classification and one durable high-water mark per entry."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
        *,
        is_blocked: Callable[[], bool],
        get_delay: Callable[[], float],
        get_calendar: Callable[[], Any] | None = None,
    ) -> None:
        self._hass = hass
        self._entry_id = entry_id
        self._is_blocked = is_blocked
        self._get_delay = get_delay
        self._get_calendar = get_calendar
        self._store = Store(
            hass, 1, f"{DOMAIN}_{entry_id}_race_summary_v1", atomic_writes=True
        )
        self._lock = asyncio.Lock()
        self._state: dict = {}
        self._activated_at: datetime | None = None
        self._calendar: Any = None
        self._candidate: _Candidate | None = None
        self._revision = 0
        self._protection_revision = 0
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
        # Keep the reset intent across entry reloads if storage is unavailable.
        reset_key = f"{store.key}_reset"
        disabled = {"enabled": False}
        if retired := _last_complete(hass.data.get(reset_key)):
            disabled["handled"] = retired
        hass.data[reset_key] = disabled
        try:
            saved = await store.async_load()
            retired = max(retired, _last_complete(saved))
            if retired:
                disabled["handled"] = retired
            confirmed = saved == disabled or (saved is None and not retired)
            if not confirmed:
                await store.async_save(disabled)
                # Store may log a write failure and return normally.
                confirmed = await store.async_load() == disabled
        except (HomeAssistantError, OSError):
            confirmed = False
        if confirmed:
            hass.data.pop(reset_key, None)
        else:
            # Drop the obsolete activation on disk. Keep its complete podium
            # in memory until a subsequent setup can verify the new baseline.
            await store.async_remove()

    async def _restore(self) -> None:
        if self._activated_at is not None:
            return
        try:
            saved = await self._store.async_load()
        except (HomeAssistantError, OSError):
            self._storage_error()
            return
        reset_key = f"{self._store.key}_reset"
        reset = self._hass.data.get(reset_key)
        if (
            saved is None
            or reset
            or (isinstance(saved, dict) and saved.get("enabled") is False)
        ):
            activated = dt_util.utcnow()
            state = {"activated_at": activated.isoformat()}
            if retired := max(_last_complete(saved), _last_complete(reset)):
                state["handled"] = retired
            if not await self._save(state):
                return
            self._hass.data.pop(reset_key, None)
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
                    for key in ("handled", "armed", "pending", "known")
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

    async def async_observe(
        self,
        calendar_data: Any,
        results_data: Any,
        *,
        result_fetched_at: float | None = None,
    ) -> None:
        """Consume a calendar and a race classification already read by the integration."""
        if self._closed:
            return
        arrived_at = dt_util.utcnow()
        races = _races(results_data)
        race = races[0] if len(races) == 1 else {}
        key = _race_key(race)
        opener = None if key else _unpublished_opener(results_data, arrived_at.year)
        key = key or opener
        if self._discard_older_result(key, calendar_data):
            return
        self._revision += 1
        revision = self._revision
        blocked_on_arrival = self._is_blocked()
        protection_at_arrival = self._protection_revision
        self._calendar = calendar_data
        async with self._lock:
            if self._closed:
                return
            await self._restore()
            if self._activated_at is None:
                return
            # A concurrent observation may have advanced the checkpoint while
            # this callback was waiting for the lock or restoring storage.
            if self._discard_older_result(key, calendar_data):
                return
            now = dt_util.utcnow()
            self._cancel()
            self._candidate = None
            fetched_since_activation = result_fetched_at is not None and (
                self._activated_at.timestamp()
                <= result_fetched_at
                <= arrived_at.timestamp()
            )
            if opener:
                race_id = list(opener)
                if fetched_since_activation and race_id > self._state.get(
                    "handled", []
                ):
                    # The first podium is still unpublished or has been withdrawn.
                    # Either way its next publication starts a new delay.
                    state = {**self._state, "armed": race_id}
                    state.pop("pending", None)
                    state.pop("observed_at", None)
                    if state != self._state:
                        await self._save(state)
                return
            if key is None or key[0] != now.year:
                return
            race_id = list(key)
            known = self._known_result()
            scheduled = _latest_started(_races(calendar_data), now)
            matches_calendar = (
                scheduled is not None
                and scheduled[0] == key
                and (race.get("date") == scheduled[1].date().isoformat())
            )
            start = _result_start(race, now, scheduled[1] if matches_calendar else None)
            if start is None or start.year != key[0]:
                return
            # A row cached before opt-in cannot establish what was unpublished
            # at opt-in. A race starting after opt-in has its own time evidence.
            if (
                start < self._activated_at
                and not fetched_since_activation
                and race_id > known
            ):
                return
            podium = _podium(race)
            if race_id == self._state.get("handled"):
                # After opt-in, seeing the previous delivered GP again is fresh
                # evidence of the provider's baseline during this activation.
                if not known and podium is not None and len(podium) == 3:
                    await self._save({**self._state, "known": race_id})
                return
            blocked = (
                blocked_on_arrival
                or protection_at_arrival != self._protection_revision
                or self._is_blocked()
                or self._suppressed == key
            )
            # A complete result is already public even if our calendar lags
            # behind. Suppression must survive the calendar catching up.
            transitioned = bool(known) and race_id > known
            armed = (
                transitioned
                or self._state.get("armed") == race_id
                or self._state.get("pending") == race_id
            )
            baseline = start < self._activated_at and not armed
            complete = podium is not None and len(podium) == 3
            if complete and (blocked or baseline):
                self._suppressed = key
                await self._consume(key)
                return
            if not complete:
                # A partial or withdrawn podium has no delivery deadline.
                checkpoint = {**self._state, "known": race_id}
                checkpoint.pop("pending", None)
                checkpoint.pop("observed_at", None)
                if checkpoint.get("armed") != race_id:
                    checkpoint.pop("armed", None)
                if (
                    not blocked
                    and start < self._activated_at
                    and (armed or podium is not None)
                ):
                    checkpoint["armed"] = race_id
                if checkpoint != self._state:
                    await self._save(checkpoint)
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
            self._candidate = _Candidate(
                key, race["date"], received or arrived_at, event, revision
            )
            await self._advance()

    def _known_result(self) -> list[int]:
        return max(
            self._state.get(field, []) for field in ("known", "armed", "pending")
        )

    def _discard_older_result(self, key: tuple[int, int] | None, calendar: Any) -> bool:
        """Ignore an older result without withdrawing a newer classification or timer."""
        if key is None:
            return False
        newest = max(
            self._known_result(),
            self._state.get("handled", []),
            list(self._candidate.key) if self._candidate else [],
        )
        if list(key) >= newest:
            return False
        # A calendar callback may carry an old cached result alongside a new
        # schedule. Preserve authoritative round changes for the dispatch check.
        current = _latest_started(_races(calendar), dt_util.utcnow())
        if current and list(current[0]) >= newest:
            self._calendar = calendar
        return True

    def _cancel(self) -> None:
        if self._cancel_timer:
            self._cancel_timer()
            self._cancel_timer = None

    async def _consume(self, key: tuple[int, int]) -> bool:
        state = {
            "activated_at": self._activated_at.isoformat(),
            "handled": list(key),
            "known": list(key),
        }
        if not await self._save(state):
            return False
        self._cancel()
        self._candidate = None
        return True

    def _still_current(self, candidate: _Candidate) -> bool | None:
        """Return None while an active calendar has yet to confirm this race."""
        now = dt_util.utcnow()
        if candidate.key[0] != now.year:
            return False
        calendar = self._get_calendar() if self._get_calendar else self._calendar
        if calendar is None:
            return True
        current = _latest_started(_races(calendar), now)
        if current is None or current[0] < candidate.key:
            return None
        if current[0] > candidate.key:
            return False
        if current[1].date().isoformat() != candidate.race_date:
            return None
        return True

    def _pending_state(self, candidate: _Candidate) -> dict:
        return {
            **self._state,
            "known": list(candidate.key),
            "pending": list(candidate.key),
            "observed_at": candidate.observed_at.isoformat(),
        }

    async def _advance(self) -> None:
        candidate = self._candidate
        if not candidate or self._closed:
            return
        self._cancel()
        key = candidate.key
        if self._suppressed == key or self._is_blocked():
            await self._consume(key)
            return
        if candidate.revision != self._revision:
            self._candidate = None
            return
        current = self._still_current(candidate)
        if current is False:
            await self._consume(key)
            return
        remaining = self._remaining(candidate)
        if current is None or remaining > 0:
            if self._state.get("pending") != list(key):
                if not await self._save(self._pending_state(candidate)):
                    return
            if current is None:
                # The calendar's next ordinary update can resume this podium.
                self._candidate = None
            elif not self._closed:
                self._cancel_timer = async_call_later(
                    self._hass, max(0, self._remaining(candidate)), self._timer_fired
                )
            return
        # Reserve durably before firing. A crash in this narrow gap can lose
        # one notification, but restarting must never repeat an automation.
        pending = self._pending_state(candidate)
        if not await self._consume(key):
            return
        if self._is_blocked() or self._suppressed == key:
            return
        current = self._still_current(candidate)
        if candidate.revision == self._revision and current is False:
            return
        if (
            current is None
            or self._closed
            or self._hass.state is CoreState.stopping
            or self._remaining(candidate) > 0
            or candidate.revision != self._revision
        ):
            # The calendar, delay or entry can change during reservation.
            # Restore the pending checkpoint since the event has not fired.
            self._candidate = candidate
            if await self._save(pending):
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
        blocked = self._is_blocked()
        if blocked:
            # A complete observation can be waiting on an earlier storage write.
            self._protection_revision += 1
        key = self._candidate.key if self._candidate else self._state.get("pending")
        if not key:
            return
        if blocked:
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
