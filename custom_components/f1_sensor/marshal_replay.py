"""Immutable marshal flag changes derived from one complete replay cache."""

from __future__ import annotations

from bisect import bisect_right
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta
import hashlib
import json
from operator import itemgetter
import re
from typing import TYPE_CHECKING

from .marshal_flags import (
    Frame,
    MarshalFlags,
    MarshalSnapshot,
    fresh_messages,
    indexed_messages,
)
from .marshal_replay_checksums import REVIEWED_RACE_CONTROL

if TYPE_CHECKING:
    from .replay_mode import ReplayIndex

# Resolve ties in the same order as the offline source audit. The cache's file
# merge order can put a track clear ahead of the start at the very same offset.
_ORDER = {
    "SessionInfo": 0,
    "SessionData": 1,
    "SessionStatus": 2,
    "TrackStatus": 3,
    "RaceControlMessages": 4,
}
# Skip large unrelated timing and position payloads in the compact replay format.
_HEADER = re.compile(rb'^\{"t":\d+,"s":"(\w+(?:\.z)?)","p":')
_TRACK_CODES = {
    "AllClear": "1",
    "Yellow": "2",
    "SCDeployed": "4",
    "Red": "5",
    "VSCDeployed": "6",
    "VSCEnding": "7",
}


@dataclass(frozen=True, slots=True)
class MarshalEvent:
    """A reviewed historical meeting, independent of any drawable geometry."""

    season: int
    meeting: str
    sectors: int
    path_prefix: str


# Some meetings supply sector numbers without a reviewed map.
_EVENTS = {
    "63": MarshalEvent(2025, "1257", 18, "2025/2025-04-13_Bahrain_Grand_Prix/"),
    "149": MarshalEvent(2025, "1258", 22, "2025/2025-04-20_Saudi_Arabian_Grand_Prix/"),
    "10": MarshalEvent(2026, "1279", 20, "2026/2026-03-08_Australian_Grand_Prix/"),
    "49": MarshalEvent(2026, "1280", 20, "2026/2026-03-15_Chinese_Grand_Prix/"),
    "46": MarshalEvent(2026, "1281", 29, "2026/2026-03-29_Japanese_Grand_Prix/"),
    "151": MarshalEvent(2026, "1284", 21, "2026/2026-05-03_Miami_Grand_Prix/"),
    "23": MarshalEvent(2026, "1285", 15, "2026/2026-05-24_Canadian_Grand_Prix/"),
    "22": MarshalEvent(2026, "1286", 19, "2026/2026-06-07_Monaco_Grand_Prix/"),
    "19": MarshalEvent(2026, "1288", 16, "2026/2026-06-28_Austrian_Grand_Prix/"),
    "2": MarshalEvent(2026, "1289", 17, "2026/2026-07-05_British_Grand_Prix/"),
    "7": MarshalEvent(2026, "1290", 21, "2026/2026-07-19_Belgian_Grand_Prix/"),
    "4": MarshalEvent(2026, "1291", 20, "2026/2026-07-26_Hungarian_Grand_Prix/"),
    "39": MarshalEvent(2026, "1293", 17, "2026/2026-09-06_Italian_Grand_Prix/"),
    "153": MarshalEvent(2026, "1294", 26, "2026/2026-09-13_Spanish_Grand_Prix/"),
    "144": MarshalEvent(2026, "1295", 21, "2026/2026-09-26_Azerbaijan_Grand_Prix/"),
    "61": MarshalEvent(2026, "1296", 16, "2026/2026-10-11_Singapore_Grand_Prix/"),
    "9": MarshalEvent(2026, "1297", 20, "2026/2026-10-25_United_States_Grand_Prix/"),
    "65": MarshalEvent(2026, "1298", 16, "2026/2026-11-01_Mexico_City_Grand_Prix/"),
    "14": MarshalEvent(2026, "1299", 16, "2026/2026-11-08_São_Paulo_Grand_Prix/"),
    "152": MarshalEvent(2026, "1300", 21, "2026/2026-11-21_Las_Vegas_Grand_Prix/"),
    "150": MarshalEvent(2026, "1301", 20, "2026/2026-11-29_Qatar_Grand_Prix/"),
    "70": MarshalEvent(2026, "1302", 30, "2026/2026-12-06_Abu_Dhabi_Grand_Prix/"),
}


def marshal_event(
    circuit: str | None, meeting: str | None, path: str | None, start: str | None
) -> MarshalEvent | None:
    """Reject other meetings at the same circuit, including tests and future seasons."""
    event = _EVENTS.get(circuit or "")
    if (
        event is None
        or meeting != event.meeting
        or not isinstance(path, str)
        or not path.startswith(event.path_prefix)
        or not (start or "").startswith(f"{event.season}-")
    ):
        return None
    return event


@dataclass(frozen=True, slots=True)
class MarshalTimeline:
    """Only keep changes, never an extra copy of the race history."""

    circuit_key: str
    changes: tuple[tuple[int, MarshalSnapshot], ...]

    def at(self, position_ms: int) -> MarshalSnapshot:
        """Return the last change at or before the requested playhead."""
        row = bisect_right(self.changes, position_ms, key=itemgetter(0))
        return self.changes[max(0, row - 1)][1]


def _read_frames(index: ReplayIndex, counts: dict) -> list[Frame]:
    """Reject missing streams, dropped source rows and truncated frame files."""
    for feed in _ORDER:
        parsed = counts[feed]
        if (
            type(parsed["accepted"]) is not int
            or parsed["accepted"] <= 0
            or type(parsed["invalid"]) is not int
            or parsed["invalid"] != 0
        ):
            raise ValueError("Incomplete marshal source")
    frames = []
    observed = Counter()
    total = 0
    with index.frames_file.open("rb") as source:
        for line in source:
            total += 1
            header = _HEADER.match(line)
            if header and header[1].decode("ascii") not in _ORDER:
                continue
            row = json.loads(line)
            feed = row["s"]
            if feed not in _ORDER:
                continue
            ms, payload = row["t"], row["p"]
            if (
                type(ms) is not int
                or ms < 0
                or ms > index.duration_ms
                or (frames and ms < frames[-1][0])
                or not isinstance(payload, dict)
            ):
                raise ValueError("Invalid marshal history")
            if feed in ("TrackStatus", "SessionStatus") and "Status" not in payload:
                raise ValueError("Missing status")
            if feed == "RaceControlMessages" and not isinstance(
                payload.get("Messages"), (dict, list)
            ):
                raise ValueError("Missing Race Control history")
            observed[feed] += 1
            frames.append((ms, feed, payload))
    if total != index.total_frames or any(
        counts[feed]["accepted"] != observed[feed] for feed in _ORDER
    ):
        raise ValueError("Incomplete marshal history")
    return sorted(frames, key=lambda row: (row[0], _ORDER[row[1]]))


def _race_control_digest(frames: list[Frame]) -> str:
    """Match the reviewed stream regardless of formatting and unrelated prose."""
    rows = []
    for ms, feed, payload in frames:
        if feed != "RaceControlMessages":
            continue
        messages = [
            (
                number,
                item.get("Utc"),
                item.get("Category"),
                item.get("Scope"),
                item.get("Sector"),
                item.get("Flag"),
            )
            for number, item in indexed_messages(payload["Messages"])
        ]
        rows.append((ms, messages))
    data = json.dumps(rows, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(data.encode()).hexdigest()


def _start_at(frames: list[Frame], start_ms: int, info: dict) -> datetime:
    """Require a dated start at exactly the replay start."""
    offset = info["GmtOffset"]
    if not offset.startswith(("+", "-")):
        offset = "+" + offset
    scheduled = datetime.fromisoformat(info["StartDate"] + offset)
    started = False
    dates = set()
    for ms, feed, row in frames:
        if ms != start_ms:
            continue
        if feed == "SessionStatus" and row["Status"] == "Started":
            started = True
        if feed == "SessionData":
            rows = row.get("StatusSeries", [])
            for entry in rows.values() if isinstance(rows, dict) else rows:
                if entry.get("SessionStatus") == "Started":
                    stamp = datetime.fromisoformat(entry["Utc"])
                    if (
                        stamp.tzinfo
                        and stamp.astimezone(scheduled.tzinfo).date()
                        == scheduled.date()
                    ):
                        dates.add(stamp)
    if not started or len(dates) != 1:
        raise ValueError("Missing or ambiguous replay start")
    return dates.pop()


def _validate_status_changes(frames: list[Frame], start_ms: int) -> None:
    """Detect lost finishes and clears even when they went missing before indexing."""
    series = {"SessionStatus": [], "TrackStatus": []}
    streams = {"SessionStatus": [], "TrackStatus": []}
    last_index = None
    for ms, feed, row in frames:
        if ms < start_ms:
            continue
        if ms == start_ms:
            # The start snapshot can include the previous day (Mexico City).
            # Anchor to its last index without replaying the older statuses.
            if feed == "SessionData":
                initial = indexed_messages(row.get("StatusSeries", []))
                if initial:
                    last_index = initial[-1][0]
            continue
        if feed in streams:
            streams[feed].append((ms, row["Status"]))
        elif feed == "SessionData":
            for number, entry in indexed_messages(row.get("StatusSeries", [])):
                # Both feeds can lose the same clear before indexing.
                if last_index is None or number != last_index + 1:
                    raise ValueError("Incomplete replay status sequence")
                last_index = number
                if ("SessionStatus" in entry) == ("TrackStatus" in entry):
                    raise ValueError("Missing or ambiguous replay status")
                if "SessionStatus" in entry:
                    series["SessionStatus"].append((ms, entry["SessionStatus"]))
                else:
                    series["TrackStatus"].append(
                        (ms, _TRACK_CODES[entry["TrackStatus"]])
                    )
    if series != streams:
        raise ValueError("Inconsistent replay status history")
    # A shared cutoff can leave a consecutive but unfinished sequence.
    phases = series["SessionStatus"]
    if not phases or phases[-1][1] not in {"Finished", "Aborted", "Finalised", "Ends"}:
        raise ValueError("Unfinished replay status history")


def build_marshal_timeline(index: ReplayIndex, counts: dict) -> MarshalTimeline | None:
    """Read an indexed pilot session in the executor. Missing proof disables only flags."""
    try:
        info = index.initial_state["SessionInfo"]
        session_key = str(info["Key"])
        meeting = info["Meeting"]
        circuit_key = str(meeting["Circuit"]["Key"])
        event = marshal_event(
            circuit_key, str(meeting["Key"]), info["Path"], info["StartDate"]
        )
        if (
            event is None
            or not session_key.isdecimal()
            or index.session_id != f"{event.season}_{event.meeting}_{session_key}"
            or index.archive_identity.get("status") != "matched"
        ):
            return None
        # A truncated source can produce a self-consistent cache. Reject
        # unreviewed sessions and known row-count mismatches before file I/O.
        reviewed = REVIEWED_RACE_CONTROL.get(index.session_id)
        if reviewed is None or counts["RaceControlMessages"]["accepted"] != reviewed[0]:
            return None
        frames = _read_frames(index, counts)
        start_ms = index.session_started_at_ms
        started = _start_at(frames, start_ms, info)
        _validate_status_changes(frames, start_ms)
        # A timestamp from a later session must not suppress valid flags.
        # Allow clock skew at the tail and retain older pre-start bulletins.
        latest = started + timedelta(
            milliseconds=index.duration_ms - start_ms, minutes=1
        )
        flags = MarshalFlags(
            session_key,
            not_before=started,
            start_position_ms=start_ms,
        )
        changes = [(0, flags.snapshot)]
        messages: list[tuple] = []
        for ms, feed, row in frames:
            if feed == "SessionData":
                continue
            if feed == "RaceControlMessages":
                row = fresh_messages(row, messages, latest=latest)
                # Check the bulletin itself. An invalid CLEAR can leave a
                # previous flag active without ever appearing in the snapshot.
                for item in row["Messages"].values():
                    if item.get("Scope") == "Sector":
                        sector = item.get("Sector")
                        if type(sector) is not int or not 1 <= sector <= event.sectors:
                            return None
            if feed == "SessionInfo":
                if (
                    row["Meeting"]["Key"] != meeting["Key"]
                    or str(row["Meeting"]["Circuit"]["Key"]) != circuit_key
                    or any(
                        row.get(k) != info.get(k)
                        for k in ("Key", "Path", "StartDate", "GmtOffset")
                    )
                ):
                    return None
            flags.observe(feed, row, position_ms=ms)
            snapshot = flags.snapshot
            if snapshot != changes[-1][1]:
                changes.append((ms, snapshot))
        if _race_control_digest(frames) != reviewed[1]:
            return None
        return MarshalTimeline(circuit_key, tuple(changes))
    except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError):
        return None
