"""Offline references for steward decisions, radio, pit stops and predictions."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
import re

from .archive import records


def _utc(value):
    stamp = datetime.fromisoformat(value)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _values(collection):
    return collection.values() if isinstance(collection, dict) else collection


def standings(entries):
    """Compare every predicted position and points total, including non-leaders."""
    return {
        str(key): [row.get("PredictedPosition"), row.get("PredictedPoints")]
        for key, row in entries.items()
    }


def details(key, attrs):
    """Select stable public fields only. Never copy signed media links."""
    attrs = attrs or {}
    if key == "race_control":
        return {k: attrs.get(k) for k in ("utc", "category", "flag")}
    if key == "team_radio":
        return {"racing_number": attrs.get("racing_number")}
    if key == "pitstops":
        return {
            "counts": {n: v.get("count") for n, v in attrs.get("cars", {}).items()},
            "stops": {
                n: [
                    [s.get("lap"), s.get("pit_stop_time"), s.get("pit_lane_time")]
                    for s in v["stops"]
                ]
                for n, v in attrs.get("cars", {}).items()
                if v.get("stops")
            },
        }
    if key == "investigations":
        return {
            "active": sorted(
                [
                    phase if not row.get("after_race") else "deferred",
                    sorted(row.get("racing_numbers", ())),
                    row.get("utc") or "",
                    row.get("lap"),
                ]
                for phase in ("noted", "under_investigation")
                for row in attrs.get(phase, ())
            ),
            "penalties": sorted(
                [
                    p.get("racing_number") or "",
                    p.get("penalty") or "",
                    p.get("utc") or "",
                ]
                for p in attrs.get("penalties", ())
            ),
        }
    if key in {"championship_prediction_drivers", "championship_prediction_teams"}:
        kind = key.rsplit("_", 1)[-1]
        leader = attrs.get("predicted_" + kind[:-1] + "_p1") or {}
        return {
            "points": leader.get("points"),
            "standings": standings(attrs.get(kind, {})),
        }
    return {}


_RULING = re.compile(
    r"NOTED|INVESTIGAT|NO FURTHER|PENALTY|REPRIMAND|FIA STEWARDS: WARNING FOR CAR", re.I
)
_TIME = re.compile(r"\((\d\d:\d\d:\d\d)\)")


@dataclass(frozen=True)
class _Incident:
    cars: frozenset[str]
    time: str
    turn: str
    reason: str
    phase: str
    utc: str
    lap: int | None


def _incidents(messages):
    """Match rulings using the reported event, separately from publication time."""
    active = []
    penalties = []
    source = "RaceControlMessages, no actionable incidents"
    for line, row in messages:
        text = row["Message"].upper()
        if not _RULING.search(text):
            continue
        source = f"RaceControlMessages:{line}"
        if "RACE CONTROL TEST" in text:
            continue
        cars = frozenset(re.findall(r"\b(\d+) \([A-Z]{2,3}\)", text))
        if not cars or not row.get("Utc"):
            return {"gap": f"{source} unsupported ruling"}
        time = _TIME.search(text)
        when = time[1] if time else ""
        turn = re.search(r"TURN (\d+)", text)
        where = turn[1] if turn else ""
        clean = (
            _TIME.sub("", text)
            .removeprefix("FIA STEWARDS: ")
            .removeprefix("PENALTY SERVED - ")
        )
        reason = clean.partition(" - ")[2].strip()
        issued = "PENALTY FOR CAR" in text or "REPRIMAND (" in text
        penalty = clean.partition(" FOR CAR")[0].strip()
        if text.startswith("FIA STEWARDS: WARNING FOR CAR "):
            ruled = [
                event
                for event in active
                if cars <= event.cars
                and when
                and when == event.time
                and reason
                and reason == event.reason
                and (not where or not event.turn or where == event.turn)
            ]
            if len(ruled) == 1:
                active.remove(ruled[0])
            continue
        if "PENALTY SERVED" in text:
            matching = [
                p
                for p in penalties
                if p[0] in cars
                and (not issued or p[1] == penalty)
                and (not reason or p[2] == reason)
            ]
            if len(matching) != 1:
                return {"gap": f"{source} unresolved penalty service"}
            penalties.remove(matching[0])
            continue

        # UPDATE can correct the printed clock or change participants. A new
        # NOTED with the same drivers and turn can still be a separate offence.
        update = "UPDATE" in text or "CORRECTION" in text
        noted = "NOTED" in text
        candidates = [
            event
            for event in active
            if (not noted or update)
            and (
                cars == event.cars
                or (issued and cars < event.cars)
                or (update and cars > event.cars)
                or (
                    update
                    and cars < event.cars
                    and when
                    and when == event.time
                    and where
                    and where == event.turn
                )
            )
            and (
                (update and cars == event.cars)
                or not when
                or not event.time
                or when == event.time
            )
            and (not where or not event.turn or where == event.turn)
        ]
        if reason:
            specific = [event for event in candidates if event.reason == reason]
            if specific:
                candidates = specific
        if update and not candidates and when and where and reason:
            replacements = [
                event
                for event in active
                if (event.time, event.turn, event.reason) == (when, where, reason)
                and (not noted or event.phase == "noted")
            ]
            if len(replacements) == 1:
                candidates = replacements
        # Two identical undated offences can be noted on different laps.
        # Apply indistinguishable rulings in the order the notes were issued.
        if len({(e.cars, e.time, e.turn, e.reason) for e in candidates}) > 1:
            return {"gap": f"{source} ambiguous incident"}
        original = candidates[0] if candidates else None
        if original:
            active.remove(original)
        if "NO FURTHER" in text:
            continue
        if issued:
            penalties.extend((n, penalty, reason, row["Utc"]) for n in cars)
            continue
        if noted:
            phase = "noted"
        elif "UNDER INVESTIGATION" in text:
            phase = "under_investigation"
        elif "INVESTIGATED AFTER" in text:
            phase = "deferred"
        else:
            return {"gap": f"{source} unsupported ruling"}
        active.append(
            _Incident(
                cars,
                when or (original.time if original else ""),
                where or (original.turn if original else ""),
                reason or (original.reason if original else ""),
                phase,
                original.utc if original else row["Utc"],
                original.lap if original else row.get("Lap"),
            )
        )
    return {
        "state": str(len(active) + len(penalties)),
        "source": source,
        "attrs": {
            "active": sorted([e.phase, sorted(e.cars), e.utc, e.lap] for e in active),
            "penalties": sorted([n, label, utc] for n, label, _, utc in penalties),
        },
    }


def _messages(folder: Path):
    seen = set()
    for ms, line, _, row in records(folder, "RaceControlMessages"):
        for item in _values(row.get("Messages", [])):
            key = item.get("Utc"), item.get("Message")
            if key not in seen and key[1]:
                seen.add(key)
                yield ms, line, item


def investigation_points(folder: Path):
    """Yield the expected actionable items immediately after each distinct ruling."""
    messages = []
    for ms, line, item in _messages(folder):
        if _RULING.search(item["Message"]):
            messages.append((line, item))
            yield ms, line, item, _incidents(messages)


def track_details(driver, attrs):
    """Check both penalised drivers and individual sanctions in public history."""
    entry = attrs.get("by_driver", {}).get(driver, {})
    return {
        "total_deletions": attrs.get("total_deletions"),
        "total_warnings": attrs.get("total_warnings"),
        "total_penalties": attrs.get("total_penalties"),
        "violations": [
            [v.get(k) for k in ("type", "utc", "lap", "turn", "penalty")]
            for v in entry.get("violations", ())
        ],
    }


def track_points(folder: Path):
    """Count offences, matching secondary lap cancellations to their primary notices."""
    unpaired = {}
    history = {}
    warned = set()
    penalised = set()
    deletions = 0
    for ms, line, item in _messages(folder):
        text = item["Message"].upper()
        if "TRACK LIMITS" not in text or "INCIDENT" in text:
            continue
        car = re.search(r"\bCAR (?:(\d+) \(([A-Z]{2,3})\)|([A-Z]{2,3})\b)", text)
        if not car or not item.get("Utc"):
            yield ms, line, item, {"gap": "Missing car or date"}
            continue
        driver = car[2] or car[3]
        rows = history.setdefault(driver, [])
        link = None
        if "DELETED" in text:
            corner = re.search(r"\bTURN (\d+)", text)
            turn = int(corner[1]) if corner else None
            clock = re.search(r"\b\d\d:\d\d:\d\d\b", text)
            candidates = unpaired.setdefault((driver, turn), [])
            if "NEXT LAP" in text:
                # An older lap can be reported after a newer cancellation.
                # A printed event time overrides the nearest preceding match.
                match = next(
                    (
                        event
                        for event in reversed(candidates)
                        if (not clock or clock[0] == event[1])
                        and (not car[1] or car[1] == event[2])
                    ),
                    None,
                )
                if not match:
                    yield ms, line, item, {"gap": "NEXT LAP without matching primary"}
                    continue
                candidates.remove(match)
                link = match[0]
            else:
                lap = re.search(r"\bLAP (\d+)", text)
                if not lap or (turn is None and "AT PIT ENTRY" not in text):
                    yield ms, line, item, {"gap": "Unknown deletion location or lap"}
                    continue
                candidates.append((line, clock[0] if clock else None, car[1]))
                rows.append(["time_deleted", item["Utc"], int(lap[1]), turn, None])
                deletions += 1
        elif "BLACK AND WHITE FLAG" in text:
            rows.append(["warning", item["Utc"], item.get("Lap"), None, None])
            warned.add(driver)
        elif "PENALTY FOR CAR" in text:
            if "PENALTY SERVED" not in text:
                label = text.partition(" FOR CAR")[0].removeprefix("FIA STEWARDS: ")
                rows.append(["penalty", item["Utc"], item.get("Lap"), None, label])
                penalised.add(driver)
        else:
            yield ms, line, item, {"gap": "Unknown track limits notice"}
            continue
        yield (
            ms,
            line,
            item,
            {
                "driver": driver,
                "primary_line": link,
                "state": str(deletions + len(warned)),
                "attrs": {
                    "total_deletions": deletions,
                    "total_warnings": len(warned),
                    "total_penalties": len(penalised),
                    "violations": list(rows),
                },
            },
        )


def _decisions(frames, scheduled):
    messages = []
    seen = set()
    for line, row in frames:
        for msg in _values(row.get("Messages", [])):
            if not msg.get("Utc") or not msg.get("Message"):
                gap = {"gap": f"RaceControlMessages:{line} incomplete"}
                return gap, gap
            key = msg["Utc"], msg["Message"]
            # A dated pre-race weather bulletin may precede the session window.
            lead = scheduled - _utc(key[0])
            if key in seen or lead > timedelta(hours=3):
                continue
            if lead > timedelta(hours=1) and "BEFORE THE F1 RACE" not in key[1].upper():
                continue
            seen.add(key)
            messages.append((line, msg))
    if not messages:
        no_data = {"state": None, "source": "RaceControlMessages, no message yet"}
        return no_data, no_data
    line, last = messages[-1]
    return {
        "state": last["Message"].strip()[:255],
        "source": f"RaceControlMessages:{line}",
        "attrs": {
            "utc": _utc(last["Utc"]).isoformat(timespec="seconds"),
            "category": last.get("Category"),
            "flag": last.get("Flag"),
        },
    }, _incidents(messages)


def _radio(frames):
    for line, row in reversed(frames):
        captures = list(_values(row.get("Captures", [])))
        if captures:
            clip = captures[-1]
            if not clip.get("Utc") or not clip.get("RacingNumber"):
                return {"gap": f"TeamRadio:{line} incomplete capture"}
            return {
                "state": _utc(clip["Utc"]).isoformat(timespec="seconds"),
                "source": f"TeamRadio:{line}",
                "attrs": {"racing_number": str(clip["RacingNumber"])},
            }
    return {"state": None, "source": "TeamRadio, no capture yet"}


def pitstops(timing, series):
    """A timing count can precede the detailed pit stop slip."""
    counts = {}
    stops = {}
    for _, row in timing:
        for rn, driver in row.get("Lines", {}).items():
            if "NumberOfPitStops" in driver:
                counts[rn] = int(driver["NumberOfPitStops"])
    for line, row in series:
        for rn, items in row.get("PitTimes", {}).items():
            for slip in _values(items):
                timestamp = slip.get("Timestamp")
                patch = slip.get("PitStop") or {}
                if not timestamp or str(patch.get("RacingNumber", rn)) != rn:
                    return {"gap": f"PitStopSeries:{line} ambiguous stop identity"}
                # Some timing sheets (e.g. Australia 2026) omit lap numbers.
                # A later correction to one field still describes a single stop.
                stop = stops.setdefault(rn, {}).setdefault(timestamp, [None] * 3)
                for index, key in enumerate(("Lap", "PitStopTime", "PitLaneTime")):
                    if key not in patch:
                        continue
                    value = patch[key]
                    try:
                        stop[index] = (
                            None
                            if value in ("", None)
                            else (int(value) if key == "Lap" else float(value))
                        )
                    except (TypeError, ValueError):
                        return {"gap": f"PitStopSeries:{line} invalid {key}"}
    for rn, entries in stops.items():
        counts[rn] = max(counts.get(rn, 0), len(entries))
    counts = {n: v for n, v in counts.items() if v}
    sources = [
        f"{name}:{rows[-1][0]}"
        for name, rows in (("TimingData", timing), ("PitStopSeries", series))
        if rows
    ]
    return {
        "state": str(sum(counts.values())),
        "source": ", ".join(sources) or "No stops yet",
        "attrs": {
            "counts": counts,
            "stops": {n: list(v.values()) for n, v in stops.items()},
        },
    }


def _prediction(frames, field, names):
    entries = {}
    source = "ChampionshipPrediction, no prediction yet"
    for line, row in frames:
        for key, patch in row.get(field, {}).items():
            entries.setdefault(key, {}).update(patch)
            source = f"ChampionshipPrediction:{line}"
    if not entries:
        return {"state": None, "source": source}
    winners = [key for key, v in entries.items() if v.get("PredictedPosition") == 1]
    if len(winners) != 1:
        return {"gap": f"{source} missing or ambiguous P1"}
    key = winners[0]
    leader = entries[key]
    name = names.get(key) if field == "Drivers" else leader.get("TeamName")
    if not name:
        return {"gap": f"{source} missing identity"}
    return {
        "state": name,
        "source": source,
        "attrs": {
            "points": leader.get("PredictedPoints"),
            "standings": standings(entries),
        },
    }


def reference(folder: Path, start_ms: int, seconds: tuple[int, ...]) -> dict:
    """Compare published data with independent prefixes of the recorded streams."""
    info = next(records(folder, "SessionInfo"))[3]
    offset = info["GmtOffset"]
    if not offset.startswith(("+", "-")):
        offset = "+" + offset
    scheduled = datetime.fromisoformat(info["StartDate"] + offset)
    end_ms = start_ms + max(seconds) * 1000
    feeds = {}
    for feed in (
        "RaceControlMessages",
        "TeamRadio",
        "TimingData",
        "PitStopSeries",
        "DriverList",
        "ChampionshipPrediction",
    ):
        if not (folder / f"{feed}.txt").is_file():
            continue
        fields = ('"NumberOfPitStops"',) if feed == "TimingData" else ()
        feeds[feed] = []
        for ms, line, _, row in records(folder, feed, fields):
            if ms > end_ms:
                break
            feeds[feed].append((ms, line, row))
    result = {}
    for second in seconds:
        rows = {
            k: [
                (line, payload)
                for ms, line, payload in prefix
                if ms <= start_ms + second * 1000
            ]
            for k, prefix in feeds.items()
        }
        current = {}
        if "RaceControlMessages" in rows:
            current["race_control"], current["investigations"] = _decisions(
                rows["RaceControlMessages"], scheduled
            )
        else:
            current["race_control"] = current["investigations"] = {
                "gap": "Missing RaceControlMessages"
            }
        current["team_radio"] = (
            _radio(rows["TeamRadio"])
            if "TeamRadio" in rows
            else {"gap": "Missing TeamRadio"}
        )
        current["pitstops"] = (
            pitstops(rows["TimingData"], rows["PitStopSeries"])
            if "TimingData" in rows and "PitStopSeries" in rows
            else {"gap": "Missing pit stop data"}
        )
        names = {
            n: v["Tla"]
            for _, r in rows.get("DriverList", [])
            for n, v in r.items()
            if isinstance(v, dict) and v.get("Tla")
        }
        for field in ("Drivers", "Teams"):
            current["championship_prediction_" + field.lower()] = (
                _prediction(rows["ChampionshipPrediction"], field, names)
                if "ChampionshipPrediction" in rows
                else {"gap": "Missing ChampionshipPrediction"}
            )
        result[str(second)] = current
    return result
