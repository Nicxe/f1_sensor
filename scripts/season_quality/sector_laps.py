"""Cross-check sector lap labels against the original driver timing deltas."""

import asyncio
from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
from itertools import groupby
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from scripts.season_audit.archive import records

# The order also breaks ties between streams. Preserve line order within a feed.
_STREAMS = ("SessionInfo", "TrackStatus", "TimingData", "TimingAppData")
_TIMING = {"NumberOfLaps", "LastLapTime", "InPit", "PitOut", "Sectors", "BestLapTime"}
_INTERRUPTED = {"2", "3", "4", "5", "6", "7"}
# The card reads nested split details before falling back to flat attributes.
_NESTED = {"sectors.current_lap": "sector_current_lap"}
for _field in ("sector_1", "sector_2", "sector_3"):
    _NESTED[f"sectors.current.{_field}.time"] = _field
    _NESTED[f"sectors.current.{_field}.lap"] = _field + "_lap"


def _millis(value):
    minutes, _, seconds = str(value).rpartition(":")
    return int(minutes or 0) * 60000 + round(float(seconds) * 1000)


def _events(folder):
    """Keep only sector-relevant changes. Drivers have independent lap counters."""
    shared = []
    session_keys = set()
    drivers = defaultdict(list)
    for stream in _STREAMS:
        found = False
        for ms, line, stamp, payload in records(folder, stream):
            head = (ms, stream, line, stamp)
            if stream == "SessionInfo":
                key = str(payload.get("Key") or "").strip()
                if key:
                    session_keys.add(key)
                    found = True
                name = payload.get("Name")
                date = payload.get("StartDate")
                if (
                    len(session_keys) > 1
                    or (name and name.replace(" ", "_") != folder.name[11:])
                    or (date and date[:10] != folder.name[:10])
                ):
                    raise ValueError(f"{folder.name}: inconsistent SessionInfo:{line}")
                shared.append((*head, payload))
            elif stream == "TrackStatus":
                found |= "Status" in payload
                shared.append((*head, payload))
            else:
                if "SessionPart" in payload:
                    shared.append((*head, {"SessionPart": payload["SessionPart"]}))
                for driver, row in payload.get("Lines", {}).items():
                    if not isinstance(row, dict):
                        continue
                    found = True
                    if stream == "TimingAppData":
                        if "Stints" not in row:
                            continue
                    else:
                        row = {k: v for k, v in row.items() if k in _TIMING}
                        sectors = row.get("Sectors")
                        if isinstance(sectors, dict):
                            # Mini-sector colours alone cannot finish a sector.
                            if not any(
                                set(d) - {"Segments"}
                                for d in sectors.values()
                                if isinstance(d, dict)
                            ):
                                row.pop("Sectors")
                        if not row:
                            continue
                    drivers[driver].append((*head, {"Lines": {driver: row}}))
        if not found:
            raise ValueError(f"{folder.name}: no usable {stream} records")
    return shared, drivers


def _splits(row):
    sectors = row.get("Sectors") or {}
    for key, delta in (
        enumerate(sectors) if isinstance(sectors, list) else sectors.items()
    ):
        if not isinstance(delta, dict) or str(key) not in ("0", "1", "2"):
            continue
        if delta.get("Deleted") or delta.get("Stopped") or delta.get("Status") == 2048:
            yield int(key), None
        elif "Value" in delta:
            yield int(key), _millis(delta["Value"]) if delta["Value"] else None


@dataclass(frozen=True)
class _Split:
    lap: int
    value: int
    line: int


class _Evidence:
    """Infer lap identity from chronology and exact sums, never from the product."""

    def __init__(self):
        self.count = 0
        self.counter = None
        self.total = None
        self.splits = {}
        self.finish = None
        self.unproven = []

    def observe(self, row, ms, line, counts):
        last = row.get("LastLapTime", {})
        if "Value" in last:
            self.total = (ms, _millis(last["Value"])) if last["Value"] else None
        number = row.get("NumberOfLaps")
        values = dict(_splits(row))
        if number is not None:
            number = int(number)
            if self.count and number > self.count + 1:
                counts["counter_jumps"] += 1
            if number != self.count:
                self.counter = (line, ms)
                self.count = number

        expected = {}
        complete = (
            number
            and all(values.get(i) for i in range(3))
            and last.get("Value")
            and sum(values.values()) == self.total[1]
        )
        for idx, value in sorted(values.items()):
            if not value:
                self.splits.pop(idx, None)
                continue
            counts["source_splits"] += 1
            # A counter and early splits in one partial snapshot do not say
            # whether the splits belong to that finish or the following lap.
            if complete:
                lap = number
            elif number and (values.get(0) or values.get(1)):
                lap = None
            elif idx < 2:
                lap = self.count + 1
            else:
                lap = self._finish(number, value, line, ms, counts)
            if not lap:
                self.unproven.append((line, idx + 1, ms, value))
                counts["unproven"] += 1
                self.splits.pop(idx, None)
                continue
            self.splits[idx] = _Split(lap, value, line)
            if idx == 2:
                self.finish = self.splits[idx]
            expected[idx] = (lap, value)
        return expected

    def _finish(self, number, value, line, ms, counts):
        if number:
            # An official finish can skip a lap, even with an exact sum.
            return number
        first, second = self.splits.get(0), self.splits.get(1)
        if (
            second
            and self.counter
            and second.line < self.counter[0] <= line
            and second.lap == self.count
            and 0 <= ms - self.counter[1] < 2000
        ):
            counts["late_s3"] += 1
            return self.count
        if (
            first
            and second
            and self.total
            and first.line < second.line < line
            and first.lap == second.lap
            and 0 <= ms - self.total[0] <= 2000
            and first.value + second.value + value == self.total[1]
        ):
            counts["matched_total"] += 1
            return second.lap
        # A previous in-lap can be repeated after the counter catches up.
        previous = self.finish
        if (
            previous
            and previous.lap == self.count
            and value == previous.value
            and (not second or second.line < previous.line)
        ):
            return self.count
        return None


def _sensor(hass, coordinator, session):
    from custom_components.f1_sensor.sensor import F1DriverPositionsSensor

    sensor = F1DriverPositionsSensor(coordinator, "positions", "audit", "F1")
    sensor.hass = hass
    sensor._session_info_coordinator = session
    return sensor


def _project(sensor, driver):
    sensor._update_from_coordinator(initial=True)
    row = next(
        (
            d
            for d in sensor.extra_state_attributes["drivers"]
            if d["racing_number"] == driver
        ),
        {},
    )
    attrs = sensor.extra_state_attributes
    sectors = row.get("sectors") or {}
    current = sectors.get("current") or {}
    result = {key: row.get(key) for key in _NESTED.values()}
    result.update(
        {
            "completed_laps": row.get("completed_laps"),
            "session_key": sensor.coordinator._live_session_key,
            "session_type": attrs.get("lap_history_session_type"),
            "session_part": attrs.get("current_qualifying_part"),
            "sectors.current_lap": sectors.get("current_lap", "missing"),
        }
    )
    for name in ("sector_1", "sector_2", "sector_3"):
        split = current.get(name) or {}
        for attr in ("time", "lap"):
            result[f"sectors.current.{name}.{attr}"] = split.get(attr, "missing")
    return result


def _context(session, part):
    """The driver sensor exposes session type and qualifying part, not the key."""
    return {
        "session_key": str(session.data["Key"]).strip(),
        "session_type": session.data.get("Type"),
        "session_part": 1 if part == 0 else part,
    }


def _candidate(bests, driver, index):
    split = bests.raw.get(driver, {}).get(index, {}).get("candidate") or {}
    value = split.get("time")
    return [split.get("lap"), _millis(value) if value is not None else None]


async def _restore(hass, session, state, driver):
    """Read the actual replay checkpoint through the driver's snapshot callbacks."""
    from custom_components.f1_sensor import LiveDriversCoordinator
    from custom_components.f1_sensor.signalr import timing_source_payload

    restored = LiveDriversCoordinator(hass, session)
    try:
        restored._handle_live_state(True, "replay")
        for stream, callback in (
            ("SessionInfo", restored._on_sessioninfo),
            ("LapHistory", restored._on_lap_history),
            ("TrackStatus", restored._on_trackstatus),
            ("TimingAppData", restored._on_timingapp),
            ("TimingData", restored._on_timingdata),
        ):
            if stream in state:
                callback(timing_source_payload(stream, state[stream], snapshot=True))
        return _project(_sensor(hass, restored, session), driver)
    finally:
        await restored.async_close()


def _source_check(
    sensor, replay, location, expected, count, counts, findings, phase, context
):
    """Check time, sector label, current lap and counter as distinct evidence."""
    driver = location["driver"]
    live = sensor.coordinator._sector_bests
    interrupted = location["status"] in _INTERRUPTED
    actual = _project(sensor, driver)
    counts["sensor_checks"] += 1
    for idx, (lap, value) in expected.items():
        field = f"sector_{idx + 1}"
        visible = None if interrupted else lap
        wanted = {
            "live": [lap, value],
            "replay": [lap, value],
            field: None if interrupted else value,
            field + "_lap": visible,
            "sector_current_lap": visible,
        }
        got = {
            "live": _candidate(live, driver, idx),
            "replay": _candidate(replay, driver, idx),
            field: _millis(actual[field]) if actual[field] is not None else None,
            field + "_lap": actual[field + "_lap"],
            "sector_current_lap": actual["sector_current_lap"],
        }
        wanted.update(context)
        got.update({key: actual[key] for key in context})
        for key, flat in _NESTED.items():
            if flat in wanted:
                wanted[key] = wanted[flat]
                value = actual[key]
                if flat == field and isinstance(value, (float, int)):
                    value = _millis(value)
                got[key] = value
        # Stint echoes can advance the public completed_laps independently.
        # Only the timing reducers track the source counter verbatim.
        if count:
            wanted["counters"] = [count, count]
            got["counters"] = [live.completed.get(driver), replay.completed.get(driver)]
        if wanted != got:
            if phase == "row":
                counts["replay_mismatches"] += int(wanted["replay"] != got["replay"])
            findings.append(
                {
                    "code": "sector_lap.source",
                    **location,
                    "phase": phase,
                    "sector": idx + 1,
                    "expected": wanted,
                    "actual": got,
                }
            )


def _pit_exit_clear(row):
    """Distinguish a blank finish on exit from absent or flag-only slots."""
    if row.get("PitOut") is not True:
        return False
    sectors = row.get("Sectors") or {}
    if isinstance(sectors, list):
        finish = sectors[2] if len(sectors) > 2 else None
    else:
        finish = sectors.get("2")
    return isinstance(finish, dict) and finish.get("Value") == ""


def _checkpoint_fields(row, expected, evidence):
    """Inspect pit sequences, delayed finishes and the first split after a stop.

    A merged snapshot may retain earlier splits of a complete lap. Only compare
    S1/S2 at their own updates, not their visibility after the finish.
    """
    if not (
        ("NumberOfLaps" in row and 2 not in expected)
        or (2 in expected and not row.get("NumberOfLaps"))
        or (row.get("LastLapTime", {}).get("Value") and not row.get("NumberOfLaps"))
        or (1 in expected and 0 not in evidence.splits)
    ):
        return set()
    fields = {"sector_3", "sector_3_lap"}
    if expected:
        fields.add("sector_current_lap")
    if 1 in expected:
        fields.update(("sector_2", "sector_2_lap"))
    return fields


def _check_views(
    continuous, restored, fields, cleared, location, context, counts, findings
):
    """Check both sensor projections even if the two playback paths agree."""
    if cleared:
        # At pit exit an explicit empty S3 is authoritative even
        # when the source never supplied an S1 for this lap.
        counts["pit_exit_clears"] += 1
        wanted = {
            "sector_3": None,
            "sector_3_lap": None,
            "sectors.current.sector_3.time": None,
            "sectors.current.sector_3.lap": None,
            **context,
        }
        actual = {
            "continuous": {k: continuous[k] for k in wanted},
            "checkpoint": {k: restored[k] for k in wanted},
        }
        if any(view != wanted for view in actual.values()):
            findings.append(
                {
                    "code": "sector_lap.pit_exit_clear",
                    **cleared,
                    "expected": dict.fromkeys(actual, wanted),
                    "actual": actual,
                }
            )
    elif any(continuous[k] != restored[k] for k in fields):
        findings.append(
            {
                "code": "sector_lap.checkpoint",
                **location,
                "expected": continuous,
                "actual": restored,
            }
        )
    else:
        # Even when both flat views agree, a restored snapshot may
        # carry a different card-facing time, lap or session.
        for channel, view in (
            ("continuous", continuous),
            ("checkpoint", restored),
        ):
            wanted = {key: view[flat] for key, flat in _NESTED.items()}
            wanted.update(context)
            actual = {key: view[key] for key in wanted}
            if actual != wanted:
                findings.append(
                    {
                        "code": "sector_lap.checkpoint",
                        **location,
                        "phase": channel,
                        "expected": wanted,
                        "actual": actual,
                    }
                )


async def _driver(hass, manager, label, driver, events, counts, findings):
    from custom_components.f1_sensor import LiveDriversCoordinator
    from custom_components.f1_sensor.replay_mode import ReplayFrame

    session = SimpleNamespace(data={})
    coordinator = LiveDriversCoordinator(hass, session)
    coordinator._handle_live_state(True, "replay")
    sensor = _sensor(hass, coordinator, session)
    evidence = _Evidence()
    accumulator = manager._new_seek_checkpoint_accumulator()
    status = "1"
    part = None

    def check(location, expected, phase):
        _source_check(
            sensor,
            accumulator["sector_bests"],
            location,
            expected,
            evidence.count,
            counts,
            findings,
            phase,
            _context(session, part),
        )

    try:
        for ms, batch in groupby(events, key=lambda x: x[0]):
            location = pending = None
            fields = set()
            cleared = False
            for _, stream, line, stamp, payload in batch:
                manager._accumulate_seek_checkpoint_frame(
                    accumulator, ReplayFrame(ms, stream, payload)
                )
                if stream == "SessionInfo":
                    session.data.update(payload)
                    coordinator._on_sessioninfo(payload)
                    continue
                if stream == "TrackStatus":
                    status = str(payload.get("Status", "1"))
                    coordinator._on_trackstatus(payload)
                    continue
                if stream == "TimingAppData":
                    coordinator._on_timingapp(payload)
                    continue
                coordinator._on_timingdata(payload)
                if "SessionPart" in payload:
                    if part is not None and payload["SessionPart"] != part:
                        evidence.splits.clear()
                        evidence.total = evidence.counter = evidence.finish = None
                    part = payload["SessionPart"]
                    continue
                row = payload["Lines"][driver]
                expected = evidence.observe(row, ms, line, counts)
                location = {
                    "session": label,
                    "driver": driver,
                    "stream": stream,
                    "line": line,
                    "time": stamp,
                    "status": status,
                }
                if expected:
                    counts["checked_splits"] += len(expected)
                    if status in _INTERRUPTED:
                        counts["hidden"] += len(expected)
                    check(location, expected, "row")
                pending = expected
                if _pit_exit_clear(row):
                    cleared = location
                elif 2 in expected:
                    cleared = False
                fields.update(_checkpoint_fields(row, expected, evidence))
            # Multiple stint echoes can arrive together. Compare after the
            # final one, never against a transient previous-lap correction.
            if pending and stream == "TimingAppData" and 2 in pending:
                check(location, {2: pending[2]}, "timestamp")
            if fields or cleared:
                state = json.loads(
                    json.dumps(manager._seek_checkpoint_state(accumulator))
                )
                restored = await _restore(hass, session, state, driver)
                continuous = _project(sensor, driver)
                counts["checkpoint_checks"] += 1
                _check_views(
                    continuous,
                    restored,
                    fields,
                    cleared,
                    location,
                    _context(session, part),
                    counts,
                    findings,
                )
    finally:
        await coordinator.async_close()
    return evidence.unproven


async def _audit(root, labels, tmp):
    from homeassistant.core import HomeAssistant

    from custom_components.f1_sensor.replay_mode import ReplaySessionManager

    hass = HomeAssistant(tmp)
    hass.config_entries = SimpleNamespace(async_get_entry=lambda _: None)
    manager = ReplaySessionManager(hass, "audit", object())
    per_session = {}
    unproven_sha256 = {}
    totals = Counter(sessions=len(labels))
    findings = []
    for label in labels:
        shared, drivers = await asyncio.to_thread(_events, root / label)
        counts = Counter(
            source_splits=0,
            checked_splits=0,
            hidden=0,
            sensor_checks=0,
            checkpoint_checks=0,
            counter_jumps=0,
            unproven=0,
            replay_mismatches=0,
            pit_exit_clears=0,
        )
        start = len(findings)
        unproven = []
        for driver, deltas in drivers.items():
            events = sorted(
                shared + deltas, key=lambda x: (x[0], _STREAMS.index(x[1]), x[2])
            )
            unknown = await _driver(
                hass, manager, label, driver, events, counts, findings
            )
            unproven.extend((driver, *row) for row in unknown)
        # Bind every unverifiable split to its driver, row, sector, source
        # timestamp and duration, including sessions with an empty set.
        unproven_sha256[label] = hashlib.sha256(
            json.dumps(sorted(unproven), separators=(",", ":")).encode()
        ).hexdigest()
        if not counts["checked_splits"]:
            raise ValueError(f"{label}: no verifiable TimingData sectors")
        counts["mismatches"] = len(findings) - start
        per_session[label] = dict(counts)
        totals.update(counts)
    return {
        "counts": dict(totals),
        "per_session": per_session,
        "findings": findings,
        "unproven_sha256": unproven_sha256,
    }


def run(root: Path, labels: list[str]) -> dict:
    """Measure the selected recordings in the candidate checkout without network IO."""
    if not labels or len(set(labels)) != len(labels):
        raise ValueError("Select one or more distinct sector sessions")
    from custom_components import f1_sensor

    with (
        TemporaryDirectory() as tmp,
        patch.object(f1_sensor, "async_get_clientsession", return_value=object()),
    ):
        return asyncio.run(_audit(root, labels, tmp))
