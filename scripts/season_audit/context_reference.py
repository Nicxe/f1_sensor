"""Reconstruct race context from dated archive rows, without the integration."""

from datetime import UTC, date, datetime, timedelta
from pathlib import Path
import re

from .archive import records

_WEATHER = {
    "air_temperature": "AirTemp",
    "track_temperature": "TrackTemp",
    "humidity": "Humidity",
    "pressure": "Pressure",
    "rainfall": "Rainfall",
    "wind_speed": "WindSpeed",
    "wind_from_direction_degrees": "WindDirection",
}
_CLOCK = ("value_seconds", "last_server_utc", "reference_utc")
_FIELDS = {
    "session_status": ("meeting_name", "start", "end", "track_grip"),
    "current_session": ("meeting_key", "session_key", "name", "active", "live_status"),
    "race_lap_count": ("total_laps",),
    "track_weather": tuple(_WEATHER),
    "session_rain_risk": ("percentage", "utc", "session_key", "meeting_key"),
    "session_time_remaining": (*_CLOCK, "clock_total_s"),
    "session_time_elapsed": (*_CLOCK, "clock_total_s", "clock_remaining_s"),
    "race_time_to_three_hour_limit": (
        *_CLOCK,
        "race_start_utc",
        "race_three_hour_cap_utc",
    ),
    "straight_mode": ("overtake_enabled",),
    "track_status": (),
}
_PHASE = {"Started": "live", "Resumed": "live", "Aborted": "suspended"}
_TRACK = {"1": "CLEAR", "2": "YELLOW", "4": "SC", "5": "RED", "6": "VSC", "7": "VSC"}
_STRAIGHT = {
    "STRAIGHT MODE - DISABLED": "disabled",
    "STRAIGHT MODE - NORMAL GRIP": "normal_grip",
    "STRAIGHT MODE - LOW GRIP": "low_grip",
}
# Independent circuit map evidence for the 2026 races with grip declarations
# in the sampled window (Zandvoort, Sepang, Interlagos, Singapore). Monaco has no
# activation zone. Unknown events need new evidence before inferring permission.
_ZONES = {(2026, 1292, 55), (2026, 1308, 12), (2026, 1299, 14), (2026, 1296, 61)}
_MONACO = (2026, 1286, 22)
_RAIN = re.compile(r"RISK OF RAIN FOR (?:THE )?F1 (.+?) IS (\d+(?:\.\d+)?)\s*%")


def details(key, attrs):
    """Select public attributes while retaining explicit nulls and omissions."""
    return {field: attrs[field] for field in _FIELDS.get(key, ()) if field in attrs}


def _value(state, source, **attrs):
    result = {
        "state": None if state is None else str(state),
        "source": source,
        "status": "ready",
    }
    if attrs:
        result["attrs"] = attrs
    return result


def _utc(text):
    stamp = datetime.fromisoformat(text)
    return stamp.astimezone(UTC) if stamp.tzinfo else stamp.replace(tzinfo=UTC)


def _members(rows):
    return rows.values() if isinstance(rows, dict) else rows


def _latest(rows):
    """Deltas such as LapCount can change only the total, leaving the lap intact."""
    result = {}
    for _, _, row in rows:
        result.update(row)
    return result


def _line(feed, rows):
    return f"{feed}:{rows[-1][1]}" if rows else feed


def _messages(rows, info, scheduled):
    """Read declarations in source time order, even inside later repeated batches."""
    notices = []
    for _, line, row in rows:
        for msg in _members(row.get("Messages", [])):
            if not msg.get("Utc"):
                continue
            when = _utc(msg["Utc"])
            if when >= scheduled - timedelta(hours=1):
                notices.append((when, line, msg.get("Message", "").strip().upper()))
    meeting = info["Meeting"]
    event = (scheduled.year, meeting["Key"], meeting["Circuit"]["Key"])
    mode = "disabled" if event == _MONACO else None
    mode_source = (
        "SessionInfo (2026 Monaco, no activation zones)"
        if mode
        else "RaceControlMessages (no permission)"
    )
    risk = {
        "state": None,
        "source": "RaceControlMessages (no session forecast)",
        "status": "loading",
    }
    grip = overtake = None
    for when, line, text in sorted(notices, key=lambda row: row[0]):
        source = f"RaceControlMessages:{line}"
        match = _RAIN.fullmatch(text)
        if match and match[1] == info["Name"].upper() and float(match[2]) <= 100:
            percentage = float(match[2])
            if percentage.is_integer():
                percentage = int(percentage)
            risk = _value(
                percentage,
                source,
                percentage=percentage,
                utc=when.isoformat(timespec="seconds"),
                session_key=str(info["Key"]),
                meeting_key=str(meeting["Key"]),
            )
        if text in ("LOW GRIP CONDITIONS", "NORMAL GRIP CONDITIONS"):
            grip = text.split()[0].lower()
            # The low-grip restriction starts at the Austrian GP in 2026.
            # Returning to normal grip does not re-enable Overtake on its own.
            if grip == "low" and scheduled.date() >= date(2026, 6, 28):
                overtake = False
            if event != _MONACO:
                mode = f"{grip}_grip" if event in _ZONES else None
                mode_source = source
        if text in _STRAIGHT:
            mode, mode_source = _STRAIGHT[text], source
        if text in ("OVERTAKE ENABLED", "OVERTAKE DISABLED", "SAFETY CAR DEPLOYED"):
            overtake = text == "OVERTAKE ENABLED"
    if mode is not None:
        straight = _value(mode, mode_source, overtake_enabled=overtake)
    elif grip:
        straight = {"gap": "Grip declared without independent circuit zone evidence"}
    else:
        straight = {"state": None, "source": mode_source, "status": "loading"}
    return risk, grip, straight


def _clock_at(rows, now):
    """Accumulate only running intervals between official clock corrections."""
    anchor = remaining = running = None
    for _, _, row in rows:
        when = _utc(row["Utc"]) if row.get("Utc") else None
        if when is None:
            # A correction with no timestamp cannot establish a new anchor.
            remaining = None
        elif row.get("Remaining"):
            hours, minutes, seconds = row["Remaining"].split(":")
            remaining = int(hours) * 3600 + int(minutes) * 60 + int(float(seconds))
        elif remaining is not None and running:
            # Sparse stop and restart messages do not repeat Remaining.
            remaining -= max(0, int((when - anchor).total_seconds()))
        running = row.get("Extrapolating", running)
        anchor = when
    if remaining is None or running is None:
        return None
    if running:
        remaining -= max(0, int((now - anchor).total_seconds()))
    return anchor, max(0, remaining)


def _clocks(frames, start_ms, scheduled, sprint):
    """Use the archive heartbeat as viewer time, matching the paused replay probe."""
    anchors = []
    for stamp, line, row in frames["SessionData"]:
        if stamp == start_ms:
            for event in _members(row.get("StatusSeries", [])):
                if event.get("SessionStatus") == "Started" and event.get("Utc"):
                    start = _utc(event["Utc"])
                    if start >= scheduled - timedelta(hours=1):
                        anchors.append((start, line))
    heartbeat = frames["Heartbeat"]
    if not heartbeat or not heartbeat[-1][2].get("Utc"):
        return {}
    now = _utc(heartbeat[-1][2]["Utc"])
    clock = _clock_at(frames["ExtrapolatedClock"], now)
    if not clock:
        return {}
    reference, remaining = clock
    if min(now, reference) < scheduled - timedelta(hours=1):
        return {}
    source = ", ".join(
        _line(key, frames[key]) for key in ("ExtrapolatedClock", "Heartbeat")
    )
    # Race time excludes red-flag stoppages. The three-hour limit is wall time.
    total = 3600 if sprint else 2 * 3600
    elapsed = max(0, total - remaining)
    attrs = {
        "last_server_utc": now.isoformat(timespec="seconds"),
        "reference_utc": reference.isoformat(timespec="seconds"),
    }
    clocks = {
        "session_time_elapsed": _value(
            timedelta(seconds=elapsed),
            source,
            value_seconds=elapsed,
            clock_total_s=total,
            clock_remaining_s=remaining,
            **attrs,
        ),
        "session_time_remaining": _value(
            timedelta(seconds=remaining),
            source,
            value_seconds=remaining,
            clock_total_s=total,
            **attrs,
        ),
    }
    if sprint:
        clocks["race_time_to_three_hour_limit"] = {
            "state": None,
            "status": "unavailable",
            "source": "SessionInfo (sprint has no three-hour race limit)",
        }
    elif anchors:
        start, line = min(anchors)
        cap = start + timedelta(hours=3)
        limit = max(0, int((cap - now).total_seconds()))
        clocks["race_time_to_three_hour_limit"] = _value(
            timedelta(seconds=limit),
            f"SessionData:{line}, {source}",
            value_seconds=limit,
            race_start_utc=start.isoformat(timespec="seconds"),
            race_three_hour_cap_utc=cap.isoformat(timespec="seconds"),
            **attrs,
        )
    return clocks


def _sample(frames, start_ms):
    result = {
        key: {"gap": f"Missing or unsupported source for {key}"} for key in _FIELDS
    }
    info = _latest(frames["SessionInfo"])
    meeting = info.get("Meeting") or {}
    if (
        info.get("Name") not in {"Race", "Sprint"}
        or not all(
            info.get(field) for field in ("GmtOffset", "StartDate", "EndDate", "Key")
        )
        or not meeting.get("Key")
        or not meeting.get("Name")
        or not (meeting.get("Circuit") or {}).get("Key")
    ):
        return result
    offset = info["GmtOffset"]
    if not offset.startswith(("+", "-")):
        offset = "+" + offset
    scheduled = datetime.fromisoformat(info["StartDate"] + offset)
    if frames["RaceControlMessages"]:
        risk, grip, straight = _messages(frames["RaceControlMessages"], info, scheduled)
        result["session_rain_risk"] = risk
        result["straight_mode"] = straight
    else:
        grip = None
    status = _latest(frames["SessionStatus"]).get("Status")
    if status in _PHASE:
        live = _PHASE[status] == "live"
        source = ", ".join(
            _line(key, frames[key]) for key in ("SessionInfo", "SessionStatus")
        )
        result["session_status"] = _value(
            _PHASE[status],
            source,
            meeting_name=meeting["Name"],
            start=info["StartDate"],
            end=info["EndDate"],
            track_grip=grip,
        )
        result["current_session"] = _value(
            info["Name"] if live else None,
            source,
            meeting_key=meeting["Key"],
            session_key=info["Key"],
            name=info["Name"],
            active=live,
            live_status=status,
        )
    flags = frames["TrackStatus"]
    code = str(_latest(flags).get("Status"))
    if code in _TRACK:
        result["track_status"] = _value(_TRACK[code], _line("TrackStatus", flags))
    laps = _latest(frames["LapCount"])
    if "CurrentLap" in laps and "TotalLaps" in laps:
        result["race_lap_count"] = _value(
            laps["CurrentLap"],
            _line("LapCount", frames["LapCount"]),
            total_laps=laps["TotalLaps"],
        )
    weather = frames["WeatherData"]
    if weather:
        raw = _latest(weather)
        values = {
            k: float(raw[v]) if raw.get(v) is not None else None
            for k, v in _WEATHER.items()
        }
        if values["air_temperature"] is not None:
            result["track_weather"] = _value(
                values["air_temperature"], _line("WeatherData", weather), **values
            )
    result.update(_clocks(frames, start_ms, scheduled, info["Name"] == "Sprint"))
    return result


def reference(folder: Path, start_ms: int, seconds: tuple[int, ...]):
    """Reconstruct each sample independently, including out-of-order seeks."""
    limit = start_ms + round(max(seconds) * 1000)
    data = {}
    for feed in (
        "SessionInfo",
        "SessionStatus",
        "SessionData",
        "Heartbeat",
        "ExtrapolatedClock",
        "RaceControlMessages",
        "TrackStatus",
        "LapCount",
        "WeatherData",
    ):
        data[feed] = []
        if (folder / f"{feed}.txt").is_file():
            for stamp, line, _, row in records(folder, feed):
                if stamp > limit:
                    break
                data[feed].append((stamp, line, row))
    return {
        str(s): _sample(
            {
                key: [row for row in rows if row[0] <= start_ms + round(s * 1000)]
                for key, rows in data.items()
            },
            start_ms,
        )
        for s in seconds
    }
