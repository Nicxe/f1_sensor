"""Confirmed feed references belong only to the modular timing payload."""

from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import AsyncMock

from homeassistant import config_entries
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components import f1_sensor as f1
from custom_components.f1_sensor import LiveDriversCoordinator
from custom_components.f1_sensor.card_data import CardDataStore
from custom_components.f1_sensor.const import DOMAIN
from custom_components.f1_sensor.live_data_models import DriverPositionsModel
from custom_components.f1_sensor.no_spoiler import NoSpoilerModeManager
from custom_components.f1_sensor.replay_mode import (
    ReplayFrame,
    ReplaySessionManager,
    ReplayState,
)


@pytest.fixture
async def runtime(hass):
    entry = MockConfigEntry(domain=DOMAIN)
    entry.add_to_hass(hass)
    object.__setattr__(
        entry, "state", config_entries.ConfigEntryState.SETUP_IN_PROGRESS
    )
    session = {"Key": 11404, "Type": "Race", "Name": "Race", "Meeting": {"Key": 1298}}
    coordinator = LiveDriversCoordinator(
        hass, SimpleNamespace(data={}), config_entry=entry
    )
    data = {
        "drivers_coordinator": coordinator,
        "session_info_coordinator": SimpleNamespace(data=session),
        "live_state": SimpleNamespace(
            is_live=True, reason="replay", replay_generation=1
        ),
        "replay_controller": SimpleNamespace(
            replay_active=True,
            active_session_id="2026_1298_11404",
            state=ReplayState.PLAYING,
        ),
    }
    hass.data[DOMAIN] = {
        "no_spoiler_manager": NoSpoilerModeManager(hass),
        entry.entry_id: data,
    }
    coordinator._on_sessioninfo(session)
    coordinator._merge_driverlist(
        {"12": {"RacingNumber": "12", "Tla": "ANT", "Line": 8}}
    )
    coordinator._merge_timingdata(
        {"Lines": {"12": {"Position": "1", "NumberOfLaps": 12}}}
    )
    coordinator._deliver()
    store = CardDataStore(hass, entry, data)
    yield coordinator, store, data
    await store.async_close()
    await coordinator.async_close()


def reference(store):
    snapshot = store.snapshot("driver_positions")
    assert snapshot["status"] == "ready"
    return snapshot["payload"]["attributes"]["starting_grid_reference"]


async def test_only_explicit_gridpos_can_establish_the_modular_reference(runtime):
    coordinator, store, _ = runtime
    assert reference(store) is None
    coordinator._on_driver_race_info({"12": {"Position": "7"}})
    coordinator._on_lap_history(
        {"12": {"grid_position": "6", "laps": {}, "last_recorded_lap": 0}}
    )
    coordinator._merge_timingapp({"Lines": {"12": {"Line": 2}}})
    assert reference(store) is None
    coordinator._merge_timingapp({"Lines": {"12": {"GridPos": "4"}}})
    assert reference(store) == {
        "source": "TimingAppData.GridPos",
        "session_key": "11404",
        "grid": [{"racing_number": "12", "grid_position": 4}],
    }


async def test_first_explicit_grid_corrects_late_fallback_in_both_payloads(
    runtime, hass
):
    coordinator, store, data = runtime
    model = DriverPositionsModel(coordinator, None, store.entry.entry_id, None)
    model.hass = hass
    before = model.snapshot()
    history = deepcopy(coordinator._state["drivers"]["12"]["lap_history"])
    # Seek reconstruction injects completed LapHistory before TimingAppData.
    assert history["completed_laps"] == 12
    assert coordinator._merge_timingapp({"Lines": {"12": {"GridPos": "4"}}}) is True
    assert coordinator._state["drivers"]["12"]["lap_history"] == {
        **history,
        "grid_position": "4",
    }
    expected = deepcopy(before.attributes)
    expected["drivers"][0]["grid_position"] = "4"
    assert model.snapshot().attributes == expected
    snapshot = store.snapshot("driver_positions")
    attributes = snapshot["payload"]["attributes"]
    assert attributes.pop("starting_grid_reference")["grid"][0]["grid_position"] == 4
    assert attributes == expected
    assert snapshot["source"] == "replay"
    assert (
        snapshot["context"]["session_id"] == data["replay_controller"].active_session_id
    )
    assert snapshot["generation"] == store.generation


@pytest.mark.parametrize(
    "value", [True, False, -1, 4.5, 4.0, "4.9", "unknown", "", None]
)
async def test_non_integer_gridpos_never_confirms_a_reference(runtime, value):
    coordinator, store, _ = runtime
    coordinator._merge_timingapp({"Lines": {"12": {"GridPos": value}}})
    assert reference(store) is None


async def test_partial_updates_pitlane_and_ambiguous_slots_remain_explicit(runtime):
    coordinator, store, _ = runtime
    coordinator._merge_timingapp(
        {"Lines": {"12": {"GridPos": 4}, "3": {"GridPos": 5}, "30": {"GridPos": 0}}}
    )
    coordinator._merge_timingapp({"Lines": {"12": {"Line": 1}, "3": {"Line": 2}}})
    grid = reference(store)["grid"]
    assert {row["racing_number"]: row["grid_position"] for row in grid} == {
        "12": 4,
        "3": 5,
        "30": 0,
    }
    coordinator._merge_timingapp({"Lines": {"3": {"GridPos": 4}}})
    assert reference(store) is None
    coordinator._merge_timingapp({"Lines": {"3": {"GridPos": 5}}})
    assert reference(store)["grid"] == grid
    coordinator._merge_timingapp({"Lines": {"12": {"GridPos": None}}})
    assert all(row["racing_number"] != "12" for row in reference(store)["grid"])


async def test_roster_updates_preserve_gridpos_without_promoting_new_line_values(
    runtime,
):
    coordinator, store, _ = runtime
    coordinator._merge_timingapp({"Lines": {"12": {"GridPos": "4"}}})
    confirmed = reference(store)
    generation = store.generation
    coordinator._on_driverlist(
        {
            "12": {"RacingNumber": "12", "Tla": "ANT", "Line": 1},
            "99": {"RacingNumber": "99", "Tla": "NEW", "Line": 4},
        }
    )
    assert reference(store) == confirmed
    assert store.generation == generation


async def test_session_and_replay_resets_require_new_feed_evidence(runtime):
    coordinator, store, data = runtime
    coordinator._merge_timingapp({"Lines": {"12": {"GridPos": "4"}}})
    old_generation = store.snapshot("driver_positions")["generation"]
    coordinator.reset_for_replay()
    store.reset_for_replay()
    coordinator._on_sessioninfo(data["session_info_coordinator"].data)
    coordinator._merge_driverlist({"12": {"Line": 8}})
    coordinator._merge_timingdata({"Lines": {"12": {"Position": "1"}}})
    coordinator._deliver()
    store._coordinator_changed("drivers_coordinator")
    assert reference(store) is None
    assert store.snapshot("driver_positions")["generation"] != old_generation
    coordinator._merge_timingapp({"Lines": {"12": {"GridPos": "4"}}})
    assert reference(store)["session_key"] == "11404"
    data["session_info_coordinator"].data = {
        "Key": 11405,
        "Type": "Race",
        "Name": "Race",
    }
    coordinator._on_sessioninfo(data["session_info_coordinator"].data)
    assert coordinator.modular_starting_grid_reference is None


async def test_unknown_or_mismatched_session_cannot_relabel_old_gridpos(runtime):
    coordinator, store, data = runtime
    coordinator.reset_for_replay()
    coordinator._merge_timingapp({"Lines": {"12": {"GridPos": "4"}}})
    assert coordinator.modular_starting_grid_reference is None
    coordinator._on_sessioninfo(data["session_info_coordinator"].data)
    assert coordinator.modular_starting_grid_reference is None
    coordinator._merge_timingapp({"Lines": {"12": {"GridPos": "4"}}})
    assert reference(store)["session_key"] == "11404"
    data["session_info_coordinator"].data = {"Key": 11405}
    # The new current-session projection arrived before the driver coordinator.
    assert reference(store) is None


async def test_grid_reference_obeys_the_existing_delayed_ingest_queue(
    runtime, monkeypatch
):
    coordinator, store, _ = runtime
    clock = SimpleNamespace(value=100.0)
    monkeypatch.setattr(f1, "time", SimpleNamespace(monotonic=lambda: clock.value))
    coordinator.set_delay(30)
    receive = f1._wrap_delayed_handler(coordinator, coordinator._on_timingapp)
    receive({"Lines": {"12": {"GridPos": "4"}}})
    assert reference(store) is None
    clock.value += 29.9
    f1._drain_delayed_ingest_queue(coordinator)
    assert reference(store) is None
    clock.value += 0.1
    f1._drain_delayed_ingest_queue(coordinator)
    assert reference(store)["grid"] == [{"racing_number": "12", "grid_position": 4}]
    coordinator.set_delay(60)
    assert reference(store) is None


async def test_real_seek_checkpoint_restores_only_its_explicit_gridpos(runtime, hass):
    coordinator, store, data = runtime
    manager = ReplaySessionManager(hass, store.entry.entry_id, AsyncMock())
    accumulator = manager._new_seek_checkpoint_accumulator()
    manager._accumulate_seek_checkpoint_frame(
        accumulator,
        ReplayFrame(0, "SessionInfo", data["session_info_coordinator"].data),
    )
    manager._accumulate_seek_checkpoint_frame(
        accumulator, ReplayFrame(1, "DriverList", {"12": {"Line": 8}})
    )
    early = manager._seek_checkpoint_state(accumulator)
    manager._accumulate_seek_checkpoint_frame(
        accumulator,
        ReplayFrame(2, "TimingAppData", {"Lines": {"12": {"GridPos": "4"}}}),
    )
    manager._accumulate_seek_checkpoint_frame(
        accumulator,
        ReplayFrame(
            3000,
            "TimingData",
            {
                "Lines": {
                    "12": {
                        "Position": "1",
                        "NumberOfLaps": 12,
                        "LastLapTime": {"Value": "1:21.500"},
                    }
                }
            },
        ),
    )
    later = manager._seek_checkpoint_state(accumulator)
    # A subsequent grid update cannot change an established start after laps.
    manager._accumulate_seek_checkpoint_frame(
        accumulator,
        ReplayFrame(4000, "TimingAppData", {"Lines": {"12": {"GridPos": "9"}}}),
    )
    after_laps = manager._seek_checkpoint_state(accumulator)
    for checkpoint in [later, after_laps, early]:
        coordinator.reset_for_replay()
        coordinator._on_sessioninfo(checkpoint["SessionInfo"])
        coordinator._on_lap_history(checkpoint.get("LapHistory", {}))
        coordinator._on_driverlist(checkpoint.get("DriverList", {}))
        coordinator._on_timingapp(checkpoint.get("TimingAppData", {}))
        coordinator._on_timingdata(checkpoint.get("TimingData", {}))
        if checkpoint is not early:
            assert reference(store)["grid"][0]["grid_position"] == 4
            assert (
                coordinator._state["drivers"]["12"]["lap_history"]["grid_position"]
                == "4"
            )
        else:
            assert reference(store) is None


async def test_seek_preserves_prestart_correction_after_running_order_changes(
    runtime, hass
):
    """Singapore sprint 2026 sent a revised Line without repeating GridPos."""
    coordinator, store, _ = runtime
    manager = ReplaySessionManager(hass, store.entry.entry_id, AsyncMock())
    frames = [
        ReplayFrame(0, "SessionInfo", {"Key": 11383, "Type": "Race", "Name": "Sprint"}),
        ReplayFrame(1, "DriverList", {"1": {"Line": 1}, "3": {"Line": 2}}),
        ReplayFrame(2, "SessionStatus", {"Status": "Inactive"}),
        ReplayFrame(3, "TimingAppData", {"Lines": {"1": {"GridPos": "1", "Line": 1}}}),
        ReplayFrame(
            4,
            "TimingAppData",
            {"Lines": {"1": {"Line": 5}, "3": {"GridPos": "1", "Line": 1}}},
        ),
        ReplayFrame(5, "SessionStatus", {"Status": "Started"}),
        ReplayFrame(6, "TimingAppData", {"Lines": {"1": {"Line": 6}}}),
        ReplayFrame(
            30_000,
            "TimingData",
            {"Lines": {"1": {"NumberOfLaps": 2}, "3": {"NumberOfLaps": 2}}},
        ),
    ]
    initial = manager._build_initial_state(frames, 5)
    later = manager._build_seek_state_checkpoints(frames)[0]["state"]
    assert later["TimingAppData"]["Lines"]["1"] == {"GridPos": "1", "Line": 6}
    coordinator._handle_live_state(True, "replay")
    for checkpoint in (initial, later, initial):
        assert checkpoint["LapHistory"]["1"]["grid_position"] == "5"
        assert checkpoint["LapHistory"]["3"]["grid_position"] == "1"
        coordinator.reset_for_replay()
        coordinator._on_sessioninfo(checkpoint["SessionInfo"])
        coordinator._on_lap_history(checkpoint["LapHistory"])
        coordinator._on_timingapp(checkpoint["TimingAppData"])
        grid = coordinator.modular_starting_grid_reference["grid"]
        assert {row["racing_number"]: row["grid_position"] for row in grid} == {
            "1": 5,
            "3": 1,
        }
        assert coordinator._state["drivers"]["1"]["lap_history"]["grid_position"] == "5"


@pytest.mark.parametrize(
    "start",
    [
        {"Status": "Started"},
        {"Status": "Resumed"},
        {"Status": "GreenFlag"},
        {"Status": "Green"},
        {"Started": True},
    ],
)
async def test_seek_never_resolves_ambiguous_grid_from_later_line(runtime, hass, start):
    coordinator, store, data = runtime
    manager = ReplaySessionManager(hass, store.entry.entry_id, AsyncMock())
    frames = [
        ReplayFrame(0, "SessionInfo", data["session_info_coordinator"].data),
        ReplayFrame(1, "SessionStatus", start),
        ReplayFrame(2, "SessionStatus", {"Status": "Inactive"}),
        ReplayFrame(
            3,
            "TimingAppData",
            {
                "Lines": {
                    "1": {"GridPos": "1", "Line": 6},
                    "3": {"GridPos": 1, "Line": 1},
                    "7": {"GridPos": 0, "Line": 20},
                }
            },
        ),
        ReplayFrame(30_000, "TimingData", {"Lines": {"1": {"Position": "6"}}}),
    ]
    checkpoint = manager._build_seek_state_checkpoints(frames)[0]["state"]
    history = checkpoint["LapHistory"]
    assert history["1"]["grid_position"] is None
    assert history["3"]["grid_position"] is None
    assert history["7"]["grid_position"] == "0"
    coordinator._handle_live_state(True, "replay")
    coordinator.reset_for_replay()
    coordinator._on_sessioninfo(checkpoint["SessionInfo"])
    coordinator._merge_sessionstatus(checkpoint["SessionStatus"])
    coordinator._on_lap_history(history)
    coordinator._on_timingapp(checkpoint["TimingAppData"])
    coordinator._on_timingapp({"Lines": {"1": {"Line": 7}}})
    assert coordinator.modular_starting_grid_reference is None


@pytest.mark.parametrize("reason", ["window-ended", "no-spoiler", "replay"])
async def test_source_boundaries_retire_the_private_reference(runtime, reason):
    coordinator, store, _ = runtime
    coordinator._merge_timingapp({"Lines": {"12": {"GridPos": "4"}}})
    assert reference(store) is not None
    coordinator._handle_live_state(reason == "replay", reason)
    assert coordinator.modular_starting_grid_reference is None


async def test_blocked_payload_never_exposes_private_grid_evidence(runtime, hass):
    coordinator, store, _ = runtime
    coordinator._merge_timingapp({"Lines": {"12": {"GridPos": "4"}}})
    assert reference(store) is not None
    await hass.data[DOMAIN]["no_spoiler_manager"].async_set_active(True)
    assert store.snapshot("driver_positions")["payload"] is None


def test_grid_is_not_backfilled_from_future_timingapp(hass):
    manager = ReplaySessionManager(hass, "test", AsyncMock())
    frames = [
        ReplayFrame(0, "SessionInfo", {"Key": 11383, "Type": "Race"}),
        ReplayFrame(1, "SessionStatus", {"Status": "Started"}),
        ReplayFrame(
            50100, "TimingAppData", {"Lines": {"1": {"GridPos": 5, "Line": 6}}}
        ),
    ]
    early = manager._build_initial_state(frames, 1)
    row = early.get("TimingAppData", {}).get("Lines", {}).get("1", {})
    assert "GridPos" not in row and "Line" not in row
    assert (
        manager._build_initial_state(frames, 50100)["LapHistory"]["1"]["grid_position"]
        == "5"
    )


def test_explicit_clear_blocks_checkpoint_running_order(hass):
    manager = ReplaySessionManager(hass, "test", AsyncMock())
    frames = [
        ReplayFrame(0, "SessionInfo", {"Key": 11383, "Type": "Race"}),
        ReplayFrame(1, "TimingAppData", {"Lines": {"1": {"GridPos": 5}}}),
        ReplayFrame(2, "TimingAppData", {"Lines": {"1": {"GridPos": None}}}),
        ReplayFrame(30000, "TimingData", {"Lines": {"1": {"Position": "6"}}}),
    ]
    state = manager._build_seek_state_checkpoints(frames)[0]["state"]
    assert state["LapHistory"]["1"]["grid_position"] is None
