"""Read the text dumps directly, independently of the replay decoder."""

from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import re

SESSION_NAME = re.compile(
    r"\d{4}-\d\d-\d\d_(Practice_[123]|Sprint_Qualifying|Qualifying|Sprint|Race)"
)
COMMON = (
    "SessionInfo",
    "SessionStatus",
    "SessionData",
    "WeatherData",
    "ExtrapolatedClock",
    "RaceControlMessages",
    "TimingData",
    "TimingAppData",
    "TimingStats",
    "DriverList",
    "Position.z",
    "TrackStatus",
    "TeamRadio",
)
RACE_ONLY = ("LapCount", "PitStopSeries", "ChampionshipPrediction")


def sessions(root: Path):
    """Use one selection for the inventory and every check."""
    return sorted(
        p
        for p in root.glob("*_Grand_Prix/*")
        if SESSION_NAME.fullmatch(p.name) and p.is_dir()
    )


def _has_data(path):
    if not path.is_file():
        return False
    with path.open("rb") as stream:
        return any(line.removeprefix(b"\xef\xbb\xbf")[:1].isdigit() for line in stream)


def inventory(root: Path, year: int):
    folders = sessions(root)
    if not folders:
        raise ValueError(f"No recorded Grand Prix sessions in {root}")
    missing = {}
    kinds = Counter()
    for folder in folders:
        if not folder.name.startswith(f"{year}-") or not folder.parent.name.startswith(
            f"{year}-"
        ):
            raise ValueError(f"Expected {year} recordings, found {folder.name}")
        kind = folder.name[11:]
        kinds[kind] += 1
        required = COMMON + (RACE_ONLY if kind in {"Race", "Sprint"} else ())
        absent = sorted(
            feed for feed in required if not _has_data(folder / f"{feed}.txt")
        )
        if absent:
            missing[str(folder.relative_to(root))] = absent
    return {
        "weekends": len({folder.parent for folder in folders}),
        "sessions": len(folders),
        "by_type": dict(kinds),
        "missing_streams": missing,
    }


def records(folder, feed, fields=()):
    """Yield milliseconds, line number, original timestamp and JSON object."""
    path = folder / (feed + ".txt")
    with path.open(encoding="utf-8-sig") as src:
        for index, line in enumerate(src, 1):
            if not line.strip() or line.startswith("URL:"):
                continue
            if fields and not any(field in line for field in fields):
                continue
            try:
                stamp, payload = line.split("{", 1)
                hours, minutes, seconds = stamp.split(":")
                days, _, hours = hours.rpartition(".")
                ms = (
                    (int(days or 0) * 24 + int(hours)) * 3600 + int(minutes) * 60
                ) * 1000
                yield (
                    ms + round(float(seconds) * 1000),
                    index,
                    stamp,
                    json.loads("{" + payload),
                )
            except ValueError as exc:
                raise ValueError(f"{path}:{index}: {exc}") from exc


def race_start_ms(folder, scheduled):
    """Distinguish a previous day's start from the race and later restarts."""
    starts = [
        ms
        for ms, _, _, row in records(folder, "SessionStatus")
        if row.get("Status") == "Started"
    ]
    if not starts:
        raise ValueError(f"No race start in {folder.name}")
    if len(starts) == 1:
        return starts[0]
    for ms, _, _, data in records(folder, "SessionData"):
        if ms not in starts:
            continue
        rows = data.get("StatusSeries") or []
        if isinstance(rows, dict):
            rows = rows.values()
        if any(
            row.get("SessionStatus") == "Started"
            and row.get("Utc")
            and datetime.fromisoformat(row["Utc"]).astimezone(scheduled.tzinfo).date()
            == scheduled.date()
            for row in rows
        ):
            return ms
    raise ValueError(f"No dated race start in {folder.name}")
