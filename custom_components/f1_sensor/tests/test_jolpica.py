from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime
import json
import time
from unittest.mock import AsyncMock, patch

from aiohttp import ClientConnectionError, ClientResponseError
from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import ConfigEntryNotReady
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.f1_sensor import F1DataCoordinator, F1SprintResultsCoordinator
from custom_components.f1_sensor.const import DOMAIN, SPRINT_RESULTS_URL
from custom_components.f1_sensor.jolpica import (
    JOLPICA_CLIENT_KEY,
    JolpicaClient,
    JolpicaConfigurationError,
    JolpicaHTTPError,
    JolpicaInvalidRequestError,
    JolpicaRateLimitError,
    JolpicaRouteNotFoundError,
    JolpicaTemporaryError,
)

_URL = "https://api.jolpi.ca/ergast/f1/current.json"
_USER_AGENT = "HomeAssistantF1Sensor/1.0.0 HomeAssistant/2026.7.0"
_CLIENTS_KEY = "_f1_sensor_test_jolpica_clients"


class _Response:
    def __init__(
        self,
        status: int = 200,
        *,
        payload: object | None = None,
        headers: dict[str, str] | None = None,
        gate: asyncio.Event | None = None,
    ) -> None:
        self.status = status
        self.headers = headers or {}
        self._payload = payload if payload is not None else {"MRData": {}}
        self._gate = gate

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback) -> None:
        return None

    def raise_for_status(self) -> None:
        if self.status >= 400:
            raise ClientResponseError(
                None,
                (),
                status=self.status,
                message=f"HTTP {self.status}",
                headers=self.headers,
            )

    async def text(self) -> str:
        if self._gate is not None:
            await self._gate.wait()
        return json.dumps(self._payload)


class _Session:
    def __init__(
        self,
        responses: list[_Response] | None = None,
        *,
        error: Exception | None = None,
    ) -> None:
        self.responses = list(responses or [_Response()])
        self.error = error
        self.calls: list[dict[str, object]] = []

    def get(self, url, *, params=None, headers=None, allow_redirects=True):
        self.calls.append(
            {
                "url": url,
                "params": params,
                "headers": headers,
                "allow_redirects": allow_redirects,
            }
        )
        if self.error is not None:
            raise self.error
        if not self.responses:
            raise AssertionError("Unexpected request")
        return self.responses.pop(0)


async def _client(hass, session: _Session, **kwargs) -> JolpicaClient:
    client = JolpicaClient(hass, session, _USER_AGENT, **kwargs)
    hass.data.setdefault(_CLIENTS_KEY, []).append(client)
    with patch.object(client._store, "async_load", AsyncMock(return_value=None)):
        await client.async_initialize()
    return client


@pytest.fixture(autouse=True)
async def close_jolpica_clients(hass) -> None:
    """Close clients created by a test and cancel their delayed saves."""
    yield
    for client in reversed(hass.data.pop(_CLIENTS_KEY, [])):
        with patch.object(client._store, "async_save", AsyncMock()):
            await client.async_close()


async def test_requires_canonical_user_agent(hass) -> None:
    client = JolpicaClient(hass, _Session(), "Python/3")
    with (
        patch.object(client._store, "async_load", AsyncMock(return_value=None)),
        pytest.raises(JolpicaConfigurationError),
    ):
        await client.async_initialize()


@pytest.mark.parametrize("slow_response", [True, False])
async def test_first_refresh_jolpica_budget_and_recovery(hass, slow_response) -> None:
    """Allow a slow valid response and recover after a transport timeout."""
    payload = {
        "MRData": {
            "total": "0",
            "limit": "100",
            "offset": "0",
            "RaceTable": {"season": "2026", "Races": []},
        }
    }
    gate = asyncio.Event()
    session = _Session(
        [_Response(payload=payload, gate=gate)],
        error=None if slow_response else TimeoutError(),
    )
    client = await _client(hass, session)
    hass.data.setdefault(DOMAIN, {})[JOLPICA_CLIENT_KEY] = client
    entry = MockConfigEntry(domain=DOMAIN)
    entry.add_to_hass(hass)
    entry.mock_state(hass, ConfigEntryState.SETUP_IN_PROGRESS)
    coordinator = F1DataCoordinator(
        hass,
        _URL,
        "Race calendar",
        session=session,
        config_entry=entry,
        cache={},
        inflight={},
        persist_map={},
    )
    release = hass.loop.call_later(11, gate.set) if slow_response else None
    try:
        if not slow_response:
            with pytest.raises(ConfigEntryNotReady, match="Jolpica request timed out"):
                await coordinator.async_config_entry_first_refresh()
            assert coordinator.last_update_success is False
            session.error = None
            gate.set()
        await coordinator.async_config_entry_first_refresh()
        assert coordinator.last_update_success is True
        assert coordinator.data == payload
        assert len(session.calls) == (1 if slow_response else 2)
    finally:
        if release is not None:
            release.cancel()
        await coordinator.async_shutdown()


@pytest.mark.parametrize("within_budget", [True, False])
async def test_sprint_pagination_honors_shared_jolpica_budget(
    hass, within_budget
) -> None:
    """Accept a page between the old 15 s cutoff and the transport's 30 s limit."""
    race = {
        "season": "2026",
        "round": "1",
        "SprintResults": [{"position": "1", "Driver": {"driverId": "test"}}],
    }

    def payload(limit: int) -> dict:
        return {
            "MRData": {
                "total": "1",
                "limit": str(limit),
                "offset": "0",
                "RaceTable": {"season": "2026", "Races": [race]},
            }
        }

    gate = asyncio.Event()
    session = _Session(
        [_Response(payload=payload(1)), _Response(payload=payload(100), gate=gate)]
    )
    hass.data.setdefault(DOMAIN, {})[JOLPICA_CLIENT_KEY] = await _client(hass, session)
    entry = MockConfigEntry(domain=DOMAIN)
    entry.add_to_hass(hass)
    entry.mock_state(hass, ConfigEntryState.SETUP_IN_PROGRESS)
    coordinator = F1SprintResultsCoordinator(
        hass,
        SPRINT_RESULTS_URL,
        "Sprint results",
        session=session,
        config_entry=entry,
        cache={},
        inflight={},
        persist_map={},
    )
    timeout = asyncio.timeout
    # Scale the real deadlines so the regression test takes less than a second.
    release = hass.loop.call_later(0.2, gate.set) if within_budget else None
    try:
        with patch.object(
            asyncio, "timeout", side_effect=lambda delay: timeout(delay / 100)
        ):
            if within_budget:
                await coordinator.async_config_entry_first_refresh()
                assert coordinator.data["MRData"]["RaceTable"]["Races"] == [race]
            else:
                with pytest.raises(
                    ConfigEntryNotReady, match="Jolpica request timed out"
                ):
                    await coordinator.async_config_entry_first_refresh()
                assert coordinator.data is None
        assert len(session.calls) == 2
    finally:
        if release is not None:
            release.cancel()
        await coordinator.async_shutdown()


@pytest.mark.parametrize(
    ("url", "params"),
    [
        ("http://api.jolpi.ca/ergast/f1/current.json", None),
        ("https://www.api.jolpi.ca/ergast/f1/current.json", None),
        ("https://api.jolpi.ca:443/ergast/f1/current.json", None),
        (_URL, {"limit": 101}),
        (_URL, {"limit": 0}),
        (f"{_URL}?limit=200", None),
    ],
)
async def test_rejects_noncanonical_or_excessive_requests(
    hass, url: str, params: dict[str, int] | None
) -> None:
    session = _Session()
    client = await _client(hass, session)

    with pytest.raises(JolpicaInvalidRequestError):
        await client.async_get_json(url, params=params)

    assert session.calls == []


async def test_identical_concurrent_requests_are_coalesced_and_shielded(hass) -> None:
    gate = asyncio.Event()
    session = _Session([_Response(gate=gate)])
    client = await _client(hass, session)

    first = asyncio.create_task(
        client.async_get_json(_URL, params={"limit": 1, "offset": 0})
    )
    second = asyncio.create_task(
        client.async_get_json(_URL, params={"offset": 0, "limit": 1})
    )
    await asyncio.sleep(0)
    first.cancel()
    with pytest.raises(asyncio.CancelledError):
        await first

    gate.set()
    assert await second == {"MRData": {}}
    assert len(session.calls) == 1
    assert session.calls[0]["headers"] == {"User-Agent": _USER_AGENT}
    assert session.calls[0]["allow_redirects"] is False


async def test_five_concurrent_requests_respect_second_limit(hass) -> None:
    session = _Session([_Response() for _ in range(5)])
    client = await _client(hass, session)

    with patch("custom_components.f1_sensor.jolpica._SECOND_WINDOW", 0.01):
        await asyncio.gather(
            *(
                client.async_get_json(
                    _URL,
                    params={"limit": 1, "offset": offset},
                )
                for offset in range(5)
            )
        )

    assert len(session.calls) == 5
    assert all(call["headers"] == {"User-Agent": _USER_AGENT} for call in session.calls)
    assert client.diagnostics()["requests_last_hour"] == 5


async def test_451st_hourly_attempt_is_blocked_without_network(hass) -> None:
    session = _Session()
    client = await _client(hass, session, max_queue_wait=0.001)
    client._hour_requests.extend([time.time()] * 450)

    with pytest.raises(JolpicaRateLimitError) as raised:
        await client.async_get_json(_URL, params={"limit": 1})

    assert raised.value.source == "local"
    assert session.calls == []
    assert client.diagnostics()["blocked_requests"] == 1


async def test_diagnostics_count_entry_cache_without_exposing_keys(hass) -> None:
    client = await _client(hass, _Session())
    hass.data.setdefault("f1_sensor", {})["entry"] = {
        "http_cache": {"private-request-a": object(), "private-request-b": object()}
    }

    diagnostics = client.diagnostics()

    assert diagnostics["cache_entries"] == 2
    assert "private-request-a" not in str(diagnostics)


async def test_numeric_retry_after_retries_once(hass) -> None:
    session = _Session(
        [
            _Response(429, headers={"Retry-After": "0"}),
            _Response(payload={"ok": True}),
        ]
    )
    client = await _client(hass, session)

    assert await client.async_get_json(_URL, params={"limit": 1}) == {"ok": True}
    assert len(session.calls) == 2
    assert client.diagnostics()["requests_last_hour"] == 2
    assert client.diagnostics()["latest_429"] is not None


async def test_second_429_is_not_retried(hass) -> None:
    session = _Session(
        [
            _Response(429, headers={"Retry-After": "0"}),
            _Response(429, headers={"Retry-After": "0"}),
        ]
    )
    client = await _client(hass, session)

    with pytest.raises(JolpicaRateLimitError) as raised:
        await client.async_get_json(_URL, params={"limit": 1})

    assert raised.value.source == "server"
    assert len(session.calls) == 2


async def test_rate_limit_retry_can_be_disabled_for_diagnostic_request(
    hass,
) -> None:
    session = _Session(
        [
            _Response(429, headers={"Retry-After": "0"}),
            _Response(payload={"would": "hide the rate limit"}),
        ]
    )
    client = await _client(hass, session)

    with pytest.raises(JolpicaRateLimitError):
        await client.async_get_json(
            _URL,
            params={"limit": 1},
            retry_on_rate_limit=False,
        )

    assert len(session.calls) == 1


def test_retry_after_supports_http_date_and_missing_backoff() -> None:
    now = datetime.now(tz=UTC).replace(microsecond=0)
    future = now + timedelta(seconds=8)
    delay = JolpicaClient._parse_retry_after(
        format_datetime(future, usegmt=True), now=now.timestamp()
    )
    assert delay == 8
    assert JolpicaClient._parse_retry_after(None, now=now.timestamp()) is None


async def test_missing_retry_after_backoff_is_shared_and_capped(hass) -> None:
    client = await _client(hass, _Session())

    delays = []
    for _ in range(8):
        client._cooldown_until = 0
        delays.append(client._record_server_limit(None))

    assert delays == [1, 2, 4, 8, 16, 32, 60, 60]
    with patch.object(client._store, "async_save", AsyncMock()):
        await client.async_close()


async def test_missing_retry_after_uses_backoff_without_retry_past_budget(
    hass,
) -> None:
    session = _Session([_Response(429)])
    client = await _client(hass, session)

    with pytest.raises(JolpicaRateLimitError) as raised:
        await client.async_get_json(_URL, params={"limit": 1}, timeout=0.01)

    assert raised.value.retry_after == 1
    assert len(session.calls) == 1


@pytest.mark.parametrize(
    ("status", "exception_type"),
    [
        (302, JolpicaHTTPError),
        (404, JolpicaRouteNotFoundError),
        (400, JolpicaHTTPError),
        (500, JolpicaHTTPError),
    ],
)
async def test_http_errors_are_not_retried(
    hass, status: int, exception_type: type[Exception]
) -> None:
    session = _Session([_Response(status)])
    client = await _client(hass, session)

    with pytest.raises(exception_type):
        await client.async_get_json(_URL, params={"limit": 1})

    assert len(session.calls) == 1


@pytest.mark.parametrize(
    ("status", "route", "location", "destination"),
    [
        (
            301,
            "schedules/2026/",
            "/f1/v1/schedules/2026.json",
            "/f1/v1/schedules/2026.json",
        ),
        (
            302,
            "results/round_test/SQ/",
            "https://api.jolpi.ca/f1/v1/results/round_test/SQ/",
            "/f1/v1/results/round_test/SQ/",
        ),
    ],
)
async def test_archive_redirect_shares_request_budget(
    hass, status, route, location, destination
) -> None:
    origin = "https://api.jolpi.ca"
    source = f"{origin}/f1/alpha/{route}"
    payload = {"data": {"verified": True}}
    session = _Session(
        [_Response(status, headers={"Location": location}), _Response(payload=payload)]
    )
    client = await _client(hass, session)

    assert await client.async_get_json(source) == payload
    assert [item["url"] for item in session.calls] == [source, origin + destination]
    assert all(item["allow_redirects"] is False for item in session.calls)
    assert len(client._hour_requests) == 2


@pytest.mark.parametrize(
    "location",
    [
        "https://elsewhere.invalid/f1/v1/schedules/2026.json",
        "http://api.jolpi.ca/f1/v1/schedules/2026.json",
        "/f1/v1/schedules/2027.json",
        "/f1/alpha/schedules/2026/",
        "/f1/v1/schedules/2026.json?other=1",
        "",
    ],
)
async def test_archive_redirect_rejects_nonmatching_destinations(hass, location):
    session = _Session([_Response(302, headers={"Location": location})])
    client = await _client(hass, session)

    with pytest.raises(JolpicaHTTPError):
        await client.async_get_json("https://api.jolpi.ca/f1/alpha/schedules/2026/")

    assert len(session.calls) == 1


async def test_archive_redirect_stops_after_one_hop(hass):
    url = "https://api.jolpi.ca/f1/alpha/results/round_test/FP1/"
    session = _Session(
        [
            _Response(301, headers={"Location": "/f1/v1/results/round_test/FP1/"}),
            _Response(302, headers={"Location": "/f1/v1/results/round_test/FP1.json"}),
        ]
    )
    client = await _client(hass, session)

    with pytest.raises(JolpicaHTTPError):
        await client.async_get_json(url)

    assert len(session.calls) == 2


async def test_network_errors_are_not_retried(hass) -> None:
    session = _Session(error=ClientConnectionError("offline"))
    client = await _client(hass, session)

    with pytest.raises(JolpicaTemporaryError):
        await client.async_get_json(_URL, params={"limit": 1})

    assert len(session.calls) == 1


async def test_persisted_budget_and_cooldown_survive_reload(hass) -> None:
    now = time.time()
    stored = {
        "request_timestamps": [now - 30, now - 10],
        "cooldown_until": now + 30,
        "backoff_step": 3,
        "latest_429": now - 1,
    }
    client = JolpicaClient(hass, _Session(), _USER_AGENT)
    with patch.object(client._store, "async_load", AsyncMock(return_value=stored)):
        await client.async_initialize()

    diagnostics = client.diagnostics()
    assert diagnostics["requests_last_hour"] == 2
    assert diagnostics["cooldown_remaining_seconds"] > 0
    assert diagnostics["latest_429"] is not None

    save = AsyncMock()
    with patch.object(client._store, "async_save", save):
        await client.async_close()
    payload = save.await_args.args[0]
    assert len(payload["request_timestamps"]) == 2
    assert payload["cooldown_until"] == stored["cooldown_until"]


async def test_close_cancels_inflight_request_and_flushes_once(hass) -> None:
    gate = asyncio.Event()
    client = await _client(hass, _Session([_Response(gate=gate)]))
    request = asyncio.create_task(client.async_get_json(_URL, params={"limit": 1}))
    await asyncio.sleep(0)

    save = AsyncMock()
    with patch.object(client._store, "async_save", save):
        await client.async_close()

    with pytest.raises(asyncio.CancelledError):
        await request
    save.assert_awaited_once()


async def test_invalid_persisted_values_json_lifecycle_and_timeout_matrix(hass) -> None:
    stored = {
        "request_timestamps": ["bad", time.time()],
        "cooldown_until": "bad",
        "backoff_step": "bad",
        "latest_429": "bad",
    }
    client = JolpicaClient(hass, _Session(), _USER_AGENT)
    with patch.object(client._store, "async_load", AsyncMock(return_value=stored)):
        await client.async_initialize()
    assert client.diagnostics()["requests_last_hour"] == 1

    class InvalidJsonResponse(_Response):
        async def text(self) -> str:
            return "{"

    client._session = _Session([InvalidJsonResponse()])
    with pytest.raises(Exception, match="invalid JSON"):
        await client.async_get_json(_URL, params={"limit": 1})

    with pytest.raises(JolpicaInvalidRequestError, match="positive"):
        await client.async_get_json(_URL, timeout=0)
    assert JolpicaClient._parse_retry_after("bad", now=time.time()) is None
    assert JolpicaClient._parse_retry_after("-1", now=time.time()) == 0.0

    await client.async_close()
    with pytest.raises(JolpicaConfigurationError, match="closed"):
        await client.async_get_json(_URL)

    uninitialized = JolpicaClient(hass, _Session(), _USER_AGENT)
    with pytest.raises(JolpicaConfigurationError, match="initialized"):
        await uninitialized.async_get_json(_URL)


async def test_jolpica_limiter_recovery_and_save_failure_are_safe(hass) -> None:
    client = await _client(hass, _Session([_Response()]))
    client._limit_problem_active = True
    client._cooldown_until = 0
    assert await client.async_get_json(_URL, params={"limit": 1}) == {"MRData": {}}
    assert client._limit_problem_active is False
    with patch.object(
        client._store, "async_save", AsyncMock(side_effect=RuntimeError("store"))
    ):
        await client.async_close()
