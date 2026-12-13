"""Opt-in HA fixture for the radio audit, with local files as archive responses."""

import asyncio
from datetime import UTC, timedelta
import json
import os
from pathlib import Path
import re
from types import SimpleNamespace
from unittest.mock import AsyncMock

from homeassistant.components.http import KEY_HASS
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant.common import (
    MockConfigEntry,
    async_fire_time_changed,
    mock_restore_cache,
)

from custom_components import f1_sensor
from custom_components.f1_sensor.const import DOMAIN, SUPPORTED_SENSOR_KEYS
from custom_components.f1_sensor.replay_mode import ReplaySession, ReplayState
from custom_components.f1_sensor.team_radio_media import TeamRadioMediaView
from scripts.season_audit.replay import _compare, subscribe
from scripts.season_quality.radio import (
    CLOCK_TOLERANCE_MS,
    Report,
    captures,
    read_source,
)

STREAMS = (
    "SessionInfo",
    "SessionStatus",
    "SessionData",
    "ExtrapolatedClock",
    "Heartbeat",
    "LapCount",
    "DriverList",
    "TeamRadio",
)
ROOT = Path(os.environ["F1_RADIO_ROOT"])
LABELS = json.loads(os.environ["F1_RADIO_LABELS"])
SOURCES = {label: read_source(ROOT / label) for label in LABELS}
CONTROL = next((name for name, src in SOURCES.items() if src.clips), None)


class Response:
    def __init__(self, status, lines):
        self.status = status
        self.content = self
        self.lines = iter(lines)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def readline(self):
        return next(self.lines, b"")


class Archive:
    """Supply original timestamps and batches. Remove only local dump headers."""

    def __init__(self, folder):
        self.feeds = {}
        for name in STREAMS:
            path = folder / (name + ".txt")
            if path.is_file():
                self.feeds[name] = [
                    line
                    for line in path.read_bytes()
                    .removeprefix(b"\xef\xbb\xbf")
                    .splitlines(keepends=True)
                    if line.strip() and not line.startswith(b"URL:")
                ]

    def get(self, url):
        key = url.rsplit("/", 1)[1].removesuffix(".jsonStream")
        lines = self.feeds.get(key, [])
        return Response(200 if lines else 403 if key == "TeamRadio" else 404, lines)


def _frames(path):
    frames = []
    with path.open(encoding="utf-8") as file:
        for line in file:
            if "TeamRadio" in line:
                row = json.loads(line)
                if row["s"] == "TeamRadio":
                    frames.extend((row["t"], clip) for clip in captures(row["p"]))
    return frames


async def _settle(hass):
    for _ in range(3):
        await asyncio.sleep(0)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=5))
    for _ in range(3):
        await asyncio.sleep(0)


class Probe:
    def __init__(self, hass, entry, tmp_path, monkeypatch, report):
        self.hass = hass
        self.entry = entry
        self.tmp = tmp_path
        self.patch = monkeypatch
        self.report = report
        self.audio = AsyncMock(return_value=(b"ID3offline", "audio/mpeg"))

    async def setup(self):
        assert await self.hass.config_entries.async_setup(self.entry.entry_id)
        await self.hass.async_block_till_done()
        runtime = self.hass.data[DOMAIN][self.entry.entry_id]
        self.controller = runtime["replay_controller"]
        self.bus = runtime["live_bus"]
        self.manager = self.controller.session_manager
        self.manager._cache_dir = self.tmp
        self.patch.setattr(
            self.manager, "_find_formation_start_utc", AsyncMock(return_value=None)
        )
        self.patch.setattr(runtime["archive_client"], "async_get_bytes", self.audio)
        self.messages, self.unsubscribe = subscribe(
            self.hass, self.entry, ["team_radio"]
        )

    async def close(self):
        self.unsubscribe()
        await self.controller.async_stop()
        assert await self.hass.config_entries.async_unload(self.entry.entry_id)

    async def play(self, label):
        source = SOURCES[label]
        info = source.info
        start = source.scheduled
        session = ReplaySession(
            year=start.year,
            meeting_key=info["Meeting"]["Key"],
            meeting_name=info["Meeting"]["Name"],
            session_key=info["Key"],
            session_name=info["Name"],
            session_type=info["Type"],
            path=info["Path"].rstrip("/"),
            start_utc=start.astimezone(UTC),
            end_utc=None,
        )
        self.manager._http = await self.hass.async_add_executor_job(
            Archive, ROOT / label
        )
        index = await self.manager._download_and_index_session(session)
        self.manager._loaded_index = index
        self.manager._state = ReplayState.READY
        await self.controller.async_play()
        await self.controller.async_pause()
        return index

    async def observe(self, stage, group=(), *, late=False):
        messages = self.messages
        if late:
            messages, off = subscribe(self.hass, self.entry, ["team_radio"])
        try:
            await _settle(self.hass)
            view = _compare(self.hass, self.entry, messages, "team_radio")["team_radio"]
            self.report.observe(stage, group, view)
        finally:
            if late:
                off()

    async def media(self, clip_id, status, stage, *, source=None, clip=None):
        request = SimpleNamespace(app={KEY_HASS: self.hass})
        self.audio.reset_mock()
        response = await TeamRadioMediaView().get(request, self.entry.entry_id, clip_id)
        if stage != "delivery":
            self.report.counts["media_checks"] += 1
        fetches = int(status == 200)
        if response.status != status:
            self.report.mismatch(stage + ".media", status, int(response.status), clip)
        elif self.audio.await_count != fetches:
            self.report.mismatch(
                stage + ".fetches", fetches, self.audio.await_count, clip
            )
        elif fetches:
            call = self.audio.await_args
            url = call.args[0] if call.args else call.kwargs.get("url")
            if (
                self.report.check_media_source(source, clip, url)
                and stage == "delivery"
            ):
                self.report.counts["media_source_checks"] += 1

    async def play_control(self):
        source = SOURCES[CONTROL]
        index = await self.play(CONTROL)
        await self.controller.async_seek_to_ms(
            min(
                index.duration_ms,
                max(source.start_ms + 1, source.clips[-1].ms + CLOCK_TOLERANCE_MS),
            )
        )
        await self.observe("control", source.clips)

    async def previous_clip(self):
        """Start with a genuine playable clip and retain its HA restore snapshot."""
        await self.play_control()
        entity_id = er.async_get(self.hass).async_get_entity_id(
            "sensor", DOMAIN, f"{self.entry.entry_id}_team_radio"
        )
        saved = self.hass.states.get(entity_id)
        url = saved.attributes.get("clip_url")
        if not url:
            await self.controller.async_stop()
            return None
        clip_id = url.split("?")[0].rsplit("/", 1)[1]
        control = SOURCES[CONTROL]
        await self.media(
            clip_id, 200, "control", source=control, clip=control.clips[-1]
        )
        # A session identity change must revoke the clip without help from
        # stop, replay reset or unloading the entry.
        if self.report.source.info["Key"] == SOURCES[CONTROL].info["Key"]:
            raise ValueError("Radio control requires a distinct session key")
        self.bus.inject_message("SessionInfo", self.report.source.info)
        await self.observe("session_info")
        await self.observe("session_info_late", late=True)
        await self.media(clip_id, 404, "session_info")
        self.report.counts["session_info_changes"] += 1
        await self.controller.async_stop()
        # Restore a positive control before testing the separate stop path.
        await self.play_control()
        await self.controller.async_stop()
        await self.observe("stop")
        await self.media(clip_id, 404, "stop")
        # A reload could hide a stale coordinator. First switch directly in
        # the same entry, then repeat with the positive restore snapshot.
        index = await self.play(self.report.label)
        await self.observe("handover")
        for seconds in (120, 748, 60):
            target = min(
                index.duration_ms, self.report.source.start_ms + seconds * 1000
            )
            await self.controller.async_seek_to_ms(target)
            await self.observe(f"handover_{seconds}")
            await self.observe(f"handover_late_{seconds}", late=True)
            await self.media(clip_id, 404, "handover")
        self.report.counts["handovers"] += 1
        await self.close()
        mock_restore_cache(self.hass, [saved])
        await self.setup()
        await self.observe("restore")
        await self.media(clip_id, 404, "restore")
        self.report.counts["restores"] += 1
        return clip_id

    async def measure(self):
        source = self.report.source
        previous = await self.previous_clip() if not source.clips and CONTROL else None
        index = await self.play(self.report.label)
        frames = await self.hass.async_add_executor_job(_frames, index.frames_file)
        self.report.check_index(frames)
        if index.session_started_at_ms != source.start_ms:
            self.report.mismatch(
                "start_time", source.start_ms, index.session_started_at_ms
            )
        if not source.clips:
            await self.observe("start")
        # Ordinary replay starts with a snapshot. Seek and rewind using source
        # time, not the clip timestamps generated by the production parser.
        points = [source.start_ms + sec * 1000 for sec in (120, 748, 60)]
        if source.clips:
            points.append(
                max(source.start_ms + 1, source.clips[-1].ms + CLOCK_TOLERANCE_MS)
            )
        for point in points:
            ms = min(index.duration_ms, point)
            await self.controller.async_seek_to_ms(ms)
            expected = [clip for clip in source.clips if clip.ms <= ms][-1:]
            await self.observe(f"seek_{ms}", expected)
            await self.observe(f"late_{ms}", expected, late=True)
            if previous:
                await self.media(previous, 404, "seek")
        if source.clips:
            # Exercise the production seek reader and bus over the entire
            # timeline, including pre-start clips hidden by the initial snapshot.
            await self.controller._run_replay_reset_callbacks()
            last = -1
            batches = self.report.batches
            for i, (ms, batch) in enumerate(batches):
                end = ms + CLOCK_TOLERANCE_MS
                if i + 1 < len(batches):
                    end = min(end, batches[i + 1][0] - 1)
                await self.controller._replay_frames_range(
                    index, start_exclusive_ms=last, end_inclusive_ms=end
                )
                await self.observe("delivery", batch)
                for clip in batch:
                    await self.media(
                        clip.clip_id, 200, "delivery", source=source, clip=clip
                    )
                last = end
        await self.controller.async_stop()
        await self.observe("final_stop")


@pytest.mark.parametrize("number", range(len(LABELS)))
async def test_radio(
    hass, enable_custom_integrations, aioclient_mock, monkeypatch, tmp_path, number
):
    """Run each selection in a fresh config entry. Fail hard on a broken harness."""
    assert (
        Path(f1_sensor.__file__).resolve().parent
        == Path(__file__).resolve().parents[2] / "custom_components/f1_sensor"
    )
    monkeypatch.setattr(
        "custom_components.f1_sensor.signalr.SignalRCoreClient.ensure_connection",
        AsyncMock(side_effect=asyncio.Event().wait),
    )
    aioclient_mock.get(
        re.compile(r"https?://.*"),
        json={"Meetings": [], "MRData": {"RaceTable": {"Races": []}}},
    )
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=4,
        data={"sensor_name": "F1", "data_choice_version": 1},
        options={
            "operation_mode": "live",
            "enable_race_control": True,
            "disabled_sensors": sorted(
                SUPPORTED_SENSOR_KEYS
                - {"team_radio", "current_session", "session_status", "track_status"}
            ),
            "card_data_features": ["team_radio"],
        },
    )
    entry.add_to_hass(hass)
    label = LABELS[number]
    report = Report(label, SOURCES[label], entry.entry_id)
    probe = Probe(hass, entry, tmp_path, monkeypatch, report)
    await probe.setup()
    try:
        await probe.measure()
    finally:
        await probe.close()
    out = Path(os.environ["F1_RADIO_OUTPUT"]) / f"{number}.json"
    data = {"label": label, "counts": report.counts, "findings": report.findings}
    await hass.async_add_executor_job(out.write_text, json.dumps(data, allow_nan=False))
