"""Shared validation for Jolpica season races, qualifying and sprints."""

from __future__ import annotations

from collections import Counter
import re

from .data_helpers import _parse_lap_time_to_secs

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


def _points(row: dict) -> float | None:
    raw = str(row.get("points"))
    if re.fullmatch(r"[0-9]{1,4}(?:\.[0-9]{1,6})?", raw):
        return float(raw)
    return None


def _season_races(
    payload: object, section: str | None
) -> tuple[int, dict[int, dict]] | None:
    """Require one source year, unique rounds and any requested classifications."""
    metadata = payload.get("MRData") if isinstance(payload, dict) else None
    table = metadata.get("RaceTable") if isinstance(metadata, dict) else None
    races = table.get("Races") if isinstance(table, dict) else None
    if not isinstance(races, list):
        return None

    year = _positive_number(table.get("season"))
    ordered = {}
    for race in races:
        if not isinstance(race, dict):
            return None
        if section and (not isinstance(race.get(section), list) or not race[section]):
            return None
        race_year = _positive_number(race.get("season"))
        number = _positive_number(race.get("round"))
        if year is None and "season" not in table:
            year = race_year
        if not race_year or race_year != year or not number or number in ordered:
            return None
        ordered[number] = race
    if year is None or year < 1950:
        return None

    return year, ordered
