"""Grand Prix teammate comparisons derived from published season classifications."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Sequence
from copy import deepcopy
from dataclasses import dataclass, field
import hashlib
import json

from .card_data_models import DataSnapshot
from .static_data_models import ProjectionModel

_UNAVAILABLE = DataSnapshot(
    None, {"season": None, "round_count": 0, "pairs": [], "unpaired": []}
)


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
    if any(mark in {"R", "D", "W", "F", "N", "E", "NC"} for mark in marks):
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


@dataclass(slots=True)
class _Pair:
    team_name: str | None
    drivers: list[dict]
    wins: list[int] = field(default_factory=lambda: [0, 0])
    results: list[dict] = field(default_factory=list)

    def add(self, number: int, name: str | None, rows: list[dict]) -> None:
        marks = [_classification(row) for row in rows]
        index, reason = _outcome(rows, marks)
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
    pairs: dict = field(default_factory=dict)
    unpaired: list = field(default_factory=list)

    def add_race(self, number: int, race: dict) -> bool:
        teams = defaultdict(list)
        identities = Counter()
        for row in race["Results"]:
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
            self.pairs[pair_key].add(number, _text(race.get("raceName")), rows)
        return True

    def projection(self) -> tuple[DataSnapshot, dict]:
        summaries = []
        details = {}
        total = 0
        for key, pair in sorted(self.pairs.items()):
            encoded = json.dumps(
                pair.results, ensure_ascii=False, separators=(",", ":")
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
                }
            )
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


def _build(payload) -> tuple[DataSnapshot, dict]:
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
            or not isinstance(race.get("Results"), list)
            or not race["Results"]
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

    season = _Season(year, len(ordered))
    for number, race in sorted(ordered.items()):
        if not season.add_race(number, race):
            return _UNAVAILABLE, {}
    return season.projection()


class TeammateDuelsModel(ProjectionModel):
    """Share one season calculation between entities, subscribers and detail lookups."""

    def _projection(self) -> tuple[DataSnapshot, dict]:
        coordinator = self.coordinator
        payload = coordinator.data
        cached = getattr(coordinator, "_teammate_duels_cache", None)
        if cached is None or cached[0] is not payload:
            # The paginator supplies a fresh merged object for every refresh.
            cached = (payload, *_build(payload))
            coordinator._teammate_duels_cache = cached
        summary, details = cached[1:]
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
