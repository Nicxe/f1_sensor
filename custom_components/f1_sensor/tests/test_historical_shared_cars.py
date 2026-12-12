"""Historical classifications can include multiple cars for one driver."""

from copy import deepcopy
import json
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from custom_components.f1_sensor.history import HistoryService
from custom_components.f1_sensor.jolpica_pagination import (
    JolpicaPaginationError,
    async_paginate_jolpica,
    merge_result_pages,
    result_leaf_keys,
    validate_single_page_jolpica,
)
from custom_components.f1_sensor.providers import ProviderRegistry


@pytest.fixture
def argentina_results():
    """Recorded Jolpica 1955 round 1 results, retrieved 7 December 2026."""
    return json.loads(
        (
            Path(__file__).parent / "fixtures/jolpica_1955_argentina_results.json"
        ).read_text(encoding="utf-8")
    )


async def test_archive_preserves_all_shared_car_results(
    hass, monkeypatch, argentina_results
):
    async def fetch(_hass, _session, _url, **kwargs):
        kwargs["validator"](argentina_results)
        return argentina_results

    monkeypatch.setattr("custom_components.f1_sensor.history.fetch_json", fetch)
    service = HistoryService(
        hass,
        AsyncMock(),
        cache={},
        inflight={},
        persisted={},
        persist_save=lambda: None,
        registry=ProviderRegistry(),
    )
    result = await service.async_get_session_results(
        year=1955,
        round_number=1,
        session_key="race",
        session_type="Race",
    )
    rows = result["results"]
    assert len(rows) == 35
    assert [row["position"] for row in rows] == [
        int(row["position"])
        for row in argentina_results["MRData"]["RaceTable"]["Races"][0]["Results"]
    ]
    assert [
        (row["position"], row["driver_number"])
        for row in rows
        if row["driver_id"] == "farina"
    ] == [(2, 12), (3, 10)]


async def test_shared_car_results_paginate_without_losing_entries(argentina_results):
    rows = argentina_results["MRData"]["RaceTable"]["Races"][0]["Results"]

    async def fetch(limit, offset, _ttl, _force, validator):
        payload = deepcopy(argentina_results)
        size = min(limit, 2)
        payload["MRData"].update(limit=str(size), offset=str(offset))
        payload["MRData"]["RaceTable"]["Races"][0]["Results"] = rows[
            offset : offset + size
        ]
        validator(payload)
        return payload

    pages = await async_paginate_jolpica(
        fetch,
        lambda payload: result_leaf_keys(payload, "Results"),
        ttl_stable=300,
        ttl_recent=200,
        ttl_latest=100,
    )
    merged = merge_result_pages(pages, "Results")
    expected = sorted(
        rows, key=lambda row: (int(row["position"]), row["Driver"]["driverId"])
    )
    assert merged["MRData"]["RaceTable"]["Races"][0]["Results"] == expected


def test_duplicate_car_result_still_rejected(argentina_results):
    rows = argentina_results["MRData"]["RaceTable"]["Races"][0]["Results"]
    rows[2] = deepcopy(rows[1])
    rows[2]["position"] = "3"
    with pytest.raises(JolpicaPaginationError, match="incomplete"):
        validate_single_page_jolpica(
            argentina_results,
            lambda payload: result_leaf_keys(payload, "Results"),
        )
