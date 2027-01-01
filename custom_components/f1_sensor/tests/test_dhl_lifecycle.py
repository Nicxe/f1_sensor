"""Verify startup and shutdown of the shared pit stop archive through HA."""

import asyncio
from functools import partial
import time

from aiohttp import ClientResponseError
from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import ConfigEntryError
from homeassistant.setup import async_setup_component
import pytest

from custom_components.f1_sensor import dhl_archive as archive
from custom_components.f1_sensor.const import DOMAIN, SUPPORTED_SENSOR_KEYS
from custom_components.f1_sensor.history_websocket import HISTORY_PIT_STOPS_WS_TYPE
from custom_components.f1_sensor.tests import test_dhl_archive
from custom_components.f1_sensor.tests.ha_helpers import MockConfigEntry
from custom_components.f1_sensor.tests.test_dhl_archive import API, PAGE, _page, _race
from custom_components.f1_sensor.tests.test_teammate_duels_integration import _setup

source = test_dhl_archive.source


@pytest.fixture
async def dashboard(hass, enable_custom_integrations, hass_ws_client):
    """Use a real HA WebSocket and clean up even on a failed assertion."""
    # Register HTTP views before the test server freezes its router.
    assert await async_setup_component(hass, "websocket_api", {})
    assert await async_setup_component(hass, DOMAIN, {})
    client = await hass_ws_client(hass)
    yield client
    await client.close()
    await archive.async_close_pit_stop_archive(hass)


async def _request(client, entry, mid):
    await client.send_json(
        {
            "id": mid,
            "type": HISTORY_PIT_STOPS_WS_TYPE,
            "entry_id": entry.entry_id,
            "year": 2025,
        }
    )


async def _status(client, mid):
    reply = await asyncio.wait_for(client.receive_json(), 3)
    assert reply["id"] == mid
    assert reply["success"], reply
    return reply["result"]["status"]


@pytest.mark.parametrize(
    ("previous", "fail"),
    [
        ("none", False),
        ("none", True),
        ("unload", False),
        ("unload", True),
        ("keep", True),
    ],
)
async def test_pending_read_during_setup(
    hass,
    aioclient_mock,
    dashboard,
    source,
    monkeypatch,
    previous,
    fail,
):
    """Only a successful setup or a remaining owner may continue the request."""
    first = await _setup(hass, aioclient_mock, False) if previous != "none" else None
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=4,
        minor_version=6,
        data={"sensor_name": "F1", "operation_mode": "live"},
        options={
            "disabled_sensors": sorted(SUPPORTED_SENSOR_KEYS),
            "enable_race_control": False,
            "install_dashboard_cards": False,
        },
    )
    entry.add_to_hass(hass)
    source.replies = [_page(2025, [843]), _race(843, "2.10")]
    started, release = asyncio.Event(), asyncio.Event()
    fetch = archive.fetch_text
    forward = hass.config_entries.async_forward_entry_setups

    async def paused_fetch(*args, **kwargs):
        started.set()
        await release.wait()
        return await fetch(*args, **kwargs)

    async def forward_platforms(current, platforms):
        if first is None:
            await _request(dashboard, current, 1)
            await asyncio.wait_for(started.wait(), 3)
        elif previous == "unload":
            assert await hass.config_entries.async_unload(first.entry_id)
        if fail:
            raise ConfigEntryError("Simulated platform setup failure")
        await forward(current, platforms)

    monkeypatch.setattr(archive, "fetch_text", paused_fetch)
    monkeypatch.setattr(
        hass.config_entries, "async_forward_entry_setups", forward_platforms
    )
    try:
        if first:
            await _request(dashboard, first, 1)
            await asyncio.wait_for(started.wait(), 3)
        if fail:
            assert not await hass.config_entries.async_setup(entry.entry_id)
            assert entry.state is ConfigEntryState.SETUP_ERROR
            assert entry.reason == "Simulated platform setup failure"
        else:
            assert await hass.config_entries.async_setup(entry.entry_id)
            assert entry.state is ConfigEntryState.LOADED
        assert started.is_set()
        assert source.calls == []
        release.set()
        if fail and previous != "keep":
            assert await _status(dashboard, 1) == "unavailable"
            assert source.calls == []
        else:
            assert await _status(dashboard, 1) == "ready"
            assert source.calls == [f"{PAGE}/overview", f"{API}/31?event=843"]
    finally:
        release.set()


@pytest.mark.parametrize("overlap", [False, True])
async def test_retry_after_survives_last_unload(
    hass,
    aioclient_mock,
    dashboard,
    source,
    monkeypatch,
    overlap,
):
    """Readers during and after the final save respect the same Retry-After."""
    source.now = time.time()
    first = await _setup(hass, aioclient_mock, False)
    source.replies = [
        ClientResponseError(None, (), status=429, headers={"Retry-After": "3600"}),
        _page(2025, [843]),
        _race(843, "2.30"),
    ]
    hass.data[archive._KEY] = source.client
    monkeypatch.setattr(
        archive,
        "PitStopArchive",
        partial(archive.PitStopArchive, clock=lambda: source.now),
    )
    # Keep the rate limit in memory until the final write, even on slow CI.
    store = source.client._store
    monkeypatch.setattr(store, "schedule_save", lambda: None)
    saving, release = asyncio.Event(), asyncio.Event()
    close = store.async_close

    async def paused_close():
        saving.set()
        await release.wait()
        await close()

    monkeypatch.setattr(store, "async_close", paused_close)
    await _request(dashboard, first, 1)
    assert await _status(dashboard, 1) == "unavailable"
    assert source.calls == [f"{PAGE}/overview"]
    closing = asyncio.create_task(hass.config_entries.async_unload(first.entry_id))
    try:
        await asyncio.wait_for(saving.wait(), 3)
        if not overlap:
            release.set()
            assert await closing
        second = await _setup(hass, aioclient_mock, False)
        await _request(dashboard, second, 2)
        assert await _status(dashboard, 2) == "unavailable"
        assert source.calls == [f"{PAGE}/overview"]
        release.set()
        assert await closing
        source.now += 3599
        await _request(dashboard, second, 3)
        assert await _status(dashboard, 3) == "unavailable"
        assert source.calls == [f"{PAGE}/overview"]
        source.now += 2
        await _request(dashboard, second, 4)
        assert await _status(dashboard, 4) == "ready"
        assert source.calls == [f"{PAGE}/overview"] * 2 + [f"{API}/31?event=843"]
    finally:
        release.set()
        await closing


async def test_last_write_finishes_before_retry_after_is_persisted(
    hass, source, monkeypatch
):
    """A cancelled coroutine cannot stop a file write already in the executor."""
    # PersistentCache checks expiry against wall time during the final save.
    source.now = time.time()
    hass.data[archive._KEY] = source.client
    store = source.client._store
    save = store._store.async_save
    writing = asyncio.Event()
    release = asyncio.Event()
    writes = []

    async def record_save(data):
        before = "retry" in data
        if not writing.is_set():
            writing.set()
            await release.wait()
        await save(data)
        writes.append(before)

    monkeypatch.setattr(store._store, "async_save", record_save)
    source.replies = [
        _page(2025, [843]),
        _race(843, "2.30"),
        ClientResponseError(None, (), status=429, headers={"Retry-After": "3600"}),
    ]
    assert (await source.client.async_get(2025))["status"] == "ready"
    await asyncio.wait_for(writing.wait(), 3)
    assert (await source.client.async_get(2024))["status"] == "unavailable"
    hass.loop.call_soon(release.set)
    await archive.async_close_pit_stop_archive(hass)
    assert writes == [False, True]


async def test_removal_waits_for_pruning_on_first_read(
    hass, source, monkeypatch, hass_storage
):
    """A load-time prune must not recreate a removed archive."""
    hass.data[archive._KEY] = source.client
    store = source.client._store._store
    await store.async_save(
        {"expired": {"saved_at": time.time() - 60, "ttl_seconds": 1, "data": {}}}
    )
    started, release, finished = asyncio.Event(), asyncio.Event(), asyncio.Event()
    save = store.async_save

    async def hold_write(data):
        started.set()
        await release.wait()
        await save(data)
        finished.set()

    monkeypatch.setattr(store, "async_save", hold_write)
    request = asyncio.create_task(archive.async_pit_stop_statistics(hass, 2025))
    try:
        await asyncio.wait_for(started.wait(), 3)
        hass.loop.call_soon(release.set)
        await archive.async_remove_pit_stop_archive(hass)
        assert finished.is_set()
        assert store.key not in hass_storage
        assert (await request)["status"] == "unavailable"
        assert source.calls == []
    finally:
        release.set()
        await request
