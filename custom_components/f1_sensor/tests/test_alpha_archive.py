"""Jolpica alpha session identity, request budgets and restart behavior."""

from __future__ import annotations

import asyncio
from datetime import UTC, date, datetime, timedelta
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, call

import pytest

from custom_components.f1_sensor import alpha_archive as alpha
from custom_components.f1_sensor.const import DOMAIN
from custom_components.f1_sensor.jolpica import (
    JOLPICA_CLIENT_KEY,
    JolpicaRateLimitError,
    JolpicaRouteNotFoundError,
    JolpicaTemporaryError,
)

BASE_URL = "https://api.jolpi.ca/f1/alpha"
ROUND_ID = "round_JqmngOvt"
DAY = date(2026, 3, 13)
SEASON = 2026
ROUND = 2
SESSION_KEY = "jolpica:2026:2:practice:Practice 1"


def _envelope(data):
    return {"metadata": {"timestamp": "2026-03-16T00:00:00Z"}, "data": data}


def _session(code, *, day=DAY, cancelled=False, round_id=ROUND_ID):
    types = ("SQ1", "SQ2", "SQ3") if code == "SQ" else (code,)
    return {
        "code": code,
        "local_timestamp": f"{day}T11:30:00",
        "sessions": [
            {"type": stage, "id": f"session_{stage}", "is_cancelled": cancelled}
            for stage in types
        ],
        "results_url": f"{BASE_URL}/results/{round_id}/{code}/",
    }


def _schedule(*sessions, round_id=ROUND_ID):
    return _envelope(
        {
            "year": SEASON,
            "events": [
                {
                    "round": {"id": round_id, "number": ROUND, "is_cancelled": False},
                    "schedule": list(sessions),
                },
                {
                    "round": {"id": "round_unlisted", "is_cancelled": True},
                    "schedule": [],
                },
            ],
        }
    )


def _row(*, position=1, **overrides):
    return {
        "driver": {
            "id": "driver_reserve",
            "given_name": "Test",
            "family_name": "Driver",
        },
        "team": {"id": "team_historical", "name": "Historical Team"},
        "car_number": 102,
        "position": position,
        "position_text": "1",
        "time": "1:35.000",
        "laps": 0,
        "is_classified": True,
        **overrides,
    }


def _result(*rows, code="FP1", round_id=ROUND_ID, **overrides):
    return _envelope(
        {
            **_session(code, round_id=round_id),
            "round": {"id": round_id, "number": ROUND, "is_cancelled": False},
            "season": {"year": SEASON},
            "results": list(rows),
            **overrides,
        }
    )


async def _get(archive, *, code="FP1", round_id=None, session_date=DAY):
    kind = "sprint_qualifying" if code == "SQ" else "practice"
    key = f"jolpica:{SEASON}:{ROUND}:{kind}:" + (
        "Sprint Qualifying" if code == "SQ" else f"Practice {code[-1]}"
    )
    return await archive.async_get_results(
        year=SEASON,
        round_number=ROUND,
        session_key=key,
        session_type=kind,
        code=code,
        round_id=round_id,
        session_date=session_date,
    )


@pytest.fixture
def provider(hass):
    get_json = AsyncMock()
    hass.data.setdefault(DOMAIN, {})[JOLPICA_CLIENT_KEY] = SimpleNamespace(
        async_get_json=get_json
    )
    return get_json


@pytest.fixture
def clock():
    return SimpleNamespace(value=datetime(2026, 3, 16, tzinfo=UTC).timestamp())


async def test_archive_is_lazy_and_shares_cache_and_normalized_rows(hass, provider):
    assert alpha.alpha_archive_diagnostics(hass) is None
    archive = await alpha.async_get_alpha_archive(hass)
    assert await alpha.async_get_alpha_archive(hass) is archive
    provider.assert_not_awaited()
    provider.side_effect = [
        _schedule(_session("FP1"), _session("SQ")),
        _result(
            _row(),
            _row(
                position=None,
                driver={"id": "driver_second"},
                position_text="NC",
                time=None,
                status="DISQUALIFIED",
                is_classified=False,
            ),
        ),
        _result(
            _row(
                time="1:36.200",
                laps=None,
                components={
                    "SQ1": {"key": "SQ1", "time": "1:36.000"},
                    "SQ2": {"key": "SQ2"},
                    "SQ3": {"key": "SQ3", "time": "1:36.200"},
                },
            ),
            code="SQ",
        ),
    ]
    practice = await _get(archive)
    sprint_qualifying = await _get(archive, code="SQ")
    assert practice == await _get(archive, round_id=ROUND_ID)
    assert practice["session_key"] == SESSION_KEY
    assert practice["session_type"] == "practice"
    assert practice["coverage"] == {
        "source": "jolpica_alpha",
        "provider": "jolpica",
        "results": "available",
        "stale": False,
    }
    assert practice["retry_at"] is None
    assert practice["results"][0]["driver_id"] == "jolpica-alpha:driver_reserve"
    assert practice["results"][0]["driver_number"] == 102
    assert practice["results"][0]["constructor_id"] == "jolpica-alpha:team_historical"
    assert practice["results"][0]["fastest_lap_time"] == "1:35.000"
    assert practice["results"][0]["laps"] == 0
    assert practice["results"][1]["position"] is None
    assert practice["results"][1]["position_text"] == "NC"
    assert practice["results"][1]["status_detail"] == "DISQUALIFIED"
    assert practice["results"][1]["fastest_lap_time"] is None
    assert sprint_qualifying["results"][0]["q1"] == "1:36.000"
    assert sprint_qualifying["results"][0]["q2"] is None
    assert sprint_qualifying["results"][0]["q3"] == "1:36.200"
    assert sprint_qualifying["results"][0]["laps"] is None
    assert provider.await_args_list == [
        call(f"{BASE_URL}/schedules/{SEASON}/", retry_on_rate_limit=False),
        call(f"{BASE_URL}/results/{ROUND_ID}/FP1/", retry_on_rate_limit=False),
        call(f"{BASE_URL}/results/{ROUND_ID}/SQ/", retry_on_rate_limit=False),
    ]
    assert alpha.alpha_archive_diagnostics(hass)["result_cache_hits"] == 1


async def test_empty_pass_remains_distinct_and_can_gain_rows(hass, provider, clock):
    archive = alpha.AlphaArchive(hass, clock=lambda: clock.value)
    provider.side_effect = [_result(), _result(_row())]
    empty = await _get(archive, round_id=ROUND_ID)
    assert empty["coverage"]["results"] == "no_data"
    assert empty["coverage"]["reason"] == "no_published_results"
    assert empty["fetched_at"] == datetime.fromtimestamp(clock.value, UTC).isoformat()
    assert (
        empty["retry_at"]
        == (datetime.fromtimestamp(clock.value, UTC) + timedelta(hours=6)).isoformat()
    )
    assert await _get(archive, round_id=ROUND_ID) == empty
    assert provider.await_count == 1
    clock.value += 6 * 3600
    assert (await _get(archive, round_id=ROUND_ID))["coverage"][
        "results"
    ] == "available"
    assert provider.await_count == 2


@pytest.mark.parametrize("second", ["empty", "rate_limit", "invalid", "route_missing"])
async def test_failed_or_empty_revalidation_keeps_last_matching_result(
    hass, provider, clock, second
):
    archive = alpha.AlphaArchive(hass, clock=lambda: clock.value)
    outcome = {
        "empty": _result(),
        "rate_limit": JolpicaRateLimitError(
            "rate limited", retry_after=600, source="server"
        ),
        "invalid": _result(_row(), local_timestamp="2026-03-14T01:00:00"),
        "route_missing": JolpicaRouteNotFoundError("route unavailable"),
    }[second]
    provider.side_effect = [_result(_row()), outcome]
    first = await _get(archive, round_id=ROUND_ID)
    clock.value += 6 * 3600
    stale = await _get(archive, round_id=ROUND_ID)
    assert stale["results"] == first["results"]
    assert stale["fetched_at"] == first["fetched_at"]
    assert stale["coverage"]["results"] == "available"
    assert stale["coverage"]["stale"] is True
    delay = {"empty": 6 * 3600, "rate_limit": 600}.get(second, 300)
    assert (
        stale["retry_at"]
        == datetime.fromtimestamp(clock.value + delay, UTC).isoformat()
    )
    assert await _get(archive, round_id=ROUND_ID) == stale
    assert provider.await_count == 2
    assert all(
        item.kwargs == {"retry_on_rate_limit": False}
        for item in provider.await_args_list
    )


async def test_expired_schedule_error_preserves_result_after_cold_mapping(
    hass, provider, clock
):
    clock.value = datetime(2026, 12, 11, tzinfo=UTC).timestamp()
    archive = alpha.AlphaArchive(hass, clock=lambda: clock.value)
    provider.side_effect = [
        _schedule(_session("FP1")),
        _result(_row()),
        JolpicaTemporaryError("timeout"),
    ]
    first = await _get(archive)
    clock.value += 30 * 24 * 3600
    stale = await _get(archive)
    assert stale["coverage"]["stale"] is True
    assert stale["results"] == first["results"]
    assert stale["fetched_at"] == first["fetched_at"]
    assert provider.await_count == 3


@pytest.mark.parametrize("suffix", ["/", ".json"])
async def test_cold_archive_accepts_v1_result_links(hass, provider, clock, suffix):
    archive = alpha.AlphaArchive(hass, clock=lambda: clock.value)
    scheduled = _session("FP1")
    scheduled["results_url"] = (
        f"https://api.jolpi.ca/f1/v1/results/{ROUND_ID}/FP1{suffix}"
    )
    provider.side_effect = [_schedule(scheduled), _result(_row())]

    result = await _get(archive)

    assert result["coverage"]["results"] == "available"
    assert provider.await_args_list == [
        call(f"{BASE_URL}/schedules/{SEASON}/", retry_on_rate_limit=False),
        call(f"{BASE_URL}/results/{ROUND_ID}/FP1/", retry_on_rate_limit=False),
    ]


@pytest.mark.parametrize(
    "case", ["wrong_date", "hostile_url", "wrong_result", "cancelled"]
)
async def test_bad_schedule_identity_never_requests_result(hass, provider, clock, case):
    archive = alpha.AlphaArchive(hass, clock=lambda: clock.value)
    scheduled = _session("FP1", cancelled=case == "cancelled")
    if case == "wrong_date":
        scheduled["local_timestamp"] = "2026-03-12T11:30:00"
    if case == "hostile_url":
        scheduled["results_url"] = "https://example.invalid/results/FP1/"
    if case == "wrong_result":
        scheduled["results_url"] = (
            f"https://api.jolpi.ca/f1/v1/results/{ROUND_ID}/FP2.json"
        )
    provider.return_value = _schedule(scheduled)
    result = await _get(archive)
    assert result["results"] == []
    if case in {"hostile_url", "wrong_result"}:
        assert result["coverage"]["results"] == "provider_unavailable"
    else:
        assert result["coverage"]["results"] == "not_available"
    assert provider.await_args_list == [
        call(f"{BASE_URL}/schedules/{SEASON}/", retry_on_rate_limit=False)
    ]


@pytest.mark.parametrize("mismatch", ["year", "number", "id", "code", "part", "rows"])
async def test_result_must_match_exact_selection(hass, provider, clock, mismatch):
    archive = alpha.AlphaArchive(hass, clock=lambda: clock.value)
    payload = _result(_row())
    data = payload["data"]
    if mismatch == "year":
        data["season"]["year"] += 1
    elif mismatch == "number":
        data["round"]["number"] += 1
    elif mismatch == "id":
        data["round"]["id"] = "round_unknown"
    elif mismatch == "code":
        data["code"] = "FP2"
    elif mismatch == "part":
        data["sessions"][0]["type"] = "FP2"
    elif mismatch == "rows":
        data["results"][0]["driver"].pop("id")
    provider.return_value = payload
    result = await _get(archive, round_id=ROUND_ID)
    assert result["results"] == []
    assert result["coverage"]["results"] == "provider_unavailable"
    assert result["coverage"]["reason"] == "invalid_provider_response"
    assert provider.await_count == 1


async def test_cancelled_consumer_keeps_shared_lookup_and_checks_second_identity(
    hass, provider, clock
):
    archive = alpha.AlphaArchive(hass, clock=lambda: clock.value)
    started = asyncio.Event()
    release = asyncio.Event()

    async def get_json(*args, **kwargs):
        started.set()
        await release.wait()
        return _result(_row())

    provider.side_effect = get_json
    first = asyncio.create_task(_get(archive, round_id=ROUND_ID))
    await started.wait()
    matching = asyncio.create_task(_get(archive, round_id=ROUND_ID))
    conflicting = asyncio.create_task(_get(archive, round_id="round_other"))
    async with asyncio.timeout(1):
        while archive.diagnostics()["coalesced"] != 2:
            await asyncio.sleep(0)
    first.cancel()
    with pytest.raises(asyncio.CancelledError):
        await first
    release.set()
    matching_result, conflicting_result = await asyncio.gather(matching, conflicting)
    assert matching_result["results"]
    assert conflicting_result["coverage"]["reason"] == "invalid_provider_response"
    assert conflicting_result["results"] == []
    assert provider.await_count == 1


async def test_remap_stale_route_and_coalesce_callers_with_stale_hints(
    hass, provider, clock
):
    archive = alpha.AlphaArchive(hass, clock=lambda: clock.value)
    new_round_id = "round_replacement"
    schedule_url = f"{BASE_URL}/schedules/{SEASON}/"
    old_result_url = f"{BASE_URL}/results/{ROUND_ID}/FP1/"
    new_result_url = f"{BASE_URL}/results/{new_round_id}/FP1/"
    provider.side_effect = [
        _schedule(_session("FP1")),
        JolpicaRouteNotFoundError("old route is gone"),
    ]
    assert (await _get(archive))["coverage"]["results"] == "provider_unavailable"
    clock.value += 300
    rewriting = asyncio.Event()
    release = asyncio.Event()

    async def lookup(url, **kwargs):
        if url == schedule_url:
            rewriting.set()
            await release.wait()
            return _schedule(
                _session("FP1", round_id=new_round_id), round_id=new_round_id
            )
        assert url == new_result_url
        return _result(_row(), round_id=new_round_id)

    provider.side_effect = lookup
    pending = asyncio.create_task(_get(archive, round_id=ROUND_ID))
    await rewriting.wait()
    concurrent = asyncio.create_task(_get(archive, round_id="round_otherstale"))
    async with asyncio.timeout(1):
        while archive.diagnostics()["coalesced"] != 1:
            await asyncio.sleep(0)
    release.set()
    resolved, shared = await asyncio.gather(pending, concurrent)
    assert resolved == shared == await _get(archive, round_id=ROUND_ID)
    assert resolved["coverage"]["results"] == "available"
    assert [attempt.args[0] for attempt in provider.await_args_list] == [
        schedule_url,
        old_result_url,
        schedule_url,
        new_result_url,
    ]


async def test_long_lived_404_revalidates_unchanged_schedule_only_once(
    hass, provider, clock
):
    archive = alpha.AlphaArchive(hass, clock=lambda: clock.value)
    schedule = _schedule(_session("FP1"))
    missing = JolpicaRouteNotFoundError("classified results route missing")
    provider.side_effect = [schedule, missing, schedule, missing, missing]
    for attempt in range(3):
        result = await _get(archive)
        assert result["coverage"]["results"] == "provider_unavailable"
        assert result["results"] == []
        assert provider.await_count == (2, 4, 5)[attempt]
        clock.value += 300
    assert archive.diagnostics()["schedule_lookups"] == 2
    assert archive.diagnostics()["result_lookups"] == 3


async def test_mapping_revalidation_respects_provider_error_cooldown(
    hass, provider, clock
):
    archive = alpha.AlphaArchive(hass, clock=lambda: clock.value)
    schedule = _schedule(_session("FP1"), _session("SQ"))
    provider.side_effect = [
        schedule,
        JolpicaRouteNotFoundError("missing"),
        JolpicaRateLimitError("limited", retry_after=600, source="server"),
        schedule,
        _result(_row()),
    ]
    await _get(archive)
    clock.value += 300
    throttled = await _get(archive)
    assert throttled["coverage"]["reason"] == "rate_limited"
    assert provider.await_count == 3
    clock.value += 300
    assert await _get(archive) == throttled
    assert (await _get(archive, code="SQ"))["coverage"]["reason"] == "rate_limited"
    assert provider.await_count == 3
    clock.value += 300
    assert (await _get(archive))["coverage"]["results"] == "available"
    assert provider.await_count == 5


async def test_direct_result_needs_exact_pass_date_when_schedule_is_uncached(
    hass, provider, clock
):
    archive = alpha.AlphaArchive(hass, clock=lambda: clock.value)
    undated = _result(_row(), local_timestamp=None)
    provider.side_effect = [undated, _schedule(_session("FP1")), undated]
    direct = await _get(archive, round_id=ROUND_ID)
    assert direct["coverage"]["reason"] == "invalid_provider_response"
    assert direct["results"] == []
    assert provider.await_count == 1
    clock.value += 300
    verified = await _get(archive, round_id=ROUND_ID)
    assert verified["coverage"]["results"] == "available"
    assert verified["results"]
    assert provider.await_count == 3


async def test_confirmed_schedule_cancellation_overrides_warm_hint_and_rows(
    hass, provider, clock
):
    archive = alpha.AlphaArchive(hass, clock=lambda: clock.value)
    provider.side_effect = [
        _result(_row()),
        _schedule(_session("FP1", cancelled=True), _session("SQ")),
        _result(_row(), code="SQ"),
    ]
    assert (await _get(archive, round_id=ROUND_ID))["results"]
    assert (await _get(archive, code="SQ"))["results"]
    cancelled = await _get(archive, round_id=ROUND_ID)
    assert cancelled["coverage"]["results"] == "not_available"
    assert cancelled["coverage"]["reason"] == "session_cancelled"
    assert cancelled["results"] == []
    assert provider.await_count == 3


async def test_cache_survives_fresh_service_load_without_any_network(hass, provider):
    clock = time.time()
    archive = alpha.AlphaArchive(hass, clock=lambda: clock)
    provider.return_value = _result(_row())
    first = await _get(archive, round_id=ROUND_ID)
    await archive._async_close(None)
    restored = alpha.AlphaArchive(hass, clock=lambda: clock + 1)
    assert await _get(restored, round_id=ROUND_ID) == first
    assert provider.await_count == 1
