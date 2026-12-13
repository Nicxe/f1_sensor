"""Audit every recorded radio clip independently of the replay decoder."""

from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
import hashlib
from itertools import groupby
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from scripts.season_audit.archive import race_start_ms, records

_REPO = Path(__file__).resolve().parents[2]
# Input clocks are truncated to milliseconds independently.
CLOCK_TOLERANCE_MS = 2
HISTORY_LIMIT = 20


@dataclass(frozen=True)
class Clip:
    line: int
    stamp: str
    ms: int
    raw: dict

    @property
    def clip_id(self):
        # The signed media route identifies the exact, unrounded feed capture.
        identity = "|".join(
            str(self.raw[key]).strip() for key in ("Utc", "RacingNumber", "Path")
        )
        return hashlib.sha256(identity.encode()).hexdigest()[:20]

    @property
    def public(self):
        return {
            "utc": _utc(self.raw["Utc"]).isoformat(timespec="seconds"),
            "path": self.raw["Path"],
            "racing_number": str(self.raw["RacingNumber"]),
            "correct_entry": True,
            "correct_clip": True,
        }


@dataclass(frozen=True)
class Source:
    info: dict
    scheduled: datetime
    start_ms: int
    missing: bool
    clips: list[Clip]


def _utc(text):
    date = datetime.fromisoformat(text)
    return date.astimezone(UTC) if date.tzinfo else date.replace(tzinfo=UTC)


def _identity(row):
    return {key: row.get(key) for key in ("Utc", "RacingNumber", "Path")}


def captures(payload):
    rows = payload.get("Captures", payload)
    if isinstance(rows, dict):
        return [rows] if "Utc" in rows else rows.values()
    return rows


def _start_utc(folder, start_ms, scheduled):
    """Select the Started event on the session's local day, even across midnight."""
    starts = set()
    for ms, _, _, payload in records(folder, "SessionData"):
        if ms != start_ms:
            continue
        rows = payload.get("StatusSeries", [])
        for row in rows.values() if isinstance(rows, dict) else rows:
            if row.get("SessionStatus") == "Started":
                utc = _utc(row["Utc"])
                if utc.astimezone(scheduled.tzinfo).date() == scheduled.date():
                    starts.add(utc)
    if len(starts) != 1:
        raise ValueError(f"No unique dated start in {folder.name}/SessionData")
    return starts.pop()


def read_source(folder: Path) -> Source:
    """Read the original rows, including original line numbers and tied deltas."""
    info = next(records(folder, "SessionInfo"))[3]
    if (
        info["StartDate"][:10] != folder.name[:10]
        or info["Name"].replace(" ", "_") != folder.name[11:]
    ):
        raise ValueError(f"SessionInfo mismatch in {folder.name}")
    offset = info["GmtOffset"]
    if not offset.startswith(("+", "-")):
        offset = "+" + offset
    scheduled = datetime.fromisoformat(info["StartDate"] + offset)
    start_ms = race_start_ms(folder, scheduled)
    start = _start_utc(folder, start_ms, scheduled)
    clips = []
    missing = True
    if (folder / "TeamRadio.txt").is_file():
        for _, line, stamp, payload in records(folder, "TeamRadio"):
            missing = False
            try:
                for raw in captures(payload):
                    identity = _identity(raw)
                    if not all(identity.values()):
                        raise ValueError("Incomplete clip")
                    ms = start_ms + (_utc(identity["Utc"]) - start) // timedelta(
                        milliseconds=1
                    )
                    clips.append(Clip(line, stamp, ms, identity))
            except (TypeError, ValueError, AttributeError) as exc:
                raise ValueError(f"{folder.name}/TeamRadio:{line}: {exc}") from exc
    return Source(info, scheduled, start_ms, missing, sorted(clips, key=lambda c: c.ms))


def _history(clips):
    """The coordinator retains twenty deliveries. The model exposes each ID once."""
    newest = {}
    for clip in reversed(clips[-HISTORY_LIMIT:]):
        newest.setdefault(clip.clip_id, clip)
    return list(newest.values())


def _public(row, entry_id, clip):
    # Never retain the entry ID, the signature or an unrecognised URL.
    url = str(row.get("clip_url") or "").partition("?")[0]
    match = re.fullmatch(r"/api/f1_sensor/team-radio/([^/]+)/([a-f0-9]{20})", url)
    return {
        "utc": row.get("utc"),
        "path": row.get("path"),
        "racing_number": row.get("racing_number"),
        "correct_entry": bool(match and match[1] == entry_id),
        "correct_clip": bool(match and match[2] == clip.clip_id),
    }


class Report:
    """Retain only observed radio metadata. Never store signed URLs or entry ids."""

    def __init__(self, label, source, entry_id):
        self.label = label
        self.source = source
        self._entry_id = entry_id
        # The raw index retains duplicates. Each delivery shows only the
        # unique new captures still in the bounded history at this instant.
        self.batches = [
            (ms, list(reversed(_history(list(group)))))
            for ms, group in groupby(source.clips, key=lambda c: c.ms)
        ]
        self.findings = []
        self.counts = {
            "sessions": 1,
            "missing_streams": int(source.missing),
            "empty_sessions": int(not source.clips),
            "captures": len(source.clips),
            "normalized": 0,
            "matched": 0,
            "visible_expected": sum(len(batch) for _, batch in self.batches),
            "media_source_checks": 0,
            "sensor_matches": 0,
            "card_matches": 0,
            "restores": 0,
            "handovers": 0,
            "session_info_changes": 0,
            "empty_checks": 0,
            "media_checks": 0,
        }

    def mismatch(self, stage, expected, actual, clip=None, channel=None):
        self.findings.append(
            {
                "code": "radio." + stage,
                "session": self.label,
                "expected": expected,
                "actual": actual,
                "channel": channel,
                "line": clip.line if clip else None,
                "stream": "TeamRadio",
                "time": clip.stamp if clip else None,
                "ms": clip.ms if clip else self.source.start_ms,
            }
        )

    def check_media_source(self, source, clip, url):
        """Use raw SessionInfo and capture paths, never the replay static root."""
        session = source.info["Path"].strip("/")
        filename = clip.raw["Path"].lstrip("/")
        if url != f"https://livetiming.formula1.com/static/{session}/{filename}":
            self.mismatch(
                "media_source", "recorded session and file", "wrong archive URL", clip
            )
            return False
        return True

    def check_index(self, frames):
        """Compare identities with multiplicity; one omission cannot shift later rows."""
        self.counts["normalized"] = len(frames)
        remaining = list(enumerate(frames))
        pairs = []
        for clip in self.source.clips:
            for index, (position, (ms, row)) in enumerate(remaining):
                if _identity(row) == clip.raw:
                    remaining.pop(index)
                    pairs.append((position, ms, clip))
                    break
            else:
                self.mismatch("missing_clip", clip.raw, None, clip)
        for _, (ms, row) in remaining:
            self.mismatch("unexpected_clip", None, {"ms": ms, **_identity(row)})
        # Compare only the paired rows in source and replay order. A tie must
        # preserve feed order because the last capture becomes the current clip.
        for (_, ms, clip), (_, _, observed) in zip(pairs, sorted(pairs), strict=True):
            if observed.raw != clip.raw:
                self.mismatch("index_order", clip.raw, observed.raw, clip)
            elif abs(ms - clip.ms) > CLOCK_TOLERANCE_MS:
                self.mismatch("time", clip.ms, ms, clip)
            else:
                self.counts["matched"] += 1

    def observe(self, stage, group, view):
        """Check each channel against the source, including simultaneous clips."""
        for channel, attrs in zip(("sensor", "card"), view["raw"], strict=True):
            state = view[channel]
            if not group:
                self.counts["empty_checks"] += 1
                fields = [
                    key
                    for key in (
                        "path",
                        "clip_url",
                        "racing_number",
                        "utc",
                        "history",
                        "raw_message",
                        "driver_tla",
                        "driver_name",
                        "team_name",
                        "team_color",
                        "received_at",
                        "transcription_status",
                        "transcription_error",
                        "transcription_generated_at",
                        "transcription_ai_task_entity_id",
                        "transcription_text",
                        "transcription_segments",
                        "sequence",
                    )
                    if attrs.get(key)
                ]
                empty = (
                    state in ("unknown", "unavailable")
                    if channel == "sensor"
                    else state in ("None", "unknown", "unavailable")
                    and view["status"] != "no_event"
                )
                if fields or not empty:
                    self.mismatch(
                        stage,
                        "empty",
                        {"state": state, "fields": fields, "status": view["status"]},
                        channel=channel,
                    )
                continue
            latest = group[-1]
            history = attrs.get("history") or []
            expected = {
                "state": latest.public["utc"],
                "latest": latest.public,
                "raw": latest.raw,
            }
            actual = {
                "state": state,
                "latest": _public(attrs, self._entry_id, latest),
                "raw": _identity(attrs.get("raw_message") or {}),
            }
            if channel == "card":
                expected["status"] = "ready"
                actual["status"] = view["status"]
            if actual != expected:
                self.mismatch(stage, expected, actual, latest, channel)
            # A seek can start from a checkpoint that retained just the
            # latest clip. Every row that was published must still be in order.
            available = (
                group
                if stage == "control"
                else [c for c in self.source.clips if c.ms <= latest.ms]
            )
            wanted = _history(available)
            if stage != "delivery":
                wanted = wanted[: max(1, len(history))]
            for i, clip in enumerate(wanted):
                item = (
                    _public(history[i], self._entry_id, clip)
                    if i < len(history)
                    else None
                )
                if item != clip.public:
                    self.mismatch(stage + ".history", clip.public, item, clip, channel)
                elif (
                    stage == "delivery"
                    and clip.ms == latest.ms
                    and (i or actual == expected)
                ):
                    self.counts[channel + "_matches"] += 1
            if len(history) > len(wanted):
                self.mismatch(
                    stage + ".history_length",
                    len(wanted),
                    len(history),
                    latest,
                    channel,
                )


def run(root: Path, labels: list[str]) -> dict:
    """Probe the selected sessions in one offline HA process with fresh fixtures."""
    if not labels or len(set(labels)) != len(labels):
        raise ValueError("Expected a non-empty selection of unique radio sessions")
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in {"PYTHONPATH", "PYTEST_ADDOPTS", "PYTEST_PLUGINS"}
    }
    with tempfile.TemporaryDirectory() as output:
        env.update(
            F1_RADIO_ROOT=str(root.resolve()),
            F1_RADIO_OUTPUT=output,
            F1_RADIO_LABELS=json.dumps(labels),
        )
        subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "pytest",
                "-p",
                "no:cacheprovider",
                "-q",
                "--tb=short",
                "--show-capture=no",
                f"--basetemp={output}/pytest",
                "scripts/season_quality/radio_replay.py",
            ],
            cwd=_REPO,
            env=env,
            check=True,
        )
        counts = Counter()
        sessions = {}
        findings = []
        for i, label in enumerate(labels):
            data = json.loads((Path(output) / f"{i}.json").read_text(encoding="utf-8"))
            if data["label"] != label:
                raise ValueError(f"Missing radio evidence for {label}")
            sessions[label] = data["counts"]
            counts.update(data["counts"])
            findings.extend(data["findings"])
        return {"counts": dict(counts), "per_session": sessions, "findings": findings}
