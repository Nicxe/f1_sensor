"""Small, language-neutral briefing rows from already fetched race results."""

from __future__ import annotations

import re

from .data_helpers import _published_date
from .season_classifications import (
    _classification,
    _fastest_lap,
    _lap_ms,
    _positive_number,
    _race_status,
    _text,
)


def _driver(row: dict) -> dict | None:
    driver, team = row.get("Driver"), row.get("Constructor")
    if not isinstance(driver, dict) or not _text(driver.get("driverId")):
        return None
    name = " ".join(
        text for key in ("givenName", "familyName") if (text := _text(driver.get(key)))
    ) or _text(driver.get("code"))
    if not name:
        return None
    return {
        "driver_name": name,
        "constructor_name": _text(team.get("name")) if isinstance(team, dict) else None,
    }


def _placed(rows: list[dict], position: int) -> dict | None:
    matches = [r for r in rows if _positive_number(r.get("position")) == position]
    if len(matches) != 1:
        return None
    row = matches[0]
    if (
        ("positionText" in row and _classification(row) != str(position))
        or row.get("is_classified") is False
        or _race_status(row) in {"dns", "dsq"}
    ):
        return None
    return row


def _gap_ms(winner: dict, second: dict) -> int | None:
    """Only use an explicit elapsed gap between two same-lap finishers."""
    if (
        not (laps := _positive_number(winner.get("laps")))
        or laps != _positive_number(second.get("laps"))
        or any(_text(row.get("status")) != "Finished" for row in (winner, second))
    ):
        return None
    timing = second.get("Time")
    gap = _text(timing.get("time")) if isinstance(timing, dict) else None
    if not gap or not (match := re.fullmatch(r"\+([0-9]{1,4})\.([0-9]{1,3})", gap)):
        return None
    return int(match[1]) * 1000 + int(match[2].ljust(3, "0")) or None


def _ranked_lap(rows: list[dict]) -> dict | None:
    matches = [r for r in rows if _positive_number(_fastest_lap(r).get("rank")) == 1]
    if len(matches) != 1:
        return None
    row = matches[0]
    lap = _fastest_lap(row)
    timing = lap.get("Time")
    time = _text(timing.get("time")) if isinstance(timing, dict) else None
    number = _positive_number(lap.get("lap"))
    driver_laps = _positive_number(row.get("laps"))
    driver = _driver(row)
    if (
        not driver
        or _race_status(row) in {"dsq", "dns"}
        or not _lap_ms(time)
        or not number
        or not driver_laps
        or number > driver_laps
    ):
        return None
    return {**driver, "lap": number, "time": time}


def _visit(race: dict, circuit_id: str) -> tuple[str, str, str] | None:
    season = _positive_number(race.get("season"))
    round_number = _positive_number(race.get("round"))
    date = _published_date(race.get("date"))
    circuit = race.get("Circuit")
    if (
        not season
        or not round_number
        or not date
        or date[:4] != str(season)
        or not isinstance(circuit, dict)
        or circuit.get("circuitId") != circuit_id
    ):
        return None
    return str(season), str(round_number), date


def briefing_race(visit: dict, result: dict, circuit_id: str) -> dict | None:
    """Match the result to the historical calendar visit before attributing it."""
    key = _visit(visit, circuit_id)
    if not key or _visit(result, circuit_id) != key:
        return None
    season, round_number, date = key
    rows = result.get("Results")
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        return None
    first = _placed(rows, 1)
    if not first or _race_status(first) == "dnf" or not (winner := _driver(first)):
        return None
    second = _placed(rows, 2)
    runner_up = _driver(second) if second else None
    if runner_up and second["Driver"]["driverId"] == first["Driver"]["driverId"]:
        runner_up = None
    return {
        "season": season,
        "round": round_number,
        "date": date,
        "race_name": _text(visit.get("raceName")),
        "winner": {
            **winner,
            "grid": _positive_number(first.get("grid")),
            "laps": _positive_number(first.get("laps")),
        },
        "runner_up": runner_up,
        "gap_ms": _gap_ms(first, second) if runner_up and second else None,
        "fastest_lap": _ranked_lap(rows),
    }


def _winner_identity(race: dict) -> tuple[str, str] | None:
    rows = race.get("Results")
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        return None
    first = _placed(rows, 1)
    if not first or _race_status(first) == "dnf":
        return None
    driver = _driver(first)
    if not driver or not driver["constructor_name"]:
        return None
    team_id = _text(first["Constructor"].get("constructorId"))
    return (first["Driver"]["driverId"], team_id) if team_id else None


def build_briefing(
    target: dict,
    visits: list[dict],
    winners: list[dict],
    details: list[tuple[dict, dict]],
) -> dict | None:
    """Reconcile independently cached calendar, winners and detailed results."""
    circuit_id = target["Circuit"]["circuitId"]
    target_key = _visit(target, circuit_id)
    if not target_key:
        return None
    calendar = {}
    previous_date = ""
    for visit in visits:
        key = _visit(visit, circuit_id)
        if not key or key[:2] in calendar or key[2] <= previous_date:
            return None
        calendar[key[:2]] = previous_date = key[2]

    identities = {}
    complete = True
    for race in winners:
        if not isinstance(race, dict):
            return None
        date = _published_date(race.get("date"))
        if date and date >= target_key[2]:
            continue
        key = _visit(race, circuit_id)
        if not key or calendar.get(key[:2]) != key[2]:
            # Even the latest five may be wrong if the calendar is older.
            return None
        identity = _winner_identity(race)
        if not identity or key[:2] in identities:
            complete = False
        identities[key[:2]] = identity

    rows = []
    for visit, result in details:
        row = briefing_race(visit, result, circuit_id)
        if not row:
            complete = False
            continue
        rows.append(row)
        if _winner_identity(result) != identities.get((row["season"], row["round"])):
            complete = False
    season, round_number, date = target_key
    return {
        "season": season,
        "round": round_number,
        "race_date": date,
        "circuit_id": circuit_id,
        "races": rows,
        "rankings_complete": complete and calendar.keys() == identities.keys(),
    }
