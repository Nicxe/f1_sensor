"""Personal sector records from the incremental public timing feeds."""

from __future__ import annotations

from collections.abc import Callable
import math
import re
from typing import Any

from .tyre_history import lap_count

INTERRUPTED = frozenset({"2", "3", "4", "5", "6", "7"})
# Keep recent improvements for late deletions, not every lap in every checkpoint.
_MAX_RECORDS = 12
_LAP_NOTICE = re.compile(
    r"\bCAR\s+(?P<driver>\d{1,3})\b.*?\b(?:TIME\s+(?P<time>\d+:\d{2}\.\d{3})|LAP(?:\s+\d{1,4})?)"
    r"\s+(?:WILL\s+BE\s+)?(?P<action>DELETED|REINSTATED)\b",
    re.I,
)
_DRIVER_LAP = re.compile(r"\bLAP\s+(\d{1,4})\b", re.I)


def _seconds(value: str) -> float | None:
    try:
        minutes, _, seconds = value.rpartition(":")
        total = int(minutes or 0) * 60 + float(seconds)
        return total if math.isfinite(total * 1000) and total > 0 else None
    except (ValueError, OverflowError):
        return None


def completed_sector_lap(row: dict) -> int | None:
    """Identify a complete lap in one timing row, never across mixed deltas."""
    last = row.get("LastLapTime")
    if not isinstance(last, dict) or not isinstance(last.get("Value"), str):
        return None
    lap = lap_count(row.get("NumberOfLaps"))
    sectors = row.get("Sectors")
    if not lap or not isinstance(sectors, (list, dict)) or len(sectors) != 3:
        return None
    total = _seconds(last["Value"])
    if total is None:
        return None
    elapsed_ms = 0
    for i in range(3):
        split = sectors[i] if isinstance(sectors, list) else sectors.get(str(i))
        if (
            not isinstance(split, dict)
            or split.get("Stopped")
            or split.get("Status") == 2048
            or split.get("Deleted") is True
            or not isinstance(split.get("Value"), str)
        ):
            return None
        seconds = _seconds(split["Value"])
        if seconds is None:
            return None
        elapsed_ms += round(seconds * 1000)
    return lap if elapsed_ms == round(total * 1000) else None


class SectorBests:
    """Bounded per-part timing evidence shared by live delivery and replay."""

    def __init__(self) -> None:
        self.part: int | None = None
        self.interrupted = False
        self.raw: dict[str, dict[int, dict]] = {}
        self.records: dict[str, dict[int, list]] = {}
        self.completed: dict[str, int] = {}
        self.pending_s3: dict[str, int] = {}
        self.deleted: dict[str, set[int]] = {}
        self.lap_times: dict[str, dict[int, str]] = {}

    def set_part(self, value: Any) -> bool:
        part = lap_count(value)
        if part is None or part == self.part:
            return False
        if self.part is not None:
            self.pending_s3.clear()
            self.raw.clear()
            self.records.clear()
            self.lap_times.clear()
        self.part = part
        return True

    def observe(self, stream: str, payload: dict) -> set[str]:
        """Replay the same deltas when generating a restartable checkpoint."""
        if not isinstance(payload, dict):
            return set()
        if stream == "RaceControlMessages":
            return self._race_control(payload)
        if stream == "TrackStatus":
            interrupted = str(payload.get("Status", "1")) in INTERRUPTED
            if interrupted and not self.interrupted:
                self.pending_s3.clear()
                # Previous splits can still prove a complete lap, but a
                # flag-only delta must not promote or redisplay one of them.
                for raw in self.raw.values():
                    for slot in raw.values():
                        if "candidate" in slot:
                            slot["carry"] = slot.pop("candidate")
            self.interrupted = interrupted
        elif stream == "TimingData":
            self.set_part(payload.get("SessionPart"))
            lines = payload.get("Lines")
            if isinstance(lines, dict):
                for rn, row in lines.items():
                    if not isinstance(row, dict):
                        continue
                    self.observe_lap(rn, row)
                    if "Sectors" in row:
                        done = self.completed.get(rn, 0)
                        self.merge(
                            rn,
                            row["Sectors"],
                            lambda _idx, lap=done + 1: lap,
                            completed_lap=completed_sector_lap(row),
                        )
                    self.confirm_replacement(rn, row)
        return set()

    def observe_lap(self, rn: str, row: dict) -> bool:
        """Use the driver's completed lap, never the leader lap of a notice."""
        count = lap_count(row.get("NumberOfLaps"))
        if count is not None:
            # S3 can cross the line together with the incremented lap count
            # even if no LastLapTime is sent (e.g. an out-lap).
            sectors = row.get("Sectors")
            if count > self.completed.get(rn, 0) and isinstance(sectors, dict):
                split = sectors.get("2")
                if isinstance(split, dict) and split.get("Value"):
                    self.pending_s3[rn] = count
            self.completed[rn] = count
        lap = self.completed.get(rn)
        last = row.get("LastLapTime")
        if not lap or not isinstance(last, dict):
            return False
        value = last.get("Value")
        # A subsequent in-lap may have no lap number. It cannot replace a
        # previously identified lap in a delayed Race Control correction.
        if (
            count is None
            and value
            and lap in self.lap_times.get(rn, {})
            and self.lap_times[rn][lap] != value
        ):
            return False
        if isinstance(value, str) and value:
            times = self.lap_times.setdefault(rn, {})
            times[lap] = value
            candidate = self.raw.get(rn, {}).get(2, {}).get("candidate")
            if not candidate or candidate["lap"] != lap:
                self.pending_s3[rn] = lap
            if len(times) > 128:
                del times[next(iter(times))]
        if last.get("Deleted") is True:
            self.deleted.setdefault(rn, set()).add(lap)
            return True
        return False

    def confirm_replacement(self, rn: str, row: dict) -> bool:
        """After a deletion, flags may still compare against the removed lap."""
        if (
            "LastLapTime" not in row
            and "BestLapTime" not in row
            and "Sectors" not in row
        ):
            return False
        lap = self.completed.get(rn)
        deleted = self.deleted.get(rn, ())
        if not lap or lap in deleted:
            return False
        # The lap time can arrive a few frames before S3 and BestLapTime.
        value = self.lap_times.get(rn, {}).get(lap)
        if not value:
            return False
        slots = self.raw.get(rn, {})
        splits = [
            slot.get("candidate") or slot.get("carry")
            for slot in (slots.get(i, {}) for i in range(3))
        ]
        if any(not split or split["lap"] != lap for split in splits):
            return False
        official = _seconds(value)
        if official is None or sum(round(r["time"] * 1000) for r in splits) != round(
            official * 1000
        ):
            return False
        best = row.get("BestLapTime")
        confirmed_best = (
            deleted
            and isinstance(best, dict)
            and not best.get("Deleted")
            and best.get("Value") == value
        )
        for i, split in enumerate(splits):
            if confirmed_best:
                self._record(rn, i, {**split, "personal_fastest": True})
                continue
            # A later deletion can promote an unflagged split on an otherwise
            # ordinary lap. Keep only the quickest verified alternatives.
            rows = self.records.get(rn, {}).get(i)
            if not rows or any(r["lap"] == lap for r in rows):
                continue
            if any(r["personal_fastest"] and r["time"] <= split["time"] for r in rows):
                rows.append({**split, "personal_fastest": False})
                backups = [r for r in rows if not r["personal_fastest"]]
                if len(backups) > 3:
                    rows.remove(max(backups, key=lambda r: r["time"]))
        return bool(deleted)

    def merge(
        self,
        rn: str,
        sectors: object,
        lap_for: Callable,
        *,
        completed_lap: int | None = None,
    ) -> tuple[dict, dict]:
        """Process value and flag deltas once, independently of live visibility."""
        if isinstance(sectors, list):
            items = enumerate(sectors)
        elif isinstance(sectors, dict):
            items = sectors.items()
        else:
            return {}, {}
        updates, flags = {}, {}
        for key, delta in items:
            if str(key) not in ("0", "1", "2") or not isinstance(delta, dict):
                continue
            idx = int(key)
            slot = self.raw.setdefault(rn, {}).setdefault(
                idx, {"overall_fastest": False, "personal_fastest": False}
            )
            for field, attr in (
                ("PersonalFastest", "personal_fastest"),
                ("OverallFastest", "overall_fastest"),
            ):
                if field in delta:
                    slot[attr] = delta[field] is True
            if (
                delta.get("Stopped")
                or delta.get("Status") == 2048
                or delta.get("Deleted") is True
            ):
                slot.pop("candidate", None)
                slot.pop("carry", None)
                continue
            if "Value" in delta:
                slot.pop("carry", None)
                value = delta["Value"]
                value = value.strip() if isinstance(value, str) else ""
                seconds = _seconds(value)
                if seconds is None:
                    slot.pop("candidate", None)
                    continue
                lap = lap_for(idx)
                if idx == 1:
                    self.pending_s3.pop(rn, None)
                elif idx == 2:
                    lap = self.pending_s3.pop(rn, lap)
                candidate = {
                    "value": value,
                    "time": seconds,
                    "lap": completed_lap or lap,
                    "source": "current",
                }
                target = updates
            elif "PersonalFastest" in delta or "OverallFastest" in delta:
                candidate = slot.get("candidate")
                if not candidate:
                    continue
                target = flags
            else:
                continue
            data = {
                **candidate,
                "personal_fastest": slot["personal_fastest"],
                "overall_fastest": slot["overall_fastest"],
            }
            slot["candidate"] = target[idx] = data
            if data["personal_fastest"]:
                self._record(rn, idx, data, confirmed_lap=completed_lap)
        return updates, flags

    def _record(
        self, rn: str, idx: int, data: dict, *, confirmed_lap: int | None = None
    ) -> None:
        records = self.records.setdefault(rn, {}).setdefault(idx, [])
        if confirmed_lap is not None:
            # A partial first row can have provisionally placed this exact
            # split on the next lap. Keep genuine ties on earlier laps.
            for i, record in enumerate(records):
                if (
                    record["personal_fastest"]
                    and record["lap"] == confirmed_lap + 1
                    and record["time"] == data["time"]
                ):
                    records[i] = data
                    return
        deleted = self.deleted.get(rn, ())
        if any(
            r["personal_fastest"]
            and r["lap"] not in deleted
            and r["time"] <= data["time"]
            for r in records
        ):
            return
        records.append(data)
        if len(records) > _MAX_RECORDS:
            records.remove(max(records, key=lambda row: row["time"]))

    def best(self, rn: str, idx: int) -> dict | None:
        records = self.records.get(rn, {}).get(idx, ())
        deleted = self.deleted.get(rn, ())
        use_backups = deleted and any(
            r["lap"] in deleted and r["personal_fastest"] for r in records
        )
        return min(
            (
                row
                for row in records
                if row["lap"] not in deleted
                and (row["personal_fastest"] or use_backups)
            ),
            key=lambda row: row["time"],
            default=None,
        )

    def _race_control(self, payload: dict) -> set[str]:
        messages = payload.get("Messages", [payload])
        if isinstance(messages, dict):
            messages = list(messages.values())
        changed = set()
        if not isinstance(messages, list):
            return changed
        for item in messages:
            text = item.get("Message") if isinstance(item, dict) else None
            if not isinstance(text, str) or not (match := _LAP_NOTICE.search(text)):
                continue
            rn = match["driver"]
            number = _DRIVER_LAP.search(text)
            duration = match["time"]
            times = self.lap_times.get(rn, {})
            if number:
                lap = int(number[1])
                # Multi-day archives may replay earlier sessions' notices
                # before the driver's first lap. A pit lap can still be open.
                if lap > self.completed.get(rn, 0) + 1:
                    continue
                if duration and lap in times and times[lap] != duration:
                    continue
            elif duration:
                matches = [lap for lap, time in times.items() if time == duration]
                if len(matches) != 1:
                    continue
                lap = matches[0]
            else:
                continue
            deleted = self.deleted.setdefault(rn, set())
            if match["action"].upper() == "DELETED":
                deleted.add(lap)
            else:
                deleted.discard(lap)
            changed.add(rn)
        return changed

    def _checkpoint_times(self, rn: str, times: dict[int, str]) -> dict[int, str]:
        # A time-only notice must stay ambiguous across a seek if two laps
        # share a time. Include the last lap while its S3 may still be pending.
        laps = {self.completed.get(rn)}
        for rows in self.records.get(rn, {}).values():
            laps.update(row["lap"] for row in rows)
        relevant = {times[lap] for lap in laps if lap in times}
        return {lap: value for lap, value in times.items() if value in relevant}

    @staticmethod
    def _pack_slot(slot: dict) -> list:
        candidate = slot.get("candidate") or slot.get("carry") or {}
        return [
            slot["personal_fastest"],
            slot["overall_fastest"],
            candidate.get("value"),
            candidate.get("lap"),
            "carry" in slot,
        ]

    @staticmethod
    def _unpack_slot(row: list) -> dict:
        personal, overall, value, lap, carry = row
        slot = {"personal_fastest": personal, "overall_fastest": overall}
        if value:
            slot["carry" if carry else "candidate"] = {
                **slot,
                "time": _seconds(value),
                "value": value,
                "lap": lap,
                "source": "current",
            }
        return slot

    def snapshot(self) -> dict:
        """Keep checkpoint storage proportional to sector improvements."""
        return {
            "part": self.part,
            "interrupted": self.interrupted,
            "completed": self.completed.copy(),
            "pending_s3": self.pending_s3.copy(),
            "raw": {
                rn: {i: self._pack_slot(slot) for i, slot in sectors.items()}
                for rn, sectors in self.raw.items()
            },
            "records": {
                rn: {
                    i: [
                        [
                            r["value"],
                            r["lap"],
                            r["overall_fastest"],
                            r["personal_fastest"],
                        ]
                        for r in rows
                    ]
                    for i, rows in sectors.items()
                }
                for rn, sectors in self.records.items()
            },
            "deleted": {rn: sorted(laps) for rn, laps in self.deleted.items() if laps},
            "times": {
                rn: self._checkpoint_times(rn, times)
                for rn, times in self.lap_times.items()
            },
        }

    def restore(self, snapshot: dict) -> None:
        """Restore integer keys and detach mutable data from the saved checkpoint."""
        self.part = snapshot.get("part")
        self.interrupted = snapshot.get("interrupted", False)
        self.completed = dict(snapshot.get("completed", {}))
        self.pending_s3 = dict(snapshot.get("pending_s3", {}))
        self.raw = {
            rn: {int(i): self._unpack_slot(row) for i, row in sectors.items()}
            for rn, sectors in snapshot.get("raw", {}).items()
        }
        self.deleted = {
            rn: set(laps) for rn, laps in snapshot.get("deleted", {}).items()
        }
        self.lap_times = {
            rn: {int(lap): v for lap, v in times.items()}
            for rn, times in snapshot.get("times", {}).items()
        }
        self.records = {}
        for rn, sectors in snapshot.get("records", {}).items():
            for idx, rows in sectors.items():
                self.records.setdefault(rn, {})[int(idx)] = [
                    {
                        "time": _seconds(value),
                        "value": value,
                        "lap": lap,
                        "overall_fastest": overall,
                        "personal_fastest": personal,
                        "source": "current",
                    }
                    for value, lap, overall, personal in rows
                ]
