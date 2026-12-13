"""Read-only archival checks of positions, grids and championship projections."""

import asyncio
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
from pathlib import Path
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

from .archive import records, sessions as session_folders


def _read(folder):
    """Keep the original order within each stream. Only read race-relevant fields."""
    events = []
    skipped = Counter()
    for seq, key in enumerate(
        (
            "SessionInfo",
            "SessionStatus",
            "DriverList",
            "TimingAppData",
            "TimingData",
            "ChampionshipPrediction",
        )
    ):
        path = folder / (key + ".txt")
        if not path.is_file():
            skipped["missing_" + key] += 1
            continue
        keep = {
            "TimingData": {"Position", "NumberOfLaps"},
            "TimingAppData": {"GridPos", "Line"},
        }.get(key)
        fields = tuple(f'"{name}"' for name in sorted(keep)) if keep else ()
        for t, n, prefix, payload in records(folder, key, fields):
            if keep:
                payload = {
                    "Lines": {
                        number: {k: v for k, v in row.items() if k in keep}
                        for number, row in payload["Lines"].items()
                        if isinstance(row, dict) and keep.intersection(row)
                    }
                }
            events.append((t, seq, n, key, prefix, payload))
    return sorted(events), skipped


def _resolve_grid(slots, lines):
    """Match duplicate claimants to vacant slots without consulting the component."""
    owners = defaultdict(set)
    for driver, slot in slots.items():
        if slot:  # Pit lane starts (zero) can be shared.
            owners[slot].add(driver)
    claims = defaultdict(list)
    for driver, slot in slots.items():
        line = lines.get(driver)
        if slot and len(owners[slot]) > 1 and line and line not in owners:
            claims[line].append(driver)
    expected = slots.copy()
    for line, drivers in claims.items():
        if len(drivers) == 1:
            driver = drivers[0]
            owners[slots[driver]].remove(driver)
            expected[driver] = line
    for drivers in owners.values():
        if len(drivers) > 1:
            for driver in drivers:
                expected[driver] = None
    return expected


def _number(value):
    text = str(value).strip()
    return int(text) if text.isdecimal() else None


def _grid_evidence(raw):
    """Read pre-start lines, explicit corrections and clears in stream order."""
    slots, lines, sources = {}, {}, {}
    completed = set()
    inactive = started = False
    for _, _, line, key, stamp, msg in raw:
        if key == "SessionStatus":
            status = msg.get("Status") or msg.get("Message")
            started |= msg.get("Started") is True or status in {
                "Started",
                "Green",
                "GreenFlag",
                "Resumed",
                "Finished",
                "Finalised",
                "Ends",
            }
            inactive = status == "Inactive" and not started
        elif key == "TimingData":
            for rn, row in msg["Lines"].items():
                if _number(row.get("NumberOfLaps")):
                    completed.add(rn)
        elif key == "TimingAppData":
            for rn, row in msg["Lines"].items():
                if inactive and not completed and (slot := _number(row.get("Line"))):
                    lines[rn] = slot
                    if rn in slots:
                        sources[rn] = stamp, line
                if "GridPos" not in row:
                    continue
                if row["GridPos"] is None:
                    slots.pop(rn, None)
                elif (pos := _number(row["GridPos"])) is not None:
                    # After a lap, accept a first or corrective slot but not a
                    # retransmission that would move an already known starter.
                    if (
                        rn in completed
                        and _resolve_grid(slots, lines).get(rn) is not None
                    ):
                        continue
                    slots[rn] = pos
                else:
                    continue
                sources[rn] = stamp, line
    return slots, lines, sources


def _check_grid(raw, output, modular, live_grid, stats, deviation):
    """Compare final sensor and card data with the reconstructed starting order."""
    slots, lines, sources = _grid_evidence(raw)
    expected = _resolve_grid(slots, lines)
    stamp, line = max(sources.values(), key=lambda item: item[1], default=(None, None))
    source = {"stream": "TimingAppData", "time": stamp, "line": line}
    unresolved = None in expected.values()
    corrected = sum(
        pos is not None and pos != slots[rn] for rn, pos in expected.items()
    )
    if corrected or unresolved:
        stats["duplicate_grid_source_sessions"] += 1
        stats[
            "unresolved_duplicate_grid_sessions"
            if unresolved
            else "resolved_duplicate_grid_sessions"
        ] += 1
        stats["corrected_grid_entries"] += corrected
    if unresolved:
        if modular:
            deviation("ambiguous_modular_grid_not_withheld", **source)
        if live_grid:
            deviation("ambiguous_confirmed_grid_not_withheld", **source)
    elif slots:
        stats["explicit_modular_grid_sessions"] += 1
        if (
            not modular
            or {p["racing_number"]: p["grid_position"] for p in modular["grid"]}
            != expected
        ):
            deviation("modular_grid_reference_mismatch", **source)
    else:
        deviation("missing_grid_source", **source)
    stats["grid_entries"] += len(slots)
    for rn, (stamp, line) in sources.items():
        pos = expected.get(rn)
        actual = output.get(rn, {}).get("grid_position")
        evidence = {
            "driver": rn,
            "time": stamp,
            "line": line,
            "stream": "TimingAppData",
            "feed": slots.get(rn),
            "prestart_Line": lines.get(rn),
            "expected": pos,
        }
        if str(actual) != str(pos):
            deviation("sensor_vs_explicit_grid", **evidence, sensor=actual)
        if rn in live_grid:
            stats["confirmed_grid_entries"] += 1
            if str(actual) != str(live_grid[rn]):
                deviation(
                    "driver_position_vs_confirmed_grid",
                    **evidence,
                    sensor=actual,
                    confirmed=live_grid[rn],
                )
        if not unresolved and live_grid.get(rn) != pos:
            deviation(
                "confirmed_vs_unambiguous_grid", **evidence, confirmed=live_grid.get(rn)
            )


def audit(root: Path, component: Path) -> dict:
    """Run in the project CI Python in an isolated process, outside an event loop."""
    from homeassistant.const import __version__ as ha_version
    from homeassistant.core import HomeAssistant

    from custom_components import f1_sensor as f1
    from custom_components.f1_sensor.sensor import (
        F1ChampionshipPredictionDriversSensor,
        F1ChampionshipPredictionTeamsSensor,
        F1DriverPositionsSensor,
    )
    from custom_components.f1_sensor.starting_grid import StartingGridCoordinator

    component = Path(component).resolve()
    if Path(f1.__file__).resolve().parent != component:
        raise RuntimeError(
            "The imported F1 Sensor package does not match the requested checkout"
        )

    totals = Counter()
    differences = Counter()
    cases = defaultdict(list)
    findings = []
    affected = defaultdict(set)
    per_session = {}
    folders = sorted(
        p
        for p in session_folders(root)
        if p.name.endswith(("_Race", "_Sprint")) and p.is_dir()
    )
    if not folders:
        raise ValueError("No race or sprint folders")

    async def run(tmp):
        h = HomeAssistant(tmp)
        h.config_entries = SimpleNamespace(async_get_entry=lambda _: None)
        for folder in folders:
            raw, skipped = await asyncio.to_thread(_read, folder)
            stats = Counter(skipped)
            label = str(folder.relative_to(root))
            await check_session(h, label, raw, stats)

    async def check_session(h, label, raw, stats):
        stamp = key = line = None

        def deviation(kind, **values):
            differences[kind] += 1
            affected[kind].add(label)
            row = {
                "session": label,
                "time": stamp,
                "stream": key,
                "line": line,
                **values,
            }
            findings.append({"code": kind, **row})
            if len(cases[kind]) < 3 and not any(
                c["session"] == label for c in cases[kind]
            ):
                cases[kind].append(row)

        stats["sprints" if label.endswith("_Sprint") else "races"] += 1
        sess = SimpleNamespace(data={})
        drivers = f1.LiveDriversCoordinator(h, sess)
        positions = F1DriverPositionsSensor(drivers, "position", "audit", "F1")
        positions.hass = h
        positions._session_info_coordinator = sess
        grid = StartingGridCoordinator(h, sess, session=object())
        grid._maybe_schedule_archive_fetch = lambda *a: None
        grid._maybe_schedule_grid_recovery = lambda *a: None
        championship = f1.ChampionshipPredictionCoordinator(h, sess)
        projections = {
            "Drivers": F1ChampionshipPredictionDriversSensor(
                championship, "driver", "audit", "F1"
            ),
            "Teams": F1ChampionshipPredictionTeamsSensor(
                championship, "team", "audit", "F1"
            ),
        }
        reference = {"Drivers": {}, "Teams": {}}
        previous = {}
        roster = {}
        live_grid = {}
        last_pos = {}
        final = False
        last_pos_source = {}
        base = datetime(int(label[:4]), 1, 1, tzinfo=UTC)
        for t, _, line, key, stamp, msg in raw:
            if key == "SessionInfo":
                sess.data.update(msg)
                drivers._on_sessioninfo(msg)
                grid._on_session_info(msg)
                championship._on_session_info(msg)
            elif key == "SessionStatus":
                drivers._on_sessionstatus(msg)
                grid._on_session_status(msg)
                final = msg.get("Status") in ("Finalised", "Ends")
            elif key == "DriverList":
                for num, row in msg.items():
                    if isinstance(row, dict) and row.get("Tla"):
                        roster[num] = row["Tla"]
                drivers._on_driverlist(msg)
                grid._on_driver_list(msg)
                championship._on_driverlist(msg)
            elif key == "TimingAppData":
                grid._on_timing_app_data(msg)
                drivers._on_timingapp(msg)
                if grid.data and grid.data.get("status") == "confirmed":
                    live_grid = {
                        v["racing_number"]: v["grid_position"]
                        for v in grid.data["grid"]
                    }
                elif grid.data and grid.data.get("status") == "unavailable":
                    live_grid = {}
            elif key == "TimingData":
                grid._on_timing_data(msg)
                drivers._on_timingdata(msg)
                if final:
                    continue
                for rn, row in msg["Lines"].items():
                    if str(row.get("Position", "")).isdigit():
                        last_pos[rn] = row["Position"]
                        last_pos_source[rn] = stamp, line
                        actual = drivers._state["drivers"][rn]["timing"].get("position")
                        stats["running_position_updates"] += 1
                        if str(actual) != str(row["Position"]):
                            deviation(
                                "timing_position",
                                driver=rn,
                                expected=row["Position"],
                                actual=actual,
                            )
            else:
                stats["prediction_frames"] += 1
                # Simulate one second resolution with an aligned source clock.
                # Separate the old-state mutation check from any clock assumptions.
                clock = base + timedelta(milliseconds=t)
                with patch.object(f1.dt_util, "utcnow", return_value=clock):
                    championship._on_bus_message(msg)
                for group, projection in projections.items():
                    patchset = msg.get(group) or {}
                    if not patchset:
                        continue
                    tab = group.lower()
                    expected = reference[group]
                    old_leader = [
                        id_
                        for id_, row in expected.items()
                        if row.get("PredictedPosition") == 1
                    ]
                    changed = []
                    for id_, update in patchset.items():
                        if not isinstance(update, dict):
                            continue
                        row = expected.setdefault(id_, {})
                        for field, new in update.items():
                            if (
                                field in ("PredictedPosition", "PredictedPoints")
                                and field in row
                                and row[field] != new
                            ):
                                changed.append((id_, field, row[field], new))
                            row[field] = new
                    leader = [
                        id_
                        for id_, row in expected.items()
                        if row.get("PredictedPosition") == 1
                    ]
                    stats[tab + "_frames"] += 1
                    if changed and leader == old_leader and len(leader) == 1:
                        stats[tab + "_same_leader_changes"] += 1
                    projection._apply_payload(championship.data)
                    actual = projection.extra_state_attributes[tab]
                    if len(leader) == 1:
                        p1 = leader[0]
                        name = (
                            roster.get(p1)
                            if group == "Drivers"
                            else expected[p1].get("TeamName", p1)
                        )
                        if name and projection.native_value != name:
                            deviation(
                                tab + "_incorrect_leader",
                                expected=name,
                                actual=projection.native_value,
                            )
                    else:
                        deviation(
                            tab + "_ambiguous_or_missing_source_P1",
                            leaders=leader,
                            observed=projection.native_value,
                        )
                    for id_, row in expected.items():
                        stats[tab + "_row_comparisons"] += 1
                        for field in ("PredictedPoints", "PredictedPosition"):
                            if (
                                field in row
                                and actual.get(id_, {}).get(field) != row[field]
                            ):
                                deviation(
                                    tab + "_incorrect_prediction",
                                    member=id_,
                                    field=field,
                                    expected=row[field],
                                    actual=actual.get(id_, {}).get(field),
                                )
                    entity_id = "sensor.local_prediction_" + tab
                    prev = previous.get(group)
                    if changed and prev:
                        stats[tab + "_changes"] += 1
                        old, old_stamp, old_line = prev
                        for id_, field, before, after in changed:
                            value = old.attributes[tab].get(id_, {}).get(field)
                            if value != before:
                                deviation(
                                    tab + "_old_state_mutated",
                                    prior_time=old_stamp,
                                    prior_line=old_line,
                                    member=id_,
                                    field=field,
                                    old=before,
                                    old_after_ingest=value,
                                    new=after,
                                )
                                break
                    h.states.async_set(
                        entity_id,
                        projection.native_value or "unknown",
                        projection.extra_state_attributes,
                    )
                    state = h.states.get(entity_id)
                    if changed and prev and prev[0] is state:
                        deviation(
                            tab + "_no_new_state_in_aligned_clock_model",
                            prior_time=prev[1],
                            prior_line=prev[2],
                            first_difference=changed[0],
                        )
                    previous[group] = state, stamp, line
        output = {}
        if drivers.data:
            positions._update_from_coordinator(initial=True)
            output = {
                row["racing_number"]: row
                for row in positions.extra_state_attributes["drivers"]
            }
            for rn, pos in last_pos.items():
                stats["last_position_checks"] += 1
                stamp, line = last_pos_source[rn]
                key = "TimingData"
                actual = output.get(rn, {}).get("current_position")
                if str(actual) != str(pos):
                    deviation(
                        "driver_sensor_last_position",
                        driver=rn,
                        expected=pos,
                        actual=actual,
                    )
        modular = drivers.modular_starting_grid_reference
        _check_grid(raw, output, modular, live_grid, stats, deviation)
        await drivers.async_close()
        await championship.async_close()
        await grid.async_close()
        per_session[label] = dict(stats)
        totals.update(stats)

    with (
        tempfile.TemporaryDirectory() as tmp,
        patch.object(f1, "async_get_clientsession", return_value=object()),
    ):
        asyncio.run(run(tmp))
    return {
        "ha_version": ha_version,
        "counts": dict(totals),
        "deviations": dict(differences),
        "affected_sessions": {k: len(v) for k, v in affected.items()},
        "examples": dict(cases),
        "findings": findings,
        "per_session": per_session,
        "scope": "Race and sprint archive. Ordered callbacks with SessionInfo, SessionStatus, DriverList, TimingAppData (Line/GridPos), TimingData (Position/NumberOfLaps), ChampionshipPrediction. Grid is compared before session teardown. Only uncontested pre-start lines can correct a duplicate GridPos. Predictions compare cumulative position/points, sensor projections and isolated Home Assistant state machine writes on nonempty group patches. An aligned source clock models possible suppressed notifications. A previous State changing after publication does not depend on clock alignment. No network, full entity setup, WebSocket, dashboard or live delivery.",
    }
