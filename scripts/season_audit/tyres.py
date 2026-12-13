"""Audit tyre, pit, lap and sector projections against saved streams offline."""

import asyncio
from collections import Counter, defaultdict
from pathlib import Path
import re
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

from .archive import records, sessions as session_folders
from .sectors import SectorEvidence, sector_check


def _qualifying_rows(engine, model, info):
    projection = engine.DriverPositionsModel(model, "positions", "audit", "F1")
    projection.hass = model.hass
    projection._session_info_coordinator = SimpleNamespace(data=info)
    model.data = model._state
    projection._update_from_coordinator()
    return {
        row["racing_number"]: row
        for row in projection._attr_extra_state_attributes["drivers"]
    }


def _noop(*args, **kwargs):
    return False


def _pairs(value):
    if isinstance(value, dict):
        return [
            (int(k), v)
            for k, v in value.items()
            if k.isdecimal() and isinstance(v, dict)
        ]
    if isinstance(value, list):
        return [(i, v) for i, v in enumerate(value) if isinstance(v, dict)]
    return []


def _read(folder, stream):
    file = folder / (stream + ".txt")
    if not file.exists():
        return
    fields = (
        (
            '"Value"',
            '"PersonalFastest"',
            '"OverallFastest"',
            '"NumberOfLaps"',
            '"InPit"',
            '"NumberOfPitStops"',
            '"SessionPart"',
            '"BestLapTime"',
            '"LastLapTime"',
            '"Stopped"',
            '"Deleted"',
            '"Status":2048',
        )
        if stream == "TimingData"
        else ()
    )
    for ms, i, _, payload in records(folder, stream, fields):
        yield ms, stream, i, payload


def _stats(folder):
    best, sectors = {}, {}
    for _, _, _, payload in _read(folder, "TimingStats"):
        for d, line in payload.get("Lines", {}).items():
            pb = line.get("PersonalBestLapTime", {})
            if "Value" in pb:
                best[d] = pb["Value"]
            for idx, sec in _pairs(line.get("BestSectors")):
                if "Value" in sec:
                    sectors[d, idx] = sec["Value"]
    return best, sectors


def _project(entry, engine):
    stints = engine.tyre_strategy_history(entry)[0]
    return [
        [
            s[k]
            for k in (
                "stint_index",
                "compound",
                "first_lap",
                "last_lap",
                "stint_laps",
                "is_current",
            )
        ]
        for s in stints
    ]


def audit(root, component):
    """Run offline with the project CI Python in a dedicated process."""
    component = Path(component).resolve()
    from homeassistant.const import __version__ as ha_version
    from homeassistant.core import HomeAssistant

    from custom_components import f1_sensor as f1
    from custom_components.f1_sensor import live_data_models, tyre_history

    if Path(f1.__file__).resolve().parent != component:
        raise RuntimeError("The loaded component differs from the requested source")
    engine = SimpleNamespace(
        LiveDriversCoordinator=f1.LiveDriversCoordinator,
        PitStopCoordinator=f1.PitStopCoordinator,
        DriverPositionsModel=live_data_models.DriverPositionsModel,
        accumulate_tyre_boundaries=tyre_history.accumulate_tyre_boundaries,
        tyre_strategy_history=tyre_history.tyre_strategy_history,
    )
    root = Path(root)
    folders = session_folders(root)
    if not folders:
        raise ValueError("No matching sessions")

    async def run(tmp):
        hass = HomeAssistant(tmp)
        hass.config_entries = SimpleNamespace(async_get_entry=lambda _: None)
        return await _scan(root, folders, engine, hass)

    with (
        tempfile.TemporaryDirectory() as tmp,
        patch.object(f1, "async_get_clientsession", return_value=object()),
    ):
        result = asyncio.run(run(tmp))
    return {"ha_version": ha_version, **result}


def _load(folder, streams, quali):
    missing = [
        s for s in streams + ["SessionInfo"] if not (folder / (s + ".txt")).exists()
    ]
    if missing:
        return None, None, None, None, missing
    first = next(_read(folder, "SessionInfo"), None)
    if first is None:
        return None, None, None, None, ["SessionInfo"]
    info = first[3]
    frames = sorted(
        (frame for s in streams for frame in _read(folder, s)), key=lambda v: v[0]
    )
    control = [
        (line, msg["Message"])
        for _, name, line, payload in frames
        if quali and name == "RaceControlMessages"
        for _, msg in _pairs(payload.get("Messages"))
        if "DELETED" in str(msg.get("Message"))
    ]
    return info, control, frames, _stats(folder), None


async def _scan(root, folders, engine, hass):
    """Run the same projected state transitions for each archive independently."""
    counts = Counter()
    anomalies = Counter()
    samples = defaultdict(list)
    findings = []
    affected = defaultdict(set)

    per_session = {}
    sector_evidence = []

    async def scan_session(folder):
        def issue(key, **data):
            anomalies[key] += 1
            affected[key].add(folder.name)
            row = {"session": folder.relative_to(root).as_posix(), **data}
            findings.append({"code": key, **row})
            if len(samples[key]) < 5:
                samples[key].append(row)

        race = folder.name.endswith(("_Race", "_Sprint"))
        quali = folder.name.endswith("_Qualifying")
        streams = ["TrackStatus", "TimingData", "RaceControlMessages", "TimingAppData"]
        if race:
            streams.extend(["LapCount", "PitStopSeries"])
        info, control, frames, stats, missing = await asyncio.to_thread(
            _load, folder, streams, quali
        )
        if missing:
            issue("missing_stream", streams=missing)
            return
        if not frames:
            issue("empty_session")
            return
        session = SimpleNamespace(data=info)
        model = engine.LiveDriversCoordinator(hass, session)
        pit = engine.PitStopCoordinator(hass, session, drivers_coordinator=model)
        model._schedule_deliver = _noop
        model._recompute_tyre_statistics = _noop
        model._minisectors = SimpleNamespace(
            merge_timing_data=_noop, reset=_noop, close=_noop
        )
        model._push_laps = SimpleNamespace(update=_noop)
        model._publish_push_laps = _noop
        pit._maybe_update_pit_delta = _noop
        try:
            proofs = _inspect(
                model,
                pit,
                engine,
                race,
                quali,
                frames,
                info,
                stats,
                control,
                counts,
                issue,
            )
            if proofs:
                sector_evidence.append(
                    {"session": str(folder.relative_to(root)), "sectors": proofs}
                )
        finally:
            await model.async_close()
            await pit.async_close()

    for folder in folders:
        before = counts.copy()
        prior = anomalies.copy()
        await scan_session(folder)
        delta = counts - before
        delta.pop("max_ms_to_replacement", None)
        per_session[str(folder.relative_to(root))] = {
            "counts": dict(delta),
            "deviations": dict(anomalies - prior),
        }
    return {
        "scope": "Offline coordinator reductions and driver projections on timed, relevant deltas. Equal timestamps use TrackStatus, TimingData, RaceControlMessages, TimingAppData, LapCount, PitStopSeries order. Isolated Home Assistant with no network. No entity setup, publication, live transport, rendering, pit deltas, tyre statistics, push laps or minisectors.",
        "counts": dict(counts),
        "deviations": dict(anomalies),
        "affected_sessions": {k: len(v) for k, v in affected.items()},
        "examples": dict(samples),
        "findings": findings,
        "per_session": per_session,
        "sector_evidence": sector_evidence,
        "interpretation": "TimingStats and stop-count differences are leads, not verdicts. Excluded track status windows, corrections, absent data and different source semantics can explain a discrepancy.",
    }


def _inspect(
    model, pit, engine, race, quali, frames, info, stats, control, counts, issue
):
    """Compare one session at a time and discard all mutable driver data afterwards."""
    counts["sessions"] += 1
    counts[
        "races_and_sprints" if race else "qualifying" if quali else "other_sessions"
    ] += 1
    drivers = model._state["drivers"]
    replay = {}
    pit_ref = defaultdict(dict)
    movement = defaultdict(dict)
    records = defaultdict(dict)
    track = "1"
    lap = None
    active_bests = {}
    stale = {}
    evidence = defaultdict(SectorEvidence)
    proofs = []
    split_flags = {}

    def finish_segment(part):
        if part not in (1, 2, 3):
            return
        for (driver, segment), value in active_bests.items():
            if part != segment or not value:
                continue
            pb = drivers[driver]["sectors"]["best"]
            if all(pb.get(k) is not None for k in range(3)):
                counts["qualifying_ideal_comparisons"] += 1
                if round(sum(pb.values()), 3) > round(
                    model._parse_laptime_secs(value) + 0.002, 3
                ):
                    issue(
                        "ideal_slower_than_segment_best",
                        driver=driver,
                        part=part,
                        best=value,
                        sectors=list(pb.values()),
                    )
            else:
                counts["qualifying_incomplete_sector_sets"] += 1

    def check_for_clear(d, line, lineno, t):
        for idx, update in _pairs(line.get("BestLapTimes")):
            if "Value" not in update:
                continue
            key = d, idx + 1
            prior = active_bests.get(key)
            active_bests[key] = update["Value"]
            if prior and not update["Value"]:
                if (
                    idx + 1 != model._state.get("session", {}).get("part")
                    or (line.get("BestLapTime") or {}).get("Value") != ""
                ):
                    counts["other_qualifying_clears"] += 1
                    continue
                counts["qualifying_explicit_time_removals"] += 1
                shown = _qualifying_rows(engine, model, info)[d]
                if shown[f"q{idx + 1}_time"] == prior:
                    evidence = [
                        n
                        for n, msg in control
                        if f"CAR {d} " in msg and f"TIME {prior} DELETED" in msg
                    ]
                    if evidence:
                        counts["stale_qualifying_with_deletion_notice"] += 1
                    stale[key] = {
                        "driver": d,
                        "part": idx + 1,
                        "deleted_time": prior,
                        "timing_line": lineno,
                        "control_lines": evidence,
                        "retained_rank": shown[f"q{idx + 1}_position"],
                        "official_after": shown["best_lap_time"],
                        "cleared_at_ms": t,
                    }
                    issue("qualifying_retains_cleared_time", **stale[key])
            if update["Value"] and key in stale:
                item = stale.pop(key)
                counts["later_replacements"] += 1
                counts["max_ms_to_replacement"] = max(
                    counts["max_ms_to_replacement"], t - item["cleared_at_ms"]
                )

    for t, s, lineno, p in frames:
        if s == "PitStopSeries":
            pit._ingest_pitstopseries(p)
            for d, events in p.get("PitTimes", {}).items():
                for index, event in _pairs(events):
                    if "PitStop" in event:
                        key = event.get("Timestamp") or index
                        if key in pit_ref[d] and pit_ref[d][key] == event["PitStop"]:
                            counts["identical_repeated_pit_events"] += 1
                        pit_ref[d].setdefault(key, {}).update(event["PitStop"])
            continue
        if s == "RaceControlMessages":
            for _, item in _pairs(p.get("Messages")):
                message = str(item.get("Message", "")).upper()
                if not quali and (
                    match := re.match(
                        r"CAR (\d+) (?:\([A-Z]+\) )?(?:LAP(?: \d+)?|TIME \d+:\d{2}\.\d{3}) "
                        r"(?:WILL BE )?(?:DELETED|REINSTATED)\b",
                        message,
                    )
                ):
                    evidence[match[1]].notice(message, lineno)
            model._on_push_lap_race_control(p)
            continue
        if s == "TrackStatus":
            track = str(p.get("Status", "1"))
            if track != "1":
                split_flags.clear()
            model._on_trackstatus(p)
            continue
        if s == "TimingData":
            if quali and "SessionPart" in p:
                previous = model._state.get("session", {}).get("part")
                if previous != p["SessionPart"]:
                    finish_segment(previous)
                    split_flags.clear()
            if not quali:
                for driver, raw in p.get("Lines", {}).items():
                    evidence[driver].timing(raw, lineno, track)
            model._merge_timingdata(p)
        elif s == "TimingAppData":
            model._merge_timingapp(p)
        elif s == "LapCount":
            model._merge_lapcount(p)
            lap = p.get("CurrentLap", lap)
        if race:
            engine.accumulate_tyre_boundaries(replay, s, p, session_lap=lap)
        for d, line in p.get("Lines", {}).items():
            if d not in drivers:
                continue
            state = movement[d]
            row = drivers[d]
            if s == "TimingData":
                if quali and "BestLapTimes" in line:
                    check_for_clear(d, line, lineno, t)
                time = (line.get("LastLapTime") or {}).get("Value")
                if line.get("NumberOfLaps") is not None:
                    state["lap"] = int(line["NumberOfLaps"])
                    if time:
                        counts["explicit_lap_time_pairs"] += 1
                        if row["lap_history"]["laps"].get(str(state["lap"])) != time:
                            issue(
                                "immediate_lap_mismatch",
                                driver=d,
                                line=lineno,
                                lap=state["lap"],
                                expected=time,
                            )
                if "InPit" in line:
                    if state.get("pit") is True and not line["InPit"]:
                        state["exit"] = state.get("lap")
                    if line["InPit"]:
                        state.pop("exit", None)
                    state["pit"] = line["InPit"]
                for idx, sector in _pairs(line.get("Sectors")):
                    value = sector.get("Value")
                    if (
                        sector.get("Stopped")
                        or sector.get("Status") == 2048
                        or "Value" in sector
                    ):
                        split_flags.pop((d, idx), None)
                    if (
                        track == "1"
                        and value
                        and sector.get("PersonalFastest") is not True
                        and not sector.get("Stopped")
                        and sector.get("Status") != 2048
                    ):
                        split_flags[d, idx] = (value, t)
                    if (
                        track == "1"
                        and sector.get("PersonalFastest") is True
                        and "Value" not in sector
                        and (d, idx) in split_flags
                    ):
                        earlier, when = split_flags.pop((d, idx))
                        if t - when <= 3000:
                            counts["green_split_flag_checks"] += 1
                            actual = row["sectors"]["best"][idx]
                            if actual is None or actual > model._parse_laptime_secs(
                                earlier
                            ):
                                issue(
                                    "split_flag_best_ignored",
                                    driver=d,
                                    sector=idx + 1,
                                    expected=earlier,
                                    actual=actual,
                                    line=lineno,
                                )
                    if (
                        value
                        and sector.get("PersonalFastest") is True
                        and track == "1"
                        and not sector.get("Stopped")
                        and sector.get("Status") != 2048
                    ):
                        counts["green_explicit_sector_bests"] += 1
                        actual = row["sectors"]["best"][idx]
                        if actual is None or actual > model._parse_laptime_secs(value):
                            issue(
                                "explicit_green_best_ignored",
                                driver=d,
                                line=lineno,
                                sector=idx + 1,
                                expected=value,
                                actual=actual,
                            )
            if s != "TimingAppData" or not race:
                continue
            history = row["tyre_history"]
            for idx, fields in _pairs(line.get("Stints")):
                record = records[d].setdefault(idx, {})
                flag = record.get("TyresNotChanged")
                record.update(fields)
                exit_lap = state.get("exit")
                n = state.get("lap")
                if (
                    flag != "1"
                    or fields.get("TyresNotChanged") != "0"
                    or exit_lap is None
                    or n is None
                    or n <= exit_lap
                ):
                    continue
                total = record.get("TotalLaps")
                age = record.get("StartLaps")
                if (
                    total is None
                    or age is None
                    or int(total) - int(age) != n - exit_lap
                ):
                    continue
                if idx != history.get("current_stint_index"):
                    counts["delayed_noncurrent_rows"] += 1
                    continue
                counts["delayed_confirmations"] += 1
                first = history["stints"][idx].get("first_lap")
                if first != exit_lap + 1:
                    issue(
                        "delayed_confirmation_wrong_start",
                        driver=d,
                        line=lineno,
                        first=first,
                        expected=exit_lap + 1,
                    )
    if quali:
        finish_segment(model._state.get("session", {}).get("part"))
        shown = _qualifying_rows(engine, model, info)
        for (driver, part), item in stale.items():
            if shown[driver][f"q{part}_time"] == item["deleted_time"]:
                issue(
                    "qualifying_stale_at_end",
                    **item,
                    final_rank=shown[driver][f"q{part}_position"],
                )
    best, sectors = stats
    if not best or not sectors:
        issue("missing_timing_stats")
    if race:
        model.data = model._state
        pit._refresh_pit_counts_from_coordinator()
        pit._deliver()
        fastest = model._state.get("fastest_lap") or {}
        lead = model._official_best_lap_reference()
        if lead is not None:
            counts["race_fastest_comparisons"] += 1
            if fastest.get("time_secs") != lead:
                issue("fastest_vs_active_official", seen=fastest, official=lead)
    for d, row in drivers.items():
        counts["driver_sessions"] += 1
        timing = row.get("timing", {})
        if not quali:
            reference = best.get(d)
            official = timing.get("official_best_lap", {}).get("time")
            if reference:
                counts["best_lap_comparisons"] += 1
                if official != reference:
                    issue(
                        "official_best_vs_stats",
                        driver=d,
                        reported=official,
                        stats=reference,
                    )
            for idx in range(3):
                value = sectors.get((d, idx))
                if value:
                    counts["best_sector_comparisons"] += 1
                    pb = row["sectors"]["personal_best"][idx]
                    reported = pb.get("value")
                    problem, proof = sector_check(evidence[d], idx, value, reported)
                    if value != reported or problem:
                        if value != reported:
                            counts["sector_stats_differences"] += 1
                        counts[f"sector_{proof['reason']}"] += 1
                        record = dict(
                            driver=d,
                            sector=idx + 1,
                            stats=value,
                            reported=reported,
                            lap=pb.get("lap"),
                            **proof,
                        )
                        proofs.append({**record, "finding": problem})
                        if problem:
                            issue(problem, **record)
        if not race:
            continue
        actual_stops = pit._by_car.get(d, [])
        if d in pit_ref:
            counts["series_cars"] += 1
            if len(actual_stops) != len(pit_ref[d]):
                issue(
                    "pit_series_count",
                    driver=d,
                    reported=len(actual_stops),
                    distinct_timestamps=len(pit_ref[d]),
                )
            counts["series_stops"] += len(actual_stops)
            for idx, stop in enumerate(actual_stops):
                raw = pit_ref[d].get(stop.get("timestamp") or idx, {})
                if raw.get("Lap") and int(raw["Lap"]) != stop.get("lap"):
                    issue(
                        "pit_series_lap",
                        driver=d,
                        index=idx,
                        expected=raw["Lap"],
                        actual=stop.get("lap"),
                    )
            counts["series_missing_lap"] += sum(x["lap"] is None for x in actual_stops)
        if timing.get("pit_stops") is not None:
            counts["pit_count_comparisons"] += 1
            published = pit._state["cars"].get(d, {}).get("count", 0)
            expected = max(timing["pit_stops"], len(pit_ref.get(d, {})))
            if published != expected:
                issue("pit_model_count", driver=d, expected=expected, actual=published)
            if timing["pit_stops"] != len(actual_stops):
                counts["different_source_count_and_detail_totals"] += 1
        if d in replay and row.get("tyre_history", {}).get("stints"):
            counts["tyre_final_comparisons"] += 1
            a, b = _project(row, engine), _project(replay[d], engine)
            if a != b:
                issue("replay_vs_incremental", driver=d, incremental=a, replay=b)
            active = [u for u in a if u[-1]]
            if active and active[0][1] not in ("UNKNOWN", None):
                counts["current_compound_comparisons"] += 1
                if row.get("tyres", {}).get("compound") != active[0][1]:
                    issue(
                        "current_vs_history",
                        driver=d,
                        incremental=row.get("tyres"),
                        history=active,
                    )
            for _, _, first, last, _, _ in a:
                if first is not None and last is not None:
                    counts["bounded_stints"] += 1
                    if first > last:
                        issue("inverted_lap_range", driver=d, stints=a)

    return proofs
