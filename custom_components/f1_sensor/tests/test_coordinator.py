from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime, timedelta
import logging
from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
import pytest
from yarl import URL

from custom_components.f1_sensor.__init__ import (
    F1DataCoordinator,
    F1LapPositionProgressionCoordinator,
    F1SeasonResultsCoordinator,
    F1SprintResultsCoordinator,
    FiaDocumentsCoordinator,
    LiveSessionCoordinator,
)
from custom_components.f1_sensor.archive import F1ArchiveClient
from custom_components.f1_sensor.const import (
    API_URL,
    SEASON_RESULTS_URL,
    SPRINT_RESULTS_URL,
)
from custom_components.f1_sensor.jolpica import JolpicaRouteNotFoundError
from custom_components.f1_sensor.jolpica_pagination import JolpicaPaginationError
from custom_components.f1_sensor.schedule_laps import (
    add_scheduled_laps,
    validate_session_page,
)


class _TimeoutSession:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def get(self, url: str):
        self.calls.append(url)
        raise TimeoutError


def _fake_init(self, hass, logger, name, update_interval=None, **kwargs) -> None:
    del kwargs
    self.hass = hass
    self.logger = logger
    self.name = name
    self.update_interval = update_interval


def _future_race_payload() -> dict:
    race_date = (datetime.now(tz=UTC) + timedelta(days=10)).date().isoformat()
    return {
        "MRData": {
            "RaceTable": {
                "Races": [
                    {
                        "season": "2026",
                        "round": "1",
                        "raceName": "Australian Grand Prix",
                        "date": race_date,
                        "time": "05:00:00Z",
                        "Circuit": {
                            "circuitId": "albert_park",
                            "circuitName": "Albert Park",
                            "Location": {
                                "locality": "Melbourne",
                                "country": "Australia",
                            },
                        },
                    }
                ]
            }
        }
    }


def test_scheduled_laps_match_round_and_session_type() -> None:
    schedule = _future_race_payload()
    race = schedule["MRData"]["RaceTable"]["Races"][0]
    race["Sprint"] = {"date": race["date"], "time": "03:00:00Z"}
    page = {
        "metadata": {"total_pages": 1},
        "data": [
            {"round": {"number": 1}, "type": "R", "scheduled_laps": 58},
            {"round": {"number": 1}, "type": "SR", "scheduled_laps": 19},
            {"round": {"number": 2}, "type": "R", "scheduled_laps": 70},
        ],
    }
    validate_session_page(page)
    enriched = add_scheduled_laps(schedule, [page])
    enriched_race = enriched["MRData"]["RaceTable"]["Races"][0]
    assert enriched_race["scheduled_laps"] == 58
    assert enriched_race["Sprint"]["scheduled_laps"] == 19
    assert "scheduled_laps" not in race
    assert "scheduled_laps" not in race["Sprint"]


@pytest.mark.parametrize(
    ("page", "message"),
    [
        (None, "Invalid session response"),
        ({"metadata": None, "data": []}, "Invalid session response"),
        (
            {"metadata": {"total_pages": 1}, "data": None},
            "Invalid session response",
        ),
        (
            {"metadata": {"total_pages": 2}, "data": []},
            "Incomplete session response",
        ),
        ({"metadata": {}, "data": []}, "Incomplete session response"),
    ],
)
def test_scheduled_laps_reject_invalid_or_incomplete_pages(page, message) -> None:
    with pytest.raises(ValueError, match=message):
        validate_session_page(page)


@pytest.mark.parametrize("schedule", [{}, {"MRData": {"RaceTable": {"Races": {}}}}])
def test_scheduled_laps_preserve_schedule_without_race_list(schedule) -> None:
    original = deepcopy(schedule)

    assert add_scheduled_laps(schedule, []) is schedule
    assert schedule == original


@pytest.mark.parametrize(
    "invalid_session",
    [
        None,
        {
            "round": {"number": 1},
            "type": "R",
            "scheduled_laps": 99,
            "is_cancelled": True,
        },
        {"round": None, "type": "R", "scheduled_laps": 99},
        {"round": {}, "type": "R", "scheduled_laps": 99},
        {"round": {"number": "unknown"}, "type": "R", "scheduled_laps": 99},
        {"round": {"number": 1}, "type": "R", "scheduled_laps": None},
        {"round": {"number": 1}, "type": "R", "scheduled_laps": "unknown"},
        {"round": {"number": 1}, "type": "R", "scheduled_laps": 0},
        {"round": {"number": 1}, "type": "Q", "scheduled_laps": 99},
    ],
)
def test_scheduled_laps_ignore_unusable_sessions(invalid_session) -> None:
    schedule = _future_race_payload()
    page = {
        "metadata": {"total_pages": 1},
        "data": [
            {"round": {"number": 1}, "type": "R", "scheduled_laps": 58},
            invalid_session,
        ],
    }
    original_schedule = deepcopy(schedule)
    original_page = deepcopy(page)

    enriched = add_scheduled_laps(schedule, [page])

    assert enriched["MRData"]["RaceTable"]["Races"][0]["scheduled_laps"] == 58
    assert schedule == original_schedule
    assert page == original_page


@pytest.mark.parametrize(
    "invalid_race", [None, {}, {"round": None}, {"round": "unknown"}]
)
def test_scheduled_laps_preserve_unmatched_race_records(invalid_race) -> None:
    schedule = _future_race_payload()
    schedule["MRData"]["RaceTable"]["Races"].insert(0, invalid_race)
    original_schedule = deepcopy(schedule)
    page = {
        "metadata": {"total_pages": 1},
        "data": [{"round": {"number": 1}, "type": "R", "scheduled_laps": 58}],
    }

    enriched = add_scheduled_laps(schedule, [page])

    races = enriched["MRData"]["RaceTable"]["Races"]
    assert races[0] == invalid_race
    assert races[1]["scheduled_laps"] == 58
    assert schedule == original_schedule


@pytest.mark.asyncio
async def test_race_schedule_keeps_base_data_when_alpha_is_unavailable(hass) -> None:
    with patch.object(DataUpdateCoordinator, "__init__", _fake_init):
        coordinator = F1DataCoordinator(
            hass,
            API_URL,
            "Test Coordinator",
            session=MagicMock(),
            user_agent="ua",
            cache={},
            inflight={},
            persist_map={},
        )

    schedule = _future_race_payload()

    async def fetch(_hass, _session, url, **_kwargs):
        if "alpha" in url:
            raise TimeoutError
        return schedule

    with patch("custom_components.f1_sensor.__init__.fetch_json", side_effect=fetch):
        result = await coordinator._async_update_data()

    assert result == schedule


@pytest.mark.asyncio
async def test_race_schedule_adds_alpha_laps_for_race_and_sprint(hass) -> None:
    with patch.object(DataUpdateCoordinator, "__init__", _fake_init):
        coordinator = F1DataCoordinator(
            hass,
            API_URL,
            "Test Coordinator",
            session=MagicMock(),
            user_agent="ua",
            cache={},
            inflight={},
            persist_map={},
        )

    schedule = _future_race_payload()
    schedule["MRData"]["RaceTable"]["Races"][0]["Sprint"] = {
        "date": "2026-03-14",
        "time": "03:00:00Z",
    }

    async def fetch(_hass, _session, url, **_kwargs):
        if "session_type=R" in url:
            kind, count = "R", 58
        elif "session_type=SR" in url:
            kind, count = "SR", 19
        else:
            return schedule
        return {
            "metadata": {"total_pages": 1},
            "data": [
                {
                    "round": {"number": 1},
                    "type": kind,
                    "scheduled_laps": count,
                }
            ],
        }

    with patch("custom_components.f1_sensor.__init__.fetch_json", side_effect=fetch):
        result = await coordinator._async_update_data()

    race = result["MRData"]["RaceTable"]["Races"][0]
    assert race["scheduled_laps"] == 58
    assert race["Sprint"]["scheduled_laps"] == 19


def _lap_position_result(driver_id: str, code: str, position: int, grid: int) -> dict:
    return {
        "number": str(position),
        "position": str(position),
        "grid": str(grid),
        "status": "Finished",
        "Driver": {
            "driverId": driver_id,
            "permanentNumber": str(position),
            "code": code,
            "givenName": f"Driver {code}",
            "familyName": "Test",
        },
        "Constructor": {
            "constructorId": "mclaren" if code == "NOR" else "red_bull",
            "name": "McLaren" if code == "NOR" else "Red Bull",
        },
    }


def _lap_position_season_payload() -> dict:
    return {
        "MRData": {
            "RaceTable": {
                "season": "2026",
                "Races": [
                    {
                        "season": "2026",
                        "round": "1",
                        "raceName": "Australian Grand Prix",
                        "date": "2026-03-08",
                        "Results": [
                            _lap_position_result("norris", "NOR", 1, 2),
                            _lap_position_result("verstappen", "VER", 2, 1),
                        ],
                    }
                ],
            }
        }
    }


def _mock_data_coordinator(data: dict | None):
    coordinator = MagicMock()
    coordinator.data = data
    return coordinator


@pytest.mark.asyncio
async def test_f1_data_coordinator_update(hass) -> None:
    session = MagicMock()

    with patch.object(DataUpdateCoordinator, "__init__", _fake_init):
        coordinator = F1DataCoordinator(
            hass,
            API_URL,
            "Test Coordinator",
            session=session,
            user_agent="ua",
            cache={},
            inflight={},
            ttl_seconds=5,
            persist_map={},
            persist_save=MagicMock(),
        )
    payload = {
        "MRData": {
            "total": "0",
            "limit": "100",
            "offset": "0",
            "RaceTable": {"season": "2025", "Races": []},
        }
    }

    mock_fetch = AsyncMock(return_value=payload)
    with pytest.MonkeyPatch().context() as monkeypatch:
        monkeypatch.setattr(
            "custom_components.f1_sensor.__init__.fetch_json",
            mock_fetch,
        )
        result = await coordinator._async_update_data()

    assert result == payload
    assert mock_fetch.await_count == 1
    assert mock_fetch.await_args.kwargs["ttl_seconds"] == 5


@pytest.mark.asyncio
async def test_f1_data_coordinator_update_failure(hass) -> None:
    with patch.object(DataUpdateCoordinator, "__init__", _fake_init):
        coordinator = F1DataCoordinator(
            hass,
            API_URL,
            "Test Coordinator",
            session=MagicMock(),
            user_agent="ua",
            cache={},
            inflight={},
            ttl_seconds=5,
            persist_map={},
            persist_save=MagicMock(),
        )

    mock_fetch = AsyncMock(side_effect=RuntimeError("boom"))
    with pytest.MonkeyPatch().context() as monkeypatch:
        monkeypatch.setattr(
            "custom_components.f1_sensor.__init__.fetch_json",
            mock_fetch,
        )
        with pytest.raises(UpdateFailed):
            await coordinator._async_update_data()


@pytest.mark.asyncio
async def test_f1_data_coordinator_timeout_maps_to_update_failed(hass) -> None:
    with patch.object(DataUpdateCoordinator, "__init__", _fake_init):
        coordinator = F1DataCoordinator(
            hass,
            API_URL,
            "Test Coordinator",
            session=MagicMock(),
            user_agent="ua",
            cache={},
            inflight={},
            ttl_seconds=5,
            persist_map={},
            persist_save=MagicMock(),
        )

    mock_fetch = AsyncMock(side_effect=TimeoutError)
    with pytest.MonkeyPatch().context() as monkeypatch:
        monkeypatch.setattr(
            "custom_components.f1_sensor.__init__.fetch_json",
            mock_fetch,
        )
        with pytest.raises(
            UpdateFailed, match="Error fetching data: request timed out"
        ):
            await coordinator._async_update_data()


@pytest.mark.asyncio
@pytest.mark.parametrize("second_season", ["2025", "2026"])
async def test_season_results_coordinator_paginates_all_pages(
    hass, second_season
) -> None:
    coordinator = F1SeasonResultsCoordinator(
        hass,
        SEASON_RESULTS_URL,
        "Test Season Results Coordinator",
        session=MagicMock(),
        user_agent="ua",
        cache={},
        inflight={},
        ttl_seconds=5,
        persist_map={},
        persist_save=MagicMock(),
        season_source=None,
    )

    def _race(round_num: int) -> dict:
        return {
            "season": second_season if round_num > 2 else "2025",
            "round": str(round_num),
            "Results": [
                {
                    "position": "1",
                    "Driver": {"driverId": f"driver_{round_num}"},
                }
            ],
        }

    async def _fake_fetch_json(_hass, _session, url, **_kwargs):
        query = URL(url).query
        requested_limit = int(query.get("limit") or "100")
        offset = int(query.get("offset") or "0")
        response_limit = min(2, requested_limit)
        response_total = 4
        races = [
            _race(round_num)
            for round_num in range(offset + 1, min(4, offset + response_limit) + 1)
        ]
        return {
            "MRData": {
                "total": str(response_total),
                "limit": str(response_limit),
                "offset": str(offset),
                "RaceTable": {"Races": races},
            }
        }

    mock_fetch = AsyncMock(side_effect=_fake_fetch_json)
    with pytest.MonkeyPatch().context() as monkeypatch:
        monkeypatch.setattr(
            "custom_components.f1_sensor.__init__.fetch_json",
            mock_fetch,
        )
        if second_season != "2025":
            with pytest.raises(UpdateFailed, match="season"):
                await coordinator._async_update_data()
            return
        data = await coordinator._async_update_data()

    races = data.get("MRData", {}).get("RaceTable", {}).get("Races", [])
    assert len(races) == 4
    assert mock_fetch.await_count == 3


@pytest.mark.asyncio
async def test_season_results_timeout_keeps_previous_snapshot_without_fallback(
    hass,
) -> None:
    coordinator = F1SeasonResultsCoordinator(
        hass,
        SEASON_RESULTS_URL,
        "Test Season Results Coordinator",
        session=MagicMock(),
        user_agent="ua",
        cache={},
        inflight={},
        persist_map={},
        persist_save=MagicMock(),
        season_source=_mock_data_coordinator(
            {"MRData": {"RaceTable": {"season": "2025", "Races": []}}}
        ),
    )
    previous = {"MRData": {"RaceTable": {"Races": [{"round": "1"}]}}}
    coordinator.data = previous
    mock_fetch = AsyncMock(side_effect=TimeoutError)

    with (
        patch("custom_components.f1_sensor.__init__.fetch_json", mock_fetch),
        pytest.raises(UpdateFailed),
    ):
        await coordinator._async_update_data()

    assert coordinator.data is previous
    mock_fetch.assert_awaited_once()


@pytest.mark.asyncio
async def test_season_results_uses_current_fallback_only_for_route_not_found(
    hass,
) -> None:
    coordinator = F1SeasonResultsCoordinator(
        hass,
        SEASON_RESULTS_URL,
        "Test Season Results Coordinator",
        session=MagicMock(),
        user_agent="ua",
        cache={},
        inflight={},
        persist_map={},
        persist_save=MagicMock(),
        season_source=_mock_data_coordinator(
            {"MRData": {"RaceTable": {"season": "2025", "Races": []}}}
        ),
    )
    urls: list[str] = []

    async def _fake_fetch(_hass, _session, url, **_kwargs):
        urls.append(url)
        if "/ergast/f1/2025/" in url:
            raise JolpicaRouteNotFoundError("missing season route")
        query = URL(url).query
        limit = int(query.get("limit") or "100")
        return {
            "MRData": {
                "total": "1",
                "limit": str(limit),
                "offset": "0",
                "RaceTable": {
                    "Races": [
                        {
                            "season": "2025",
                            "round": "1",
                            "Results": [
                                {
                                    "position": "1",
                                    "Driver": {"driverId": "driver_1"},
                                }
                            ],
                        }
                    ]
                },
            }
        }

    with patch(
        "custom_components.f1_sensor.__init__.fetch_json",
        AsyncMock(side_effect=_fake_fetch),
    ):
        data = await coordinator._async_update_data()

    assert len(data["MRData"]["RaceTable"]["Races"]) == 1
    assert len(urls) == 4
    assert sum("/ergast/f1/2025/" in url for url in urls) == 2
    assert sum("/ergast/f1/current/" in url for url in urls) == 2


@pytest.mark.asyncio
async def test_sprint_results_coordinator_keeps_all_120_rows(hass) -> None:
    coordinator = F1SprintResultsCoordinator(
        hass,
        SPRINT_RESULTS_URL,
        "Test Sprint Results Coordinator",
        session=MagicMock(),
        user_agent="ua",
        cache={},
        inflight={},
        ttl_seconds=5,
        persist_map={},
        persist_save=MagicMock(),
    )
    drivers = [f"driver_{index}" for index in range(120)]

    async def _fake_fetch_json(_hass, _session, url, **_kwargs):
        query = URL(url).query
        limit = int(query.get("limit") or "100")
        offset = int(query.get("offset") or "0")
        selected = drivers[offset : offset + limit]
        return {
            "MRData": {
                "total": "120",
                "limit": str(limit),
                "offset": str(offset),
                "RaceTable": {
                    "season": "2025",
                    "Races": [
                        {
                            "season": "2025",
                            "round": "6",
                            "SprintResults": [
                                {
                                    "position": str(offset + index + 1),
                                    "Driver": {"driverId": driver_id},
                                }
                                for index, driver_id in enumerate(selected)
                            ],
                        }
                    ],
                },
            }
        }

    mock_fetch = AsyncMock(side_effect=_fake_fetch_json)
    with pytest.MonkeyPatch().context() as monkeypatch:
        monkeypatch.setattr(
            "custom_components.f1_sensor.__init__.fetch_json",
            mock_fetch,
        )
        data = await coordinator._async_update_data()

    races = data["MRData"]["RaceTable"]["Races"]
    assert len(races) == 1
    assert len(races[0]["SprintResults"]) == 120
    assert mock_fetch.await_count == 3


@pytest.mark.asyncio
async def test_lap_position_progression_coordinator_paginates_and_merges_laps(
    hass,
) -> None:
    coordinator = F1LapPositionProgressionCoordinator(
        hass,
        _mock_data_coordinator(
            {"MRData": {"RaceTable": {"season": "2026", "Races": []}}}
        ),
        _mock_data_coordinator(_lap_position_season_payload()),
        _mock_data_coordinator({"MRData": {"RaceTable": {"Races": []}}}),
        "Test Lap Position Progression Coordinator",
        session=MagicMock(),
        user_agent="ua",
        cache={},
        inflight={},
        persist_map={},
        persist_save=MagicMock(),
    )

    async def _fake_fetch_json(_hass, _session, url, **_kwargs):
        query = URL(url).query
        requested_limit = int(query.get("limit") or "100")
        offset = int(query.get("offset") or "0")
        response_limit = min(3, requested_limit)
        all_timings = [
            ("1", {"driverId": "norris", "position": "1"}),
            ("1", {"driverId": "verstappen", "position": "2"}),
            ("2", {"driverId": "norris", "position": "2"}),
            ("2", {"driverId": "verstappen", "position": "1"}),
        ]
        selected = all_timings[offset : offset + response_limit]
        timings_by_lap = {}
        for lap_number, timing in selected:
            timings_by_lap.setdefault(lap_number, []).append(timing)
        laps = [
            {"number": lap_number, "Timings": timings}
            for lap_number, timings in timings_by_lap.items()
        ]
        return {
            "MRData": {
                "total": "4",
                "limit": str(response_limit),
                "offset": str(offset),
                "RaceTable": {
                    "season": "2026",
                    "round": "1",
                    "Races": [
                        {
                            "season": "2026",
                            "round": "1",
                            "raceName": "Australian Grand Prix",
                            "date": "2026-03-08",
                            "Laps": laps,
                        }
                    ],
                },
            }
        }

    mock_fetch = AsyncMock(side_effect=_fake_fetch_json)
    with pytest.MonkeyPatch().context() as monkeypatch:
        monkeypatch.setattr(
            "custom_components.f1_sensor.__init__.fetch_json",
            mock_fetch,
        )
        data = await coordinator.async_get_session("race:2026:1")

    session = data["session"]
    assert session["status"] == "available"
    assert session["labels"] == ["L1", "L2"]
    assert mock_fetch.await_count == 3

    drivers = {driver["code"]: driver for driver in session["drivers"]}
    assert drivers["NOR"]["positions"] == [1, 2]
    assert drivers["NOR"]["net_position_change"] == 1
    assert drivers["VER"]["positions"] == [2, 1]
    assert drivers["VER"]["net_position_change"] == -1
    assert session["series"]["series"][0]["data"] == [1, 2]


@pytest.mark.asyncio
async def test_lap_position_progression_coordinator_metadata_refresh_does_not_fetch_laps(
    hass,
) -> None:
    coordinator = F1LapPositionProgressionCoordinator(
        hass,
        _mock_data_coordinator(
            {"MRData": {"RaceTable": {"season": "2026", "Races": []}}}
        ),
        _mock_data_coordinator(_lap_position_season_payload()),
        _mock_data_coordinator({"MRData": {"RaceTable": {"Races": []}}}),
        "Test Lap Position Progression Coordinator",
        session=MagicMock(),
        user_agent="ua",
        cache={},
        inflight={},
        persist_map={},
        persist_save=MagicMock(),
    )
    mock_fetch = AsyncMock()

    with pytest.MonkeyPatch().context() as monkeypatch:
        monkeypatch.setattr(
            "custom_components.f1_sensor.__init__.fetch_json",
            mock_fetch,
        )
        data = await coordinator._async_update_data()

    assert data["data_mode"] == "metadata"
    assert data["session_data_type"] == "f1_sensor/lap_position/session"
    assert data["sessions"][0]["status"] == "available"
    assert data["sessions"][0]["drivers"] == []
    assert mock_fetch.await_count == 0


@pytest.mark.asyncio
async def test_lap_position_progression_coordinator_marks_pending_when_laps_missing(
    hass,
) -> None:
    coordinator = F1LapPositionProgressionCoordinator(
        hass,
        _mock_data_coordinator(None),
        _mock_data_coordinator(_lap_position_season_payload()),
        _mock_data_coordinator(None),
        "Test Lap Position Progression Coordinator",
        session=MagicMock(),
        user_agent="ua",
        cache={},
        inflight={},
        persist_map={},
        persist_save=MagicMock(),
    )
    mock_fetch = AsyncMock(
        return_value={
            "MRData": {
                "total": "0",
                "limit": "1",
                "offset": "0",
                "RaceTable": {"Races": []},
            }
        }
    )
    with pytest.MonkeyPatch().context() as monkeypatch:
        monkeypatch.setattr(
            "custom_components.f1_sensor.__init__.fetch_json",
            mock_fetch,
        )
        data = await coordinator.async_get_session("race:2026:1")

    assert data["session"]["status"] == "pending"
    assert data["session"]["reason"]
    assert mock_fetch.await_args.kwargs["ttl_seconds"] == coordinator._ttl_pending


@pytest.mark.asyncio
async def test_lap_position_failure_reuses_only_previous_complete_session(hass) -> None:
    coordinator = F1LapPositionProgressionCoordinator(
        hass,
        _mock_data_coordinator(None),
        _mock_data_coordinator(_lap_position_season_payload()),
        _mock_data_coordinator(None),
        "Test Lap Position Progression Coordinator",
        session=MagicMock(),
        user_agent="ua",
        cache={},
        inflight={},
        persist_map={},
        persist_save=MagicMock(),
    )
    previous = {
        "key": "race:2026:1",
        "status": "available",
        "labels": ["L1"],
        "drivers": [{"driver_id": "norris", "positions": [1]}],
        "series": {"labels": ["L1"], "series": []},
    }
    coordinator._session_payload_cache["race:2026:1"] = previous

    with patch(
        "custom_components.f1_sensor.__init__.fetch_json",
        AsyncMock(side_effect=JolpicaPaginationError("incomplete laps")),
    ):
        data = await coordinator.async_get_session("race:2026:1")

    assert data["cached"] is True
    assert data["session"] is previous
    assert data["warning"] == "incomplete laps"


@pytest.mark.asyncio
async def test_lap_position_failure_without_complete_cache_returns_error(hass) -> None:
    coordinator = F1LapPositionProgressionCoordinator(
        hass,
        _mock_data_coordinator(None),
        _mock_data_coordinator(_lap_position_season_payload()),
        _mock_data_coordinator(None),
        "Test Lap Position Progression Coordinator",
        session=MagicMock(),
        user_agent="ua",
        cache={},
        inflight={},
        persist_map={},
        persist_save=MagicMock(),
    )

    with patch(
        "custom_components.f1_sensor.__init__.fetch_json",
        AsyncMock(side_effect=JolpicaPaginationError("incomplete laps")),
    ):
        data = await coordinator.async_get_session("race:2026:1")

    assert data["status"] == "error"
    assert data["session"]["status"] == "error"
    assert data["session"]["labels"] == []


@pytest.mark.asyncio
async def test_lap_metadata_rejects_previous_sprint_without_calendar(hass):
    races = _lap_position_season_payload()
    table = races["MRData"]["RaceTable"]
    table["season"] = table["Races"][0]["season"] = "2027"
    coordinator = F1LapPositionProgressionCoordinator(
        hass,
        _mock_data_coordinator(None),
        _mock_data_coordinator(races),
        _mock_data_coordinator(_lap_position_season_payload()),
        "Lap positions",
    )
    metadata = await coordinator._async_update_data()
    assert [session["key"] for session in metadata["sessions"]] == ["race:2027:1"]
    assert (await coordinator.async_get_session("sprint:2027:1"))[
        "status"
    ] == "not_found"


@pytest.mark.asyncio
async def test_lap_metadata_clears_when_both_results_expire(hass):
    calendar = _mock_data_coordinator(_lap_position_season_payload())
    races = _mock_data_coordinator(_lap_position_season_payload())
    sprints = _mock_data_coordinator(_lap_position_season_payload())
    coordinator = F1LapPositionProgressionCoordinator(
        hass, calendar, races, sprints, "Lap positions"
    )
    coordinator._handle_results_update()
    assert {session["key"] for session in coordinator.data["sessions"]} == {
        "race:2026:1",
        "sprint:2026:1",
    }
    coordinator.async_start()
    races.data = None
    coordinator._handle_results_update()
    sprints.data = None
    coordinator._handle_results_update()
    assert coordinator.data["sessions"] == []
    calendar.data = {"MRData": {"RaceTable": {"season": "2027", "Races": []}}}
    calendar.async_add_listener.call_args.args[0]()
    coordinator.async_stop()
    assert coordinator.data["season"] == "2027"
    assert coordinator.data["sessions"] == []


@pytest.mark.asyncio
async def test_lap_position_progression_coordinator_marks_sprints_unsupported(
    hass,
) -> None:
    sprint_payload = {
        "MRData": {
            "RaceTable": {
                "season": "2026",
                "Races": [
                    {
                        "season": "2026",
                        "round": "5",
                        "raceName": "Chinese Grand Prix",
                        "SprintResults": [_lap_position_result("norris", "NOR", 1, 2)],
                    }
                ],
            }
        }
    }
    coordinator = F1LapPositionProgressionCoordinator(
        hass,
        _mock_data_coordinator(None),
        _mock_data_coordinator({"MRData": {"RaceTable": {"Races": []}}}),
        _mock_data_coordinator(sprint_payload),
        "Test Lap Position Progression Coordinator",
        session=MagicMock(),
        user_agent="ua",
        cache={},
        inflight={},
        persist_map={},
        persist_save=MagicMock(),
    )

    data = await coordinator._async_update_data()

    assert data["sessions"] == [
        {
            "key": "sprint:2026:5",
            "type": "sprint",
            "status": "unsupported",
            "source": "jolpica_sprint_results",
            "reason": (
                "Jolpica exposes sprint classification but not sprint "
                "lap-by-lap positions"
            ),
            "season": "2026",
            "round": "5",
            "race_name": "Chinese Grand Prix",
            "date": None,
            "total_laps": None,
            "driver_count": 1,
            "labels": [],
            "drivers": [],
            "series": {"labels": [], "series": []},
        }
    ]


@pytest.mark.asyncio
async def test_lap_position_progression_coordinator_no_spoiler_blocks_uncached_session(
    hass,
) -> None:
    coordinator = F1LapPositionProgressionCoordinator(
        hass,
        _mock_data_coordinator(None),
        _mock_data_coordinator(_lap_position_season_payload()),
        _mock_data_coordinator(None),
        "Test Lap Position Progression Coordinator",
        session=MagicMock(),
        user_agent="ua",
        cache={},
        inflight={},
        persist_map={},
        persist_save=MagicMock(),
    )
    coordinator.data = None
    mock_fetch = AsyncMock(
        return_value={
            "MRData": {
                "total": "2",
                "limit": "100",
                "offset": "0",
                "RaceTable": {
                    "Races": [
                        {
                            "Laps": [
                                {
                                    "number": "1",
                                    "Timings": [
                                        {"driverId": "norris", "position": "1"},
                                        {"driverId": "verstappen", "position": "2"},
                                    ],
                                }
                            ]
                        }
                    ]
                },
            }
        }
    )
    with pytest.MonkeyPatch().context() as monkeypatch:
        monkeypatch.setattr(
            "custom_components.f1_sensor.__init__.fetch_json",
            mock_fetch,
        )
        monkeypatch.setattr(
            "custom_components.f1_sensor.__init__._is_no_spoiler_jolpica_blocked",
            lambda _coord: True,
        )
        data = await coordinator.async_get_session("race:2026:1")

    assert data["status"] == "blocked"
    assert data["session"]["status"] == "blocked"
    assert mock_fetch.await_count == 0


@pytest.mark.asyncio
async def test_lap_position_progression_coordinator_no_spoiler_keeps_previous_data(
    hass,
) -> None:
    previous_session = {
        "key": "race:2026:1",
        "type": "race",
        "status": "available",
        "season": "2026",
        "round": "1",
        "race_name": "Australian Grand Prix",
        "drivers": [{"code": "NOR", "positions": [1]}],
        "labels": ["L1"],
        "series": {"labels": ["L1"], "series": []},
    }
    coordinator = F1LapPositionProgressionCoordinator(
        hass,
        _mock_data_coordinator(None),
        _mock_data_coordinator(_lap_position_season_payload()),
        _mock_data_coordinator(None),
        "Test Lap Position Progression Coordinator",
        session=MagicMock(),
        user_agent="ua",
        cache={},
        inflight={},
        persist_map={},
        persist_save=MagicMock(),
    )
    coordinator._session_payload_cache["race:2026:1"] = previous_session
    mock_fetch = AsyncMock(
        return_value={
            "MRData": {
                "total": "0",
                "limit": "100",
                "offset": "0",
                "RaceTable": {"Races": []},
            }
        }
    )
    with pytest.MonkeyPatch().context() as monkeypatch:
        monkeypatch.setattr(
            "custom_components.f1_sensor.__init__.fetch_json",
            mock_fetch,
        )
        monkeypatch.setattr(
            "custom_components.f1_sensor.__init__._is_no_spoiler_jolpica_blocked",
            lambda _coord: True,
        )
        data = await coordinator.async_get_session("race:2026:1")

    assert data["cached"] is True
    assert data["session"] is previous_session
    assert mock_fetch.await_count == 0


@pytest.mark.asyncio
async def test_fia_documents_timeout_never_uses_a_different_season(hass) -> None:
    race_coordinator = MagicMock()
    race_coordinator.data = _future_race_payload()
    coordinator = FiaDocumentsCoordinator(
        hass,
        race_coordinator,
        session=MagicMock(),
        cache={},
        inflight={},
        persist_map={},
        persist_save=MagicMock(),
    )

    mock_fetch = AsyncMock(side_effect=TimeoutError)
    with pytest.MonkeyPatch().context() as monkeypatch:
        monkeypatch.setattr(
            "custom_components.f1_sensor.__init__.fetch_text",
            mock_fetch,
        )
        with pytest.raises(UpdateFailed, match="season page for 2026 is unavailable"):
            await coordinator._get_season_url("2026")


@pytest.mark.asyncio
async def test_fia_documents_fetch_timeout_maps_to_update_failed(hass) -> None:
    race_coordinator = MagicMock()
    race_coordinator.data = _future_race_payload()
    coordinator = FiaDocumentsCoordinator(
        hass,
        race_coordinator,
        session=MagicMock(),
        cache={},
        inflight={},
        persist_map={},
        persist_save=MagicMock(),
    )

    mock_fetch = AsyncMock(side_effect=TimeoutError)
    with pytest.MonkeyPatch().context() as monkeypatch:
        monkeypatch.setattr(
            coordinator,
            "_get_season_url",
            AsyncMock(return_value="https://fia.example/2026"),
        )
        monkeypatch.setattr(
            "custom_components.f1_sensor.__init__.fetch_text",
            mock_fetch,
        )
        with pytest.raises(UpdateFailed, match="Error fetching FIA documents"):
            await coordinator._async_update_data()


async def test_fia_documents_refresh_after_schedule_recovers(hass, monkeypatch) -> None:
    schedule = _future_race_payload()
    race_coordinator = DataUpdateCoordinator(
        hass,
        logging.getLogger(__name__),
        config_entry=None,
        name="Race schedule",
        update_method=AsyncMock(
            side_effect=[UpdateFailed("Jolpica timeout"), schedule]
        ),
    )
    coordinator = FiaDocumentsCoordinator(hass, race_coordinator, session=MagicMock())
    fetch = AsyncMock(
        side_effect=[
            '<a href="/documents/season/season-2026-1234">2026</a>',
            '<a href="/sites/default/files/decision.pdf">Decision</a>',
        ]
    )
    monkeypatch.setattr("custom_components.f1_sensor.__init__.fetch_text", fetch)

    coordinator.async_start()
    try:
        await race_coordinator.async_refresh()
        await coordinator.async_refresh()
        assert coordinator.data["event_key"] is None
        fetch.assert_not_awaited()

        await race_coordinator.async_refresh()
        await hass.async_block_till_done()

        assert coordinator.data["event_key"] == "2026_1"
        assert [doc["name"] for doc in coordinator.data["documents"]] == ["Decision"]
        assert fetch.await_count == 2
    finally:
        await coordinator.async_close()


@pytest.mark.asyncio
async def test_live_session_coordinator_fetch_index_timeout_returns_none(hass) -> None:
    timeout_session = _TimeoutSession()
    coordinator = LiveSessionCoordinator(hass, 2026, session=timeout_session)

    payload = await coordinator._fetch_index()

    assert payload is None
    assert timeout_session.calls
    assert coordinator.last_http_status is None


@pytest.mark.asyncio
async def test_live_session_coordinator_skips_archive_without_f1tv_auth(hass) -> None:
    timeout_session = _TimeoutSession()
    coordinator = LiveSessionCoordinator(
        hass,
        2026,
        session=timeout_session,
        archive_client=F1ArchiveClient(timeout_session, ""),
    )

    payload = await coordinator._fetch_index()

    assert payload is None
    assert timeout_session.calls == []
    assert coordinator.last_http_status == 401
