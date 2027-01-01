"""Acceptance tests for Phase 3 history and new data models."""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path
from time import monotonic
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from custom_components.f1_sensor import history
from custom_components.f1_sensor.history import HistoryService, LapAnalysisStore
from custom_components.f1_sensor.jolpica import JolpicaError, JolpicaRateLimitError
from custom_components.f1_sensor.models.history import (
    LapQuality,
    _as_float,
    _as_int,
    assess_lap_quality,
    normalize_lap_record,
)
from custom_components.f1_sensor.providers import ProviderRegistry
from custom_components.f1_sensor.schedule_laps import scheduled_laps_query_url

FIXTURES = Path(__file__).parent / "fixtures"


def _service(hass, *, cache=None) -> HistoryService:
    return HistoryService(
        hass,
        AsyncMock(),
        cache={} if cache is None else cache,
        inflight={},
        persisted={},
        persist_save=lambda: None,
        registry=ProviderRegistry(),
    )


def test_lap_quality_matches_local_contract_cases() -> None:
    cases = json.loads(
        (FIXTURES / "lap_quality_cases.json").read_text(encoding="utf-8")
    )

    for case in cases:
        quality = assess_lap_quality(**case["input"])
        assert isinstance(quality, LapQuality)
        assert quality.clean is case["expected"]["clean"], case["name"]
        assert quality.confidence == case["expected"]["confidence"], case["name"]
        assert list(quality.reasons) == case["expected"]["reasons"], case["name"]


def test_history_scalar_parsers_reject_malformed_values() -> None:
    assert _as_float("bad:time") is None
    assert _as_float(object()) is None
    assert _as_int("bad") is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("now", "expected_final"),
    [
        ("2026-12-31T23:59:59Z", False),
        ("2027-01-01T00:00:00Z", True),
    ],
)
async def test_history_catalog_uses_jolpica_as_only_historical_source(
    hass, monkeypatch, freezer, now, expected_final
) -> None:
    freezer.move_to(now)
    payload = {
        "MRData": {
            "total": "1",
            "limit": "100",
            "offset": "0",
            "RaceTable": {
                "season": "2026",
                "Races": [
                    {
                        "season": "2026",
                        "round": "1",
                        "raceName": "Bahrain Grand Prix",
                        "Circuit": {
                            "circuitId": "bahrain",
                            "circuitName": "Bahrain International Circuit",
                            "Location": {"country": "Bahrain", "locality": "Sakhir"},
                        },
                        "date": "2026-03-08",
                        "time": "15:00:00Z",
                        "FirstPractice": {
                            "date": "2026-03-06",
                            "time": "11:30:00Z",
                        },
                        "SprintQualifying": {
                            "date": "2026-03-06",
                            "time": "15:30:00Z",
                        },
                        "Sprint": {"date": "2026-03-07", "time": "11:00:00Z"},
                        "Qualifying": {
                            "date": "2026-03-07",
                            "time": "15:00:00Z",
                        },
                    }
                ],
            },
        }
    }
    fetch = AsyncMock(return_value=payload)
    monkeypatch.setattr("custom_components.f1_sensor.history.fetch_json", fetch)

    catalog = await _service(hass).async_get_catalog(2026)

    assert catalog["coverage"] == {
        "provider": "jolpica",
        "historical_source": "jolpica_only",
        "results": "session_dependent",
        "lap_times": "race_only",
        "speed_traps": "not_available_from_jolpica",
        "minisectors": "not_available_from_jolpica",
        "final": expected_final,
    }
    sessions = catalog["meetings"][0]["sessions"]
    assert [session["kind"] for session in sessions] == [
        "practice",
        "sprint_qualifying",
        "sprint",
        "qualifying",
        "race",
    ]
    assert sessions[-1]["coverage"]["lap_times"] == "available"
    assert sessions[0]["coverage"]["results"] == "on_demand"
    assert sessions[1]["coverage"]["results"] == "on_demand"
    assert sessions[0]["final"] is False
    assert fetch.await_args.kwargs["params"] == {"limit": 100, "offset": 0}


@pytest.mark.asyncio
async def test_history_results_explain_unsupported_sessions(hass) -> None:
    result = await _service(hass).async_get_session_results(
        year=2026,
        session_key="jolpica:2026:1:practice:Practice 1",
        round_number=1,
        session_type="Practice 1",
    )

    assert result["results"] == []
    assert result["coverage"]["reason"] == (
        "session_results_not_available_from_jolpica"
    )
    assert result["coverage"]["results"] == "not_available"


def _alpha_archive_calendar(race_changes=None):
    race = {
        "season": "2026",
        "round": "1",
        "raceName": "Australian Grand Prix",
        "Circuit": {"circuitId": "albert_park"},
        "date": "2026-03-08",
        "time": "04:00:00Z",
        "FirstPractice": {"date": "2026-03-06", "time": "01:30:00Z"},
        "SecondPractice": {"date": "2026-03-06", "time": "05:00:00Z"},
        "ThirdPractice": {"date": "2026-03-07", "time": "01:30:00Z"},
        "SprintShootout": {"date": "2026-03-06", "time": "06:30:00Z"},
        "Sprint": {"date": "2026-03-07", "time": "05:00:00Z"},
    }
    race.update(race_changes or {})
    return {"MRData": {"RaceTable": {"season": "2026", "Races": [race]}}}


_FP1 = {
    "year": 2026,
    "session_key": "jolpica:2026:1:practice:Practice 1",
    "round_number": 1,
    "session_type": "practice",
}


@pytest.fixture
def alpha_archive_engine(monkeypatch):
    engine = SimpleNamespace(async_get_results=AsyncMock(return_value={"results": []}))
    factory = AsyncMock(return_value=engine)
    monkeypatch.setattr(history, "async_get_alpha_archive", factory)
    return factory, engine.async_get_results


@pytest.mark.parametrize("canonical", [False, True])
async def test_history_archive_sprint_shootout_alias_preserves_session_identity(
    hass, monkeypatch, freezer, alpha_archive_engine, canonical
) -> None:
    freezer.move_to("2026-03-08T00:00:00Z")
    canonical_session = {
        "SprintQualifying": {"date": "2026-03-07", "time": "01:30:00Z"}
    }
    fetch = AsyncMock(
        return_value=_alpha_archive_calendar(canonical_session if canonical else None)
    )
    monkeypatch.setattr(history, "fetch_json", fetch)
    service = _service(hass)

    catalog = await service.async_get_catalog(2026)
    sprint_qualifying = [
        session
        for session in catalog["meetings"][0]["sessions"]
        if session["kind"] == "sprint_qualifying"
    ]
    assert len(sprint_qualifying) == 1
    selected = sprint_qualifying[0]
    assert (
        selected["session_key"] == "jolpica:2026:1:sprint_qualifying:Sprint Qualifying"
    )
    assert selected["date"] == ("2026-03-07" if canonical else "2026-03-06")
    assert selected["coverage"]["results"] == "on_demand"
    await service.async_get_archive_results(
        year=2026,
        session_key=selected["session_key"],
        round_number=1,
        session_type="sprint_qualifying",
    )
    assert alpha_archive_engine[1].await_args.kwargs["code"] == "SQ"


@pytest.mark.parametrize(
    "request_changes",
    [
        {"session_key": 42},
        {"session_key": "jolpica:2026:1:practice:Practice 4"},
        {"round_number": 2},
        {"year": 2025},
        {"session_type": "sprint_qualifying"},
        {"session_type": "Practice 1"},
    ],
)
async def test_history_archive_rejects_mismatched_selection_without_network(
    hass, monkeypatch, alpha_archive_engine, request_changes
) -> None:
    fetch = AsyncMock()
    monkeypatch.setattr(history, "fetch_json", fetch)

    result = await _service(hass).async_get_archive_results(**(_FP1 | request_changes))

    assert result["coverage"]["reason"] == "session_unverified"
    fetch.assert_not_awaited()
    alpha_archive_engine[0].assert_not_awaited()


@pytest.mark.parametrize(
    ("race_changes", "duplicate", "reason"),
    [
        ({"round": None}, False, "session_unverified"),
        ({"season": "2025"}, False, "session_unverified"),
        ({"Circuit": {}}, False, "session_unverified"),
        ({"FirstPractice": {"date": "2026-03-06"}}, False, "session_unverified"),
        ({"FirstPractice": None}, False, "session_unverified"),
        ({}, True, "session_unverified"),
        ({"is_cancelled": True}, False, "session_cancelled"),
        (
            {
                "FirstPractice": {
                    "date": "2026-03-06",
                    "time": "01:30:00Z",
                    "cancelled": True,
                }
            },
            False,
            "session_cancelled",
        ),
    ],
)
async def test_history_archive_requires_verified_scheduled_pass(
    hass, monkeypatch, alpha_archive_engine, race_changes, duplicate, reason
) -> None:
    payload = _alpha_archive_calendar(race_changes)
    if duplicate:
        races = payload["MRData"]["RaceTable"]["Races"]
        races.append(dict(races[0]))
    monkeypatch.setattr(history, "fetch_json", AsyncMock(return_value=payload))

    result = await _service(hass).async_get_archive_results(**_FP1)

    assert result["coverage"]["reason"] == reason
    alpha_archive_engine[0].assert_not_awaited()


async def test_history_archive_circuit_date_gates_even_for_explicit_refresh(
    hass, monkeypatch, freezer, alpha_archive_engine
) -> None:
    # 23:30 UTC on March 5 is already March 6 in Melbourne.
    fetch = AsyncMock(
        return_value=_alpha_archive_calendar(
            {
                "FirstPractice": {"date": "2026-03-05", "time": "23:30:00Z"},
            }
        )
    )
    monkeypatch.setattr(history, "fetch_json", fetch)
    service = _service(hass)
    freezer.move_to("2026-03-06T12:59:59Z")
    result = await service.async_get_archive_results(**_FP1, force_refresh=True)
    assert result["coverage"]["results"] == "not_yet_available"
    assert result["retry_at"] == "2026-03-06T13:00:00+00:00"
    assert fetch.await_args.kwargs["force_refresh"] is False
    alpha_archive_engine[0].assert_not_awaited()

    freezer.move_to("2026-03-06T13:00:00Z")
    await service.async_get_archive_results(**_FP1, force_refresh=True)
    alpha_archive_engine[1].assert_awaited_once_with(
        **_FP1,
        code="FP1",
        session_date=date(2026, 3, 6),
        round_id=None,
    )


@pytest.mark.parametrize(
    ("error", "reason", "retry_at"),
    [
        (JolpicaError("down"), "catalog_unavailable", "2026-03-08T00:05:00+00:00"),
        (
            JolpicaRateLimitError("wait", retry_after=600, source="server"),
            "rate_limited",
            "2026-03-08T00:10:00+00:00",
        ),
    ],
)
async def test_history_archive_catalog_failure_differs_from_empty_provider_results(
    hass, monkeypatch, freezer, alpha_archive_engine, error, reason, retry_at
) -> None:
    freezer.move_to("2026-03-08T00:00:00Z")
    monkeypatch.setattr(history, "fetch_json", AsyncMock(side_effect=error))
    result = await _service(hass).async_get_archive_results(**_FP1)
    assert result["coverage"]["results"] == "provider_unavailable"
    assert result["coverage"]["reason"] == reason
    assert result["retry_at"] == retry_at
    alpha_archive_engine[0].assert_not_awaited()


@pytest.mark.parametrize("practice", [1, 2, 3])
async def test_history_archive_selects_exact_practice_code(
    hass, monkeypatch, freezer, alpha_archive_engine, practice
) -> None:
    freezer.move_to("2026-03-09T00:00:00Z")
    monkeypatch.setattr(
        history, "fetch_json", AsyncMock(return_value=_alpha_archive_calendar())
    )
    session_key = f"jolpica:2026:1:practice:Practice {practice}"
    await _service(hass).async_get_archive_results(
        **(_FP1 | {"session_key": session_key})
    )
    assert alpha_archive_engine[1].await_args.kwargs["code"] == f"FP{practice}"


@pytest.mark.parametrize(
    ("racing_page", "sprint_page", "expected"),
    [
        ("match", None, "round_AB123"),
        (None, "match", "round_AB123"),
        ("match", "match", "round_AB123"),
        ("match", "different_id", None),
        ("expired", None, None),
        ("wrong_day", None, None),
        ("wrong_round", None, None),
        ("cancelled", None, None),
        ("invalid_page", None, None),
    ],
)
async def test_history_archive_reuses_only_verified_existing_alpha_schedule(
    hass, monkeypatch, freezer, alpha_archive_engine, racing_page, sprint_page, expected
) -> None:
    freezer.move_to("2026-03-09T00:00:00Z")
    monkeypatch.setattr(
        history, "fetch_json", AsyncMock(return_value=_alpha_archive_calendar())
    )
    cache = {}
    for code, page in (("R", racing_page), ("SR", sprint_page)):
        if page is None:
            continue
        timestamp = "2026-03-08T04:00:00Z" if code == "R" else "2026-03-07T05:00:00Z"
        if page == "wrong_day":
            timestamp = "2026-03-07T04:00:00Z"
        round_number = 2 if page == "wrong_round" else 1
        round_id = "round_XYZ456" if page == "different_id" else "round_AB123"
        cache[scheduled_laps_query_url(2026, code)] = (
            monotonic() + (-1 if page == "expired" else 3600),
            {
                "metadata": {"total_pages": 2 if page == "invalid_page" else 1},
                "data": [
                    {
                        "type": code,
                        "timestamp": timestamp,
                        "is_cancelled": page == "cancelled",
                        "round": {
                            "id": round_id,
                            "number": round_number,
                            "is_cancelled": False,
                        },
                    }
                ],
            },
        )
    await _service(hass, cache=cache).async_get_archive_results(**_FP1)
    assert alpha_archive_engine[1].await_args.kwargs["round_id"] == expected


@pytest.mark.asyncio
async def test_history_results_normalize_jolpica_classification(
    hass, monkeypatch
) -> None:
    payload = {
        "MRData": {
            "total": "1",
            "limit": "100",
            "offset": "0",
            "RaceTable": {
                "season": "2026",
                "round": "1",
                "Races": [
                    {
                        "season": "2026",
                        "round": "1",
                        "Results": [
                            {
                                "number": "4",
                                "position": "1",
                                "grid": "2",
                                "points": "25",
                                "Driver": {
                                    "driverId": "norris",
                                    "code": "NOR",
                                    "givenName": "Lando",
                                    "familyName": "Norris",
                                },
                                "Constructor": {
                                    "constructorId": "mclaren",
                                    "name": "McLaren",
                                },
                                "laps": "57",
                                "status": "Finished",
                                "Time": {"time": "1:31:42.123"},
                            }
                        ],
                    }
                ],
            },
        }
    }
    monkeypatch.setattr(
        "custom_components.f1_sensor.history.fetch_json",
        AsyncMock(return_value=payload),
    )

    result = await _service(hass).async_get_session_results(
        year=2026,
        session_key="jolpica:2026:1:race:Race",
        round_number=1,
        session_type="Race",
    )

    assert result["results"][0] == {
        "driver_id": "norris",
        "driver_number": 4,
        "driver_name": "Lando Norris",
        "driver_acronym": "NOR",
        "constructor_id": "mclaren",
        "constructor_name": "McLaren",
        "position": 1,
        "grid": 2,
        "points": 25.0,
        "status": "classified",
        "status_detail": "Finished",
        "laps": 57,
        "duration": "1:31:42.123",
        "gap_to_leader": "1:31:42.123",
        "q1": None,
        "q2": None,
        "q3": None,
        "fastest_lap_time": None,
        "fastest_lap_number": None,
        "fastest_lap_rank": None,
    }
    assert result["coverage"]["provider"] == "jolpica"
    assert result["coverage"]["results"] == "available"


@pytest.mark.asyncio
async def test_history_race_laps_are_complete_and_telemetry_limits_are_explicit(
    hass, monkeypatch
) -> None:
    probe = {
        "MRData": {
            "total": "2",
            "limit": "1",
            "offset": "0",
            "RaceTable": {
                "season": "2026",
                "round": "1",
                "Races": [
                    {
                        "season": "2026",
                        "round": "1",
                        "Laps": [
                            {
                                "number": "1",
                                "Timings": [
                                    {
                                        "driverId": "norris",
                                        "position": "1",
                                        "time": "1:36.000",
                                    }
                                ],
                            }
                        ],
                    }
                ],
            },
        }
    }
    full = {
        "MRData": {
            "total": "2",
            "limit": "100",
            "offset": "0",
            "RaceTable": {
                "season": "2026",
                "round": "1",
                "Races": [
                    {
                        "season": "2026",
                        "round": "1",
                        "Laps": [
                            {
                                "number": "1",
                                "Timings": [
                                    {
                                        "driverId": "norris",
                                        "position": "1",
                                        "time": "1:36.000",
                                    },
                                    {
                                        "driverId": "piastri",
                                        "position": "2",
                                        "time": "1:36.500",
                                    },
                                ],
                            }
                        ],
                    }
                ],
            },
        }
    }
    fetch = AsyncMock(side_effect=[probe, full])
    monkeypatch.setattr("custom_components.f1_sensor.history.fetch_json", fetch)

    laps = await _service(hass).async_get_laps(
        year=2026,
        round_number=1,
        session_type="Race",
    )

    assert laps["lap_summary"] == {
        "total": 2,
        "timed": 2,
        "drivers": 2,
        "first_lap": 1,
        "last_lap": 1,
    }
    assert laps["laps"][0] == {
        "provider": "jolpica",
        "driver_id": "norris",
        "lap_number": 1,
        "position": 1,
        "lap_duration": 96.0,
    }
    assert laps["coverage"] == {
        "provider": "jolpica",
        "lap_times": "available",
        "positions": "available",
        "speed_traps": "not_available_from_jolpica",
        "sectors": "not_available_from_jolpica",
        "minisectors": "not_available_from_jolpica",
        "lap_quality": "timing_only",
        "final": True,
    }
    assert fetch.await_count == 2


@pytest.mark.asyncio
async def test_history_laps_do_not_query_non_race_sessions(hass, monkeypatch) -> None:
    fetch = AsyncMock()
    monkeypatch.setattr("custom_components.f1_sensor.history.fetch_json", fetch)

    laps = await _service(hass).async_get_laps(
        year=2026,
        round_number=1,
        session_type="Qualifying",
    )

    fetch.assert_not_awaited()
    assert laps["laps"] == []
    assert laps["coverage"]["lap_times"] == "not_available_for_session"


def test_speed_traps_and_minisectors_normalize_for_live_and_replay() -> None:
    live = normalize_lap_record(
        {
            "RacingNumber": "4",
            "NumberOfLaps": 12,
            "LastLapTime": {"Value": "1:29.500"},
            "Sectors": {
                "0": {"Value": "29.500", "Segments": {"0": {"Status": 2048}}},
                "1": {"Value": "30.000", "Segments": {"0": {"Status": 2049}}},
                "2": {"Value": "30.000", "Segments": {"0": {"Status": 2051}}},
            },
            "Speeds": {
                "I1": {"Value": "301"},
                "I2": {"Value": "287"},
                "FL": {"Value": "299"},
                "ST": {"Value": "318"},
            },
        },
        provider="f1_live",
        session_type="Qualifying",
    )
    replay = normalize_lap_record(
        live.source_payload,
        provider="replay",
        session_type="Qualifying",
    )

    assert live.speed_traps.as_dict() == {
        "i1": 301.0,
        "i2": 287.0,
        "finish": 299.0,
        "straight": 318.0,
    }
    assert replay.minisectors == live.minisectors
    assert {live.provider, replay.provider} == {"f1_live", "replay"}


def test_live_lap_analysis_resets_between_sessions() -> None:
    callbacks: dict[str, object] = {}

    class Bus:
        def subscribe(self, stream, callback):
            callbacks[stream] = callback
            return lambda: callbacks.pop(stream, None)

    store = LapAnalysisStore(Bus(), source_provider=lambda: "f1_live")
    assert set(callbacks) == {
        "RaceControlMessages",
        "SessionInfo",
        "TimingData",
        "TrackStatus",
    }
    callbacks["SessionInfo"]({"Key": 10, "Name": "Qualifying", "Type": "Qualifying"})
    callbacks["TimingData"](
        {
            "Lines": {
                "4": {
                    "NumberOfLaps": 1,
                    "LastLapTime": {"Value": "1:30.000"},
                    "Sectors": {
                        "0": {
                            "Value": "30.000",
                            "Segments": {"0": {"Status": 2048}},
                        },
                        "1": {"Value": "30.000"},
                        "2": {"Value": "30.000"},
                    },
                    "Speeds": {"ST": {"Value": "320"}},
                }
            }
        }
    )

    first = store.snapshot()
    assert first["session_id"] == "10:Qualifying"
    assert first["lap_quality"]["total"] == 1
    assert first["coverage"] == {
        "speed_traps": "available",
        "minisectors": "available",
    }

    callbacks["SessionInfo"]({"Key": 11, "Name": "Race", "Type": "Race"})

    second = store.snapshot()
    assert second["session_id"] == "11:Race"
    assert second["laps"] == []
    assert second["lap_quality"]["total"] == 0


def test_integration_contains_no_removed_history_provider_references() -> None:
    integration = Path(__file__).resolve().parents[1]
    source = "\n".join(
        path.read_text(encoding="utf-8", errors="ignore")
        for path in integration.rglob("*")
        if path.is_file()
        and "__pycache__" not in path.parts
        and path.suffix in {".py", ".js", ".json", ".md"}
    ).lower()

    for removed_name in ("open" + "f1", "fast" + "f1"):
        assert removed_name not in source
