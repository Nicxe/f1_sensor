"""Published fastest laps reuse the archive's existing classification request."""

import asyncio
import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.f1_sensor.const import DOMAIN
from custom_components.f1_sensor.history import HistoryService
from custom_components.f1_sensor.jolpica import JOLPICA_CLIENT_KEY
from custom_components.f1_sensor.providers import ProviderRegistry


@pytest.fixture
def australia_results():
    """Jolpica 2026 round 1 response recorded 7 December 2026."""
    return json.loads(
        (
            Path(__file__).parent / "fixtures/jolpica_2026_australia_results.json"
        ).read_text(encoding="utf-8")
    )


def service(hass, persisted=None):
    return HistoryService(
        hass,
        MagicMock(),
        cache={},
        inflight={},
        persisted=persisted if persisted is not None else {},
        persist_save=lambda: None,
        registry=ProviderRegistry(),
    )


async def results(archive):
    return await archive.async_get_session_results(
        year=2026,
        round_number=1,
        session_key="race",
        session_type="Race",
    )


async def test_archive_preserves_published_fastest_laps(hass, australia_results):
    client = MagicMock()
    client.async_get_json = AsyncMock(return_value=australia_results)
    hass.data.setdefault(DOMAIN, {})[JOLPICA_CLIENT_KEY] = client
    data = await results(service(hass))
    rows = data["results"]
    assert len(rows) == 22
    assert [row["driver_id"] for row in rows] == [
        row["Driver"]["driverId"]
        for row in australia_results["MRData"]["RaceTable"]["Races"][0]["Results"]
    ]
    assert sum(row["fastest_lap_time"] is not None for row in rows) == 20
    fastest = next(row for row in rows if row["fastest_lap_rank"] == 1)
    assert fastest["driver_id"] == "max_verstappen"
    assert fastest["fastest_lap_time"] == "1:22.091"
    assert fastest["fastest_lap_number"] == 43
    assert rows[0]["fastest_lap_rank"] == 6


async def test_fastest_laps_add_no_requests_for_two_consumers_or_warm_cache(
    hass,
    australia_results,
):
    client = MagicMock()
    client.async_get_json = AsyncMock(return_value=australia_results)
    hass.data.setdefault(DOMAIN, {})[JOLPICA_CLIENT_KEY] = client
    persisted = {}
    archive = service(hass, persisted)
    first, second = await asyncio.gather(results(archive), results(archive))
    assert first == second
    assert client.async_get_json.await_count == 1
    assert await results(archive) == first
    assert client.async_get_json.await_count == 1
    assert client.async_get_json.call_args.args[0].endswith("/2026/1/results.json")


@pytest.mark.parametrize(
    ("fastest", "expected"),
    [
        ({}, (None, None, None)),
        ({"Time": {"time": "1:22.091"}}, ("1:22.091", None, None)),
        ({"lap": "43", "rank": "1"}, (None, 43, 1)),
        ({"Time": None, "lap": "bad", "rank": "bad"}, (None, None, None)),
    ],
)
def test_missing_fastest_lap_fields_remain_independent(
    hass,
    australia_results,
    fastest,
    expected,
):
    australia_results["MRData"]["RaceTable"]["Races"][0]["Results"][0]["FastestLap"] = (
        fastest
    )
    row = service(hass)._normalize_results(australia_results, "Results")["results"][0]
    assert (
        row["fastest_lap_time"],
        row["fastest_lap_number"],
        row["fastest_lap_rank"],
    ) == expected


def test_older_results_keep_classification_without_fastest_laps(hass):
    payload = json.loads(
        (
            Path(__file__).parent / "fixtures/jolpica_1955_argentina_results.json"
        ).read_text(encoding="utf-8")
    )
    rows = service(hass)._normalize_results(payload, "Results")["results"]
    assert len(rows) == 35
    assert all(row["fastest_lap_time"] is None for row in rows)
