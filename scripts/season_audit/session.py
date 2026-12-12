"""Offline session and Race Control audit. Run with the project's CI Python."""

from __future__ import annotations

from collections import Counter, defaultdict, deque
from datetime import UTC, datetime
from pathlib import Path
import re
from types import SimpleNamespace

from custom_components import f1_sensor as f
from custom_components.f1_sensor import (
    data_helpers as helpers,
    live_data_models as models,
    live_window as window,
)

from .archive import records, sessions as session_folders


def _rows(folder, feed):
    for ms, n, _, payload in records(folder, feed):
        yield ms, n, payload


def _utc(value):
    dt = datetime.fromisoformat(value)
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def _race_control(folder, info, rows, counts, record):
    registry = {
        "live_state": SimpleNamespace(is_live=True, reason="live"),
        "session_info_coordinator": SimpleNamespace(data=info),
        "session_status_coordinator": SimpleNamespace(data={}),
    }
    hass = SimpleNamespace(
        data={f.DOMAIN: {"entry": registry}},
        config_entries=SimpleNamespace(async_get_entry=lambda _: None),
    )
    co = SimpleNamespace(hass=hass, data={}, data_list=[], available=True)
    inv = models.InvestigationsModel(co, None, "entry", None)
    track = models.TrackLimitsModel(co, None, "entry", None)
    # Mirror replay admission and run the actual coordinator's deduplication.
    rc = f.RaceControlCoordinator.__new__(f.RaceControlCoordinator)
    rc._startup_cutoff = None
    rc._seen_ids_set = set()
    rc._seen_ids_order = deque(maxlen=1024)
    inbox = []
    rc._schedule_deliver = inbox.append
    green = []
    notices = {}
    expired = set()
    checked = set()
    active_checked = set()
    intervals = [
        (start, stop)
        for (start, _, event), (stop, _, _) in zip(rows, rows[1:], strict=False)
        if event["Status"] == "Started"
    ]

    def continuous(start, end):
        return end - start > 300000 and any(a <= start < end <= b for a, b in intervals)

    issues = defaultdict(list)
    served = defaultdict(list)
    previous = {}
    for at, n, payload in _rows(folder, "RaceControlMessages"):
        counts["race_control_frames"] += 1
        counts["raw_messages"] += len(rc._extract_items(payload))
        inbox.clear()
        rc._on_bus_message(payload)
        for msg in inbox:
            counts["admitted_messages"] += 1
            text = msg.get("Message", "").upper()
            utc = msg.get("Utc")
            point = {"line": n, "offset_ms": at, "utc": utc, "text": text}
            if "GREEN LIGHT - PIT EXIT OPEN" in text:
                green.append(at)
            co.data = msg
            co.data_list = [msg]
            before_total = track.extra_state_attributes["total_deletions"]
            before_detail = sum(
                x["type"] == "penalty"
                for d in track._by_driver.values()
                for x in d["violations"]
            )
            inv.snapshot()
            track.snapshot()
            attrs = inv.extra_state_attributes
            if utc:
                for decision in attrs["no_further_action"]:
                    key = (decision["nfi_utc"], tuple(decision["drivers"]))
                    notices.setdefault(key, point)
                    age = (_utc(utc) - _utc(key[0])).total_seconds()
                    if age > 300 and key not in expired:
                        expired.add(key)
                        if continuous(notices[key]["offset_ms"], at):
                            record(
                                "nfi_stale_during_uninterrupted_running",
                                folder,
                                **point,
                                decision=notices[key],
                                elapsed_s=age,
                                model_clock=inv._session_time.isoformat(),
                            )
                        else:
                            counts["nfi_later_but_not_continuous_running"] += 1
                for key in notices:
                    if (_utc(utc) - _utc(key[0])).total_seconds() > 300:
                        checked.add(key)
                        if continuous(notices[key]["offset_ms"], at):
                            active_checked.add(key)
            drivers = sorted(set(re.findall(r"\d+ \(([A-Z]{2,3})\)", text)))
            if " NOTED" in text:
                previous[tuple(drivers)] = point
            deferred = re.search(r"WILL BE INVESTIGATED AFTER THE (\w+)", text)
            if deferred and drivers:
                kind = deferred[1].lower()
                counts["deferred_" + kind] += 1
                linked = any(
                    x.get("after_race") and sorted(set(x["drivers"])) == drivers
                    for x in attrs["under_investigation"]
                )
                if not linked:
                    cause = "track_limits" if "TRACK LIMITS" in text else kind
                    remains = any(
                        sorted(set(x["drivers"])) == drivers for x in attrs["noted"]
                    )
                    counts[
                        "deferred_still_noted" if remains else "deferred_absent"
                    ] += 1
                    record(
                        "deferred_not_promoted_" + cause,
                        folder,
                        **point,
                        earlier_note=previous.get(tuple(drivers)),
                        still_noted=remains,
                    )
                else:
                    counts["deferred_recognised"] += 1
            if "DELETED - TRACK LIMITS" in text:
                supplement = "NEXT LAP" in text
                kind = "next_lap" if supplement else "primary"
                counts["deletion_" + kind] += 1
                if track.extra_state_attributes["total_deletions"] <= before_total:
                    record(
                        "unparsed_deletion_" + kind,
                        folder,
                        **point,
                        before=before_total,
                        after=track.extra_state_attributes["total_deletions"],
                    )
            if "PENALTY FOR CAR" in text and " - TRACK LIMITS" in text and drivers:
                if "PENALTY SERVED" in text:
                    served[drivers[0]].append(point)
                    after_detail = sum(
                        x["type"] == "penalty"
                        for d in track._by_driver.values()
                        for x in d["violations"]
                    )
                    if after_detail > before_detail:
                        record(
                            "served_added_as_track_penalty",
                            folder,
                            **point,
                            detail_count_before=before_detail,
                            detail_count_after=after_detail,
                        )
                else:
                    issues[drivers[0]].append(point)
    counts["nfi_with_uninterrupted_five_minute_followup"] += len(active_checked)
    counts["nfi_observed"] += len(notices)
    counts["nfi_with_later_message_over_five_minutes"] += len(checked)
    counts["track_penalties_issued"] += sum(map(len, issues.values()))
    counts["track_penalties_served"] += sum(map(len, served.values()))
    if issues:
        total = track.extra_state_attributes["total_penalties"]
        issued = sum(map(len, issues.values()))
        if total != issued:
            record(
                "track_penalty_count_differs_from_issued",
                folder,
                expected=issued,
                actual=total,
                issued=dict(issues),
            )
    for driver, rows in issues.items():
        labels = [r["text"].split(": ", 1)[-1] for r in rows]
        acknowledgements = [r["text"].split("SERVED - ", 1)[-1] for r in served[driver]]
        if sorted(labels) == sorted(acknowledgements) and len(set(labels)) == len(
            labels
        ):
            counts["all_issued_have_exact_service_text"] += 1
            pending = [
                row
                for row in inv.extra_state_attributes["penalties"]
                if row.get("driver") == driver
                and row["utc"] in {p["utc"] for p in rows}
            ]
            if pending:
                record(
                    "matching_service_notices_still_listed",
                    folder,
                    driver=driver,
                    issued=rows,
                    served=served[driver],
                    pending=pending,
                )
    return green


def _session(folder, info_rows, rows, green, counts, record, prior):
    co = f.SessionStatusCoordinator.__new__(f.SessionStatusCoordinator)
    co._reset_status_context()
    co._replay_mode = True
    co._last_message = None
    co.hass = SimpleNamespace(data={})
    co.async_set_updated_data = lambda value: setattr(co, "data", value)
    co.data = None
    info = info_rows[0][2]
    target = SimpleNamespace(session_key=info["Key"])
    status = window._LiveSessionStatus()
    if prior:
        status.update_info(prior)
        status.update_status({"Status": "Ends", "Started": "Finished"})
        counts["previous_session_end_probes"] += 1
        if status.ended(target):
            record("previous_session_closes_next_window", folder, previous=prior["Key"])
    ends = {at for at, _, raw in rows if raw["Status"] == "Ends"}
    counts["session_status_frames"] += len(rows)
    streams = [
        (at, source, n, payload)
        for source, frames in enumerate(
            (
                info_rows,
                _rows(folder, "SessionData"),
                rows,
                _rows(folder, "TrackStatus"),
            )
        )
        for at, n, payload in frames
    ]
    qualifying = "Qualifying" in folder.name
    last_finish = max(
        (at for at, _, row in rows if row["Status"] == "Finished"), default=None
    )
    interrupted = False
    intermediate = None
    flag = None
    # Distinguish archive preambles with a prior day's race start from actual starts.
    first_real = min(
        (at for at, _, row in rows if row["Status"] == "Started"), default=None
    )
    if folder.name.endswith("_Race") and any(at >= 86400000 for at, _, _ in rows):
        first_real = next(
            (
                at
                for at, _, row in rows
                if at >= 86400000 and row["Status"] == "Started"
            ),
            None,
        )
        counts["multi_day_race_archives"] += 1
    for at, source, n, raw in sorted(streams):
        if source == 0:
            co._on_session_info_context(raw)
            status.update_info(raw)
        elif source == 1:
            co._on_session_data_context(raw)
            status.update_data(raw)
        elif source == 3:
            flag = raw.get("Message")
        else:
            co._deliver(raw)
            status.update_status(raw)
            kind = raw["Status"]
            actual = helpers._current_session_phase(co, co.data)
            point = {
                "line": n,
                "offset_ms": at,
                "raw": raw,
                "phase": actual,
                "track": flag,
            }
            if kind == "Aborted":
                counts["interruptions"] += 1
                interrupted = True
                intermediate = None
            if interrupted and kind == "Inactive":
                intermediate = at
            if interrupted and kind == "Started":
                if intermediate is not None:
                    counts["restarts_with_intermediate"] += 1
                    if any(abs(x - at) <= 1000 for x in green):
                        counts[
                            "intermediate_restarts_confirmed_by_pit_exit_within_one_second"
                        ] += 1
                    else:
                        record("restart_without_nearby_pit_exit", folder, **point)
                else:
                    counts["direct_restarts"] += 1
                interrupted = False
            if interrupted and kind in ("Finished", "Finalised", "Ends"):
                counts["interruptions_without_restart"] += 1
                interrupted = False
            expected = {
                "Started": "live",
                "Aborted": "suspended",
                "Finished": "break" if qualifying and at != last_finish else "finished",
                "Finalised": "finalised",
                "Ends": "ended",
                "Inactive": "suspended"
                if interrupted
                else ("break" if raw.get("Started") == "Finished" else "pre"),
            }.get(kind)
            if first_real is not None and at < first_real:
                expected = "pre"
            if expected != actual:
                record("session_phase_mismatch", folder, **point, expected=expected)
            if kind == "Finalised" and at in ends:
                counts["simultaneous_finalised_and_ends"] += 1
            if status.ended(target) != (at in ends):
                record(
                    "window_end_mismatch", folder, **point, ended=status.ended(target)
                )
            if kind not in {"Finalised", "Ends"}:
                counts["duplicate_status_probes"] += 1
                co._deliver(dict(raw))
                if helpers._current_session_phase(co, co.data) != actual:
                    record("duplicate_status_changes_phase", folder, **point)
        if interrupted and helpers._current_session_phase(co, co.data) == "live":
            record("premature_resume", folder, offset_ms=at, source=source, line=n)
    if not status.ended(target):
        record("missing_window_end", folder, key=target.session_key)


def audit(root: Path, component: Path) -> dict:
    """Check all archived Grand Prix weekends, excluding preseason testing."""
    if Path(f.__file__).resolve().parent != component.resolve():
        raise ValueError(f"Imported {f.__file__} instead of requested {component}")
    counts = Counter()
    samples = defaultdict(list)
    sessions = defaultdict(set)
    totals = Counter()

    def record(code, folder, **detail):
        totals[code] += 1
        label = folder.relative_to(root).as_posix()
        sessions[code].add(label)
        if len(samples[code]) < 3:
            samples[code].append({"session": label, **detail})

    prior = None
    for folder in session_folders(root):
        counts["session_folders"] += 1
        try:
            info_rows = list(_rows(folder, "SessionInfo"))
            info = info_rows[0][2]
            rows = list(_rows(folder, "SessionStatus"))
            green = _race_control(folder, info, rows, counts, record)
            _session(folder, info_rows, rows, green, counts, record, prior)
            prior = info
            counts["sessions_completed"] += 1
        except (OSError, ValueError, KeyError, IndexError) as exc:
            record("incomplete_input_or_processing_error", folder, error=str(exc))
    if not counts["session_folders"]:
        raise ValueError(f"No Grand Prix session directories found under {root}")
    return {
        "scope": "Offline GP sessions. Uses status coordinator context and delivery, phase mapping, live window state, Race Control admission and incremental Track Limits and Investigations models. No HA startup, UI, transport or live delivery.",
        "counts": dict(counts),
        "observations": {
            code: {
                "count": total,
                "sessions": len(sessions[code]),
                "examples": samples[code],
            }
            for code, total in totals.items()
        },
        "limits": [
            "File lines are one-based including the URL header. Examples refer to RaceControlMessages.txt or SessionStatus.txt.",
            "Previous terminal signals and duplicate status probes are synthetic. SessionData precedes SessionStatus on a timestamp tie.",
            "NEXT LAP notices can be secondary consequences of one offence. Do not equate missed notices with missing violations.",
            "NFI checks require both source UTC and stream offset to advance over 300 seconds inside the same Started interval. Ambiguous service matches require manual inspection.",
        ],
    }
