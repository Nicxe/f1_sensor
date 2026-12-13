"""Verify the archive boundary with local table responses and real HA storage."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from email.utils import formatdate
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from aiohttp import ClientResponseError
from homeassistant.setup import async_setup_component
import pytest

from custom_components import f1_sensor
from custom_components.f1_sensor import dhl_archive as archive, history_websocket as ws
from custom_components.f1_sensor.team_radio_media import (
    TEAM_RADIO_MEDIA_VIEW_REGISTERED,
)
from custom_components.f1_sensor.tests.ha_helpers import MockConfigEntry
from custom_components.f1_sensor.tests.test_teammate_duels_integration import _setup

PAGE = "https://inmotion.dhl/en/formula-1/fastest-pit-stop-award"
API = "https://inmotion.dhl/api/f1-award-element-data"


def _page(year, ids=(843, 854)):
    # Two distinct events at the same circuit.
    selectors = "".join(
        f'<input type="radio" name="f1-award-form-31" id="f1-award-form-31_{i}" value="{i}">'
        f'<label for="f1-award-form-31_{i}">Raceway</label>'
        for i in ids
    )
    return (
        f'<h2>{year}</h2><section data-url="/api/f1-award-element-data/31" '
        f'data-type="pit_stop" data-statistic="event_info">{selectors}</section>'
        '<section data-url="/api/f1-award-element-data/74" data-type="pit_stop" '
        'data-statistic="season_average"></section>'
    )


def _dates(*dates):
    return {
        "data": {
            "chart": {
                "events": [
                    {"id": i, "date": {"date": dt, "timezone": "UTC"}}
                    for i, dt in zip((843, 854), dates, strict=False)
                ]
            }
        }
    }


def _race(event, *times):
    body = "".join(
        f"<tr><td>{index}</td><td>Green</td><td>Driver</td><td>{value}</td>"
        f"<td>{index}</td><td>0</td></tr>"
        for index, value in enumerate(times, 1)
    )
    table = (
        "<table><tr><th>Pos.</th><th>Team</th><th>Driver</th><th>Time (sec)</th>"
        f"<th>Lap</th><th>Points</th></tr>{body}</table>"
    )
    return {"data": {"event_id": event}, "htmlList": {"table": table}}


EMPTY = {"data": {"chart": []}, "htmlList": {"table": ""}}


class _Response:
    status = 200
    request_info = None
    history = ()
    headers = None

    def __init__(self, value):
        self.body = (value if isinstance(value, str) else json.dumps(value)).encode()
        self.content = self

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None

    def raise_for_status(self):
        pass

    async def iter_chunked(self, size):
        for start in range(0, len(self.body), size):
            yield self.body[start : start + size]


@pytest.fixture
def source(hass, monkeypatch):
    state = SimpleNamespace(
        now=datetime(2026, 12, 6, 18, tzinfo=UTC).timestamp(), calls=[], replies=[]
    )

    def get(url, *, headers, params, allow_redirects):
        assert headers == {"User-Agent": "Test integration"}
        assert not allow_redirects
        state.calls.append(url)
        result = state.replies.pop(0)
        if isinstance(result, Exception):
            raise result
        if isinstance(result, _Response):
            return result
        return _Response(result)

    monkeypatch.setattr(archive, "_REQUEST_SPACING", 0)
    monkeypatch.setattr(
        archive, "async_get_clientsession", lambda _: SimpleNamespace(get=get)
    )
    monkeypatch.setattr(
        archive, "build_user_agent", AsyncMock(return_value="Test integration")
    )
    state.client = archive.PitStopArchive(hass, clock=lambda: state.now)
    return state


async def test_bulk_load_shares_work_and_survives_restart(hass, source, freezer):
    freezer.move_to("2026-12-06 18:00:00+00:00")
    source.replies = [
        _page(2025),
        _race(843, "2.00", "2.33", "3.00"),
        _race(854, "5.00"),
    ]
    result, other = await asyncio.gather(
        *(source.client.async_get(2025) for _ in range(2))
    )
    assert result == other == await source.client.async_get(2025)
    assert source.calls == [
        f"{PAGE}/overview",
        f"{API}/31?event=843",
        f"{API}/31?event=854",
    ]
    assert result["status"] == "ready"
    assert result["teams"] == [
        {
            "team": "Green",
            "median": 2.665,
            "races": 2,
            "stops": 4,
            "fastest": 2,
            "under_three": 2,
            "five_or_more": 1,
        }
    ]
    await source.client._async_close(None)
    restored = archive.PitStopArchive(hass, clock=lambda: source.now + 1)
    assert await restored.async_get(2025) == result
    assert len(source.calls) == 3


async def test_bulk_24_race_season_uses_one_request_per_race(source, monkeypatch):
    schedule = Mock(wraps=source.client._store.schedule_save)
    monkeypatch.setattr(source.client._store, "schedule_save", schedule)
    ids = list(range(75, 51, -1))
    source.replies = [_page(2025, ids), *(_race(i, "3.01") for i in ids)]
    result = await source.client.async_get(2025)
    assert result["completed_races"] == result["published_races"] == 24
    assert result["teams"][0]["stops"] == 24
    assert len(source.calls) == 25
    assert await source.client.async_get(2025) == result
    assert len(source.calls) == 25
    schedule.assert_called_once()


@pytest.mark.parametrize("damage", [{"driver": ""}, {"lap": "1"}, {"points": False}])
async def test_repair_only_the_race_with_unusable_comparison_data(hass, source, damage):
    hass.data[archive._KEY] = source.client
    source.replies = [_page(2025), _race(843, "2"), _race(854, "4")]
    await source.client.async_get(2025)
    source.client._read("race:2025:843")["rows"][0].update(damage)
    source.replies = [ClientResponseError(None, (), status=404), _race(843, "3")]
    partial = await archive.async_pit_stop_statistics(hass, 2025)
    assert partial["published_races"] == 1
    assert partial["refresh_after"] == 900
    source.now += 900
    fresh = await source.client.async_get(2025)
    assert fresh["teams"][0]["median"] == 3.5
    assert source.calls[3:] == [f"{API}/31?event=843"] * 2


async def test_current_season_checks_today_but_skips_future_races(hass, source):
    hass.data[archive._KEY] = source.client
    source.replies = [
        _page(2026),
        _dates("2026-12-06", "2026-12-13"),
        EMPTY,
    ]
    first = await archive.async_pit_stop_statistics(hass, 2026)
    assert first["pending_races"] == 1
    assert first["refresh_after"] == 900
    source.now += 899
    assert (await archive.async_pit_stop_statistics(hass, 2026))["refresh_after"] == 1
    source.now += 1
    source.replies = [_race(843, "2.45")]
    ready = await archive.async_pit_stop_statistics(hass, 2026)
    assert ready["status"] == "ready" and ready["published_races"] == 1
    assert ready["refresh_after"] == 21600
    assert source.calls == [PAGE, f"{API}/74", *[f"{API}/31?event=843"] * 2]


async def test_current_season_only_fetches_past_dates_then_new_round(hass, source):
    hass.data[archive._KEY] = source.client
    source.replies = [
        _page(2026),
        _dates("2026-12-07", "2026-11-29"),
        _race(854, "2.53"),
    ]
    result = await source.client.async_get(2026)
    assert result["status"] == "ready"
    assert result["completed_races"] == 1
    assert source.calls == [PAGE, f"{API}/74", f"{API}/31?event=854"]
    first = await archive.async_pit_stop_statistics(hass, 2026)
    assert first["refresh_after"] == 21600
    source.now += 7 * 3600
    source.replies = [EMPTY]
    result = await source.client.async_get(2026)
    assert result["status"] == "partial"
    assert result["pending_races"] == 1
    assert result["published_races"] == 1
    assert result["failed_races"] == 0
    assert await source.client.async_get(2026) == result
    source.now += 6 * 3600
    source.replies = [_race(843, "3.00")]
    result = await source.client.async_get(2026)
    assert result["status"] == "ready"
    assert result["teams"][0]["median"] == 2.765
    assert source.calls[3:] == [f"{API}/31?event=843"] * 2


async def test_unpublished_race_is_not_a_provider_error(source):
    source.replies = [_page(2025, [843]), EMPTY]
    result = await source.client.async_get(2025)
    assert result["status"] == "pending"
    assert result["pending_races"] == 1
    assert result["failed_races"] == 0
    assert result["teams"] == []


@pytest.mark.parametrize(
    "response", [EMPTY, TimeoutError(), _race(855, "3.1"), "not json"]
)
async def test_refresh_failure_preserves_last_verified_race(source, response):
    source.replies = [_page(2026, [843]), _dates("2026-12-05"), _race(843, "2.55")]
    first = await source.client.async_get(2026)
    source.now += 6 * 3600
    source.replies = [response]
    stale = await source.client.async_get(2026)
    assert stale["status"] == "stale"
    assert stale["stale_races"] == 1
    assert stale["teams"] == first["teams"]
    assert await source.client.async_get(2026) == stale
    source.now += 901
    source.replies = [_race(843, "2.45")]
    fresh = await source.client.async_get(2026)
    assert fresh["status"] == "ready"
    assert fresh["teams"][0]["median"] == 2.45


async def test_rate_limit_stops_batch_and_survives_new_request(source):
    limited = ClientResponseError(None, (), status=429, headers={"Retry-After": "3600"})
    source.replies = [_page(2025), limited]
    failed = await source.client.async_get(2025)
    assert failed["failed_races"] == 2
    assert failed["status"] == "unavailable"
    source.now += 3599
    assert await source.client.async_get(2025) == failed
    assert (await source.client.async_get(2024))["status"] == "unavailable"
    assert len(source.calls) == 2
    source.now += 2
    source.replies = [_race(843, "2.53"), _race(854, "2.45")]
    assert (await source.client.async_get(2025))["status"] == "ready"
    assert len(source.calls) == 4


@pytest.mark.parametrize("status", [302, 404, 429, 503])
async def test_retry_after_applies_to_all_years_and_survives_restart(
    hass, source, status, freezer
):
    freezer.move_to("2026-12-06 18:00:00+00:00")
    headers = {"Retry-After": formatdate(source.now + 3600, usegmt=True)}
    if status == 302:
        failure = _Response("redirect")
        failure.status = status
        failure.headers = headers
    else:
        failure = ClientResponseError(None, (), status=status, headers=headers)
    source.replies = [_page(2025), failure, _race(854, "2.20")]
    assert (await source.client.async_get(2025))["status"] == "unavailable"
    await source.client._async_close(None)
    restored = archive.PitStopArchive(hass, clock=lambda: source.now)
    source.now += 3599
    assert (await restored.async_get(2024))["status"] == "unavailable"
    assert len(source.calls) == 2
    source.now += 2
    source.replies = [_race(843, "2.50"), _race(854, "2.60")]
    assert (await restored.async_get(2025))["status"] == "ready"
    assert len(source.calls) == 4


@pytest.mark.parametrize(
    "failure", ["<html>Maintenance</html>", ClientResponseError(None, (), status=404)]
)
async def test_repeated_invalid_tables_pause_requests_and_keep_cached_races(
    source, failure
):
    ids = list(range(1, 25))
    page = _page(2025, ids)
    source.replies = [page, *(_race(i, "2.30") for i in ids)]
    first = await source.client.async_get(2025)
    source.now += 31 * 86400
    source.calls.clear()
    source.replies = [page, *([failure] * 24)]
    stale = await source.client.async_get(2025)
    assert stale["status"] == "stale"
    assert stale["teams"] == first["teams"]
    assert len(source.calls) == 4
    assert (await source.client.async_get(2024))["status"] == "unavailable"
    assert len(source.calls) == 4
    source.now += 901
    source.replies = [_race(i, "2.40") for i in ids]
    assert (await source.client.async_get(2025))["status"] == "ready"


@pytest.mark.parametrize("recovered", [False, True])
async def test_bad_archive_allows_refresh_of_other_races_and_years(source, recovered):
    """Retrying three broken tables first must not starve other requests."""
    source.replies = [_page(2022, [1, 2, 3]), "bad", "bad", "bad"]
    assert (await source.client.async_get(2022))["failed_races"] == 3
    source.now += 899
    assert (await source.client.async_get(2026))["status"] == "unavailable"
    assert len(source.calls) == 4

    source.now += 1
    source.replies = ["bad", _race(2, "2.3") if recovered else "bad", "bad"]
    older = await source.client.async_get(2022)
    assert older["published_races"] == int(recovered)
    assert len(source.calls) == 7
    if not recovered:
        assert (await source.client.async_get(2026))["status"] == "unavailable"
        source.now += 900
        assert await source.client.async_get(2022) == older
        assert len(source.calls) == 7

    source.replies = [_page(2026, [843]), _dates("2026-12-06"), _race(843, "2.4")]
    current = await source.client.async_get(2026)
    assert current["status"] == "ready"
    assert current["teams"][0]["median"] == 2.4
    source.now += 1800
    source.replies = [_race(i, "2.3") for i in [1, 2, 3] if i != 2 or not recovered]
    assert (await source.client.async_get(2022))["published_races"] == 3


async def test_two_failing_seasons_leave_room_for_new_results(source):
    """Retry each old season before the latest one after every global pause."""
    for attempt in range(5):
        if attempt in (0, 2):
            source.replies.append(_page(2022 if attempt == 0 else 2023, [1, 2, 3]))
        source.replies.extend(["bad"] * 3)
        for old in (2022, 2023):
            assert (await source.client.async_get(old))["status"] == "unavailable"
        assert not source.replies
        assert (await source.client.async_get(2026))["status"] == "unavailable"
        source.now += 900
    source.replies = [_page(2026, [843]), _dates("2026-12-06"), _race(843, "2.4")]
    for old in (2022, 2023):
        assert (await source.client.async_get(old))["status"] == "unavailable"
    assert (await source.client.async_get(2026))["status"] == "ready"


async def test_valid_table_resets_consecutive_failures(source):
    source.replies = [
        _page(2025, range(1, 7)),
        "invalid",
        "invalid",
        _race(3, "2.50"),
        "invalid",
        "invalid",
        _race(6, "2.30"),
    ]
    result = await source.client.async_get(2025)
    assert result["status"] == "partial"
    assert result["published_races"] == 2
    assert result["failed_races"] == 4
    assert len(source.calls) == 7


async def test_slow_batch_returns_progress_and_resumes_from_cache(source, monkeypatch):
    monkeypatch.setattr(archive, "_BATCH_TIMEOUT", 0.25)
    source.replies = [_page(2025), _race(843, "2.20"), _race(854, "2.40")]
    fetch = source.client._text

    async def stalled(url):
        if url.endswith("=854"):
            await asyncio.Event().wait()
        return await fetch(url)

    monkeypatch.setattr(source.client, "_text", stalled)
    partial = await asyncio.wait_for(source.client.async_get(2025), 1)
    assert partial["status"] == "partial"
    assert partial["published_races"] == 1
    assert partial["failed_races"] == 1
    assert partial["teams"][0]["median"] == 2.20
    monkeypatch.setattr(source.client, "_text", fetch)
    assert (await source.client.async_get(2025))["status"] == "ready"
    assert len(source.calls) == 3


async def test_calendar_failure_shows_saved_results_as_stale(source):
    source.replies = [_page(2025), _race(843, "3"), _race(854, "4")]
    first = await source.client.async_get(2025)
    source.now += 31 * 86400
    source.replies = ["<html>Not the season page</html>"]
    result = await source.client.async_get(2025)
    assert result["status"] == "stale"
    assert result["teams"] == first["teams"]
    assert result["stale_races"] == 2
    assert len(source.calls) == 4


@pytest.mark.parametrize(
    "page",
    ["X" * (3 * 1024 * 1024 + 1), _page(2025), _page(2026)],
    ids=["oversize", "wrong_year", "missing_date"],
)
async def test_calendar_rejects_unverified_season(source, page):
    source.replies = [page, _dates("2026-03-08")]
    assert (await source.client.async_get(2026))["status"] == "unavailable"
    assert all("?event=" not in url for url in source.calls)


async def test_close_cancels_pending_work_and_does_not_reopen(source, monkeypatch):
    started = asyncio.Event()

    async def delay(*_):
        started.set()
        await asyncio.Event().wait()

    monkeypatch.setattr(source.client, "_text", delay)
    task = asyncio.create_task(source.client.async_get(2025))
    await started.wait()
    await source.client._async_close(None)
    with pytest.raises(asyncio.CancelledError):
        await task
    assert (await source.client.async_get(2025))["status"] == "unavailable"
    assert (await source.client.async_get(2027))["status"] == "unsupported"


async def test_slow_season_does_not_block_startup_or_cancel_other_readers(
    hass, source, monkeypatch
):
    started = asyncio.Event()
    release = asyncio.Event()
    fetch = source.client._text

    async def paused(url):
        started.set()
        await release.wait()
        return await fetch(url)

    monkeypatch.setattr(source.client, "_text", paused)
    hass.data[archive._KEY] = source.client
    source.replies = [_page(2025, [843]), _race(843, "2.00")]
    first, second = [
        asyncio.create_task(archive.async_pit_stop_statistics(hass, 2025))
        for _ in range(2)
    ]
    await started.wait()
    first.cancel()
    with pytest.raises(asyncio.CancelledError):
        await first
    try:
        await asyncio.wait_for(hass.async_block_till_done(), 1)
    finally:
        release.set()
        await second
    assert second.result()["status"] == "ready"
    assert len(source.calls) == 2


async def test_removal_keeps_archive_only_while_another_entry_exists(
    hass, source, hass_storage
):
    first = MockConfigEntry(domain=archive.DOMAIN)
    second = MockConfigEntry(domain=archive.DOMAIN)
    second.add_to_hass(hass)
    source.replies = [_page(2025, [843]), _race(843, "2.20")]
    await source.client.async_get(2025)
    await source.client._async_close(None)
    key = source.client._store._store.key
    await f1_sensor.async_remove_entry(hass, first)
    assert key in hass_storage
    await f1_sensor.async_remove_entry(hass, second)
    assert key not in hass_storage
    fresh = archive.PitStopArchive(hass, clock=lambda: source.now)
    assert not await fresh._store.load()


async def test_bad_race_does_not_block_later_races_or_poison_cache(source):
    source.replies = [
        _page(2025, [843, 844, 854]),
        _race(843, "2.20"),
        _race(999, "1.7"),
        _race(854, "2.5"),
    ]
    result = await source.client.async_get(2025)
    assert result["status"] == "partial"
    assert result["failed_races"] == 1
    assert result["teams"][0]["median"] == 2.35
    assert await source.client.async_get(2025) == result
    assert len(source.calls) == 4
    source.now += 901
    source.replies = [_race(844, "2.3")]
    assert (await source.client.async_get(2025))["status"] == "ready"
    assert source.calls[4:] == [f"{API}/31?event=844"]


async def test_prior_season_remains_available_during_rollover(source):
    source.replies = [_page(2026, [843]), _dates("2026-12-05"), _race(843, "2.80")]
    first = await source.client.async_get(2026)
    source.now += 30 * 86400
    source.replies = [_page(2025)]
    previous = await source.client.async_get(2026)
    assert previous["status"] == "stale"
    assert previous["teams"] == first["teams"]
    assert len(source.calls) == 4


async def test_last_unload_closes_shared_archive_and_reuses_data(
    hass, source, monkeypatch, freezer
):
    freezer.move_to("2026-12-06 18:00:00+00:00")
    source.replies = [_page(2025, [843]), _race(843, "2.80")]
    entries = [MockConfigEntry(domain=archive.DOMAIN) for _ in range(2)]
    for entry in entries:
        entry.add_to_hass(hass)
    hass.data[archive.DOMAIN] = {e.entry_id: {} for e in entries}
    monkeypatch.setattr(
        hass.config_entries, "async_unload_platforms", AsyncMock(return_value=True)
    )
    result = await archive.async_pit_stop_statistics(hass, 2025)
    assert result["status"] == "ready"
    assert await f1_sensor.async_unload_entry(hass, entries[0])
    assert archive._KEY in hass.data
    assert await f1_sensor.async_unload_entry(hass, entries[1])
    assert archive._KEY not in hass.data
    assert await archive.async_pit_stop_statistics(hass, 2025) == result
    assert len(source.calls) == 2


@pytest.mark.parametrize("cut", ["interrupted", "shorter", "replaced", "venue"])
async def test_calendar_keeps_published_events_until_recovery(
    hass, source, freezer, cut
):
    freezer.move_to("2026-12-06 18:00:00+00:00")
    page = _page(2025)
    source.replies = [page, _race(843, "2"), _race(854, "4")]
    first = await source.client.async_get(2025)
    assert first["teams"][0]["median"] == 3
    source.now += 31 * 86400
    broken = {
        "interrupted": page.split("</label>", 1)[0] + "</label>",
        "shorter": _page(2025, [843]),
        "replaced": _page(2025, [843, 855]),
        "venue": page.replace("Raceway", "Another circuit", 1),
    }[cut]
    source.replies = [broken, _race(843, "2"), _race(855, "1")]
    stale = await source.client.async_get(2025)
    assert stale["completed_races"] == stale["stale_races"] == 2
    assert stale["status"] == "stale"
    assert stale["teams"] == first["teams"]
    assert len(source.calls) == 4
    await source.client._async_close(None)
    restored = archive.PitStopArchive(hass, clock=lambda: source.now)
    try:
        assert await restored.async_get(2025) == stale
        assert len(source.calls) == 4
        source.now += 901
        source.replies = [page, _race(843, "2"), _race(854, "5")]
        fresh = await restored.async_get(2025)
        assert fresh["status"] == "ready"
        assert fresh["teams"][0]["median"] == 3.5
    finally:
        await restored._async_close(None)


async def test_archived_calendar_cannot_drop_an_unpublished_race(source):
    source.replies = [_page(2025), _race(843, "2"), EMPTY]
    assert (await source.client.async_get(2025))["pending_races"] == 1
    source.now += 31 * 86400
    source.replies = [_page(2025, [843]), _race(843, "2")]
    updated = await source.client.async_get(2025)
    assert updated["completed_races"] == 2
    assert updated["stale_races"] == 1
    assert updated["status"] == "partial"


@pytest.mark.parametrize("rollover", [False, True])
@pytest.mark.parametrize("second", [EMPTY, "invalid response"])
async def test_missing_elapsed_race_preserves_coverage_until_recovery(
    source, rollover, second
):
    dates = _dates("2026-11-18", "2026-11-28")
    source.replies = [_page(2026), dates, _race(843, "2"), second]
    first = await source.client.async_get(2026)
    assert first["completed_races"] == 2
    assert first["status"] == "partial"

    source.now += 31 * 86400 if rollover else 86401
    source.replies = [_page(2026, [843])]
    if not rollover:
        source.replies.append(_dates("2026-11-18"))
    else:
        source.replies.append(_race(843, "2"))
    partial = await source.client.async_get(2026)
    assert partial["status"] == "partial"
    assert partial["completed_races"] == 2
    assert partial["published_races"] == 1
    assert partial["teams"] == first["teams"]
    assert await source.client.async_get(2026) == partial

    source.now += 901
    source.replies = [
        _page(2026),
        _race(843, "2") if rollover else dates,
        _race(854, "4"),
    ]
    fresh = await source.client.async_get(2026)
    assert fresh["status"] == "ready"
    assert fresh["published_races"] == fresh["completed_races"] == 2
    assert fresh["teams"][0]["median"] == 3


@pytest.mark.parametrize("year", [2025, 2026])
async def test_repeat_calendar_change_only_confirms_unpublished_current_race(
    source, year
):
    current = year == 2026
    initial = [_page(year)]
    shorter = [_page(year, [843])]
    if current:
        initial.append(_dates("2026-11-18", "2026-11-28"))
        shorter.append(_dates("2026-11-18"))
    source.replies = [*initial, _race(843, "2"), EMPTY]
    assert (await source.client.async_get(year))["pending_races"] == 1
    source.now += 86401 if current else 31 * 86400
    source.replies = shorter * 2
    assert (await source.client.async_get(year))["completed_races"] == 2
    source.now += 901
    confirmed = await source.client.async_get(year)
    if current:
        assert confirmed["status"] == "ready"
        assert confirmed["completed_races"] == 1
    else:
        assert confirmed["status"] == "partial"
        assert confirmed["completed_races"] == 2


async def test_calendar_allows_removal_of_future_race(source):
    source.replies = [_page(2026), _dates("2026-12-01", "2026-12-15"), _race(843, "2")]
    first = await source.client.async_get(2026)
    source.now += 86401
    source.replies = [_page(2026, [843]), _dates("2026-12-01"), _race(843, "2.10")]
    updated = await source.client.async_get(2026)
    assert first["status"] == updated["status"] == "ready"
    assert updated["teams"][0]["median"] == 2.1


async def test_rollover_rejects_missing_published_race(source):
    source.replies = [
        _page(2026),
        _dates("2026-11-18", "2026-11-28"),
        _race(843, "2"),
        _race(854, "4"),
    ]
    first = await source.client.async_get(2026)
    source.now += 31 * 86400
    source.replies = [_page(2026, [843]), _race(843, "2")]
    result = await source.client.async_get(2026)
    assert result["status"] == "stale"
    assert result["teams"] == first["teams"]


async def test_short_chart_detects_lost_winner_and_keeps_median(source):
    def response(*times):
        race = _race(843, *times)
        race["data"]["chart"] = [
            {"team": "Green", "lastName": "Driver", "duration": 1.8}
        ]
        return race

    page = _page(2025, [843])
    source.replies = [page, response("1.80", "2.14", "2.56")]
    first = await source.client.async_get(2025)
    assert first["teams"][0]["median"] == 2.14
    source.now += 31 * 86400
    source.replies = [page, response("2.14", "2.56")]
    stale = await source.client.async_get(2025)
    assert stale["teams"] == first["teams"]
    assert stale["status"] == "stale"
    assert await source.client.async_get(2025) == stale
    assert len(source.calls) == 4
    source.now += 901
    source.replies = [response("1.80", "2.20", "31.200")]
    recovered = await source.client.async_get(2025)
    assert recovered["status"] == "ready"
    assert recovered["teams"][0]["median"] == 2.2
    assert recovered["teams"][0]["five_or_more"] == 1


@pytest.mark.parametrize("loss", ["gap", "conflict", "tail"])
async def test_refresh_protects_unscored_stops(source, loss):
    def response(*times):
        data = _race(843, "1.80", *times)
        data["data"]["chart"] = [{"duration": 1.8}]
        return data

    page = _page(2025, [843])
    source.replies = [page, response("2.20", "3.10", "7.00")]
    first = await source.client.async_get(2025)
    assert first["teams"][0]["median"] == 2.65
    assert first["teams"][0]["five_or_more"] == 1
    source.now += 31 * 86400
    reduced = response("2.20", "3.10")
    if loss == "gap":
        reduced["htmlList"]["table"] = reduced["htmlList"]["table"].replace(
            "<td>3</td><td>Green", "<td>4</td><td>Green"
        )
    elif loss == "conflict":
        reduced = response("2.20", "2.30", "7.00")
        reduced["htmlList"]["table"] = reduced["htmlList"]["table"].replace(
            "<td>2.30</td><td>3", "<td>2.30</td><td>2"
        )
    source.replies = [page, reduced]
    stale = await source.client.async_get(2025)
    assert stale["status"] == "stale"
    assert stale["teams"] == first["teams"]
    assert await source.client.async_get(2025) == stale
    source.now += 901
    source.replies = [response("2.20", "3.80", "7.00")]
    restored = await source.client.async_get(2025)
    assert restored["status"] == "ready"
    assert restored["teams"][0]["median"] == 3
    assert len(source.calls) == 5


async def test_shorter_table_requires_matching_confirmation(source):
    page = _page(2025, [843])
    source.replies = [page, _race(843, "2", "3", "7")]
    await source.client.async_get(2025)
    source.now += 31 * 86400
    source.replies = [
        page,
        _race(843, "2", "3"),
        _race(843, "2", "4"),
        _race(843, "2", "4"),
    ]
    for _ in range(2):
        assert (await source.client.async_get(2025))["status"] == "stale"
        source.now += 901
    result = await source.client.async_get(2025)
    assert result["status"] == "ready"
    assert result["teams"][0]["stops"] == 2
    assert result["teams"][0]["median"] == 3


async def test_millisecond_thresholds_keep_half_millisecond_median(source):
    source.replies = [
        _page(2025, [843]),
        _race(843, "2.999", "3.000", "4.999", "5.000"),
    ]
    team = (await source.client.async_get(2025))["teams"][0]
    assert (team["median"], team["fastest"]) == (3.9995, 2.999)
    assert (team["under_three"], team["five_or_more"]) == (1, 1)


@pytest.mark.parametrize("valid", [False, True])
async def test_consecutive_invalid_tables_span_reads(source, valid):
    source.replies = [
        _page(2024, [1, 2]),
        EMPTY,
        EMPTY,
        _page(2025, [3, 4]),
        EMPTY,
        EMPTY,
    ]
    for year in (2024, 2025):
        assert (await source.client.async_get(year))["status"] == "pending"
    source.calls.clear()
    source.now += 21601
    source.replies = ["bad", "bad", _race(3, "2.5") if valid else "bad", "bad"]
    assert (await source.client.async_get(2024))["failed_races"] == 2
    assert (await source.client.async_get(2025))["failed_races"] == (1 if valid else 2)
    assert len(source.calls) == (4 if valid else 3)
    source.replies = [_page(2023, [7]), _race(7, "2")]
    if not valid:
        source.now += 899
        assert (await source.client.async_get(2023))["status"] == "unavailable"
        assert len(source.calls) == 3
        source.now += 2
    assert (await source.client.async_get(2023))["status"] == "ready"


@pytest.mark.parametrize(
    ("preload_http", "two_entries"), [(True, False), (False, False), (True, True)]
)
async def test_last_entry_stops_shared_fetch_and_reload_works(
    hass,
    enable_custom_integrations,
    aioclient_mock,
    source,
    monkeypatch,
    preload_http,
    two_entries,
):
    if preload_http:
        assert await async_setup_component(hass, "websocket_api", {})
    entry = await _setup(hass, aioclient_mock, False)
    if preload_http:
        assert hass.data[archive.DOMAIN][TEAM_RADIO_MEDIA_VIEW_REGISTERED]
    other = await _setup(hass, aioclient_mock, False) if two_entries else None
    hass.data[archive._KEY] = source.client
    started, release = asyncio.Event(), asyncio.Event()
    fetch = source.client._text

    async def paused(url):
        started.set()
        await release.wait()
        return await fetch(url)

    monkeypatch.setattr(source.client, "_text", paused)
    source.replies = [_page(2025, [843]), _race(843, "2")]
    # WebSocket handlers are background tasks, so a quiet HA task queue
    # does not mean a reply has arrived.
    replies = asyncio.Queue()
    conn = SimpleNamespace(
        send_result=lambda mid, result: replies.put_nowait((mid, result)),
        send_error=lambda *args: replies.put_nowait(args),
    )
    msg = {
        "id": 1,
        "type": ws.HISTORY_PIT_STOPS_WS_TYPE,
        "entry_id": entry.entry_id,
        "year": 2025,
    }
    try:
        ws._ws_get_pit_stops(hass, conn, msg)
        await asyncio.wait_for(started.wait(), 2)
        if other:
            assert await hass.config_entries.async_unload(other.entry_id)
            assert hass.data[archive._KEY] is source.client
            assert not source.client._closed
            assert replies.empty()
        assert await hass.config_entries.async_unload(entry.entry_id)
        release.set()
        mid, result = await asyncio.wait_for(replies.get(), 3)
        assert source.calls == []
        assert mid == 1 and result["status"] == "unavailable"
        assert archive._KEY not in hass.data
        assert await hass.config_entries.async_setup(entry.entry_id)
        ws._ws_get_pit_stops(hass, conn, {**msg, "id": 2})
        mid, result = await asyncio.wait_for(replies.get(), 3)
        assert mid == 2 and result["status"] == "ready"
        assert len(source.calls) == 2
    finally:
        release.set()
        await archive.async_close_pit_stop_archive(hass)
