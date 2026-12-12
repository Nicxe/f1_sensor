from __future__ import annotations

import asyncio
import base64
from contextlib import ExitStack
from datetime import UTC, datetime, timedelta
import json
import logging
from pathlib import Path
import re
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.exceptions import ConfigEntryNotReady, ServiceValidationError
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.entity_platform import DATA_ENTITY_PLATFORM
from homeassistant.helpers.storage import Store
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from yarl import URL

from custom_components.f1_sensor import (
    _JOLPICA_STATS_KEY,
    _NO_SPOILER_MANAGER_KEY,
    _RC_LOG_RESET_EVENT,
    _RC_LOG_SERVICE,
    _RC_LOG_SERVICE_MARKER,
    CONFIG_SCHEMA,
    RACE_CONTROL_LOG_MAX_FIELD_CHARS,
    RACE_CONTROL_LOG_MAX_ITEMS,
    F1DataCoordinator,
    RaceControlCoordinator,
    RaceControlLogStore,
    _async_close_runtime_mapping,
    _async_get_shared_jolpica_client,
    _async_setup_race_summary,
    _ensure_jolpica_stats_reporting,
    async_migrate_entry,
    async_remove_entry,
    async_setup_entry,
    async_unload_entry,
)
from custom_components.f1_sensor.auth import f1tv_auth_repair_issue_id
from custom_components.f1_sensor.const import (
    API_URL,
    CONF_LIVE_TIMING_AUTH_HEADER,
    CONF_OPERATION_MODE,
    CONF_REPLAY_FILE,
    DOMAIN,
    DRIVER_STANDINGS_URL,
    LAST_RACE_RESULTS_URL,
    OPERATION_MODE_DEVELOPMENT,
    OPERATION_MODE_LIVE,
    PLATFORMS,
    SUPPORTED_SENSOR_KEYS,
)
from custom_components.f1_sensor.jolpica import JolpicaClient
from custom_components.f1_sensor.live_delay import LiveDelayReferenceController
from custom_components.f1_sensor.live_window import LiveAvailabilityTracker
from custom_components.f1_sensor.no_spoiler import NoSpoilerModeManager
from custom_components.f1_sensor.replay_mode import ReplayState
from custom_components.f1_sensor.runtime import F1RuntimeData
from custom_components.f1_sensor.signalr import LiveBus
from custom_components.f1_sensor.team_radio_transcription import (
    TRANSCRIPTION_MANAGER_KEY,
)
from custom_components.f1_sensor.track_map import (
    TrackMapReplayAdapter,
    TrackMapStore,
)


def test_config_schema_marks_integration_config_entry_only(caplog) -> None:
    caplog.set_level(logging.ERROR)

    assert CONFIG_SCHEMA({}) == {}
    assert CONFIG_SCHEMA({DOMAIN: {}}) == {DOMAIN: {}}
    assert "does not support YAML setup" in caplog.text


@pytest.mark.asyncio
async def test_dev_jolpica_stats_reporting_logs_resets_and_deduplicates(
    hass, monkeypatch
) -> None:
    scheduled = None
    unsubscribe = MagicMock()

    def _track(_hass, callback, interval):
        nonlocal scheduled
        assert interval == timedelta(days=1)
        scheduled = callback
        return unsubscribe

    monkeypatch.setattr(
        "custom_components.f1_sensor.const.ENABLE_DEVELOPMENT_MODE_UI", True
    )
    monkeypatch.setattr("custom_components.f1_sensor.async_track_time_interval", _track)
    _ensure_jolpica_stats_reporting(hass)
    assert scheduled is not None
    stats = hass.data[DOMAIN][_JOLPICA_STATS_KEY]
    assert stats["unsub"] is unsubscribe

    _ensure_jolpica_stats_reporting(hass)
    assert stats["unsub"] is unsubscribe

    await scheduled(None)
    assert "since" in stats
    stats["counts"] = {"race": 3, "drivers": 1}
    await scheduled(None)
    assert stats["counts"] == {}
    stats["counts"] = {"bad": "not-a-number"}
    await scheduled(None)
    assert stats["counts"] == {}


class FakeLiveBus:
    last_instance = None
    configure_observations = LiveBus.configure_observations

    def __init__(
        self,
        _hass,
        _session,
        transport_factory=None,
        auth_header=None,
        auth_failed_callback=None,
        requested_streams=None,
        provider_registry=None,
    ) -> None:
        self._transport_factory = transport_factory
        self.auth_header = auth_header
        self.auth_failed_callback = auth_failed_callback
        self.requested_streams = frozenset(requested_streams or ())
        self.active_streams = self.requested_streams
        self.provider_registry = provider_registry
        self.stream_updates: list[frozenset[str]] = []
        self.started = False
        self.closed = False
        FakeLiveBus.last_instance = self

    @property
    def auth_enabled(self) -> bool:
        return bool(self.auth_header)

    async def start(self) -> None:
        self.started = True
        self.closed = False

    async def async_close(self) -> None:
        self.started = False
        self.closed = True

    async def async_update_streams(self, streams) -> None:
        self.requested_streams = frozenset(streams)
        self.active_streams = self.requested_streams
        self.stream_updates.append(self.requested_streams)

    def subscribe(self, _stream, _callback):
        return lambda: None


def _jwt(exp: datetime) -> str:
    def _part(value: dict) -> str:
        raw = json.dumps(value, separators=(",", ":")).encode()
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()

    return ".".join(
        (
            _part({"alg": "RS256", "typ": "JWT"}),
            _part(
                {
                    "iat": int(datetime.now(UTC).timestamp()),
                    "exp": int(exp.timestamp()),
                }
            ),
            "signature",
        )
    )


class DummyCoordinator:
    def __init__(self, *args, **kwargs) -> None:
        self.config_entry = kwargs.get("config_entry")
        self.data = kwargs.get("data", {})
        self.data_list = []
        self.last_update_success = True
        self.available = True
        self._listeners = []
        self.closed = False

    async def async_config_entry_first_refresh(self) -> None:
        return None

    async def async_refresh(self) -> None:
        return None

    def async_start(self) -> None:
        return None

    def async_stop(self) -> None:
        return None

    async def async_close(self) -> None:
        self.closed = True
        self._listeners.clear()

    def async_add_listener(self, update_callback):
        self._listeners.append(update_callback)

        def _unsubscribe() -> None:
            if update_callback in self._listeners:
                self._listeners.remove(update_callback)

        return _unsubscribe

    def trigger_update(self) -> None:
        for listener in list(self._listeners):
            listener()


class DummyJolpicaClient:
    instances = 0
    created: list[object] = []

    def __init__(self, *_args, **_kwargs) -> None:
        type(self).instances += 1
        type(self).created.append(self)
        self.initialized = False
        self.closed = False

    async def async_initialize(self) -> None:
        self.initialized = True

    async def async_close(self) -> None:
        self.closed = True

    def diagnostics(self) -> dict:
        return {}


class FakeReplayController:
    replay_active = False
    state = ReplayState.IDLE

    def __init__(self, *args, **kwargs) -> None:
        self._initialized = False
        self.closed = False
        self.session_manager = SimpleNamespace(
            add_listener=lambda _listener: lambda: None
        )

    async def async_initialize(self) -> None:
        self._initialized = True

    async def async_close(self) -> None:
        self.closed = True


class FakeLiveSupervisor:
    last_instance = None

    def __init__(self, _hass, _session_coord, _live_bus, **kwargs) -> None:
        self.availability = LiveAvailabilityTracker()
        self.fallback_source = kwargs.get("fallback_source")
        self.closed = False
        FakeLiveSupervisor.last_instance = self

    async def async_start(self) -> None:
        return None

    async def async_close(self) -> None:
        self.closed = True

    def wake(self) -> None:
        return None


class DummyRaceControlLogStore:
    def __init__(self, *args, **kwargs) -> None:
        return None

    async def async_initialize(self) -> None:
        return None

    async def async_close(self) -> None:
        return None


def _coordinator_patches(
    fia_documents_coordinator_cls=DummyCoordinator,
):
    """Return context managers that replace all coordinator classes with DummyCoordinator."""
    return (
        patch("custom_components.f1_sensor.JolpicaClient", DummyJolpicaClient),
        patch(
            "custom_components.f1_sensor.F1DataCoordinator",
            DummyCoordinator,
        ),
        patch(
            "custom_components.f1_sensor.F1SeasonResultsCoordinator",
            DummyCoordinator,
        ),
        patch(
            "custom_components.f1_sensor.F1SprintResultsCoordinator",
            DummyCoordinator,
        ),
        patch(
            "custom_components.f1_sensor.F1LapPositionProgressionCoordinator",
            DummyCoordinator,
        ),
        patch(
            "custom_components.f1_sensor.FiaDocumentsCoordinator",
            fia_documents_coordinator_cls,
        ),
        patch("custom_components.f1_sensor.TrackStatusCoordinator", DummyCoordinator),
        patch("custom_components.f1_sensor.SessionStatusCoordinator", DummyCoordinator),
        patch("custom_components.f1_sensor.SessionInfoCoordinator", DummyCoordinator),
        patch("custom_components.f1_sensor.RaceControlCoordinator", DummyCoordinator),
        patch("custom_components.f1_sensor.WeatherDataCoordinator", DummyCoordinator),
        patch("custom_components.f1_sensor.LapCountCoordinator", DummyCoordinator),
        patch("custom_components.f1_sensor.IncidentCoordinator", DummyCoordinator),
        patch("custom_components.f1_sensor.LiveModeCoordinator", DummyCoordinator),
        patch("custom_components.f1_sensor.SessionClockCoordinator", DummyCoordinator),
        patch("custom_components.f1_sensor.LiveDriversCoordinator", DummyCoordinator),
        patch("custom_components.f1_sensor.TopThreeCoordinator", DummyCoordinator),
        patch("custom_components.f1_sensor.TeamRadioCoordinator", DummyCoordinator),
        patch("custom_components.f1_sensor.PitStopCoordinator", DummyCoordinator),
        patch(
            "custom_components.f1_sensor.ChampionshipPredictionCoordinator",
            DummyCoordinator,
        ),
        patch("custom_components.f1_sensor.StartingGridCoordinator", DummyCoordinator),
        patch(
            "custom_components.f1_sensor.RaceControlLogStore",
            DummyRaceControlLogStore,
        ),
    )


class FailingFiaDocumentsCoordinator(DummyCoordinator):
    last_instance = None

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.data = None
        FailingFiaDocumentsCoordinator.last_instance = self

    async def async_refresh(self) -> None:
        self.last_update_success = False

    def async_set_updated_data(self, data) -> None:
        self.data = data

    def build_empty_result(self) -> dict:
        return {"event_key": None, "race": None, "documents": []}


@pytest.mark.asyncio
async def test_shared_jolpica_client_initializes_once_for_concurrent_entries(
    hass,
) -> None:
    DummyJolpicaClient.instances = 0
    with patch(
        "custom_components.f1_sensor.JolpicaClient",
        DummyJolpicaClient,
    ):
        first, second = await asyncio.gather(
            _async_get_shared_jolpica_client(hass, MagicMock(), "ua"),
            _async_get_shared_jolpica_client(hass, MagicMock(), "ua"),
        )

    assert first is second
    assert first.initialized is True
    assert DummyJolpicaClient.instances == 1


def test_integration_does_not_depend_on_recorder_or_logbook() -> None:
    manifest = json.loads(
        (Path(__file__).parents[1] / "manifest.json").read_text(encoding="utf-8")
    )

    assert "recorder" not in manifest.get("after_dependencies", [])
    assert "logbook" not in manifest.get("after_dependencies", [])


@pytest.mark.asyncio
async def test_race_control_log_store_keeps_newest_first_and_resets(hass) -> None:
    session_info = DummyCoordinator(
        data={
            "Meeting": {"Key": 1001},
            "StartDate": "2026-03-12T14:00:00Z",
            "Type": "Race",
            "Name": "Grand Prix",
        }
    )
    session_status = DummyCoordinator(data={"Status": "Started", "Started": True})
    store = RaceControlLogStore(
        hass,
        "entry-1",
        session_info_coordinator=session_info,
        session_status_coordinator=session_status,
    )
    reset_events = []
    unsub = hass.bus.async_listen(
        _RC_LOG_RESET_EVENT,
        lambda event: reset_events.append(event.data),
    )

    try:
        await store.async_initialize()

        first = store.append(
            {
                "Utc": "2026-03-12T14:01:00Z",
                "Flag": "YELLOW",
                "Message": "Yellow flag in sector 1",
            }
        )
        second = store.append(
            {
                "Utc": "2026-03-12T14:02:00Z",
                "Category": "SafetyCar",
                "Message": "Safety car deployed",
            }
        )
        await hass.async_block_till_done()

        assert first is not None
        assert second is not None
        assert [item["message"] for item in store.get_items()] == [
            "Safety car deployed",
            "Yellow flag in sector 1",
        ]
        assert [item["sequence"] for item in store.get_items()] == [2, 1]

        await store.async_clear(reason="manual")
        await hass.async_block_till_done()

        assert store.get_items() == []
        assert reset_events[-1]["reason"] == "manual"
        assert reset_events[-1]["entry_id"] == "entry-1"

        after_clear = store.append(
            {
                "Utc": "2026-03-12T14:03:00Z",
                "Flag": "GREEN",
                "Message": "Track clear",
            }
        )
        assert after_clear is not None
        assert after_clear["sequence"] == 1

        session_info.data = {
            "Meeting": {"Key": 1002},
            "StartDate": "2026-03-19T14:00:00Z",
            "Type": "Race",
            "Name": "Grand Prix",
        }
        session_info.trigger_update()
        await hass.async_block_till_done()

        assert store.get_items() == []
        assert reset_events[-1]["reason"] == "session_change"
        assert reset_events[-1]["session_key"] == "1002|2026-03-19T14:00:00Z|Grand Prix"
    finally:
        unsub()
        await store.async_close()


@pytest.mark.asyncio
async def test_race_control_log_clears_when_source_stops(hass) -> None:
    session_info = DummyCoordinator(
        data={
            "Meeting": {"Key": 1001},
            "StartDate": "2026-03-12T14:00:00Z",
            "Type": "Race",
            "Name": "Grand Prix",
        }
    )
    session_status = DummyCoordinator(data={"Status": "Started", "Started": True})
    store = RaceControlLogStore(
        hass,
        "entry-1",
        session_info_coordinator=session_info,
        session_status_coordinator=session_status,
    )
    live_state = LiveAvailabilityTracker()
    config_entry = MockConfigEntry(
        domain=DOMAIN,
        entry_id="entry-1",
        data={CONF_OPERATION_MODE: OPERATION_MODE_LIVE},
    )
    config_entry.add_to_hass(hass)
    coordinator = RaceControlCoordinator(
        hass,
        session_coord=object(),
        bus=FakeLiveBus(None, None),
        config_entry=config_entry,
        live_state=live_state,
        log_store=store,
    )
    reset_events = []
    unsub = hass.bus.async_listen(
        _RC_LOG_RESET_EVENT,
        lambda event: reset_events.append(event.data),
    )

    try:
        await store.async_initialize()

        coordinator._deliver(  # noqa: SLF001 - targeted behavior test
            {
                "Utc": "2026-03-12T14:01:00Z",
                "Flag": "YELLOW",
                "Message": "Yellow flag in sector 1",
            }
        )
        await hass.async_block_till_done()
        assert [item["message"] for item in store.get_items()] == [
            "Yellow flag in sector 1"
        ]

        live_state.set_state(False, "replay-stopped")
        await hass.async_block_till_done()

        assert store.get_items() == []
        assert reset_events[-1]["reason"] == "replay-stopped"
    finally:
        unsub()
        await coordinator.async_close()
        await store.async_close()


@pytest.mark.asyncio
async def test_race_control_log_store_bounds_history_and_fields(hass) -> None:
    store = RaceControlLogStore(hass, "entry-1")

    try:
        await store.async_initialize()

        for idx in range(RACE_CONTROL_LOG_MAX_ITEMS + 5):
            store.append(
                {
                    "Utc": f"2026-03-12T14:{idx % 60:02d}:00Z",
                    "Category": "Other",
                    "Message": f"{idx}-"
                    + ("x" * (RACE_CONTROL_LOG_MAX_FIELD_CHARS + 10)),
                }
            )
        await hass.async_block_till_done()

        items = store.get_items()
        assert len(items) == RACE_CONTROL_LOG_MAX_ITEMS
        assert items[0]["message"].startswith(f"{RACE_CONTROL_LOG_MAX_ITEMS + 4}-")
        assert len(items[0]["message"]) == RACE_CONTROL_LOG_MAX_FIELD_CHARS
        assert all(len(item["event_id"]) == 40 for item in items)
        assert len(store.get_items(limit=1)) == 1
        assert store.get_items(limit=0) == []
    finally:
        await store.async_close()


@pytest.mark.asyncio
async def test_async_setup_entry_minimal(hass, mock_config_entry) -> None:
    with ExitStack() as stack:
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.build_user_agent",
                AsyncMock(return_value="ua"),
            )
        )
        stack.enter_context(patch("custom_components.f1_sensor.LiveBus", FakeLiveBus))
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.LiveSessionCoordinator",
                DummyCoordinator,
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.ReplayController",
                FakeReplayController,
            )
        )
        for cm in _coordinator_patches():
            stack.enter_context(cm)
        hass.config_entries.async_forward_entry_setups = AsyncMock(return_value=None)

        result = await async_setup_entry(hass, mock_config_entry)

    assert result is True
    hass.config_entries.async_forward_entry_setups.assert_awaited_once_with(
        mock_config_entry, PLATFORMS
    )

    entry_data = hass.data[DOMAIN][mock_config_entry.entry_id]
    assert entry_data["operation_mode"] == OPERATION_MODE_DEVELOPMENT
    assert entry_data["replay_file"] == mock_config_entry.data[CONF_REPLAY_FILE]
    assert entry_data["live_bus"].started is True
    assert isinstance(mock_config_entry.runtime_data, F1RuntimeData)
    assert isinstance(entry_data["track_map_store"], TrackMapStore)
    assert isinstance(entry_data["track_map_replay_adapter"], TrackMapReplayAdapter)
    assert entry_data["race_weather_coordinator"] is not None
    assert (
        entry_data["track_map_store"] is mock_config_entry.runtime_data.track_map_store
    )


@pytest.mark.asyncio
async def test_setup_seeds_persistent_cache_with_endpoint_specific_ttls(
    hass, mock_config_entry
) -> None:
    persisted_map = {
        "https://api.jolpi.ca/ergast/f1/current.json": {
            "data": {"kind": "schedule"},
            "ttl_seconds": "bad",
        },
        "https://api.jolpi.ca/ergast/f1/current/driverstandings.json": {
            "data": {"kind": "drivers"},
            "ttl_seconds": None,
        },
        "https://api.jolpi.ca/ergast/f1/current/last/results.json": {
            "data": {"kind": "last"},
            "ttl_seconds": {},
        },
        "https://api.jolpi.ca/ergast/f1/current/sprint.json": {
            "data": {"kind": "sprint"},
        },
        "https://api.jolpi.ca/ergast/f1/2026/1/laps.json": {
            "data": {"kind": "laps"},
        },
        "https://api.jolpi.ca/ergast/f1/current/results.json?offset=350": {
            "data": {"kind": "latest"},
        },
        "https://api.jolpi.ca/ergast/f1/current/results.json?offset=150": {
            "data": {"kind": "recent"},
        },
        "https://api.jolpi.ca/ergast/f1/current/results.json?offset=bad": {
            "data": {"kind": "stable"},
        },
        "https://api.jolpi.ca/ergast/f1/circuits/monza/races.json": {
            "data": {"kind": "history"},
        },
        "https://api.jolpi.ca/ergast/f1/2025/2/qualifying.json": {
            "data": {"kind": "round"},
        },
        "https://api.jolpi.ca/ergast/f1/status.json": {
            "data": {"kind": "default"},
            "ttl_seconds": 60,
            "saved_at": "bad",
        },
        "skip": {"data": None},
    }
    with ExitStack() as stack:
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.build_user_agent",
                AsyncMock(return_value="ua"),
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.PersistentCache.load",
                AsyncMock(return_value=persisted_map),
            )
        )
        stack.enter_context(patch("custom_components.f1_sensor.LiveBus", FakeLiveBus))
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.LiveSessionCoordinator",
                DummyCoordinator,
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.ReplayController",
                FakeReplayController,
            )
        )
        for context_manager in _coordinator_patches():
            stack.enter_context(context_manager)
        hass.config_entries.async_forward_entry_setups = AsyncMock(return_value=None)

        assert await async_setup_entry(hass, mock_config_entry)

    cache = hass.data[DOMAIN][mock_config_entry.entry_id]["http_cache"]
    assert set(cache) == set(persisted_map) - {"skip"}
    assert {value[1]["kind"] for value in cache.values()} == {
        "schedule",
        "drivers",
        "last",
        "sprint",
        "laps",
        "latest",
        "recent",
        "stable",
        "history",
        "round",
        "default",
    }


@pytest.mark.asyncio
async def test_setup_unload_reload_flushes_and_recreates_shared_transport(
    hass,
    mock_config_entry,
) -> None:
    DummyJolpicaClient.instances = 0
    DummyJolpicaClient.created = []
    with ExitStack() as stack:
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.build_user_agent",
                AsyncMock(return_value="ua"),
            )
        )
        stack.enter_context(patch("custom_components.f1_sensor.LiveBus", FakeLiveBus))
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.LiveSessionCoordinator",
                DummyCoordinator,
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.ReplayController",
                FakeReplayController,
            )
        )
        for context_manager in _coordinator_patches():
            stack.enter_context(context_manager)
        hass.config_entries.async_forward_entry_setups = AsyncMock(return_value=None)
        hass.config_entries.async_unload_platforms = AsyncMock(return_value=True)

        assert await async_setup_entry(hass, mock_config_entry)
        first_client = hass.data[DOMAIN][mock_config_entry.entry_id]["jolpica_client"]
        assert await async_unload_entry(hass, mock_config_entry)
        assert first_client.closed is True

        assert await async_setup_entry(hass, mock_config_entry)
        second_client = hass.data[DOMAIN][mock_config_entry.entry_id]["jolpica_client"]
        assert second_client is not first_client
        assert second_client.initialized is True
        assert await async_unload_entry(hass, mock_config_entry)

    assert second_client.closed is True
    assert DummyJolpicaClient.instances == 2


@pytest.mark.asyncio
async def test_setup_unload_is_stable_across_fifty_cycles(
    hass,
    mock_config_entry,
) -> None:
    """Repeated reloads must not leave entry runtime or live transports behind."""
    with ExitStack() as stack:
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.build_user_agent",
                AsyncMock(return_value="ua"),
            )
        )
        stack.enter_context(patch("custom_components.f1_sensor.LiveBus", FakeLiveBus))
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.LiveSessionCoordinator",
                DummyCoordinator,
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.ReplayController",
                FakeReplayController,
            )
        )
        for context_manager in _coordinator_patches():
            stack.enter_context(context_manager)
        hass.config_entries.async_forward_entry_setups = AsyncMock(return_value=None)
        hass.config_entries.async_unload_platforms = AsyncMock(return_value=True)

        for _cycle in range(50):
            assert await async_setup_entry(hass, mock_config_entry)
            bus = hass.data[DOMAIN][mock_config_entry.entry_id]["live_bus"]
            assert bus.started is True
            assert await async_unload_entry(hass, mock_config_entry)
            assert bus.started is False
            assert mock_config_entry.entry_id not in hass.data[DOMAIN]
            assert mock_config_entry.runtime_data is None


@pytest.mark.asyncio
async def test_failed_first_refresh_rolls_back_all_started_runtime(
    hass,
    mock_config_entry,
) -> None:
    """A setup retry must not inherit tasks, transports, or entry data."""

    class _FailingCoordinator(DummyCoordinator):
        refresh_calls = 0

        async def async_config_entry_first_refresh(self) -> None:
            type(self).refresh_calls += 1
            if type(self).refresh_calls == 1:
                raise ConfigEntryNotReady("injected refresh failure")

    DummyJolpicaClient.created = []
    FakeLiveBus.last_instance = None
    with ExitStack() as stack:
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.build_user_agent",
                AsyncMock(return_value="ua"),
            )
        )
        stack.enter_context(patch("custom_components.f1_sensor.LiveBus", FakeLiveBus))
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.LiveSessionCoordinator",
                _FailingCoordinator,
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.ReplayController",
                FakeReplayController,
            )
        )
        for context_manager in _coordinator_patches():
            stack.enter_context(context_manager)
        hass.config_entries.async_forward_entry_setups = AsyncMock(return_value=None)
        hass.config_entries.async_unload_platforms = AsyncMock(return_value=True)

        with pytest.raises(ConfigEntryNotReady, match="injected refresh failure"):
            await async_setup_entry(hass, mock_config_entry)
        hass.config_entries.async_forward_entry_setups.assert_not_awaited()
        hass.config_entries.async_unload_platforms.assert_not_awaited()
        failed_bus = FakeLiveBus.last_instance
        failed_client = DummyJolpicaClient.created[-1]
        assert mock_config_entry.entry_id not in hass.data[DOMAIN]
        assert mock_config_entry.runtime_data is None
        assert failed_bus is not None
        assert failed_bus.closed is True
        assert failed_client.closed is True

        assert await async_setup_entry(hass, mock_config_entry)
        retry_bus = hass.data[DOMAIN][mock_config_entry.entry_id]["live_bus"]
        assert retry_bus is not None
        assert retry_bus.started is True
        assert isinstance(mock_config_entry.runtime_data, F1RuntimeData)
        assert await async_unload_entry(hass, mock_config_entry)


@pytest.mark.parametrize("schedule_season", ["2026", "2027"], ids=["expired", "mixed"])
async def test_restart_refreshes_previous_season_standings(
    hass, freezer, enable_custom_integrations, monkeypatch, schedule_season
) -> None:
    """A fresh season must replace the still-cached standings when HA starts."""
    freezer.move_to("2027-01-02T00:00:00Z")
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=4,
        data={"sensor_name": "F1", "data_choice_version": 1},
        options={
            "disabled_sensors": sorted(
                SUPPORTED_SENSOR_KEYS - {"current_season", "driver_standings"}
            )
        },
    )
    entry.add_to_hass(hass)
    schedule_url = f"{API_URL}?limit=100"
    now = datetime.now(UTC).timestamp()
    previous_standings = {
        "season": "2026",
        "round": "23",
        "DriverStandings": [{"Driver": {"driverId": "test_driver"}, "position": "1"}],
    }
    store = Store(hass, 1, f"{DOMAIN}_{entry.entry_id}_http_cache_v1")
    await store.async_save(
        {
            schedule_url: {
                "saved_at": now - 90000 if schedule_season == "2026" else now,
                "ttl_seconds": 86400,
                "data": {
                    "MRData": {
                        "total": "0",
                        "limit": "100",
                        "offset": "0",
                        "RaceTable": {"season": schedule_season, "Races": []},
                    }
                },
            },
            DRIVER_STANDINGS_URL: {
                "saved_at": now - 3600,
                "ttl_seconds": 86400,
                "data": {
                    "MRData": {
                        "total": "1",
                        "limit": "100",
                        "offset": "0",
                        "StandingsTable": {
                            "season": "2026",
                            "StandingsLists": [previous_standings],
                        },
                    }
                },
            },
        }
    )
    responses = {
        schedule_url: {"RaceTable": {"season": "2027", "Races": []}},
        DRIVER_STANDINGS_URL: {
            "StandingsTable": {"season": "2027", "StandingsLists": []}
        },
    }

    async def get_json(_client, url, **kwargs):
        return {
            "MRData": {"total": "0", "limit": "100", "offset": "0", **responses[url]}
        }

    monkeypatch.setattr(JolpicaClient, "async_get_json", get_json)
    assert await hass.config_entries.async_setup(entry.entry_id)
    try:
        await hass.async_block_till_done(wait_background_tasks=True)
        assert (
            hass.states.get("sensor.f1_current_season").attributes["season"] == "2027"
        )
        assert hass.states.get("sensor.f1_driver_standings").state == "0"
    finally:
        assert await hass.config_entries.async_unload(entry.entry_id)
    retained = await store.async_load()
    assert retained[schedule_url]["data"]["MRData"]["RaceTable"]["season"] == "2027"
    assert (
        retained[DRIVER_STANDINGS_URL]["data"]["MRData"]["StandingsTable"]["season"]
        == "2027"
    )


@pytest.mark.parametrize("complete_outage", [False, True], ids=["sprint", "all"])
async def test_jolpica_timeout_keeps_entry_live_and_static_data_recovers(
    hass, enable_custom_integrations, aioclient_mock, monkeypatch, complete_outage
) -> None:
    """Test setup and recovery with real HA platforms and unavailable Jolpica data."""
    static_sensors = {
        "current_season": "race_coordinator",
        "driver_standings": "driver_coordinator",
        "constructor_standings": "constructor_coordinator",
        "last_race_results": "last_race_coordinator",
        "season_results": "season_results_coordinator",
    }
    progression = {
        "driver_points_progression": ("drivers", "TST"),
        "constructor_points_progression": ("constructors", "test_team"),
    }
    enabled = {*static_sensors, *progression, "track_status"}
    if complete_outage:
        enabled.add("sprint_results")
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=4,
        data={"sensor_name": "F1", "data_choice_version": 1},
        options={
            CONF_OPERATION_MODE: OPERATION_MODE_LIVE,
            "enable_race_control": True,
            "disabled_sensors": sorted(SUPPORTED_SENSOR_KEYS - enabled),
        },
    )
    entry.add_to_hass(hass)
    aioclient_mock.get(re.compile(r"https://.*"), json={"Meetings": []})

    race = {
        "season": "2026",
        "round": "1",
        "raceName": "Australian Grand Prix",
        "date": "2026-03-08",
        "time": "04:00:00Z",
    }
    result = {
        "position": "1",
        "positionText": "1",
        "points": "25",
        "Driver": {"driverId": "test_driver", "code": "TST", "familyName": "Test"},
        "Constructor": {"constructorId": "test_team", "name": "Test Team"},
    }
    failing = True
    requested = asyncio.Event()
    release = asyncio.Event()

    async def fetch_jolpica(_client, url, **_kwargs):
        request = URL(url)
        route = request.name
        if failing and (complete_outage or route == "sprint.json"):
            requested.set()
            await release.wait()
            raise TimeoutError
        if request.path == "/f1/alpha/core/sessions/":
            return {"metadata": {"total_pages": 1}, "data": []}
        metadata = {
            "limit": request.query.get("limit", "100"),
            "offset": request.query.get("offset", "0"),
            "total": "1",
        }
        if route == "driverstandings.json":
            standings = {**race, "DriverStandings": [result]}
        elif route == "constructorstandings.json":
            standings = {**race, "ConstructorStandings": [result]}
        else:
            if route == "sprint.json":
                row = {**race, "SprintResults": [{**result, "points": "8"}]}
            elif route == "results.json":
                row = {**race, "Results": [result]}
            else:
                assert route == "current.json", request.path
                row = race
            return {"MRData": {**metadata, "RaceTable": {"Races": [row]}}}
        return {
            "MRData": {**metadata, "StandingsTable": {"StandingsLists": [standings]}}
        }

    monkeypatch.setattr(JolpicaClient, "async_get_json", fetch_jolpica)
    try:
        async with asyncio.timeout(5):
            assert await hass.config_entries.async_setup(entry.entry_id)
            await requested.wait()
            await hass.async_block_till_done()
        assert entry.state is ConfigEntryState.LOADED
        runtime = entry.runtime_data
        data = runtime.legacy
        warmup = data["card_data_sources"]._task
        assert warmup is not None
        if complete_outage:
            assert (
                hass.states.get("sensor.f1_current_season").state == STATE_UNAVAILABLE
            )
            assert (
                hass.states.get("sensor.f1_sprint_results").state == STATE_UNAVAILABLE
            )

        data["live_state"].set_state(True, "test session")
        runtime.live.bus._dispatch("SessionInfo", {"Key": "1", "Type": "Race"})
        runtime.live.bus._dispatch("SessionStatus", {"Status": "Started"})
        runtime.live.bus._dispatch("TrackStatus", {"Status": "2", "Message": "Yellow"})
        await hass.async_block_till_done()
        assert hass.states.get("sensor.f1_track_status").state == "YELLOW"

        release.set()
        async with asyncio.timeout(5):
            await warmup
            await hass.async_block_till_done()
        sprint = data["sprint_results_coordinator"]
        assert sprint.data is None
        assert not sprint.last_update_success

        for key in static_sensors:
            state = hass.states.get(f"sensor.f1_{key}")
            assert state is not None
            assert (state.state == STATE_UNAVAILABLE) == complete_outage
        for key in progression:
            assert hass.states.get(f"sensor.f1_{key}").state == STATE_UNAVAILABLE
            assert runtime.card_data.snapshot(key)["payload"] is None
        sprint_state = hass.states.get("sensor.f1_sprint_results")
        if complete_outage:
            assert sprint_state.state == STATE_UNAVAILABLE
        else:
            assert sprint_state is None

        failing = False
        if complete_outage:
            for coordinator_key in static_sensors.values():
                await data[coordinator_key].async_refresh()
        await sprint.async_refresh()
        await hass.async_block_till_done()

        assert entry.runtime_data is runtime
        assert sprint.last_update_success
        for key, (attribute, identity) in progression.items():
            state = hass.states.get(f"sensor.f1_{key}")
            assert state.state == "1"
            assert state.attributes[attribute][identity]["points_per_round"] == [33.0]
            assert runtime.card_data.snapshot(key)["status"] == "ready"
        if complete_outage:
            assert hass.states.get("sensor.f1_sprint_results").state == "1"
    finally:
        release.set()
        if entry.state is ConfigEntryState.LOADED:
            assert await hass.config_entries.async_unload(entry.entry_id)


@pytest.mark.asyncio
async def test_failed_setup_unloads_only_platforms_for_its_entry(
    hass,
    mock_config_entry,
) -> None:
    """A partial startup must not unload untouched platforms or other entries."""
    other_entry = MockConfigEntry(domain=DOMAIN)
    hass.data[DATA_ENTITY_PLATFORM] = {
        DOMAIN: [
            SimpleNamespace(domain="calendar", config_entry=mock_config_entry),
            SimpleNamespace(domain="button", config_entry=other_entry),
            SimpleNamespace(domain="weather", config_entry=None),
        ]
    }

    async def partial_setup(*args):
        hass.data[DATA_ENTITY_PLATFORM][DOMAIN].append(
            SimpleNamespace(domain="sensor", config_entry=mock_config_entry)
        )
        raise ConfigEntryNotReady("partial startup failure")

    hass.config_entries.async_unload_platforms = AsyncMock(return_value=True)
    with patch(
        "custom_components.f1_sensor._async_setup_entry",
        side_effect=partial_setup,
    ):
        with pytest.raises(ConfigEntryNotReady, match="partial startup failure"):
            await async_setup_entry(hass, mock_config_entry)
    hass.config_entries.async_unload_platforms.assert_awaited_once_with(
        mock_config_entry, ["sensor"]
    )
    hass.data.pop(DATA_ENTITY_PLATFORM)


@pytest.mark.asyncio
async def test_async_setup_entry_creates_lap_position_dependencies_when_enabled(
    hass, replay_file
) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "sensor_name": "F1",
            "enable_race_control": False,
            CONF_OPERATION_MODE: OPERATION_MODE_LIVE,
            CONF_REPLAY_FILE: "",
            "disabled_sensors": sorted(
                SUPPORTED_SENSOR_KEYS - {"lap_position_progression"}
            ),
        },
    )
    entry.add_to_hass(hass)
    FakeLiveBus.last_instance = None

    with ExitStack() as stack:
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.build_user_agent",
                AsyncMock(return_value="ua"),
            )
        )
        stack.enter_context(patch("custom_components.f1_sensor.LiveBus", FakeLiveBus))
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.LiveSessionCoordinator",
                DummyCoordinator,
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.ReplayController",
                FakeReplayController,
            )
        )
        for cm in _coordinator_patches():
            stack.enter_context(cm)
        hass.config_entries.async_forward_entry_setups = AsyncMock(return_value=None)

        result = await async_setup_entry(hass, entry)

    assert result is True
    entry_data = hass.data[DOMAIN][entry.entry_id]
    assert entry_data["race_coordinator"] is not None
    assert entry_data["season_results_coordinator"] is not None
    assert entry_data["sprint_results_coordinator"] is not None
    assert entry_data["lap_position_progression_coordinator"] is not None


@pytest.mark.asyncio
async def test_async_setup_entry_skips_lap_position_coordinator_when_disabled(
    hass, replay_file
) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "sensor_name": "F1",
            "enable_race_control": False,
            CONF_OPERATION_MODE: OPERATION_MODE_LIVE,
            CONF_REPLAY_FILE: "",
            "disabled_sensors": sorted(SUPPORTED_SENSOR_KEYS),
        },
    )
    entry.add_to_hass(hass)
    FakeLiveBus.last_instance = None

    with ExitStack() as stack:
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.build_user_agent",
                AsyncMock(return_value="ua"),
            )
        )
        stack.enter_context(patch("custom_components.f1_sensor.LiveBus", FakeLiveBus))
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.LiveSessionCoordinator",
                DummyCoordinator,
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.ReplayController",
                FakeReplayController,
            )
        )
        for cm in _coordinator_patches():
            stack.enter_context(cm)
        hass.config_entries.async_forward_entry_setups = AsyncMock(return_value=None)

        result = await async_setup_entry(hass, entry)

    assert result is True
    entry_data = hass.data[DOMAIN][entry.entry_id]
    assert entry_data["lap_position_progression_coordinator"] is not None
    assert entry_data["race_weather_coordinator"] is not None
    assert (
        "lap_position_progression_coordinator"
        not in entry_data["card_data_sources"].required
    )
    assert "race_weather_coordinator" not in entry_data["card_data_sources"].required
    assert entry_data["live_bus"] is None
    assert entry.runtime_data.live is None
    assert FakeLiveBus.last_instance is None


@pytest.mark.asyncio
async def test_async_setup_entry_live_mode_wires_event_tracker_fallback(hass) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "sensor_name": "F1",
            "enable_race_control": True,
            CONF_OPERATION_MODE: OPERATION_MODE_LIVE,
            CONF_REPLAY_FILE: "",
        },
    )
    entry.add_to_hass(hass)
    sentinel_source = object()

    with ExitStack() as stack:
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.build_user_agent",
                AsyncMock(return_value="ua"),
            )
        )
        stack.enter_context(patch("custom_components.f1_sensor.LiveBus", FakeLiveBus))
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.LiveSessionCoordinator",
                DummyCoordinator,
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.ReplayController",
                FakeReplayController,
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.EventTrackerScheduleSource",
                lambda *_args, **_kwargs: sentinel_source,
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.LiveSessionSupervisor",
                FakeLiveSupervisor,
            )
        )
        for cm in _coordinator_patches():
            stack.enter_context(cm)
        hass.config_entries.async_forward_entry_setups = AsyncMock(return_value=None)
        hass.config_entries.async_unload_platforms = AsyncMock(return_value=True)
        result = await async_setup_entry(hass, entry)

    assert result is True
    assert FakeLiveSupervisor.last_instance is not None
    assert FakeLiveSupervisor.last_instance.fallback_source is sentinel_source


@pytest.mark.asyncio
async def test_async_setup_entry_live_mode_exposes_auth_capability(
    hass, monkeypatch
) -> None:
    monkeypatch.setattr("custom_components.f1_sensor.const.ENABLE_F1TV_AUTH", True)
    token = _jwt(datetime.now(UTC) + timedelta(days=2))
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "sensor_name": "F1",
            "enable_race_control": True,
            CONF_OPERATION_MODE: OPERATION_MODE_LIVE,
            CONF_REPLAY_FILE: "",
            CONF_LIVE_TIMING_AUTH_HEADER: f"Authorization: Bearer {token}",
        },
    )
    entry.add_to_hass(hass)
    FakeLiveBus.last_instance = None

    with ExitStack() as stack:
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.build_user_agent",
                AsyncMock(return_value="ua"),
            )
        )
        stack.enter_context(patch("custom_components.f1_sensor.LiveBus", FakeLiveBus))
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.LiveSessionCoordinator",
                DummyCoordinator,
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.ReplayController",
                FakeReplayController,
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.EventTrackerScheduleSource",
                lambda *_args, **_kwargs: object(),
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.LiveSessionSupervisor",
                FakeLiveSupervisor,
            )
        )
        for cm in _coordinator_patches():
            stack.enter_context(cm)
        hass.config_entries.async_forward_entry_setups = AsyncMock(return_value=None)
        hass.config_entries.async_unload_platforms = AsyncMock(return_value=True)
        result = await async_setup_entry(hass, entry)

    assert result is True
    assert FakeLiveBus.last_instance is not None
    assert FakeLiveBus.last_instance.auth_header == f"Bearer {token}"
    entry_data = hass.data[DOMAIN][entry.entry_id]
    assert entry_data["signalr_stream_capabilities"]["auth_enabled"] is True
    assert (
        "CarData.z"
        in entry_data["signalr_stream_capabilities"]["auth_gated_live_streams"]
    )
    assert (
        "CarData.z" in entry_data["signalr_stream_capabilities"]["active_live_streams"]
    )
    assert (
        "CarData.z"
        not in entry_data["signalr_stream_capabilities"]["public_live_streams"]
    )
    assert entry_data["f1tv_auth_status"].status == "valid"
    assert entry_data["f1tv_auth_status"].used_for_live_timing is True
    entry.async_start_reauth = MagicMock()

    FakeLiveBus.last_instance.auth_failed_callback()

    assert entry_data["signalr_stream_capabilities"]["auth_enabled"] is False
    assert entry_data["f1tv_auth_status"].status == "rejected"
    entry.async_start_reauth.assert_not_called()
    assert (
        ir.async_get(hass).async_get_issue(
            DOMAIN, f1tv_auth_repair_issue_id(entry.entry_id)
        )
        is not None
    )
    assert await async_unload_entry(hass, entry)


@pytest.mark.asyncio
async def test_async_setup_entry_uses_auth_when_development_ui_disabled(
    hass, monkeypatch
) -> None:
    monkeypatch.setattr(
        "custom_components.f1_sensor.const.ENABLE_DEVELOPMENT_MODE_UI", False
    )
    token = _jwt(datetime.now(UTC) + timedelta(days=2))
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "sensor_name": "F1",
            "enable_race_control": True,
            CONF_OPERATION_MODE: OPERATION_MODE_LIVE,
            CONF_REPLAY_FILE: "",
            CONF_LIVE_TIMING_AUTH_HEADER: f"Bearer {token}",
        },
    )
    entry.add_to_hass(hass)
    FakeLiveBus.last_instance = None

    with ExitStack() as stack:
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.build_user_agent",
                AsyncMock(return_value="ua"),
            )
        )
        stack.enter_context(patch("custom_components.f1_sensor.LiveBus", FakeLiveBus))
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.LiveSessionCoordinator",
                DummyCoordinator,
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.ReplayController",
                FakeReplayController,
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.EventTrackerScheduleSource",
                lambda *_args, **_kwargs: object(),
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.LiveSessionSupervisor",
                FakeLiveSupervisor,
            )
        )
        for cm in _coordinator_patches():
            stack.enter_context(cm)
        hass.config_entries.async_forward_entry_setups = AsyncMock(return_value=None)
        hass.config_entries.async_unload_platforms = AsyncMock(return_value=True)
        result = await async_setup_entry(hass, entry)

    assert result is True
    assert FakeLiveBus.last_instance is not None
    assert FakeLiveBus.last_instance.auth_header == f"Bearer {token}"
    entry_data = hass.data[DOMAIN][entry.entry_id]
    assert entry_data["signalr_stream_capabilities"]["auth_enabled"] is True
    assert entry_data["f1tv_auth_status"].status == "valid"
    assert entry_data["f1tv_auth_status"].used_for_live_timing is True
    assert await async_unload_entry(hass, entry)


@pytest.mark.asyncio
async def test_async_setup_entry_creates_repair_for_expired_auth_and_keeps_public_live(
    hass, monkeypatch
) -> None:
    monkeypatch.setattr("custom_components.f1_sensor.const.ENABLE_F1TV_AUTH", True)
    token = _jwt(datetime.now(UTC) - timedelta(hours=1))
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "sensor_name": "F1",
            "enable_race_control": True,
            CONF_OPERATION_MODE: OPERATION_MODE_LIVE,
            CONF_REPLAY_FILE: "",
            CONF_LIVE_TIMING_AUTH_HEADER: f"Bearer {token}",
        },
    )
    entry.async_start_reauth = MagicMock()
    entry.add_to_hass(hass)
    FakeLiveBus.last_instance = None

    with ExitStack() as stack:
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.build_user_agent",
                AsyncMock(return_value="ua"),
            )
        )
        stack.enter_context(patch("custom_components.f1_sensor.LiveBus", FakeLiveBus))
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.LiveSessionCoordinator",
                DummyCoordinator,
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.ReplayController",
                FakeReplayController,
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.EventTrackerScheduleSource",
                lambda *_args, **_kwargs: object(),
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.LiveSessionSupervisor",
                FakeLiveSupervisor,
            )
        )
        for cm in _coordinator_patches():
            stack.enter_context(cm)
        hass.config_entries.async_forward_entry_setups = AsyncMock(return_value=None)
        result = await async_setup_entry(hass, entry)

    assert result is True
    assert FakeLiveBus.last_instance is not None
    assert FakeLiveBus.last_instance.auth_header == ""
    entry_data = hass.data[DOMAIN][entry.entry_id]
    assert entry_data["signalr_stream_capabilities"]["auth_enabled"] is False
    assert entry_data["f1tv_auth_status"].status == "expired"
    entry.async_start_reauth.assert_not_called()
    assert (
        ir.async_get(hass).async_get_issue(
            DOMAIN, f1tv_auth_repair_issue_id(entry.entry_id)
        )
        is not None
    )


@pytest.mark.asyncio
async def test_async_setup_entry_suppresses_expired_auth_when_gate_disabled(
    hass, monkeypatch
) -> None:
    monkeypatch.setattr("custom_components.f1_sensor.const.ENABLE_F1TV_AUTH", False)
    token = _jwt(datetime.now(UTC) - timedelta(hours=1))
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "sensor_name": "F1",
            "enable_race_control": True,
            CONF_OPERATION_MODE: OPERATION_MODE_LIVE,
            CONF_REPLAY_FILE: "",
            CONF_LIVE_TIMING_AUTH_HEADER: f"Bearer {token}",
        },
    )
    entry.add_to_hass(hass)
    FakeLiveBus.last_instance = None

    with ExitStack() as stack:
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.build_user_agent",
                AsyncMock(return_value="ua"),
            )
        )
        stack.enter_context(patch("custom_components.f1_sensor.LiveBus", FakeLiveBus))
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.LiveSessionCoordinator",
                DummyCoordinator,
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.ReplayController",
                FakeReplayController,
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.EventTrackerScheduleSource",
                lambda *_args, **_kwargs: object(),
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.LiveSessionSupervisor",
                FakeLiveSupervisor,
            )
        )
        for cm in _coordinator_patches():
            stack.enter_context(cm)
        hass.config_entries.async_forward_entry_setups = AsyncMock(return_value=None)
        result = await async_setup_entry(hass, entry)

    assert result is True
    assert FakeLiveBus.last_instance is not None
    assert FakeLiveBus.last_instance.auth_header == ""
    entry_data = hass.data[DOMAIN][entry.entry_id]
    assert entry_data["signalr_stream_capabilities"]["auth_enabled"] is False
    assert entry_data["f1tv_auth_status"].status == "not_configured"

    issue = ir.async_get(hass).async_get_issue(
        DOMAIN, f1tv_auth_repair_issue_id(entry.entry_id)
    )
    assert issue is None


@pytest.mark.asyncio
async def test_async_setup_entry_live_mode_registers_replay_only_components(
    hass,
) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "sensor_name": "F1",
            "enable_race_control": True,
            CONF_OPERATION_MODE: OPERATION_MODE_LIVE,
            CONF_REPLAY_FILE: "",
        },
    )
    entry.add_to_hass(hass)
    sentinel_tracker = object()

    with ExitStack() as stack:
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.build_user_agent",
                AsyncMock(return_value="ua"),
            )
        )
        stack.enter_context(patch("custom_components.f1_sensor.LiveBus", FakeLiveBus))
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.LiveSessionCoordinator",
                DummyCoordinator,
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.ReplayController",
                FakeReplayController,
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.EventTrackerScheduleSource",
                lambda *_args, **_kwargs: object(),
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.LiveSessionSupervisor",
                FakeLiveSupervisor,
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.TrackStatusCoordinator", DummyCoordinator
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.SessionStatusCoordinator", DummyCoordinator
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.SessionInfoCoordinator", DummyCoordinator
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.RaceControlCoordinator", DummyCoordinator
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.WeatherDataCoordinator", DummyCoordinator
            )
        )
        stack.enter_context(
            patch("custom_components.f1_sensor.LapCountCoordinator", DummyCoordinator)
        )
        stack.enter_context(
            patch("custom_components.f1_sensor.LiveModeCoordinator", DummyCoordinator)
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.SessionClockCoordinator", DummyCoordinator
            )
        )
        stack.enter_context(
            patch("custom_components.f1_sensor.TopThreeCoordinator", DummyCoordinator)
        )
        stack.enter_context(
            patch("custom_components.f1_sensor.TeamRadioCoordinator", DummyCoordinator)
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.LiveDriversCoordinator", DummyCoordinator
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.FormationStartTracker",
                lambda *_args, **_kwargs: sentinel_tracker,
            )
        )
        for name in (
            "TrackStatusCoordinator",
            "SessionStatusCoordinator",
            "SessionInfoCoordinator",
            "SessionClockCoordinator",
            "RaceControlCoordinator",
            "WeatherDataCoordinator",
            "LapCountCoordinator",
            "IncidentCoordinator",
            "LiveModeCoordinator",
            "LiveDriversCoordinator",
            "TopThreeCoordinator",
            "TeamRadioCoordinator",
            "PitStopCoordinator",
            "ChampionshipPredictionCoordinator",
        ):
            stack.enter_context(
                patch(f"custom_components.f1_sensor.{name}", DummyCoordinator)
            )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.RaceControlLogStore",
                DummyRaceControlLogStore,
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor._async_register_race_control_log_interfaces",
                lambda *_args, **_kwargs: None,
            )
        )
        for cm in _coordinator_patches():
            stack.enter_context(cm)
        hass.config_entries.async_forward_entry_setups = AsyncMock(return_value=None)

        result = await async_setup_entry(hass, entry)

    assert result is True
    entry_data = hass.data[DOMAIN][entry.entry_id]
    assert entry_data["operation_mode"] == OPERATION_MODE_LIVE
    assert entry_data["formation_start_tracker"] is sentinel_tracker
    assert entry_data["incident_coordinator"] is not None
    assert entry_data["team_radio_coordinator"] is not None
    assert entry_data["pitstop_coordinator"] is not None
    assert entry_data["championship_prediction_coordinator"] is not None


@pytest.mark.asyncio
async def test_setup_transcription_resolves_current_session_radio_source(hass) -> None:
    """The service uses the same verified session path as radio playback."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "sensor_name": "F1",
            "enable_race_control": True,
            CONF_OPERATION_MODE: OPERATION_MODE_LIVE,
            CONF_REPLAY_FILE: "",
        },
    )
    entry.add_to_hass(hass)
    with ExitStack() as stack:
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.build_user_agent",
                AsyncMock(return_value="ua"),
            )
        )
        stack.enter_context(patch("custom_components.f1_sensor.LiveBus", FakeLiveBus))
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.LiveSessionCoordinator", DummyCoordinator
            )
        )
        stack.enter_context(
            patch("custom_components.f1_sensor.ReplayController", FakeReplayController)
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.LiveSessionSupervisor", FakeLiveSupervisor
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.EventTrackerScheduleSource",
                lambda *_args, **_kwargs: object(),
            )
        )
        for context_manager in _coordinator_patches():
            stack.enter_context(context_manager)
        hass.config_entries.async_forward_entry_setups = AsyncMock(return_value=None)
        assert await async_setup_entry(hass, entry)

    runtime = hass.data[DOMAIN][entry.entry_id]
    runtime["session_coordinator"].year = 2026
    runtime["live_supervisor"].current_window = SimpleNamespace(
        path="", session_key=11399
    )
    session_info = runtime["session_info_coordinator"]
    session_info.data = {
        "Key": 11399,
        "Path": "2026/2026-11-01_Mexico_City_Grand_Prix/2026-10-31_Practice_3/",
    }
    radio = runtime["team_radio_coordinator"]
    radio.data = {
        "latest": {
            "Utc": "2026-10-31T17:44:21.042Z",
            "RacingNumber": "14",
            "Path": "TeamRadio/ALO_14_20261031_114347.mp3",
        }
    }
    manager = runtime[TRANSCRIPTION_MANAGER_KEY]
    local_clip_url = "/api/f1_sensor/team-radio/entry/signed"

    capture = manager._latest_capture(local_clip_url)  # noqa: SLF001
    assert capture["clip_url"] == (
        "https://livetiming.formula1.com/static/"
        "2026/2026-11-01_Mexico_City_Grand_Prix/2026-10-31_Practice_3/"
        "TeamRadio/ALO_14_20261031_114347.mp3"
    )

    # SessionInfo from another session must not be used for live audio.
    session_info.data["Key"] = 11398
    with pytest.raises(ServiceValidationError, match="has no audio URL"):
        manager._latest_capture(local_clip_url)  # noqa: SLF001

    # A missing live session identity is not sufficient to trust SessionInfo.
    runtime["live_supervisor"].current_window.session_key = None
    session_info.data["Key"] = 11399
    with pytest.raises(ServiceValidationError, match="has no audio URL"):
        manager._latest_capture(local_clip_url)  # noqa: SLF001

    # A path supplied by the active window takes priority over SessionInfo.
    runtime["live_supervisor"].current_window.path = "2026/active/session/"
    assert manager._latest_capture(local_clip_url)["clip_url"] == (  # noqa: SLF001
        "https://livetiming.formula1.com/static/2026/active/session/"
        "TeamRadio/ALO_14_20261031_114347.mp3"
    )

    # Replay provides its own static root even without a live session path.
    runtime["live_supervisor"].current_window.path = ""
    radio.data["latest"]["_static_root"] = (
        "https://livetiming.formula1.com/static/replay/session"
    )
    assert manager._latest_capture(local_clip_url)["clip_url"] == (  # noqa: SLF001
        "https://livetiming.formula1.com/static/replay/session/"
        "TeamRadio/ALO_14_20261031_114347.mp3"
    )


@pytest.mark.asyncio
async def test_live_delay_reference_controller_rejects_formation_reference(
    hass,
) -> None:
    controller = LiveDelayReferenceController(hass, "entry-1")

    with (
        patch.object(
            controller._store,  # noqa: SLF001 - targeted storage load assertion
            "async_load",
            AsyncMock(return_value={"reference": "formation_start"}),
        ),
        patch.object(controller, "_async_commit", AsyncMock()),
    ):
        result = await controller.async_initialize("formation_start")

    assert result == "session_live"
    assert controller.current == "session_live"


@pytest.mark.asyncio
async def test_async_setup_entry_continues_when_fia_documents_fail(
    hass, mock_config_entry
):
    FailingFiaDocumentsCoordinator.last_instance = None

    with ExitStack() as stack:
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.build_user_agent",
                AsyncMock(return_value="ua"),
            )
        )
        stack.enter_context(patch("custom_components.f1_sensor.LiveBus", FakeLiveBus))
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.LiveSessionCoordinator",
                DummyCoordinator,
            )
        )
        stack.enter_context(
            patch(
                "custom_components.f1_sensor.ReplayController",
                FakeReplayController,
            )
        )
        for cm in _coordinator_patches(
            fia_documents_coordinator_cls=FailingFiaDocumentsCoordinator
        ):
            stack.enter_context(cm)
        hass.config_entries.async_forward_entry_setups = AsyncMock(return_value=None)

        result = await async_setup_entry(hass, mock_config_entry)
        sources = mock_config_entry.runtime_data.legacy["card_data_sources"]
        if warmup := sources._task:
            await warmup

    assert result is True
    hass.config_entries.async_forward_entry_setups.assert_awaited_once_with(
        mock_config_entry, PLATFORMS
    )
    assert FailingFiaDocumentsCoordinator.last_instance is not None
    assert FailingFiaDocumentsCoordinator.last_instance.data == {
        "event_key": None,
        "race": None,
        "documents": [],
    }


@pytest.mark.asyncio
async def test_async_unload_entry_cleans_up_runtime_data_on_success(hass) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "sensor_name": "F1",
        },
    )
    entry.add_to_hass(hass)

    closed = []
    unsubscribed = []

    class _Closable:
        async def async_close(self) -> None:
            closed.append("ok")

    def _activity_unsub() -> None:
        unsubscribed.append("ok")

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {
        "activity_filter_unsub": _activity_unsub,
        "live_bus": _Closable(),
    }
    hass.config_entries.async_unload_platforms = AsyncMock(return_value=True)

    result = await async_unload_entry(hass, entry)

    assert result is True
    assert entry.entry_id not in hass.data[DOMAIN]
    assert unsubscribed == ["ok"]
    assert closed == ["ok"]


@pytest.mark.asyncio
async def test_async_unload_entry_keeps_runtime_data_on_failed_platform_unload(
    hass,
) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "sensor_name": "F1",
        },
    )
    entry.add_to_hass(hass)

    closed = []
    unsubscribed = []

    class _Closable:
        async def async_close(self) -> None:
            closed.append("ok")

    def _activity_unsub() -> None:
        unsubscribed.append("ok")

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {
        "activity_filter_unsub": _activity_unsub,
        "live_bus": _Closable(),
    }
    hass.config_entries.async_unload_platforms = AsyncMock(return_value=False)

    result = await async_unload_entry(hass, entry)

    assert result is False
    assert entry.entry_id in hass.data[DOMAIN]
    assert unsubscribed == []
    assert closed == []


@pytest.mark.asyncio
async def test_async_unload_entry_keeps_domain_service_registered(
    hass,
) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "sensor_name": "F1",
        },
    )
    entry.add_to_hass(hass)

    hass.services.async_register(DOMAIN, _RC_LOG_SERVICE, lambda call: None)
    hass.data.setdefault(DOMAIN, {})[_NO_SPOILER_MANAGER_KEY] = object()
    hass.data[DOMAIN][_RC_LOG_SERVICE_MARKER] = True
    hass.data[DOMAIN][entry.entry_id] = {}
    hass.config_entries.async_unload_platforms = AsyncMock(return_value=True)

    result = await async_unload_entry(hass, entry)

    assert result is True
    assert hass.services.has_service(DOMAIN, _RC_LOG_SERVICE)


@pytest.mark.asyncio
async def test_legacy_enabled_sensor_migration_is_lossless_and_idempotent(hass) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=1,
        data={
            "sensor_name": "F1",
            "enabled_sensors": ["next_session", "driver_standings", "retired_key"],
        },
    )
    entry.add_to_hass(hass)

    assert await async_migrate_entry(hass, entry)
    first_data = dict(entry.data)

    assert entry.version == 4
    assert entry.minor_version == 6
    assert entry.unique_id == DOMAIN
    assert "disabled_sensors" not in entry.data
    assert "next_race" not in entry.options["disabled_sensors"]
    assert "driver_standings" not in entry.options["disabled_sensors"]
    assert "team_radio" in entry.options["disabled_sensors"]
    assert "favorite_driver" in entry.options["disabled_sensors"]
    assert entry.data["enabled_sensors"][-1] == "retired_key"

    assert await async_migrate_entry(hass, entry)
    assert dict(entry.data) == first_data


@pytest.mark.asyncio
async def test_async_remove_entry_removes_only_entry_owned_storage(hass) -> None:
    entry = MockConfigEntry(domain=DOMAIN, data={"sensor_name": "F1"})
    remover = AsyncMock()

    with patch(
        "custom_components.f1_sensor.async_remove_entry_storage",
        remover,
    ):
        await async_remove_entry(hass, entry)

    remover.assert_awaited_once_with(hass, entry.entry_id)


@pytest.mark.parametrize(
    ("enabled", "mode"),
    [
        ({"season_results"}, OPERATION_MODE_LIVE),
        (set(), OPERATION_MODE_LIVE),
        ({"last_race_results"}, OPERATION_MODE_DEVELOPMENT),
    ],
)
async def test_gp_summary_observes_only_selected_last_race_sensor(hass, enabled, mode):
    entry = MockConfigEntry(domain=DOMAIN)
    data = {"operation_mode": mode, "last_race_coordinator": DummyCoordinator()}

    with patch(
        "custom_components.f1_sensor.RaceSummaryTracker", autospec=True
    ) as tracker:
        await _async_setup_race_summary(hass, entry, data, enabled)
    tracker.assert_not_called()
    tracker.async_deactivate.assert_awaited_once_with(hass, entry.entry_id)
    assert "race_summary_tracker" not in data


async def test_gp_summary_passively_observes_normal_reads_and_survives_storage_failure(
    hass, caplog
):
    """Normal sensor refreshes alone supply results, including during spoiler protection."""
    entry = MockConfigEntry(domain=DOMAIN, options={"live_delay_seconds": 18})
    entry.add_to_hass(hass)
    spoiler = NoSpoilerModeManager(hass)
    hass.data[DOMAIN] = {_NO_SPOILER_MANAGER_KEY: spoiler}
    results = F1DataCoordinator(
        hass, LAST_RACE_RESULTS_URL, "Results", config_entry=entry
    )
    calendar = F1DataCoordinator(hass, API_URL, "Calendar", config_entry=entry)
    data = {
        "operation_mode": OPERATION_MODE_LIVE,
        "last_race_coordinator": results,
        "race_coordinator": calendar,
    }
    published = {"MRData": {"RaceTable": {"Races": [{"raceName": "Published GP"}]}}}
    schedule = {"MRData": {"RaceTable": {"Races": []}}}
    revised = {"MRData": {"RaceTable": {"Races": [{"raceName": "Revised GP"}]}}}

    with (
        patch(
            "custom_components.f1_sensor.RaceSummaryTracker", autospec=True
        ) as tracker_type,
        patch(
            "custom_components.f1_sensor.fetch_json", new_callable=AsyncMock
        ) as fetch,
    ):
        tracker = tracker_type.return_value
        await _async_setup_race_summary(hass, entry, data, {"last_race_results"})
        assert tracker_type.call_args.kwargs["get_delay"]() == 18
        fetch.assert_not_awaited()
        assert list(results.async_contexts()) == list(calendar.async_contexts()) == []

        fetch.return_value = published
        tracker.async_observe.side_effect = OSError("store unavailable")
        await results.async_refresh()
        assert results.last_update_success and results.data == published
        tracker.async_observe.assert_awaited_once_with(
            None, published, result_fetched_at=None
        )
        assert "Could not process GP podium event" in caplog.text

        tracker.async_observe.side_effect = None
        fetch.return_value = schedule
        await calendar.async_refresh()
        tracker.async_observe.assert_awaited_with(
            schedule, published, result_fetched_at=None
        )

        await spoiler.async_set_active(True)
        assert tracker_type.call_args.kwargs["is_blocked"]()
        fetch.return_value = revised
        await results.async_refresh()
        tracker.async_observe.assert_awaited_with(
            schedule, revised, result_fetched_at=None
        )
        assert results.data == published
        assert fetch.await_count == 3

        await _async_close_runtime_mapping(data)
        assert results.observe_race_summary is None
        assert calendar.observe_race_summary is None
        tracker.async_close.assert_awaited_once()


async def test_gp_summary_rechecks_replay_on_actual_input_changes(hass):
    entry = MockConfigEntry(domain=DOMAIN)
    hass.data[DOMAIN] = {}
    replay = FakeReplayController()
    replay.session_manager = MagicMock()
    data = {
        "operation_mode": OPERATION_MODE_LIVE,
        "last_race_coordinator": DummyCoordinator(),
        "replay_controller": replay,
        "live_delay_controller": MagicMock(),
    }
    with patch(
        "custom_components.f1_sensor.RaceSummaryTracker", autospec=True
    ) as tracker_type:
        await _async_setup_race_summary(hass, entry, data, {"last_race_results"})
        tracker = tracker_type.return_value
        blocked = tracker_type.call_args.kwargs["is_blocked"]
        replay_changed = replay.session_manager.add_listener.call_args.args[0]
        replay.state = ReplayState.LOADING
        replay_changed({})
        assert blocked()
        replay.state = ReplayState.PAUSED
        replay_changed({})
        tracker.context_changed.assert_called_once()
        replay.state = ReplayState.IDLE
        replay_changed({})
        assert not blocked()
        assert tracker.context_changed.call_count == 2

        await _async_close_runtime_mapping(data)
