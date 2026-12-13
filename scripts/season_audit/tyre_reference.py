"""Derive tyre checks from archive rows without importing the integration."""

from collections import defaultdict
from datetime import datetime
from heapq import merge

from .archive import race_start_ms, records


def race_origin(folder):
    info = next(records(folder, "SessionInfo"))[3]
    offset = info["GmtOffset"]
    if not offset.startswith(("+", "-")):
        offset = "+" + offset
    return race_start_ms(folder, datetime.fromisoformat(info["StartDate"] + offset))


def _updates(folder, start, end=None):
    """Keep lap completion and pit transitions ahead of same-time stint data."""

    def rows(name, fields=()):
        for ms, line, _, row in records(folder, name, fields):
            if end is not None and ms > end:
                return
            yield ms - start, name, line, row

    return merge(
        rows("TimingData", ("NumberOfLaps", "InPit")),
        rows("TimingAppData"),
        key=lambda row: row[0],
    )


def _stints(row):
    stints = row.get("Stints", {})
    return stints.items() if isinstance(stints, dict) else enumerate(stints or [])


def _known(value):
    return value not in (None, "", "UNKNOWN")


def delayed_changes(folder, start):
    """Identify delayed tyre confirmations using pit exits and subsequent lap reports."""
    drivers = defaultdict(dict)
    tyres = defaultdict(dict)
    found = []
    for ms, stream, line, payload in _updates(folder, start):
        for number, row in payload.get("Lines", {}).items():
            car = drivers[number]
            if stream == "TimingData":
                if "NumberOfLaps" in row:
                    car["lap"] = int(row["NumberOfLaps"])
                if ms > 0 and "InPit" in row:
                    if row["InPit"]:
                        car["enter"] = ms
                        car.pop("exit", None)
                    elif "enter" in car and "exit" not in car:
                        car["exit"] = ms
                        car["exit_lap"] = car.get("lap", 0)
                continue
            for index, delta in _stints(row):
                if not delta:
                    continue
                key = (number, int(index))
                data = tyres[key]
                if "LapNumber" in delta and "case" in data:
                    data.pop("case").update(
                        lap_reported=ms, lap_line=line, lap_number=delta["LapNumber"]
                    )
                previous = data.get("TyresNotChanged")
                data.update(delta)
                if delta.get("Compound") == "UNKNOWN":
                    data["unknown"] = ms
                elif _known(delta.get("Compound")):
                    data.setdefault("named", ms)
                if (
                    previous != "1"
                    or delta.get("TyresNotChanged") != "0"
                    or "exit" not in car
                ):
                    continue
                if car.get("lap", 0) <= car["exit_lap"]:
                    continue
                item = {
                    "driver": number,
                    "index": int(index),
                    "enter": car["enter"],
                    "exit": car["exit"],
                    "exit_lap": car["exit_lap"],
                    "first": car["exit_lap"] + 1,
                    "unknown": data.get("unknown"),
                    "named": data.get("named"),
                    "compound": data.get("Compound"),
                    "new": data.get("New"),
                    "total": data.get("TotalLaps"),
                    "age": data.get("StartLaps"),
                    "lap": car["lap"],
                    "confirmed": ms,
                    "line": line,
                }
                found.append(item)
                if "LapNumber" in delta:
                    item.update(
                        lap_reported=ms, lap_line=line, lap_number=delta["LapNumber"]
                    )
                else:
                    data["case"] = item
    return found


def changes(folder, start):
    """Require an actual pending set at this pit exit, not a later edit to an old stint."""
    return [
        item
        for item in delayed_changes(folder, start)
        if item["unknown"] is not None
        and item["named"] is not None
        and item["exit"] <= item["unknown"] < item["named"] <= item["confirmed"]
    ]


def tyre_points(change):
    """Anchor a nonlinear replay to the data, not a circuit-specific timestamp."""
    points = {}
    for key in ("enter", "exit", "unknown", "named", "confirmed"):
        ms = change[key]
        if key != "unknown":
            points[key + "_before"] = ms - 1
        points[key + "_after"] = ms + 1
    if "lap_reported" in change:
        points["reported"] = change["lap_reported"] + 1
    return points


def public_tyre(attributes, driver):
    rows = [
        r
        for r in attributes.get("drivers", [])
        if str(r.get("racing_number")) == driver
    ]
    if len(rows) != 1:
        return {"rows": len(rows)}
    row = rows[0]
    return {
        k: row.get(k)
        for k in (
            "racing_number",
            "compound",
            "new",
            "completed_laps",
            "in_pit",
            "stint_laps",
        )
    } | {
        "stints": [
            {
                k: stint.get(k)
                for k in (
                    "stint_index",
                    "compound",
                    "first_lap",
                    "last_lap",
                    "stint_laps",
                    "is_current",
                )
            }
            for stint in row.get("stints") or []
        ]
    }


def _snapshots(folder, start, offsets):
    """Assemble partial source rows only through each requested instant."""
    cars = defaultdict(dict)
    sets = defaultdict(dict)
    first = {}
    feed = iter(_updates(folder, start, start + max(offsets)))
    next_row = next(feed, None)
    last = {}
    for offset in sorted(set(offsets)):
        while next_row and next_row[0] <= offset:
            ms, stream, line, rows = next_row
            last[stream] = line
            for number, fields in rows.get("Lines", {}).items():
                car = cars[number]
                if stream == "TimingData":
                    if "NumberOfLaps" in fields:
                        car["completed_laps"] = int(fields["NumberOfLaps"])
                    if "InPit" in fields:
                        car["in_pit"] = fields["InPit"]
                        if fields["InPit"] is False and fields.get("PitOut") and ms > 0:
                            car["start"] = car.get("completed_laps", 0) + 1
                    continue
                for index, change in _stints(fields):
                    if not change:
                        continue
                    idx = int(index)
                    stint = sets[number].setdefault(idx, {})
                    stint.update(change)
                    if "Compound" in change:
                        first.setdefault(
                            (number, idx), 1 if idx == 0 else car.get("start")
                        )
            next_row = next(feed, None)
        yield offset, cars, sets, first, dict(last)


def _seconds(time):
    parts = time.split(":")
    return sum(float(part) * 60**i for i, part in enumerate(reversed(parts)))


def _strategy(number, car, sets, first):
    """A pending unknown set does not establish a new compound."""
    valid = []
    for i, data in sorted(sets.items()):
        if not _known(data.get("Compound")):
            continue
        if (
            valid
            and data.get("TyresNotChanged") == "1"
            and data["Compound"] == sets[valid[-1]]["Compound"]
        ):
            # Without a change of compound the new set still awaits confirmation.
            continue
        valid.append(i)
    if not valid:
        return {}
    current = sets[valid[-1]]
    completed = car.get("completed_laps")
    stints = []
    for pos, i in enumerate(valid):
        begin = first.get((number, i))
        active = pos == len(valid) - 1
        finish = completed if active else (first.get((number, valid[pos + 1])) or 0) - 1
        stints.append(
            {
                "stint_index": i,
                "compound": sets[i]["Compound"],
                "first_lap": begin,
                "last_lap": finish if finish and begin and finish >= begin else None,
                "stint_laps": max(0, (finish or 0) - begin + 1) if begin else None,
                "is_current": active,
            }
        )
    return {
        "racing_number": number,
        "compound": current["Compound"],
        "new": {"true": True, "false": False}.get(current.get("New")),
        "completed_laps": completed,
        "in_pit": car.get("in_pit"),
        "stint_laps": current.get("TotalLaps"),
        "stints": stints,
    }


def expectations(folder, start, points):
    """Freeze each expected row before later deltas can mutate it."""
    wanted = defaultdict(set)
    for p in points:
        wanted[p["offset_ms"]].add(p["driver"])
    rows = {}
    for ms, cars, sets, first, source in _snapshots(folder, start, wanted):
        for driver in wanted[ms]:
            rows[ms, driver] = {
                "source": source,
                "expected": _strategy(driver, cars[driver], sets[driver], first),
            }
    return rows


def _order(row):
    return (_seconds(row[0]), row[1])


def reference(folder, start_ms, seconds):
    """Time each physical set independently of the replay's TimingAppData index."""
    results = {}
    if not (folder / "CurrentTyres.txt").is_file():
        return {
            str(s): {
                key: {"gap": "Missing CurrentTyres"}
                for key in ("current_tyres", "tyre_statistics")
            }
            for s in seconds
        }

    def stream(name, fields=()):
        for ms, line, _, row in records(folder, name, fields):
            if ms > start_ms + max(seconds) * 1000:
                return
            yield ms - start_ms, name, line, row

    events = merge(
        stream("TimingData", ("LastLapTime", "InPit", "NumberOfLaps")),
        stream("CurrentTyres"),
        stream("DriverList"),
        key=lambda row: row[0],
    )
    event = next(events, None)
    index = defaultdict(int)
    compound = {}
    current = {}
    drivers = set()
    times = {}
    source = {}
    for second in sorted(seconds):
        while event and event[0] <= second * 1000:
            ms, name, line, row = event
            source[name] = line
            if name == "DriverList":
                drivers.update(k for k in row if k.isdecimal())
            elif name == "CurrentTyres":
                for number, item in row.get("Tyres", {}).items():
                    if not isinstance(item, dict):
                        continue
                    value = item.get("Compound")
                    if _known(value):
                        compound[number, index[number]] = value
                        current[number] = value
            elif ms > 0:
                for number, item in row.get("Lines", {}).items():
                    key = (number, index[number])
                    elapsed = (item.get("LastLapTime") or {}).get("Value")
                    if elapsed and (
                        key not in times or _seconds(elapsed) < _seconds(times[key])
                    ):
                        times[key] = elapsed
                    if item.get("InPit") is False and item.get("PitOut") is True:
                        index[number] += 1
            event = next(events, None)
        best = defaultdict(dict)
        for key, time in times.items():
            if key in compound:
                ranks = best[compound[key]]
                number = key[0]
                if number not in ranks or _seconds(time) < _seconds(ranks[number]):
                    ranks[number] = time
        top = {
            kind: sorted(([time, rn] for rn, time in ranks.items()), key=_order)[:3]
            for kind, ranks in best.items()
        }
        leader = min(top, key=lambda c: _seconds(top[c][0][0]), default=None)
        results[str(second)] = {
            "tyre_statistics": {
                "state": leader,
                "source": dict(source),
                "attrs": {
                    "best": top,
                    "fastest_time": top[leader][0][0] if leader else None,
                },
            },
            "current_tyres": {
                "state": str(len(drivers)),
                "source": dict(source),
                "attrs": {"compounds": dict(current)},
            },
        }
    return results


def details(key, attrs):
    if key == "current_tyres":
        return {
            "compounds": {
                str(d["racing_number"]): d["compound"]
                for d in attrs.get("drivers", [])
                if _known(d.get("compound"))
            }
        }
    if key == "tyre_statistics":
        best = {}
        for compound, data in attrs.get("compounds", {}).items():
            if times := data.get("best_times"):
                best[compound] = [[p["time"], str(p["racing_number"])] for p in times]
        return {"best": best, "fastest_time": attrs.get("fastest_time")}
    return {}
