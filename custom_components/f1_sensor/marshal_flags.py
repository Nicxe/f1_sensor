"""Session-local marshal flags for map and automation consumers.

Feed ordered source deltas before event notification filtering. Each owner must
isolate sessions and source generations, invalidate on gaps, and rebuild from
the same generation's ordered history before exposing the new position.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

type Frame = tuple[int, str, dict]


@dataclass(frozen=True, slots=True)
class MarshalSnapshot:
    """Only 'clear' means known empty. Active pairs use Race Control sector IDs."""

    session_key: str
    status: Literal["unknown", "clear", "active"]
    flags: tuple[tuple[int, str], ...] = ()


def indexed_messages(raw: object) -> list[tuple[int, dict]]:
    """Only indexed bulletin history can prove interior continuity."""
    if isinstance(raw, list):
        return list(enumerate(raw))
    if not isinstance(raw, dict) or any(
        not isinstance(k, str)
        or not k.isascii()
        or not k.isdecimal()
        or len(k) > 10
        or str(int(k)) != k
        for k in raw
    ):
        raise ValueError("Invalid Race Control indices")
    return sorted((int(k), v) for k, v in raw.items())


def fresh_messages(
    row: dict, history: list[tuple], *, latest: datetime | None = None
) -> dict:
    """Check all bulletin indices from zero, including any before the start.

    Keep signatures only while reading the prefix. An altered redelivery
    cannot establish which sector is currently affected.
    """
    if row.get("_f1_snapshot"):
        raise ValueError("A snapshot cannot prove Race Control history")
    fresh = {}
    for i, item in indexed_messages(row.get("Messages")):
        if (
            not isinstance(item, dict)
            or i > len(history)
            or (stamp := _utc(item.get("Utc"))) is None
            or (latest is not None and stamp > latest)
            or not (item.get("Category") or item.get("Flag"))
            or (item.get("Category") == "Flag" and not item.get("Flag"))
        ):
            raise ValueError("Incomplete Race Control history")
        if ("Sector" in item and item.get("Scope") != "Sector") or (
            (item.get("Category") == "Flag" or "Flag" in item)
            and item.get("Scope") not in ("Sector", "Track", "Driver")
        ):
            raise ValueError("Ambiguous Race Control flag scope")
        signature = tuple(item.get(k) for k in ("Utc", "Scope", "Sector", "Flag"))
        if i < len(history):
            if signature != history[i]:
                raise ValueError("Conflicting Race Control bulletin")
            continue
        history.append(signature)
        fresh[str(i)] = item
    return {"Messages": fresh}


def _utc(value: object) -> datetime | None:
    if not isinstance(value, str) or "T" not in value:
        return None
    try:
        when = datetime.fromisoformat(value)
    except ValueError:
        return None
    return when if when.tzinfo else when.replace(tzinfo=UTC)


class MarshalFlags:
    """Reduce unfiltered timing deltas without retaining an event log or a clock."""

    def __init__(
        self, session_key: str, *, not_before: datetime, start_position_ms: int
    ) -> None:
        """Bind the first dated Started to its position in the ordered feed."""
        if (
            not session_key.strip()
            or not_before.utcoffset() is None
            or type(start_position_ms) is not int
            or start_position_ms < 0
        ):
            raise ValueError(
                "Expected a session key, timezone-aware start and start position"
            )
        self._key = session_key
        self._start = not_before.replace(microsecond=0)
        self._start_ms = start_position_ms
        self._reset()

    def _reset(self) -> None:
        self._position = -1
        self._invalid = False
        self._started = self._running = False
        self._track: str | None = None
        self._active: dict[int, str] = {}
        self._floor = self._latest = (self._start, -1)
        self._last: dict[int, tuple[datetime, int]] = {}
        self._source_index: int | None = None

    @property
    def snapshot(self) -> MarshalSnapshot:
        """Return a stable value that consumers can compare independently."""
        if self._running and not self._invalid and self._track != "5":
            if self._active:
                return MarshalSnapshot(
                    self._key, "active", tuple(sorted(self._active.items()))
                )
            if self._track == "1":
                return MarshalSnapshot(self._key, "clear")
        return MarshalSnapshot(self._key, "unknown")

    @property
    def requires_rebuild(self) -> bool:
        """Distinguish a broken history from an ordinary unknown track state."""
        return self._invalid

    def invalidate(self) -> None:
        """Withdraw the entire observation after a gap, source change or stop."""
        self._invalid = True
        self._active.clear()

    def rebuild(self, frames: Iterable[Frame]) -> None:
        """Rewind or reconnect using a complete source prefix through the target."""
        self._reset()
        complete = False
        try:
            for ms, stream, payload in frames:
                self.observe(stream, payload, position_ms=ms)
            complete = True
        finally:
            if not complete:
                self.invalidate()

    def observe(self, stream: str, payload: dict, *, position_ms: int) -> None:
        """Apply one ordered frame. Offset ties retain delivery order."""
        if self._invalid:
            return
        if (
            type(position_ms) is not int
            or position_ms < 0
            or position_ms < self._position
            or not isinstance(payload, dict)
            or payload.get("_f1_snapshot")
        ):
            self.invalidate()
            return
        self._position = position_ms
        if stream == "SessionInfo":
            if "Key" in payload and str(payload["Key"]) != self._key:
                self.invalidate()
            return
        # A previous day's Started and AllClear can precede this race in
        # the same file. A late subscription alone cannot prove continuity.
        if position_ms < self._start_ms:
            return
        if not self._started and position_ms > self._start_ms:
            self.invalidate()
            return
        if stream == "SessionStatus" and "Status" in payload:
            phase = payload["Status"]
            # Finished also separates consecutive qualifying parts.
            if phase in ("Finalised", "Ends"):
                self.invalidate()
            elif phase != "Started":
                self._running = False
                self._track = None
                self._reset_sectors()
            elif not self._running:
                self._started = self._running = True
        elif stream == "TrackStatus" and self._running and "Status" in payload:
            self._track_status(str(payload["Status"]))
        elif stream == "RaceControlMessages":
            self._messages(payload)

    def _reset_sectors(self) -> None:
        self._active.clear()
        self._last.clear()
        self._floor = self._latest

    def _track_status(self, status: str) -> None:
        # A new AllClear resolves missing local clears. A previously observed
        # AllClear must never block more recent local flags (Baku FP1 2026).
        if status not in ("1", "2", "4", "5", "6", "7"):
            self.invalidate()
            return
        self._track = status
        if status in ("1", "5"):
            self._reset_sectors()

    def _messages(self, payload: dict) -> None:
        if "Messages" not in payload:
            self._message(payload, None)
            return
        messages = payload["Messages"]
        if isinstance(messages, dict):
            # Source order matters for changes within one UTC second. Repeated
            # indexed snapshots must not re-open a sector on their second pass.
            if any(
                not str(k).isascii() or not str(k).isdecimal() or len(str(k)) > 10
                for k in messages
            ):
                self.invalidate()
                return
            for key in sorted(messages, key=int):
                self._message(messages[key], int(key))
        elif isinstance(messages, list):
            # A full Messages array uses implicit source indices.
            for index, item in enumerate(messages):
                self._message(item, index)
        else:
            self.invalidate()

    def _message(self, item: dict, index: int | None) -> None:
        if self._invalid:
            return
        if not isinstance(item, dict):
            self.invalidate()
            return
        # Count all messages, including unrelated bulletins. A missing row
        # could have changed a flag, even if a different sector updates next.
        if index is not None and (
            self._source_index is None or index > self._source_index
        ):
            if self._source_index is not None and index > self._source_index + 1:
                self.invalidate()
                return
            self._source_index = index
        scope, flag = item.get("Scope"), item.get("Flag")
        if scope == "Track":
            # GREEN also means PIT EXIT OPEN, even during a double yellow.
            if flag not in ("CLEAR", "RED"):
                return
            sector = None
        elif scope == "Sector":
            sector = item.get("Sector")
            if (
                flag not in ("YELLOW", "DOUBLE YELLOW", "CLEAR")
                or type(sector) is not int
                or not 1 <= sector <= 64
            ):
                self.invalidate()
                return
        else:
            return
        stamp = _utc(item.get("Utc"))
        if stamp is None:
            self.invalidate()
            return
        # A delayed clear can be newer for its sector even if a different
        # sector changed later. Only global resets retire all earlier events.
        if index is None:
            # There is no ordering proof for an unindexed item tied with a
            # global reset. Do not revive the old flag on redelivery.
            if stamp == self._floor[0] and self._floor[1] >= 0:
                if self._running and self._track != "5":
                    self.invalidate()
                return
            index = self._latest[1] + 1 if stamp == self._latest[0] else 0
        event = stamp, index
        if event <= self._floor:
            return
        if sector is not None:
            if event <= self._last.get(sector, self._floor):
                return
            self._last[sector] = event
        elif event < self._latest:
            # A late track clear retires only flags it actually covers.
            # An out-of-order red leaves the running phase uncertain.
            if flag == "RED":
                self.invalidate()
                return
            self._floor = event
            for number in tuple(self._active):
                if self._last[number] <= event:
                    del self._active[number]
            return
        self._latest = max(event, self._latest)
        if not self._running:
            self._floor = self._latest
            return
        if sector is None:
            self._track_status("1" if flag == "CLEAR" else "5")
        elif self._track != "5":
            if flag == "CLEAR":
                self._active.pop(sector, None)
            else:
                self._active[sector] = flag
