"""Race grid corrections in delayed live timing and driver projections."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from custom_components.f1_sensor import LiveDriversCoordinator
from custom_components.f1_sensor.starting_grid import StartingGridCoordinator


def _positions(drivers):
    return {
        rn: row["lap_history"]["grid_position"]
        for rn, row in drivers._state["drivers"].items()
    }


def _reference(drivers):
    grid = drivers.modular_starting_grid_reference
    return {row["racing_number"]: row["grid_position"] for row in grid["grid"]}


@pytest.mark.parametrize("line_first", [False, True])
async def test_singapore_sprint_prestart_correction(hass, line_first):
    """The two sides of the duplicate can arrive in either order."""
    drivers = LiveDriversCoordinator(hass, SimpleNamespace(data={}))
    drivers._on_sessioninfo({"Key": 11383, "Name": "Sprint", "Type": "Race"})
    drivers._merge_sessionstatus({"Status": "Inactive"})
    drivers._merge_timingapp({"Lines": {"1": {"Line": 1, "GridPos": "1"}}})
    correction = {"1": {"Line": 5}}
    pole = {"3": {"Line": 1, "GridPos": "1"}}
    for lines in [correction, pole] if line_first else [pole, correction]:
        drivers._merge_timingapp({"Lines": lines})
    assert _positions(drivers) == {"1": "5", "3": "1"}
    assert _reference(drivers) == {"1": 5, "3": 1}

    drivers._merge_sessionstatus({"Status": "Started"})
    drivers._merge_timingapp({"Lines": {"1": {"Line": 6, "GridPos": "1"}}})
    drivers._merge_sessionstatus({"Status": "Inactive"})
    drivers._merge_timingapp({"Lines": {"1": {"Line": 7}}})
    assert _positions(drivers) == {"1": "5", "3": "1"}
    assert _reference(drivers) == {"1": 5, "3": 1}
    await drivers.async_close()


async def test_unresolved_grid_is_not_replaced_by_running_order(hass):
    drivers = LiveDriversCoordinator(hass, SimpleNamespace(data={}))
    drivers._on_sessioninfo({"Key": 11383, "Type": "Race"})
    drivers._merge_sessionstatus({"Status": "Started"})
    drivers._merge_timingapp(
        {
            "Lines": {
                "1": {"Line": 6, "GridPos": "1"},
                "3": {"Line": 1, "GridPos": 1},
                "7": {"GridPos": 0, "Line": 19},
                "9": {"GridPos": "0", "Line": 20},
            }
        }
    )
    drivers._merge_timingdata({"Lines": {"1": {"Position": "6"}}})
    drivers._on_driver_race_info({"3": {"Position": "2"}})
    assert _positions(drivers) == {"1": None, "3": None, "7": "0", "9": "0"}
    assert drivers.modular_starting_grid_reference is None
    drivers._merge_timingdata({"Lines": {"1": {"NumberOfLaps": 2}}})
    drivers._merge_timingapp({"Lines": {"1": {"GridPos": 5}}})
    assert _positions(drivers) == {"1": "5", "3": "1", "7": "0", "9": "0"}
    assert _reference(drivers) == {"1": 5, "3": 1, "7": 0, "9": 0}
    await drivers.async_close()


@pytest.mark.parametrize("archive_first", [False, True])
async def test_late_grid_reuses_matching_archive_recovery(hass, archive_first):
    """A delayed driver feed may see the collision before or after recovery."""
    session = SimpleNamespace(data={})
    grid = StartingGridCoordinator(hass, session, session=AsyncMock())
    drivers = LiveDriversCoordinator(hass, session, starting_grid=grid)
    info = {"Key": 11383, "Name": "Sprint", "Type": "Race", "Path": "2026/test/sprint/"}
    grid._fetch_stream = AsyncMock(
        side_effect=[
            '00:00:01.000 {"Status":"Inactive"}\n00:02:00.000 {"Status":"Started"}',
            '00:00:02.000 {"Lines":{"1":{"GridPos":1,"Line":1}}}\n'
            '00:01:30.265 {"Lines":{"1":{"Line":5},"3":{"Line":1,"GridPos":1}}}',
        ]
    )
    grid._on_session_info(info)
    grid._on_session_status({"Status": "Started"})
    drivers._on_sessioninfo(info)
    drivers._merge_sessionstatus({"Status": "Started"})
    snapshot = {
        "Lines": {"1": {"Line": 6, "GridPos": 1}, "3": {"Line": 1, "GridPos": 1}}
    }
    grid._on_timing_app_data(snapshot)
    if archive_first:
        await hass.async_block_till_done()
    drivers._merge_timingapp(snapshot)
    drivers._merge_timingdata({"Lines": {"1": {"NumberOfLaps": 2}}})
    await hass.async_block_till_done()
    assert _positions(drivers) == {"1": "5", "3": "1"}
    assert _reference(drivers) == {"1": 5, "3": 1}
    assert grid._fetch_stream.await_count == 2

    drivers._on_sessioninfo({"Key": 11384, "Name": "Race", "Type": "Race"})
    drivers._merge_sessionstatus({"Status": "Started"})
    drivers._merge_timingapp(snapshot)
    assert drivers.modular_starting_grid_reference is None
    assert _positions(drivers) == {"1": None, "3": None}
    await drivers.async_close()
    await grid.async_close()


async def test_grid_listeners_do_not_reopen_prestart_after_start(hass):
    session = SimpleNamespace(data={})
    grid = StartingGridCoordinator(hass, session, session=AsyncMock())
    drivers = LiveDriversCoordinator(hass, session, starting_grid=grid)
    info = {"Key": 11383, "Name": "Sprint", "Type": "Race"}
    grid._on_session_info(info)
    drivers._on_sessioninfo(info)
    for status, lines in [
        ("Started", {"1": {"GridPos": 1}, "3": {"GridPos": 1}}),
        ("Inactive", {"1": {"Line": 6}}),
    ]:
        grid._on_session_status({"Status": status})
        drivers._merge_sessionstatus({"Status": status})
        grid._on_timing_app_data({"Lines": lines})
        drivers._merge_timingapp({"Lines": lines})
    assert _positions(drivers) == {"1": None, "3": None}
    assert grid.data["grid"] == []
    await drivers.async_close()
    await grid.async_close()


async def test_prestart_line_can_precede_grid_and_pit_lane_is_explicit(hass):
    session = SimpleNamespace(data={})
    grid = StartingGridCoordinator(hass, session, session=AsyncMock())
    drivers = LiveDriversCoordinator(hass, session)
    info = {"Key": 11383, "Name": "Sprint", "Type": "Race"}
    grid._on_session_info(info)
    drivers._on_sessioninfo(info)
    grid._on_session_status({"Status": "Inactive"})
    drivers._merge_sessionstatus({"Status": "Inactive"})
    for lines in [
        {"1": {"Line": 5}, "9": {"GridPos": 19}},
        {"1": {"GridPos": 1}, "3": {"GridPos": 1}, "9": {"GridPos": 0}},
    ]:
        grid._on_timing_app_data({"Lines": lines})
        drivers._merge_timingapp({"Lines": lines})
    assert _positions(drivers) == {"1": "5", "3": "1", "9": "0"}
    assert {
        r["racing_number"]: int(r["grid_position"]) for r in grid.data["grid"]
    } == _reference(drivers)
    await drivers.async_close()
    await grid.async_close()


async def test_confirmed_grid_survives_late_retransmit_but_respects_clear(hass):
    session = SimpleNamespace(data={})
    grid = StartingGridCoordinator(hass, session, session=AsyncMock())
    drivers = LiveDriversCoordinator(hass, session)
    info = {"Key": 11383, "Name": "Sprint", "Type": "Race"}
    grid._on_session_info(info)
    drivers._on_sessioninfo(info)
    for position in (5, 7, None):
        payload = {"Lines": {"1": {"GridPos": position}}}
        grid._on_timing_app_data(payload)
        drivers._merge_timingapp(payload)
        timing = {"Lines": {"1": {"NumberOfLaps": 2, "Position": "6"}}}
        grid._on_timing_data(timing)
        drivers._merge_timingdata(timing)
        expected = "5" if position is not None else None
        assert _positions(drivers) == {"1": expected}
        assert [str(row["grid_position"]) for row in grid.data["grid"]] == (
            [expected] if expected else []
        )
    await drivers.async_close()
    await grid.async_close()
