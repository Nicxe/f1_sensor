"""Simulate sensor restoration before and after the last recorded decision repeats."""

import asyncio
from collections import Counter
from copy import deepcopy
from functools import partial
import json
from pathlib import Path
from types import SimpleNamespace

from scripts.season_audit.archive import records, sessions
from scripts.season_audit.officials_reference import (
    details,
    investigation_points,
    track_points,
)
from scripts.season_audit.reference import differences


def _inputs(folder):
    info = next(records(folder, "SessionInfo"), None)
    key = info[3].get("Key") if info else None
    if not isinstance(key, (int, str)) or not str(key).strip() or isinstance(key, bool):
        raise ValueError(f"{folder.name}: missing SessionInfo key")
    messages = []
    for _, line, _, row in records(folder, "RaceControlMessages"):
        items = row.get("Messages")
        if not isinstance(items, (list, dict)):
            raise ValueError(f"{folder.name}: invalid RaceControlMessages:{line}")
        for msg in items.values() if isinstance(items, dict) else items:
            if (
                not isinstance(msg, dict)
                or not isinstance(msg.get("Message"), str)
                or not msg["Message"].strip()
                or not isinstance(msg.get("Utc"), str)
                or not msg["Utc"].strip()
            ):
                raise ValueError(f"{folder.name}: invalid RaceControlMessages:{line}")
            messages.append((line, msg))
    if not messages:
        raise ValueError(f"{folder.name}: no RaceControlMessages")
    return str(key).strip(), messages


def _sensor(dataset, key):
    # Load only the candidate integration, in the standalone audit process.
    from custom_components.f1_sensor.sensor import (
        F1InvestigationsSensor,
        F1TrackLimitsSensor,
    )

    coordinator = SimpleNamespace(available=True, data_list=[], session_key=key)
    if dataset == "track_limits":
        return F1TrackLimitsSensor(coordinator, dataset, "entry", "F1")
    entity = F1InvestigationsSensor(coordinator, dataset, "entry", "F1")
    entity._session_key = key
    return entity


def _view(sensor):
    # Publication time changes when HA writes the rebuilt state.
    attrs = dict(sensor.extra_state_attributes)
    attrs.pop("last_update", None)
    return {"state": sensor.state, **attrs}


async def _restore(sensor, target):
    """Round-trip HA's public and private snapshots, never sharing mutable rows."""
    from homeassistant.helpers.restore_state import RestoredExtraData

    attrs = json.loads(json.dumps(sensor.extra_state_attributes))
    extra = sensor.extra_restore_state_data

    async def last():
        return SimpleNamespace(state=str(sensor.state), attributes=attrs)

    async def private():
        return (
            RestoredExtraData(json.loads(json.dumps(extra.as_dict())))
            if extra
            else None
        )

    # Supply the saved payload directly to exercise both sensors' session guards
    # even when HA would normally filter a snapshot for a different session.
    target._async_get_session_restore = last
    target.async_get_last_extra_data = private
    await target._restore_from_last()


async def _probe(dataset, key, sensor, message, record):
    expected = _view(sensor)
    if expected.get("session_key") != key:
        record("restart.session_key", fields=["session_key"])

    def compare(code, wanted, found, *, accepted=False):
        fields = sorted(
            k
            for k in wanted.keys() | found.keys()
            if k not in wanted
            or k not in found
            or next(differences(wanted[k], found[k]), None) is not None
        )
        if accepted or fields:
            record(
                code, fields=fields, expected=wanted, actual=found, accepted=accepted
            )

    restored = _sensor(dataset, key)
    await _restore(sensor, restored)
    compare("restart.restore", expected, _view(restored))
    accepted = restored._process_message(message)
    restored._update_attributes()
    compare("restart.redelivery", expected, _view(restored), accepted=accepted)

    other_key = f"other-{key}"
    other = _sensor(dataset, other_key)
    empty = deepcopy(_view(other))
    await _restore(sensor, other)
    observed = _view(other)
    # A reset may explicitly publish the new session identity.
    if observed.get("session_key") == other_key:
        empty["session_key"] = other_key
    compare("restart.other_session", empty, observed)


def _expected(folder, source):
    """Anchor a probe to a unique message even when a frame contains a batch."""
    result = {}
    for _, line, message, reference in source(folder):
        if "gap" in reference:
            raise ValueError(
                f"{folder.name}: RaceControlMessages:{line} {reference['gap']}"
            )
        result[line, message["Utc"], message["Message"]] = reference
    return result


def _scan(folder, loop, record):
    key, messages = _inputs(folder)
    investigations = _expected(folder, investigation_points)
    track = _expected(folder, track_points)
    counts = Counter(
        messages=len(messages), investigations=0, track_limits=0, other_session=0
    )
    sensors = {name: _sensor(name, key) for name in ("investigations", "track_limits")}
    for line, msg in messages:
        identity = line, msg["Utc"], msg["Message"]
        for dataset, sensor in sensors.items():
            changed = sensor._process_message(msg)
            if changed:
                sensor._update_attributes()
            point = {
                "dataset": dataset,
                "line": line,
                "utc": msg["Utc"],
                "text": msg["Message"],
            }

            if dataset == "track_limits":
                ruling = track.pop(identity, None)
                expected = (
                    ruling is not None
                    and ruling.get("primary_line") is None
                    and "PENALTY SERVED" not in msg["Message"].upper()
                )
                if changed != expected:
                    record(
                        "restart.admission", **point, expected=expected, actual=changed
                    )
            elif ruling := investigations.pop(identity, None):
                actual = {
                    "state": str(sensor.state),
                    "attrs": details(dataset, sensor.extra_state_attributes),
                }
                expected = {field: ruling[field] for field in actual}
                if next(differences(expected, actual), None) is not None:
                    record("restart.source", **point, expected=expected, actual=actual)
            if changed:
                loop.run(_probe(dataset, key, sensor, msg, partial(record, **point)))
                counts[dataset] += 1
                counts["other_session"] += 1
    return dict(counts)


def run(root: Path) -> dict:
    """Probe each mutation in isolation, preserving the uninterrupted control."""
    folders = sessions(root)
    if not folders:
        raise ValueError("No recorded Grand Prix sessions")
    counts = Counter(sessions=len(folders))
    per_session = {}
    findings = []

    def record(code, **point):
        # A resend can otherwise mutate the evidence for its own restore failure.
        findings.append({"code": code, **deepcopy(point)})

    with asyncio.Runner() as loop:
        for folder in folders:
            session = folder.relative_to(root).as_posix()
            per_session[session] = _scan(folder, loop, partial(record, session=session))
            counts.update(per_session[session])
    return {"counts": dict(counts), "per_session": per_session, "findings": findings}
