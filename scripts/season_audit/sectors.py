"""Reconstruct driver laps from the archive without using production reducers."""

from collections import defaultdict
from dataclasses import dataclass, field
import re

_DRIVER_LAP = re.compile(r"\bLAP (\d+)\b")
_TIME = re.compile(r"\bTIME (\d+:\d{2}\.\d{3})\b")


def _millis(value):
    minutes, _, seconds = value.rpartition(":")
    return int(minutes or 0) * 60000 + round(float(seconds) * 1000)


@dataclass
class _Lap:
    duration: str | None = None
    splits: dict[int, str] = field(default_factory=dict)
    pit_sectors: set[int] = field(default_factory=set)
    pit_entry: bool = False
    invalid: bool = False

    def complete(self):
        return (
            bool(self.duration)
            and self.splits.keys() == {0, 1, 2}
            and sum(_millis(v) for v in self.splits.values()) == _millis(self.duration)
        )


class SectorEvidence:
    """One driver in one session. Match notices to the driver's own lap count."""

    def __init__(self):
        self.laps = defaultdict(_Lap)
        self.completed = 0
        self.in_pit = False
        self.sources = defaultdict(dict)
        self.notices = []

    def timing(self, row, line, track):
        finish = int(row.get("NumberOfLaps") or 0)
        current = self.completed + 1
        if "InPit" in row:
            self.in_pit = row["InPit"]
            if self.in_pit:
                self.laps[current].pit_entry = True
        sectors = row.get("Sectors") or {}
        for key, split in (
            sectors.items() if isinstance(sectors, dict) else enumerate(sectors)
        ):
            if not isinstance(split, dict) or not str(key).isdecimal():
                continue
            idx = int(key)
            number = finish if idx == 2 and finish else current
            lap = self.laps[number]
            value = split.get("Value")
            if (
                split.get("Stopped")
                or split.get("Deleted")
                or split.get("Status") == 2048
            ):
                lap.splits.pop(idx, None)
            elif value:
                self.sources[idx, value][number] = (line, track)
                lap.splits[idx] = value
                if self.in_pit:
                    lap.pit_sectors.add(idx)
            elif "Value" in split:
                lap.splits.pop(idx, None)
        if finish:
            self.completed = finish
        last = row.get("LastLapTime") or {}
        if self.completed and last:
            lap = self.laps[self.completed]
            if last.get("Value") and (finish or not lap.duration):
                lap.duration = last["Value"]
            if isinstance(last.get("Deleted"), bool):
                lap.invalid = last["Deleted"]

    def notice(self, text, line):
        """Keep stream order, including a later reinstatement without a lap number."""
        number = _DRIVER_LAP.search(text)
        duration = _TIME.search(text)
        if number and int(number[1]) > self.completed + 1:
            return  # A previous session can appear at the start of a multi-day dump.
        if (
            not number
            and duration
            and not any(lap.duration == duration[1] for lap in self.laps.values())
        ):
            return
        if number or duration:
            self.notices.append(
                (
                    int(number[1]) if number else None,
                    duration[1] if duration else None,
                    "REINSTATED" in text,
                    line,
                )
            )

    def deletions(self):
        removed = {}
        for number, duration, reinstated, line in self.notices:
            if number is not None:
                lap = self.laps.get(number)
                if lap is None or (duration and duration != lap.duration):
                    continue
                if not duration and not reinstated and not lap.pit_entry:
                    continue
                reason = "deleted_lap_and_time" if duration else "deleted_pit_lap"
            else:
                matches = [
                    n for n, lap in self.laps.items() if lap.duration == duration
                ]
                if reinstated:
                    for n in matches:
                        removed.pop(n, None)
                    continue
                if len(matches) != 1:
                    continue
                number = matches[0]
                reason = "deleted_time"
            if reinstated:
                removed.pop(number, None)
            else:
                removed[number] = (reason, line)
        return removed

    def compare(self, idx, expected, reported):
        """Explain a difference only when a unique split can be tied to a deletion."""
        sources = self.sources.get((idx, expected), {})
        proof = {"reason": "unresolved" if sources else "source_gap"}
        removed = self.deletions()
        if len(sources) == 1:
            number, (line, track) = next(iter(sources.items()))
            lap = self.laps[number]
            proof.update(source_lap=number, line=line, status=track)
            if number in removed:
                reason, control = removed[number]
                # Leaving the pits can clear the display without a timed lap.
                if reason == "deleted_pit_lap" or (
                    lap.splits.get(idx) == expected and lap.complete()
                ):
                    proof.update(reason=reason, control_line=control)
        if expected != reported:
            faster = [
                (_millis(lap.splits[idx]), number)
                for number, lap in self.laps.items()
                if number not in removed
                and not lap.invalid
                and idx not in lap.pit_sectors
                and lap.complete()
                and (not reported or _millis(lap.splits[idx]) < _millis(reported))
            ]
            if faster:
                _, n = min(faster)
                proof["faster_candidate"] = {
                    "lap": n,
                    "value": self.laps[n].splits[idx],
                }
        return proof


def sector_check(evidence, idx, stats, reported):
    """Report retained deletions even if the integration agrees with TimingStats."""
    proof = evidence.compare(idx, stats, reported)
    deleted = proof["reason"].startswith("deleted_")
    if stats == reported:
        return ("retained_deleted_sector" if deleted else None), proof
    if "faster_candidate" in proof:
        return "faster_complete_sector", proof
    if proof["reason"] == "source_gap":
        return "sector_source_gap", proof
    if deleted:
        if reported:
            replacement = evidence.compare(idx, reported, reported)
            if replacement["reason"] == "source_gap":
                return "replacement_source_gap", proof
            if replacement["reason"].startswith("deleted_"):
                proof["replacement"] = replacement
                return "retained_deleted_sector", proof
        return None, proof
    return "sector_vs_stats", proof
