"""Teammate comparisons derived from published season classifications."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Sequence
from copy import deepcopy
from dataclasses import dataclass, field
import hashlib
import json
import re
from statistics import median

from .card_data_models import DataSnapshot
from .data_helpers import _parse_lap_time_to_secs
from .static_data_models import ProjectionModel

_UNAVAILABLE = DataSnapshot(
    None, {"season": None, "round_count": 0, "pairs": [], "unpaired": []}
)
_UNCLASSIFIED = frozenset({"R", "D", "W", "F", "N", "E", "NC"})


def _text(value: object) -> str | None:
    if isinstance(value, str):
        return value.strip() or None
    return None


def _positive_number(value: object) -> int | None:
    text = str(value)
    if 1 <= len(text) <= 4 and text.isascii() and text.isdecimal():
        return int(text) or None
    return None


def _classification(row: dict) -> str | None:
    raw = row.get("positionText")
    if type(raw) is int:
        return str(raw)
    return _text(raw)


def _outcome(
    rows: list[dict], marks: list[str | None]
) -> tuple[int | None, str | None]:
    """Return the index of the winner, or why this pair cannot be compared."""
    if None in marks:
        return None, "missing_classification"
    if any(mark in _UNCLASSIFIED for mark in marks):
        return None, "unclassified"
    first, second = (_positive_number(mark) for mark in marks)
    if (
        first is None
        or second is None
        or first == second
        or first != _positive_number(rows[0].get("position"))
        or second != _positive_number(rows[1].get("position"))
    ):
        return None, "ambiguous_position"
    return int(second < first), None


def _driver_info(row: dict) -> dict:
    driver = row["Driver"]
    name = " ".join(
        part for key in ("givenName", "familyName") if (part := _text(driver.get(key)))
    )
    return {
        "id": driver["driverId"].strip(),
        "code": _text(driver.get("code")),
        "name": name or None,
    }


def _lap_ms(value: object) -> int | None:
    """Parse published lap times, rejecting placeholders and malformed seconds."""
    time = _text(value)
    if not time or not re.fullmatch(r"(?:[0-9]{1,2}:)?[0-5]?[0-9]\.[0-9]{1,3}", time):
        return None
    return round(_parse_lap_time_to_secs(time) * 1000) or None


def _status(row: dict) -> str:
    return (_text(row.get("status")) or "").casefold().replace("_", " ")


def _qualifying_mark(row: dict, positions: Counter) -> str | None:
    """Use qualifying order only when the position and participation are clear."""
    place = _positive_number(row.get("position"))
    if (
        not place
        or positions[place] != 1
        or not _lap_ms(row.get("Q1"))
        or row.get("is_classified") is False
        or _status(row) in {"disqualified", "dsq", "did not qualify", "dnq", "excluded"}
        or ("positionText" in row and _classification(row) != str(place))
    ):
        return None
    return str(place)


def _average(values: list[int]) -> float | None:
    return round(sum(values) / len(values), 2) if values else None


def _qualifying_stats(rounds: list[list[dict]]) -> dict:
    """Only counted sessions contribute, using the last common timed segment."""
    positions = [[], []]
    timed = {"Q2": [0, 0], "Q3": [0, 0]}
    gaps = []
    for rows in rounds:
        for i, row in enumerate(rows):
            positions[i].append(int(row["position"]))
        gap = None
        for segment in ("Q1", "Q2", "Q3"):
            first, second = (_lap_ms(row.get(segment)) for row in rows)
            if segment in timed:
                timed[segment][0] += int(first is not None)
                timed[segment][1] += int(second is not None)
            if first is not None and second is not None:
                gap = first - second
        if gap is not None:
            gaps.append(gap)
    return {
        "avg_position": [_average(p) for p in positions],
        "first_places": [p.count(1) if p else None for p in positions],
        "q2_times": timed["Q2"] if rounds else [None, None],
        "q3_times": timed["Q3"] if rounds else [None, None],
        "gap_seconds": median(gaps) / 1000 if gaps else None,
        "gap_samples": len(gaps),
    }


def _race_status(row: dict) -> str:
    """A classified driver can retire, and an unclassified driver can finish."""
    status = _status(row)
    mark = _classification(row)
    if mark == "D" or status in {"disqualified", "dsq"}:
        return "dsq"
    if mark == "W" or status in {"did not start", "dns", "withdrew"}:
        return "dns"
    if status in {"finished", "lapped"} or re.fullmatch(r"\+[0-9]+ laps?", status):
        return "finished"
    if status in {"retired", "dnf", "did not finish"}:
        # Jolpica has reported both pre-start and first-lap exits as
        # "Retired" with zero completed laps.
        if (
            status != "retired"
            or _positive_number(row.get("laps"))
            or _positive_number(mark)
        ):
            return "dnf"
    return "unknown_status"


def _fastest_lap(row: dict) -> dict:
    lap = row.get("FastestLap")
    return lap if isinstance(lap, dict) else {}


def _best_time(row: dict) -> int | None:
    time = _fastest_lap(row).get("Time")
    return _lap_ms(time.get("time")) if isinstance(time, dict) else None


def _driver_stats(rows: list[dict]) -> dict:
    """Keep actual points and outcomes even on weekends excluded from the duel."""
    marks = [_classification(row) for row in rows]
    statuses = Counter(_race_status(row) for row in rows)
    grids, finishes, gains, points, ranks = [], [], [], [], []
    for row, mark in zip(rows, marks, strict=True):
        grid = _positive_number(row.get("grid"))
        if grid:
            grids.append(grid)
        place = _positive_number(mark)
        if place and place == _positive_number(row.get("position")):
            finishes.append(place)
            if grid:
                gains.append(grid - place)
        raw = str(row.get("points"))
        if re.fullmatch(r"[0-9]{1,4}(?:\.[0-9]{1,6})?", raw):
            points.append(float(raw))
        if rank := _positive_number(_fastest_lap(row).get("rank")):
            ranks.append(rank)
    unclassified = sum(mark in _UNCLASSIFIED for mark in marks)
    positions_known = len(finishes) + unclassified == len(rows)
    points_known = len(points) == len(rows)
    return {
        "points": round(sum(points), 6) if points_known else None,
        "victories": finishes.count(1) if positions_known else None,
        "podiums": sum(place <= 3 for place in finishes) if positions_known else None,
        "points_finishes": sum(p > 0 for p in points) if points_known else None,
        "avg_grid": _average(grids),
        "grid_samples": len(grids),
        "avg_finish": _average(finishes),
        "finish_samples": len(finishes),
        "positions_gained": sum(gains) if gains else None,
        "positions_samples": len(gains),
        "fastest_laps": ranks.count(1) if ranks else None,
        "unclassified": unclassified if positions_known else None,
        "unknown_status": statuses["unknown_status"],
        **{
            key: statuses[key] if statuses["unknown_status"] < len(rows) else None
            for key in ("dnf", "dns", "dsq")
        },
    }


def _race_stats(rounds: list[list[dict]]) -> dict:
    first, second = (_driver_stats([rows[i] for rows in rounds]) for i in range(2))
    faster = [0, 0]
    samples = 0
    for rows in rounds:
        a, b = map(_best_time, rows)
        if a is not None and b is not None:
            samples += 1
            if a != b:
                faster[int(b < a)] += 1
    return {
        **{key: [value, second[key]] for key, value in first.items()},
        "faster_laps": faster if samples else [None, None],
        "faster_lap_samples": samples,
    }


@dataclass(slots=True)
class _Pair:
    team_name: str | None
    drivers: list[dict]
    wins: list[int] = field(default_factory=lambda: [0, 0])
    results: list[dict] = field(default_factory=list)
    rows: list[list[dict]] = field(default_factory=list)

    def add(
        self,
        number: int,
        name: str | None,
        rows: list[dict],
        qualifying_positions: Counter | None,
    ) -> None:
        marks = [
            _qualifying_mark(row, qualifying_positions)
            if qualifying_positions is not None
            else _classification(row)
            for row in rows
        ]
        index, reason = _outcome(rows, marks)
        if qualifying_positions is None or index is not None:
            self.rows.append(rows)
        winner = None
        if index is not None:
            self.wins[index] += 1
            winner = self.drivers[index]["id"]
        self.results.append(
            {
                "round": number,
                "race_name": name,
                "positions": marks,
                "winner": winner,
                "reason": reason,
            }
        )


@dataclass(slots=True)
class _Season:
    season: int
    rounds: int
    section: str | None
    pairs: dict = field(default_factory=dict)
    unpaired: list = field(default_factory=list)

    def add_race(self, number: int, race: dict) -> bool:
        teams = defaultdict(list)
        identities = Counter()
        entries_for_round = race[self.section or "Results"]
        for row in entries_for_round:
            if not isinstance(row, dict):
                return False
            constructor = row.get("Constructor")
            team = (
                _text(constructor.get("constructorId"))
                if isinstance(constructor, dict)
                else None
            )
            if team is None:
                # The missing team could affect any of the lineups at this race.
                return False
            driver = row.get("Driver")
            driver_id = (
                _text(driver.get("driverId")) if isinstance(driver, dict) else None
            )
            identities[driver_id] += 1
            teams[team].append((driver_id, row))

        qualifying_positions = (
            Counter(_positive_number(row.get("position")) for row in entries_for_round)
            if self.section == "QualifyingResults"
            else None
        )
        for team, entries in sorted(teams.items()):
            team_name = _text(entries[0][1]["Constructor"].get("name"))
            driver_ids = sorted(driver_id for driver_id, _ in entries if driver_id)
            if (
                len(entries) != 2
                or len(driver_ids) != 2
                or any(identities[driver_id] != 1 for driver_id in driver_ids)
            ):
                self.unpaired.append(
                    {
                        "round": number,
                        "constructor_id": team,
                        "constructor_name": team_name,
                        "driver_ids": driver_ids,
                        "reason": "incomplete_lineup"
                        if len(entries) != 2
                        else "ambiguous_driver_identity",
                    }
                )
                continue
            rows = [row for _, row in sorted(entries, key=lambda entry: entry[0])]
            pair_key = (team, *driver_ids)
            if pair_key not in self.pairs:
                self.pairs[pair_key] = _Pair(
                    team_name, [_driver_info(row) for row in rows]
                )
            self.pairs[pair_key].add(
                number, _text(race.get("raceName")), rows, qualifying_positions
            )
        return True

    def projection(self) -> tuple[DataSnapshot, dict]:
        summaries = []
        details = {}
        total = 0
        for key, pair in sorted(self.pairs.items()):
            stats = None
            if self.section:
                stats = (
                    _qualifying_stats(pair.rows)
                    if self.section == "QualifyingResults"
                    else _race_stats(pair.rows)
                )
            encoded = json.dumps(
                [pair.results, stats] if stats else pair.results,
                ensure_ascii=False,
                separators=(",", ":"),
            ).encode()
            revision = hashlib.blake2s(encoded, digest_size=12).hexdigest()
            counted = sum(pair.wins)
            total += counted
            summaries.append(
                {
                    "constructor_id": key[0],
                    "constructor_name": pair.team_name,
                    "drivers": pair.drivers,
                    "wins": pair.wins,
                    "counted": counted,
                    "excluded": len(pair.results) - counted,
                    "revision": revision,
                    **({"stats": stats} if stats else {}),
                }
            )
            if self.section:
                continue
            details[key] = {
                "season": self.season,
                "constructor_id": key[0],
                "driver_ids": list(key[1:]),
                "revision": revision,
                "results": pair.results,
            }
        summary = DataSnapshot(
            total,
            {
                "season": self.season,
                "round_count": self.rounds,
                "pairs": summaries,
                "unpaired": self.unpaired,
            },
        )
        return summary, details


def _build(payload, section: str | None = None) -> tuple[DataSnapshot, dict]:
    """Use one unambiguous source year and one complete classification per round."""
    metadata = payload.get("MRData") if isinstance(payload, dict) else None
    table = metadata.get("RaceTable") if isinstance(metadata, dict) else None
    races = table.get("Races") if isinstance(table, dict) else None
    if not isinstance(races, list):
        return _UNAVAILABLE, {}

    year = _positive_number(table.get("season"))
    ordered = {}
    for race in races:
        if (
            not isinstance(race, dict)
            or not isinstance(race.get(section or "Results"), list)
            or not race[section or "Results"]
        ):
            return _UNAVAILABLE, {}
        race_year = _positive_number(race.get("season"))
        number = _positive_number(race.get("round"))
        if year is None and "season" not in table:
            year = race_year
        if not race_year or race_year != year or not number or number in ordered:
            return _UNAVAILABLE, {}
        ordered[number] = race
    if year is None or year < 1950:
        return _UNAVAILABLE, {}

    season = _Season(year, len(ordered), section)
    for number, race in sorted(ordered.items()):
        if not season.add_race(number, race):
            return _UNAVAILABLE, {}
    return season.projection()


class TeammateDuelsModel(ProjectionModel):
    """Share one season calculation between entities, subscribers and detail lookups."""

    _section: str | None = None

    def _projection(self) -> tuple[DataSnapshot, dict]:
        coordinator = self.coordinator
        payload = coordinator.data
        cached = getattr(coordinator, "_teammate_duels_cache", None)
        if cached is None or cached[0] is not payload:
            # The paginator supplies a fresh merged object for every refresh.
            cached = (payload, {})
            coordinator._teammate_duels_cache = cached
        sections = cached[1]
        if self._section not in sections:
            sections[self._section] = _build(payload, self._section)
        summary, details = sections[self._section]
        requested_year = _positive_number(
            getattr(coordinator, "requested_season", None)
        )
        if not self.available or (
            requested_year and requested_year != summary.attributes["season"]
        ):
            return _UNAVAILABLE, {}
        return summary, details

    @property
    def state(self):
        return self._projection()[0].value

    @property
    def extra_state_attributes(self):
        return deepcopy(self._projection()[0].attributes)

    def snapshot(self) -> DataSnapshot:
        summary, _ = self._projection()
        return DataSnapshot(summary.value, deepcopy(summary.attributes))

    def pair_details(
        self, season: int, constructor_id: str, driver_ids: Sequence[str]
    ) -> dict | None:
        summary, details = self._projection()
        if summary.attributes["season"] != season:
            return None
        return deepcopy(details.get((constructor_id, *driver_ids)))


class TeammateGPStatsModel(TeammateDuelsModel):
    """GP statistics and retirement counts, separate from the sensor summary."""

    _section = "Results"


class TeammateQualifyingModel(TeammateDuelsModel):
    """Qualifying classifications and comparable segment times."""

    _section = "QualifyingResults"


class TeammateSprintModel(TeammateDuelsModel):
    """Sprint scores and statistics, without combining them with Grand Prix."""

    _section = "SprintResults"
