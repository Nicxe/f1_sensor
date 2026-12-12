"""Small season classifications for constructor dashboards, independent of driver pairs."""

from __future__ import annotations

from collections import Counter
from copy import deepcopy

from .card_data_models import DataSnapshot
from .season_classifications import (
    _UNCLASSIFIED,
    _classification,
    _fastest_lap,
    _lap_ms,
    _points,
    _positive_number,
    _qualifying_mark,
    _race_status,
    _season_races,
    _text,
)
from .static_data_models import ProjectionModel

_UNAVAILABLE = DataSnapshot(None, {"season": None, "rounds": []})


def _race_car(row: dict, positions: Counter, ranks: Counter) -> dict:
    """Keep actual retirement and published classification independent."""
    status = _race_status(row)
    mark = _classification(row)
    position = _positive_number(mark)
    if (
        position != _positive_number(row.get("position"))
        or positions[position] != 1
        or status in {"dns", "dsq"}
        or row.get("is_classified") is False
    ):
        position = None
    rank = _positive_number(_fastest_lap(row).get("rank"))
    laps = row.get("laps")
    return {
        "position": position,
        "classified": True if position else False if mark in _UNCLASSIFIED else None,
        "grid": _positive_number(row.get("grid")),
        "points": _points(row),
        "laps": 0 if str(laps) == "0" else _positive_number(laps),
        "status": status,
        "fastest": rank == 1 if rank and ranks[rank] == 1 else None,
    }


def _qualifying_car(row: dict, positions: Counter, leader: dict | None) -> dict:
    position = _positive_number(_qualifying_mark(row, positions))
    gap = None
    if position and leader:
        for segment in ("Q3", "Q2", "Q1"):
            time = _lap_ms(row.get(segment))
            reference = _lap_ms(leader.get(segment))
            if time is not None and reference is not None:
                gap = time - reference
                break
    return {
        "position": position,
        "q2": bool(_lap_ms(row.get("Q2"))) if position else None,
        "q3": bool(_lap_ms(row.get("Q3"))) if position else None,
        "gap_ms": gap,
    }


def _round(number: int, race: dict, section: str) -> dict | None:
    rows = race[section]
    if not all(isinstance(row, dict) for row in rows):
        return None
    positions = Counter(_positive_number(row.get("position")) for row in rows)
    qualifying = section == "QualifyingResults"
    if qualifying:
        leader = next(
            (row for row in rows if _qualifying_mark(row, positions) == "1"), None
        )
    else:
        ranks = Counter(_positive_number(_fastest_lap(row).get("rank")) for row in rows)

    teams = {}
    drivers = set()
    numbers = set()
    winner_laps = None
    for row in rows:
        constructor, driver = row.get("Constructor"), row.get("Driver")
        if not isinstance(constructor, dict) or not isinstance(driver, dict):
            return None
        team_id = _text(constructor.get("constructorId"))
        driver_id = _text(driver.get("driverId"))
        car_number = _positive_number(row.get("number"))
        if not team_id or not driver_id or driver_id in drivers:
            return None
        drivers.add(driver_id)
        if car_number:
            # Shared cars cannot be attributed by counting driver rows.
            if car_number in numbers:
                return None
            numbers.add(car_number)
        team = teams.setdefault(
            team_id, {"id": team_id, "name": _text(constructor.get("name")), "cars": []}
        )
        if qualifying:
            stats = _qualifying_car(row, positions, leader)
        else:
            stats = _race_car(row, positions, ranks)
            if stats["position"] == 1:
                winner_laps = stats["laps"]
        team["cars"].append(
            {"id": driver_id, "code": _text(driver.get("code")), **stats}
        )

    result = {
        "round": number,
        "race_name": _text(race.get("raceName")),
        "teams": list(teams.values()),
    }
    if not qualifying:
        result["winner_laps"] = winner_laps
    return result


def _build(payload: object, section: str, calendar: dict | None) -> DataSnapshot:
    source = _season_races(payload, section)
    if source is None:
        return _UNAVAILABLE
    year, races = source
    schedule = _season_races(calendar, None)
    rounds = []
    for number, race in sorted(races.items()):
        result = _round(number, race, section)
        if result is None:
            return _UNAVAILABLE
        if section == "Results":
            event = (
                schedule[1].get(number) if schedule and schedule[0] == year else None
            )
            scheduled = None
            if event is not None:
                if "Sprint" not in event:
                    scheduled = False
                elif isinstance(event["Sprint"], dict):
                    scheduled = True
            result["sprint_scheduled"] = scheduled
        rounds.append(result)
    return DataSnapshot(len(rounds), {"season": year, "rounds": rounds})


class TeamGPStatsModel(ProjectionModel):
    """Reuse one projection per card store until its merged input changes."""

    _section = "Results"
    _cached: tuple | None = None

    def _snapshot_for_owner(self) -> DataSnapshot:
        """The card store copies this result at its consumer boundary."""
        if not self.available:
            return _UNAVAILABLE
        payload = self.coordinator.data
        calendar = (
            getattr(self.coordinator, "season_calendar", None)
            if self._section == "Results"
            else None
        )
        cached = self._cached
        if cached is None or cached[0] is not payload or cached[1] is not calendar:
            cached = (payload, calendar, _build(payload, self._section, calendar))
            self._cached = cached
        result = cached[2]
        year = _positive_number(getattr(self.coordinator, "requested_season", None))
        if year and year != result.attributes["season"]:
            return _UNAVAILABLE
        return result

    def snapshot(self) -> DataSnapshot:
        return deepcopy(self._snapshot_for_owner())


class TeamSprintStatsModel(TeamGPStatsModel):
    """Sprint results stay separate even if no GP has been held yet."""

    _section = "SprintResults"


class TeamQualifyingModel(TeamGPStatsModel):
    """Qualifying order and timed segment comparisons."""

    _section = "QualifyingResults"
