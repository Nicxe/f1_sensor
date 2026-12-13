"""Join stationary times to the same race, team and drivers as the GP cards."""

from collections import Counter, defaultdict
from datetime import date
from unicodedata import normalize
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .helpers import _parse_race_datetime, get_circuit_timezone
from .season_classifications import _positive_number, _text

# DHL's event selectors and Jolpica disagree on several circuit spellings.
_CIRCUITS = {
    "circuitparkzandvoort": "circuitzandvoort",
    "autodromonazionaledimonza": "autodromonazionalemonza",
    "lasvegasstripstreetcircuit": "lasvegasstripcircuit",
    "autodromointernazionaleenzoedinoferrari": "autodromoenzoedinoferrari",
}
_TEAMS = {
    "racingbulls": "rb",
    "redbullracing": "redbull",
    "kicksauber": "sauber",
}


def _key(value: object) -> str:
    """Compare complete names ignoring punctuation, case and accents."""
    text = normalize("NFD", (_text(value) or "").casefold())
    return "".join(char for char in text if char.isalnum())


def _venue(value: object) -> str:
    key = _key(value)
    return _CIRCUITS.get(key, key)


def _team(value: object) -> str:
    key = _key(value)
    return _TEAMS.get(key, key)


def _matches_day(event: dict, dates: set) -> bool:
    scheduled = event["date"]
    if scheduled is None or scheduled in dates:
        return True
    # Some calendar entries give the start of the weekend (Monza 2026).
    # Only use a later date when the actual stops agree with the GP day.
    day = event.get("service_day")
    if not isinstance(day, str) or day not in dates:
        return False
    try:
        return 1 <= (date.fromisoformat(day) - date.fromisoformat(scheduled)).days <= 2
    except ValueError:
        return False


def _event_candidates(race: dict, events: list[dict]) -> list[dict]:
    circuit = race.get("Circuit")
    if not isinstance(circuit, dict) or not (
        venue := _venue(circuit.get("circuitName"))
    ):
        return []
    # The local race day in Las Vegas can precede the UTC date of the start.
    day, time = _text(race.get("date")), _text(race.get("time"))
    dates = {day}
    zone = get_circuit_timezone(_text(circuit.get("circuitId")))
    if zone and time and (start := _parse_race_datetime(day, time, default_time="")):
        try:
            dates.add(start.astimezone(ZoneInfo(zone)).date().isoformat())
        except ZoneInfoNotFoundError:
            pass
    return [
        event
        for event in events
        if venue == _venue(event["venue"]) and _matches_day(event, dates)
    ]


def _entrants(results: list[dict]) -> tuple[dict, dict]:
    """Build the lineup from this round only, including drivers without a stop."""
    teams = {}
    identities = defaultdict(set)
    seen = set()
    cars = set()
    for row in results:
        if not isinstance(row, dict):
            return {}, {}
        team, driver = row.get("Constructor"), row.get("Driver")
        number = _positive_number(row.get("number"))
        if (
            not isinstance(team, dict)
            or not isinstance(driver, dict)
            or not (team_id := _text(team.get("constructorId")))
            or not (driver_id := _text(driver.get("driverId")))
            or driver_id in seen
            or (number and number in cars)
        ):
            return {}, {}
        seen.add(driver_id)
        cars.add(number)
        teams.setdefault(team_id, {})[driver_id] = []
        surname = _key(driver.get("familyName"))
        if not surname:
            continue
        full = _key(driver.get("givenName")) + surname
        for name in {_team(team_id), _team(team.get("name"))} - {""}:
            for label in {surname, full}:
                identities[name, label].add((team_id, driver_id))
    return teams, identities


def _stops(rows: list[dict], identities: dict) -> list[tuple] | None:
    """Reject the entire table if a winner or field median would be ambiguous."""
    stops = []
    seen = set()
    for row in rows:
        matches = identities.get((_team(row["team"]), _key(row.get("driver"))))
        if not matches or len(matches) != 1:
            return None
        ((team, driver),) = matches
        lap, points = row.get("lap"), row.get("points")
        duration = row["time_ms"]
        identity = (driver, lap, None if lap else duration)
        if (
            (lap is not None and (type(lap) is not int or lap < 1))
            or (points is not None and (type(points) is not int or points < 0))
            or identity in seen
        ):
            return None
        seen.add(identity)
        stops.append(
            (team, driver, {"time_ms": duration, "lap": lap, "points": points})
        )
    return stops


def comparison(summary: dict, events: list[dict], races: dict[int, dict]) -> dict:
    """Require a one-to-one event match, even for repeated venues in the archive."""
    matches = {
        number: _event_candidates(race, events) for number, race in races.items()
    }
    uses = Counter(
        event["id"] for candidates in matches.values() for event in candidates
    )
    rounds = []
    for number, race in sorted(races.items()):
        teams, identities = _entrants(race["Results"])
        candidates = matches[number]
        state = "unmatched" if events else "failed"
        if teams and len(candidates) == 1 and uses[candidates[0]["id"]] == 1:
            event = candidates[0]
            stops = _stops(event.get("rows", []), identities)
            if stops is not None:
                state = event["state"]
                for team, driver, stop in stops:
                    teams[team][driver].append(stop)
        rounds.append({"round": number, "state": state, "teams": teams})

    states = Counter(r["state"] for r in rounds)
    published = states["ready"] + states["stale"]
    if published:
        status = (
            "partial"
            if published < len(rounds)
            else "stale"
            if states["stale"]
            else "ready"
        )
    else:
        status = "unavailable" if states["failed"] or states["unmatched"] else "pending"
    return {
        "provider": summary["provider"],
        "year": summary["year"],
        "attribution": summary["attribution"],
        "status": status,
        "rounds": rounds,
        "completed_races": len(rounds),
        "published_races": published,
        "pending_races": states["pending"],
        "failed_races": states["failed"],
        "stale_races": states["stale"],
        "unmatched_races": states["unmatched"],
    }
