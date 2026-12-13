"""Offline sampling of Position.z, TimingData segments and complete TeamRadio metadata."""

import asyncio
import base64
from collections import Counter, defaultdict, deque
from datetime import datetime
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import zlib

from homeassistant.core import HomeAssistant

from custom_components import f1_sensor as f1
from custom_components.f1_sensor.minisectors import MiniSectorStateStore
from custom_components.f1_sensor.sensor import F1TeamRadioSensor
from custom_components.f1_sensor.team_radio_common import team_radio_clip_id
from custom_components.f1_sensor.team_radio_media import _find_capture
from custom_components.f1_sensor.track_map import TrackMapStore, parse_position_z_line

from .archive import sessions


def _samples(path, limit, marker):
    """Three disjoint windows at file start, one third and two thirds by byte."""
    if not path.is_file():
        return
    size = path.stat().st_size
    with path.open("rb") as stream:
        for index in range(3):
            start = size * index // 3
            if start:
                stream.seek(start - 1)
                stream.readline()
            seen = 0
            while stream.tell() < size * (index + 1) // 3 and seen < limit:
                raw = stream.readline()
                if not raw:
                    break
                if marker in raw and not raw.startswith(b"URL:"):
                    yield index, raw.decode("utf-8-sig").strip()
                    seen += 1


def _load(folder):
    radio = folder / "TeamRadio.txt"
    return (
        list(_samples(folder / "Position.z.txt", 3, b'"')),
        list(_samples(folder / "TimingData.txt", 24, b'"Segments"')),
        [
            row
            for row in radio.read_text(encoding="utf-8-sig").splitlines()
            if "{" in row
        ]
        if radio.is_file()
        else [],
    )


def _indexed(data):
    return data.items() if isinstance(data, dict) else enumerate(data or [])


def _position(line, store, counts):
    compressed = json.loads(line[line.index('"') :])
    raw = zlib.decompressobj(-15).decompress(base64.b64decode(compressed), 2_000_000)
    expected = [
        (
            str(rn),
            datetime.fromisoformat(frame["Timestamp"]),
            row["X"],
            row["Y"],
            row.get("Z"),
            row["Status"],
        )
        for frame in json.loads(raw)["Position"]
        for rn, row in frame["Entries"].items()
    ]
    # The driver map excludes auxiliary transmitters, e.g. 241-243 in Miami.
    counts["position_auxiliary_entries"] += sum(
        not 1 <= int(r[0]) <= 99 for r in expected
    )
    expected = [r for r in expected if 1 <= int(r[0]) <= 99]
    positions = parse_position_z_line(line)
    counts["position_entries"] += len(expected)
    if [
        (p.racing_number, p.timestamp, p.x, p.y, p.z, p.status) for p in positions
    ] != expected:
        return "position_decode"
    if all(x == y == 0 for _, _, x, y, _, _ in expected):
        counts["position_zero_frames"] += 1
        return None
    store.update_positions(positions)
    actual = {
        p["racing_number"]: (p["x"], p["y"], p["z"])
        for p in store.snapshot()["drivers"]
    }
    latest = {rn: (x, y, z) for rn, _, x, y, z, _ in expected}
    if any(actual.get(rn) != value for rn, value in latest.items()):
        return "position_latest"
    return None


def _segments(msg, mini, expected, counts):
    mini.merge_timing_data(msg)
    for rn, row in msg["Lines"].items():
        for sector, item in _indexed(row.get("Sectors")):
            if not isinstance(item, dict) or "Segments" not in item:
                continue
            values = item["Segments"]
            key = (rn, str(sector))
            if isinstance(values, list):
                expected[key] = {}
            for i, data in _indexed(values):
                if isinstance(data, dict) and "Status" in data:
                    counts["segment_statuses"] += 1
                    expected.setdefault(key, {})[str(i)] = data["Status"]
    actual = {
        (rn, sector): {i: v["raw_status"] for i, v in row["segments"].items()}
        for rn, driver in mini.snapshot()["drivers"].items()
        for sector, row in driver["sectors"].items()
    }
    if expected != actual:
        return "minisector_status_or_index"
    return None


def _radio(msg, radio, sensor, history, counts):
    raw = msg.get("Captures", [])
    for _, clip in _indexed(raw):
        history.append((clip["Utc"], str(clip["RacingNumber"]), clip["Path"]))
        counts["radio_clips"] += 1
    radio._on_bus_message(msg)
    projected = sensor._build_history()
    expected = [(rn, path) for _, rn, path in dict.fromkeys(reversed(history))]
    if [(x["racing_number"], x["path"]) for x in projected] != expected:
        return "radio_history"
    for clip in radio.data.get("history", []):
        if not _find_capture(radio, team_radio_clip_id(clip)):
            return "radio_clip_lookup"
    return None


def _subscriptions(store, mini, radio, counts, record):
    """Check that resets notify only current listeners and cancellation releases them."""
    for name, add, reset in (
        ("position", store.add_listener, store.reset_session),
        ("segments", mini.add_listener, lambda: mini.reset("session_change")),
        ("radio", radio.async_add_listener, radio._reset_store),
    ):
        events = []
        for cycle in range(1, 101):
            stop = add(lambda events=events: events.append(1))
            before = len(events)
            reset()
            if len(events) != before + 1:
                record(name + "_missing_or_duplicate_callback", cycle=cycle)
            stop()
            before = len(events)
            reset()
            if len(events) != before:
                record(name + "_callback_after_cancel", cycle=cycle)
        counts[name + "_listener_cycles"] = 100
        counts[name + "_notifications"] = len(events)
        count = len(
            {"position": store, "segments": mini, "radio": radio}[name]._listeners
        )
        counts[name + "_listeners_remaining"] = count
        if count:
            record(name + "_listener_leak", remaining=count)


def audit(root: Path, component: Path) -> dict:
    if Path(f1.__file__).resolve().parent != component.resolve():
        raise ValueError("Unexpected F1 Sensor package")
    folders = sessions(root)
    if not folders:
        raise ValueError("No Grand Prix sessions")
    counts = Counter()
    problems = Counter()
    examples = defaultdict(list)
    findings = []
    scanned = []

    def record(code, session="", **detail):
        problems[code] += 1
        findings.append({"session": session, "code": code, **detail})

    async def run(tmp):
        hass = HomeAssistant(tmp)
        store = TrackMapStore("audit", source="replay")
        mini = MiniSectorStateStore()
        radio = f1.TeamRadioCoordinator(hass, SimpleNamespace(data={}))
        sensor = F1TeamRadioSensor(radio, "radio", "audit", "F1")
        sensor.hass = hass
        _subscriptions(store, mini, radio, counts, record)
        for folder in folders:
            label = folder.relative_to(root).as_posix()
            positions, segments, clips = await asyncio.to_thread(_load, folder)
            counts["sessions"] += 1
            history = deque(maxlen=20)
            previous = None
            expected = {}
            for name, rows in (
                ("position", positions),
                ("segments", segments),
                ("radio", enumerate(clips)),
            ):
                used = 0
                for index, line in rows:
                    used += 1
                    try:
                        if name == "position":
                            error = _position(line, store, counts)
                        else:
                            msg = json.loads(line[line.index("{") :])
                            if name == "segments":
                                if index != previous:
                                    mini.reset("sample_window")
                                    expected.clear()
                                    previous = index
                                error = _segments(msg, mini, expected, counts)
                            else:
                                error = _radio(msg, radio, sensor, history, counts)
                    except (KeyError, ValueError, TypeError, zlib.error) as exc:
                        error = name + "_source_or_decode_" + type(exc).__name__
                    if error:
                        stamp = line.split(chr(34), 1)[0].split("{", 1)[0]
                        record(error, label, time=stamp, stream=name, sample=used)
                        if len(examples[error]) < 3:
                            examples[error].append([label, stamp])
                counts[name + "_frames"] += used
                counts[name + "_sessions_with_data"] += bool(used)
            counts["reset_checks"] += 1
            store.reset_for_replay()
            mini.reset("replay_seek")
            radio._reset_store()
            if (
                store.snapshot()["drivers"]
                or mini.snapshot()["drivers"]
                or sensor._build_history()
            ):
                record("retained_after_reset", label)
            scanned.append(label)
        mini.close()
        await store.async_close()
        await radio.async_close()

    with tempfile.TemporaryDirectory() as tmp:
        asyncio.run(run(tmp))
    return {
        "counts": dict(counts),
        "deviations": dict(problems),
        "examples": dict(examples),
        "findings": findings,
        "scanned": scanned,
        "scope": "All Grand Prix sessions. Driver numbers 1-99 only. Up to 3 Position.z rows and 24 TimingData segment rows per file third. Full TeamRadio metadata and local history lookup. Store/coordinator subscriptions. No audio, network, frontend, actual WebSocket or live transport.",
    }
