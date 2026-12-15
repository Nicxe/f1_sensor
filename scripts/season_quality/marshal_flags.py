"""Check local marshal flags against recorded events and simulated interruptions.

Run python -m scripts.season_quality.marshal_flags with one or more GrandPrix
or Streams directories. The report goes to stdout. No Home Assistant is started.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime
import json
from pathlib import Path

from scripts.season_audit.archive import records

_NORMAL = {"Practice_1", "Practice_2", "Practice_3", "Qualifying", "Race"}
_SPRINT = {"Practice_1", "Sprint_Qualifying", "Sprint", "Qualifying", "Race"}


def _rows(folder, feed):
    # Older exports prefix each file with the event and session path.
    paths = list(folder.glob(f"*{feed}.txt"))
    if len(paths) != 1:
        raise ValueError(f"{feed}: expected one recording, found {len(paths)}")
    rows = list(records(folder, paths[0].stem))
    if not rows:
        raise ValueError(f"{feed}: empty recording")
    return rows


def _session_start(folder, info, frames):
    """Keep Miami's early start and skip Mexico's previous-day start."""
    offset = info["GmtOffset"]
    if not offset.startswith(("+", "-")):
        offset = "+" + offset
    scheduled = datetime.fromisoformat(info["StartDate"] + offset)
    starts = set()
    for _, _, _, row in _rows(folder, "SessionData"):
        series = row.get("StatusSeries", [])
        for item in series.values() if isinstance(series, dict) else series:
            if item.get("SessionStatus") == "Started":
                stamp = datetime.fromisoformat(item["Utc"])
                if not stamp.tzinfo:
                    raise ValueError("SessionData: start without timezone")
                starts.add(stamp)
    # A SessionData snapshot can repeat past starts, and its arrival offset
    # can differ from SessionStatus. Pair distinct starts in source order.
    positions = sorted(
        {
            ms
            for ms, feed, row in frames
            if feed == "SessionStatus" and row["Status"] == "Started"
        }
    )
    if len(positions) != len(starts):
        raise ValueError("SessionStatus and SessionData start counts disagree")
    for ms, stamp in zip(positions, sorted(starts), strict=True):
        if stamp.astimezone(scheduled.tzinfo).date() == scheduled.date():
            # Race Control timestamps only have whole-second precision.
            return ms, stamp.astimezone(UTC).replace(microsecond=0)
    raise ValueError("SessionData: no dated start on the session day")


def _inputs(folder):
    session = _rows(folder, "SessionInfo")
    info = session[0][3]
    key = str(info["Key"] or "")
    if (
        not key
        or folder.name
        not in {
            info["Name"].replace(" ", "_"),
            info["StartDate"][:10] + "_" + info["Name"].replace(" ", "_"),
        }
        or any(str(row.get("Key", key)) != key for _, _, _, row in session)
    ):
        raise ValueError("SessionInfo mismatch")

    frames = [(ms, "SessionInfo", row) for ms, _, _, row in session]
    # Stable sort preserves line order and resolves ties in this feed order.
    for feed in ("SessionStatus", "TrackStatus", "RaceControlMessages"):
        for ms, line, _, row in _rows(folder, feed):
            if feed == "RaceControlMessages":
                if not isinstance(row.get("Messages"), (dict, list)):
                    raise ValueError(f"{feed}:{line}: invalid Messages")
            elif "Status" not in row:
                raise ValueError(f"{feed}:{line}: missing Status")
            frames.append((ms, feed, row))
    start_ms, start = _session_start(folder, info, frames)
    return key, start_ms, start, sorted(frames, key=lambda frame: frame[0])


def _scan(folder, model):
    key, start_ms, start, frames = _inputs(folder)
    flags = model(key, not_before=start, start_position_ms=start_ms)
    counts = Counter(sessions=1, frames=len(frames))
    running = False
    track = None
    states = []
    local = []
    uncertain = False
    for ms, feed, row in frames:
        flags.observe(feed, row, position_ms=ms)
        snapshot = flags.snapshot
        states.append(snapshot)
        if ms < start_ms:
            counts["prestart_frames"] += 1
        elif feed == "SessionStatus":
            running = row["Status"] == "Started"
            if not running:
                track = None
                local.clear()
        elif running and feed == "TrackStatus":
            track = str(row["Status"])
            if track in {"1", "5"}:
                local.clear()
        # Compare every active sector, including unaffected neighbours.
        messages = row.get("Messages", []) if running else []
        entries = (
            sorted((int(k), v) for k, v in messages.items())
            if isinstance(messages, dict)
            else enumerate(messages)
        )
        for index, item in entries:
            if item.get("Scope") not in {"Track", "Sector"}:
                continue
            utc = datetime.fromisoformat(item["Utc"])
            if not utc.tzinfo:
                utc = utc.replace(tzinfo=UTC)
            if utc < start:
                counts["before_start"] += 1
                continue
            flag = item["Flag"]
            if item["Scope"] == "Track":
                if flag in {"RED", "CLEAR"}:
                    # Check source history independently of the model's state.
                    local = [event for event in local if event[:2] > (utc, index)]
                    if not local:
                        track = "5" if flag == "RED" else "1"
                    elif flag == "RED":
                        uncertain = True
            elif track != "5":
                counts[flag] += 1
                local.append((utc, index, item["Sector"], flag))
        expected = {}
        for _, _, sector, flag in sorted(local):
            if flag == "CLEAR":
                expected.pop(sector, None)
            else:
                expected[sector] = flag
        status = "active" if expected else "clear" if track == "1" else "unknown"
        if uncertain:
            expected.clear()
            status = "unknown"
        counts[f"source_{status}"] += 1
        if (
            snapshot.flags != tuple(sorted(expected.items()))
            or snapshot.status != status
        ):
            raise AssertionError(
                f"{ms} ms: expected {status} {expected}, got {snapshot}"
            )

    # Reconnect at maximum concurrency, continue to the end and rewind across
    # every visible transition, including clear/unknown and racing again.
    peak = max(range(len(states)), key=lambda i: len(states[i].flags))
    counts["flagged_sessions"] = int(bool(states[peak].flags))
    counts["multiple_sessions"] = int(len(states[peak].flags) > 1)
    flags.rebuild(frames[: peak + 1])
    if flags.snapshot != states[peak]:
        raise AssertionError(
            f"{frames[peak][0]} ms: seek to peak {flags.snapshot} != {states[peak]}"
        )
    flags.invalidate()
    if flags.snapshot.status != "unknown" or flags.snapshot.flags:
        raise AssertionError("Invalidated state retained flag information")
    flags.rebuild(frames[: peak + 1])
    for i in range(peak, len(frames)):
        ms, feed, row = frames[i]
        if i != peak:
            flags.observe(feed, row, position_ms=ms)
        if flags.snapshot != states[i]:
            raise AssertionError(f"{ms} ms: reconnect {flags.snapshot} != {states[i]}")
        counts["reconnect_checks"] += 1
    for i in reversed(range(len(states))):
        if i and states[i] == states[i - 1]:
            continue
        flags.rebuild(frames[: i + 1])
        if flags.snapshot != states[i]:
            raise AssertionError(
                f"{frames[i][0]} ms: rewind {flags.snapshot} != {states[i]}"
            )
        counts[f"rewind_{states[i].status}"] += 1
    return counts


def run(root, model):
    """Keep missing input separate from state mismatches in measured sessions."""
    counts = Counter()
    errors = {}
    findings = {}
    for weekend in sorted(root.glob("*_Grand_Prix")):
        folders = {}
        for folder in weekend.iterdir():
            name = folder.name[11:] if folder.name[:4].isdigit() else folder.name
            if name in _NORMAL | _SPRINT and folder.is_dir():
                if name in folders:
                    errors[weekend.name] = f"Duplicate session {name}"
                folders[name] = folder
        expected = (
            _SPRINT
            if "Sprint" in folders or "Sprint_Qualifying" in folders
            else _NORMAL
        )
        if folders.keys() != expected:
            errors[weekend.name] = (
                f"Missing or unexpected sessions: {sorted(expected ^ folders.keys())}"
            )
        for folder in sorted(folders.values()):
            label = folder.relative_to(root).as_posix()
            try:
                counts.update(_scan(folder, model))
            except (OSError, KeyError, TypeError, ValueError) as exc:
                errors[label] = str(exc)
            except AssertionError as exc:
                findings[label] = str(exc)
    if not counts["sessions"] and not findings:
        errors["archive"] = "No complete Grand Prix sessions"
    return {"counts": counts, "errors": errors, "findings": findings}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roots", nargs="+", type=Path)
    args = parser.parse_args()
    from custom_components.f1_sensor.marshal_flags import MarshalFlags

    reports = [run(root, MarshalFlags) for root in args.roots]
    print(json.dumps(reports, indent=2))
    if any(report["errors"] for report in reports):
        return 2
    return int(any(report["findings"] for report in reports))


if __name__ == "__main__":
    raise SystemExit(main())
