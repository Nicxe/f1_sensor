"""Reconstruct Track Limits violations from dated Race Control messages."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
import re

from .archive import race_start_ms, records

_FIELDS = ("total_deletions", "total_warnings", "total_penalties", "by_driver")
_CAR = re.compile(r"CAR (\d+) \(([A-Z]{2,3})\)")
_LOCATION = re.compile(r"AT (?:TURN (\d+)|PIT ENTRY) LAP (\d+)\b")


def details(key, attrs):
    """Compare every violation, excluding HA presentation and local write time."""
    if key != "track_limits":
        return {}
    return {field: attrs[field] for field in _FIELDS if field in attrs}


@dataclass(frozen=True)
class _Event:
    offset: int
    line: int
    kind: str
    number: str = ""
    tla: str = ""
    violation: dict | None = None


def _schedule(folder):
    first = next(records(folder, "SessionInfo"), None)
    if first is None:
        raise ValueError(f"No SessionInfo for {folder.name}")
    info = first[3]
    offset = info["GmtOffset"]
    if not offset.startswith(("+", "-")):
        offset = "+" + offset
    return datetime.fromisoformat(info["StartDate"] + offset)


def _classify(offset, line, text, item):
    """Separate the reported infringement from its consequences and inquiries."""
    if "NEXT LAP" in text or "PENALTY SERVED" in text or "INCIDENT INVOLVING" in text:
        return None
    notice, sep, where = text.partition(" - TRACK LIMITS")
    car = _CAR.search(notice)
    unknown = _Event(offset, line, "uncertain")
    if not sep or not car:
        return unknown
    before, after = notice[: car.start()], notice[car.end() :]
    violation = {"utc": item["Utc"], "lap": item.get("Lap"), "turn": None}
    if not before and re.fullmatch(r" (?:TIME [\d:.]+|LAP) DELETED", after):
        # The envelope's Lap is the leader's lap at announcement time.
        location = _LOCATION.match(where.strip())
        if not location:
            return unknown
        turn, lap = location.groups()
        violation.update(
            type="time_deleted", lap=int(lap), turn=int(turn) if turn else None
        )
    elif before == "BLACK AND WHITE FLAG FOR ":
        violation.update(type="warning")
    elif penalty := re.fullmatch(
        r"(?:FIA STEWARDS: )?(\d+ SECOND TIME PENALTY) FOR ", before
    ):
        violation.update(type="penalty", penalty=penalty[1])
    else:
        return unknown
    return _Event(offset, line, violation["type"], car[1], car[2], violation)


def _events(folder, start, end, schedule):
    """Use arrival time for visibility and UTC for session membership and deduplication."""
    cutoff = schedule - timedelta(hours=1)
    seen = set()
    observed = False
    for ms, line, _, row in records(folder, "RaceControlMessages"):
        offset = ms - start
        if offset > end:
            break
        messages = row.get("Messages") or []
        for item in messages.values() if isinstance(messages, dict) else messages:
            text = (item.get("Message") or "").strip().upper()
            if not text:
                continue
            try:
                when = datetime.fromisoformat(item.get("Utc") or "")
            except ValueError:
                when = None
            if when and when.tzinfo is None:
                when = when.replace(tzinfo=UTC)
            if not observed and (not when or when >= cutoff):
                yield _Event(offset, line, "observed")
                observed = True
            if "TRACK LIMITS" not in text or (when, text) in seen:
                continue
            seen.add((when, text))
            if when is None:
                yield _Event(offset, line, "uncertain")
            elif when < cutoff:
                yield _Event(offset, line, "stale")
            elif event := _classify(offset, line, text, item):
                yield event


def _snapshot(events, end):
    lines, excluded, uncertain = [], [], []
    observed = None
    by_driver = {}
    for event in events:
        if event.offset > end:
            break
        if event.kind == "observed":
            observed = event.line
        elif event.kind == "stale":
            excluded.append(event.line)
        elif event.kind == "uncertain":
            uncertain.append(event.line)
        else:
            driver = by_driver.setdefault(
                event.tla,
                {"racing_number": event.number, "violations": []},
            )
            if driver["racing_number"] != event.number:
                uncertain.append(event.line)
            driver["violations"].append(event.violation)
            lines.append(event.line)
    for driver in by_driver.values():
        violations = driver["violations"]
        penalties = [v["penalty"] for v in violations if v["type"] == "penalty"]
        driver.update(
            deletions=sum(v["type"] == "time_deleted" for v in violations),
            warning=any(v["type"] == "warning" for v in violations),
            penalty=penalties[-1] if penalties else None,
        )
    drivers = by_driver.values()
    attrs = {
        "by_driver": by_driver,
        "total_deletions": sum(d["deletions"] for d in drivers),
        "total_warnings": sum(d["warning"] for d in drivers),
        "total_penalties": sum(d["penalty"] is not None for d in drivers),
    }
    total = attrs["total_deletions"] + attrs["total_warnings"]
    audit = {
        "expected": None if uncertain or not observed else total,
        "source_lines": lines,
        "excluded_lines": excluded,
        "uncertain_lines": uncertain,
    }
    if uncertain:
        product = {"gap": f"RaceControlMessages:{uncertain[0]} unsupported notice"}
    elif not observed:
        product = {"gap": "No current Race Control messages"}
    else:
        product = {
            "state": str(total),
            "status": "ready",
            "source": "RaceControlMessages:" + ",".join(map(str, lines or [observed])),
            "attrs": attrs,
        }
    return audit, product


def counts(folder: Path):
    """Expose the original paired comparison's line evidence and expected count."""
    schedule = _schedule(folder)
    start = race_start_ms(folder, schedule)
    events = list(_events(folder, start, 748000, schedule))
    return {str(s): _snapshot(events, s * 1000)[0] for s in (60, 120, 748)}


def reference(folder: Path, start_ms: int, seconds: tuple[int, ...]):
    """Rebuild the public count and driver history separately at each sample."""
    offsets = {str(s): round(s * 1000) for s in seconds}
    events = list(_events(folder, start_ms, max(offsets.values()), _schedule(folder)))
    return {
        key: {"track_limits": _snapshot(events, ms)[1]} for key, ms in offsets.items()
    }


def boundary_points(folder: Path, start_ms: int, until_ms: int = 748000):
    """Sample each new event at the exact millisecond and either side of it."""
    return [
        {
            "product": "track_limits",
            "driver": event.number,
            "line": event.line,
            "offset_ms": event.offset + delta,
            "phase": event.kind + suffix,
        }
        for event in _events(folder, start_ms, until_ms, _schedule(folder))
        if event.violation and event.offset >= 0
        for delta, suffix in ((-1, "_before"), (0, ""), (1000, "_after"))
        if 0 <= event.offset + delta <= until_ms
    ]
