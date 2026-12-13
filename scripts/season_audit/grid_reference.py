"""Read driver identities, running positions and historical slots at replay time."""

from pathlib import Path

from .archive import records
from .positions import _grid_evidence, _resolve_grid

_FIELDS = {
    "SessionInfo": (),
    "SessionStatus": (),
    "DriverList": (),
    "TimingAppData": ('"GridPos"', '"Line"'),
    "TimingData": ('"Position"', '"NumberOfLaps"'),
    "LapCount": (),
}
_LIST = ("tla", "name", "team", "team_color", "first_name", "last_name", "reference")
_POSITIONS = ("tla", "team", "current_position", "grid_position", "completed_laps")


def details(key, attrs, channel=None):
    """Project public fields only, preserving duplicate rows as a count mismatch."""
    if key == "starting_grid":
        return {
            "session_key": attrs.get("session_key"),
            "grid_count": attrs.get("grid_count", 0),
            "grid": attrs.get("grid", []),
        }
    if key not in {"driver_list", "driver_positions"}:
        return {}
    fields = _LIST if key == "driver_list" else _POSITIONS
    rows = attrs.get("drivers") or []
    result = {
        "drivers": {
            str(row.get("racing_number")): {name: row.get(name) for name in fields}
            for row in rows
        },
        "rows": len(rows),
    }
    if key == "driver_positions":
        result["total_laps"] = attrs.get("total_laps")
        if channel == "card":
            result["starting_grid_reference"] = attrs.get("starting_grid_reference")
    return result


def _events(folder, end):
    events = []
    for order, (stream, fields) in enumerate(_FIELDS.items()):
        if not (folder / f"{stream}.txt").is_file():
            continue
        for ms, line, stamp, row in records(folder, stream, fields):
            if ms > end:
                break
            if stream in {"TimingData", "TimingAppData"} and not isinstance(
                row.get("Lines"), dict
            ):
                continue
            events.append((ms, order, line, stream, stamp, row))
    # A repeated DriverList snapshot in a multi-day archive can restart at zero.
    return sorted(events)


def _identity(row):
    color = row.get("TeamColour")
    return {
        "tla": row.get("Tla"),
        "name": row.get("FullName") or row.get("BroadcastName"),
        "team": row.get("TeamName"),
        "team_color": "#" + color.lstrip("#") if color else color,
        "first_name": row.get("FirstName"),
        "last_name": row.get("LastName"),
        "reference": row.get("Reference"),
    }


def _snapshot(events):
    names, positions, completed, laps, lines = {}, {}, {}, {}, {}
    session_key = None
    for _, _, line, stream, _, msg in events:
        lines[stream] = line
        if stream == "SessionInfo" and msg.get("Key") is not None:
            session_key = str(msg["Key"])
        elif stream == "DriverList":
            for rn, row in msg.items():
                if rn.isdecimal() and isinstance(row, dict):
                    names.setdefault(rn, {}).update(row)
        elif stream == "TimingData":
            for rn, row in msg["Lines"].items():
                if not isinstance(row, dict):
                    continue
                if "Position" in row:
                    value = row["Position"]
                    positions[rn] = (
                        (str(value).strip() or None) if value is not None else None
                    )
                if row.get("NumberOfLaps") is not None:
                    completed[rn] = int(row["NumberOfLaps"])
        elif stream == "LapCount":
            laps.update(msg)
    # The replay harness has no current weekend. Historical slots belong to
    # driver_positions and must not overwrite the separate live grid.
    result = {
        "starting_grid": {
            "state": None,
            "source": "Replay without a live weekend",
            "attrs": {"session_key": None, "grid_count": 0, "grid": []},
        }
    }
    if names:
        result["driver_list"] = {
            "state": str(len(names)),
            "source": f"DriverList:{lines['DriverList']}",
            "attrs": {
                "drivers": {rn: _identity(row) for rn, row in names.items()},
                "rows": len(names),
            },
        }
    else:
        result["driver_list"] = {"gap": "No DriverList rows at sample time"}

    slots, prestart, sources = _grid_evidence(events)
    if not names or not positions or not sources or laps.get("CurrentLap") is None:
        result["driver_positions"] = {
            "gap": "Incomplete driver, position, explicit grid or lap evidence"
        }
        return result

    grid = _resolve_grid(slots, prestart)
    drivers = {}
    for rn, row in names.items():
        slot = grid.get(rn)
        drivers[rn] = {
            "tla": row.get("Tla"),
            "team": row.get("TeamName"),
            "current_position": positions.get(rn),
            "grid_position": str(slot) if slot is not None else None,
            "completed_laps": completed.get(rn, 0),
        }
    card_grid = None
    if grid and None not in grid.values():
        card_grid = {
            "source": "TimingAppData.GridPos",
            "session_key": session_key,
            "grid": [
                {"racing_number": rn, "grid_position": grid[rn]}
                for rn in sorted(grid, key=lambda n: (grid[n], n))
            ],
        }
    result["driver_positions"] = {
        "state": str(laps["CurrentLap"]),
        "source": ", ".join(
            f"{key}:{lines[key]}"
            for key in ("DriverList", "TimingData", "TimingAppData", "LapCount")
        ),
        "attrs": {
            "drivers": drivers,
            "rows": len(names),
            "total_laps": laps.get("TotalLaps"),
        },
        "card_attrs": {"starting_grid_reference": card_grid},
    }
    return result


def reference(folder: Path, start_ms: int, seconds: tuple[int, ...]) -> dict:
    """Compare every driver at the requested offsets, including backward seeks."""
    events = _events(folder, start_ms + max(seconds, default=0) * 1000)
    result = {}
    for second in seconds:
        target = start_ms + second * 1000
        result[str(second)] = _snapshot(
            [event for event in events if event[0] <= target]
        )
    return result
