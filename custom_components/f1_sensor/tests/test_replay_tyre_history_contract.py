"""Recorded race boundaries survive replay bootstrap, checkpoints and seeks."""

from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

from homeassistant.config_entries import ConfigEntryState
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.f1_sensor import LiveDriversCoordinator
from custom_components.f1_sensor.const import DOMAIN
from custom_components.f1_sensor.live_data_models import CurrentTyresModel
from custom_components.f1_sensor.replay_mode import ReplayController, ReplayFrame
from custom_components.f1_sensor.signalr import LiveBus


@pytest.fixture
async def tyre_replay(hass):
    entry = MockConfigEntry(domain=DOMAIN, data={})
    entry.add_to_hass(hass)
    entry.mock_state(hass, ConfigEntryState.SETUP_IN_PROGRESS)
    bus = LiveBus(hass, AsyncMock())
    session = SimpleNamespace(data={}, async_add_listener=lambda _cb: lambda: None)
    coordinator = LiveDriversCoordinator(hass, session, bus=bus, config_entry=entry)
    await coordinator.async_config_entry_first_refresh()
    controller = ReplayController(hass, entry.entry_id, AsyncMock(), bus)
    model = CurrentTyresModel(coordinator, None, entry.entry_id, None)
    model.hass = hass
    fixture = json.loads(
        (Path(__file__).parent / "fixtures/mexico_2026_tyre_seek.json").read_text()
    )
    frames = [
        ReplayFrame(0, "SessionInfo", {"Key": 11404, "Type": "Race", "Name": "Race"})
    ]
    frames.extend(
        ReplayFrame(item["t"], item["s"], item["p"]) for item in fixture["frames"]
    )
    yield SimpleNamespace(
        bus=bus,
        coordinator=coordinator,
        controller=controller,
        manager=controller.session_manager,
        model=model,
        frames=frames,
    )
    await coordinator.async_close()
    await controller.async_close()


def snapshot(harness):
    assert harness.model._update_from_coordinator()
    return deepcopy(harness.model._attr_extra_state_attributes)


def play_through(harness, target):
    for frame in harness.frames:
        if frame.timestamp_ms <= target:
            harness.bus.inject_message(frame.stream, frame.payload)


async def test_recorded_start_and_delayed_confirmation_have_real_lap_ranges(
    tyre_replay,
):
    harness = tyre_replay
    play_through(harness, 1_932_499)
    attrs = snapshot(harness)
    old, current = attrs["drivers"][0]["stints"]
    assert (old["first_lap"], old["last_lap"], old["stint_laps"]) == (1, 11, 11)
    assert (
        current["first_lap"],
        current["last_lap"],
        current["stint_laps"],
        current["tyre_age_at_start"],
        current["total_laps"],
    ) == (12, 12, 1, 3, 4)
    assert attrs["lap_total"] == 71


@pytest.mark.parametrize("builder", ["initial", "checkpoint", "scan"])
@pytest.mark.parametrize("lap_as_string", [False, True])
async def test_rebuild_before_after_and_backwards_never_uses_future_sets(
    tyre_replay, builder, lap_as_string, tmp_path
):
    harness = tyre_replay
    if lap_as_string:
        for frame in harness.frames:
            if frame.stream == "LapCount":
                frame.payload["CurrentLap"] = str(frame.payload["CurrentLap"])
    for target in (1_932_499, 1_772_499, 1_932_499):
        if builder == "initial":
            state = harness.manager._build_initial_state(harness.frames, target)
        elif builder == "checkpoint":
            accumulator = harness.manager._new_seek_checkpoint_accumulator()
            for frame in harness.frames:
                if frame.timestamp_ms <= target:
                    harness.manager._accumulate_seek_checkpoint_frame(
                        accumulator, frame
                    )
            state = harness.manager._seek_checkpoint_state(accumulator)
        else:
            path = tmp_path / "frames.jsonl"
            path.write_text(
                "".join(
                    json.dumps({"t": f.timestamp_ms, "s": f.stream, "p": f.payload})
                    + "\n"
                    for f in harness.frames
                )
            )
            index = harness.manager._scan_merged_frames_sync(path, None)
            checkpoint = next(
                cp for cp in reversed(index["seek_checkpoints"]) if cp["t"] <= target
            )
            state = checkpoint["state"]
        harness.coordinator.reset_for_replay()
        harness.controller._inject_initial_state(state)
        if builder == "scan":
            for frame in harness.frames:
                if checkpoint["t"] < frame.timestamp_ms <= target:
                    harness.bus.inject_message(frame.stream, frame.payload)
        attrs = snapshot(harness)
        stints = attrs["drivers"][0]["stints"]
        assert attrs["lap_total"] == 71
        assert stints[0]["first_lap"] == 1
        if target == 1_932_499:
            assert len(stints) == 2
            assert (
                stints[0]["last_lap"],
                stints[1]["first_lap"],
                stints[1]["last_lap"],
            ) == (11, 12, 12)
            assert stints[1]["tyre_age_at_start"] == 3
        else:
            assert len(stints) == 1
            assert stints[0]["compound"] == "MEDIUM"
            assert stints[0]["last_lap"] == 10


@pytest.mark.parametrize("next_set", [False, True])
async def test_observed_continuation_counter_correction_survives_checkpoint(
    tyre_replay, next_set
):
    harness = tyre_replay
    frames = [
        ReplayFrame(0, "SessionInfo", {"Key": 1, "Type": "Race"}),
        ReplayFrame(0, "LapCount", {"CurrentLap": 1, "TotalLaps": 56}),
        ReplayFrame(
            1000,
            "TimingAppData",
            {
                "Lines": {
                    "30": {
                        "Stints": {
                            "0": {
                                "Compound": "SOFT",
                                "TyresNotChanged": "0",
                                "StartLaps": 0,
                                "TotalLaps": 3,
                            }
                        }
                    }
                }
            },
        ),
        ReplayFrame(
            2000,
            "TimingAppData",
            {
                "Lines": {
                    "30": {
                        "Stints": {
                            "1": {
                                "Compound": "SOFT",
                                "TyresNotChanged": "1",
                                "StartLaps": 3,
                                "TotalLaps": 5,
                            }
                        }
                    }
                }
            },
        ),
        ReplayFrame(
            3000,
            "TimingAppData",
            {"Lines": {"30": {"Stints": {"1": {"TotalLaps": 2}}}}},
        ),
    ]
    if next_set:
        frames.append(
            ReplayFrame(
                4000,
                "TimingAppData",
                {
                    "Lines": {
                        "30": {
                            "Stints": {
                                "2": {
                                    "Compound": "HARD",
                                    "TyresNotChanged": "0",
                                    "StartLaps": 0,
                                    "TotalLaps": 1,
                                }
                            }
                        }
                    }
                },
            )
        )
    accumulator = harness.manager._new_seek_checkpoint_accumulator()
    for frame in frames:
        harness.bus.inject_message(frame.stream, frame.payload)
        harness.manager._accumulate_seek_checkpoint_frame(accumulator, frame)
    before = snapshot(harness)
    assert before["drivers"][0]["stints"][0]["total_laps"] == 2
    state = harness.manager._seek_checkpoint_state(accumulator)
    harness.coordinator.reset_for_replay()
    harness.controller._inject_initial_state(state)
    after = snapshot(harness)
    assert after == before


@pytest.mark.parametrize("explicit_null", [False, True])
async def test_lap_distance_delta_matches_checkpoint_and_live(
    tyre_replay, explicit_null
):
    harness = tyre_replay
    accumulator = harness.manager._new_seek_checkpoint_accumulator()
    for payload in (
        {"CurrentLap": 1, "TotalLaps": 71},
        {"CurrentLap": 2, **({"TotalLaps": None} if explicit_null else {})},
    ):
        frame = ReplayFrame(0, "LapCount", payload)
        harness.bus.inject_message(frame.stream, frame.payload)
        harness.manager._accumulate_seek_checkpoint_frame(accumulator, frame)
    expected = None if explicit_null else 71
    assert harness.coordinator.data["lap_total"] == expected
    assert (
        harness.manager._seek_checkpoint_state(accumulator)["LapCount"]["TotalLaps"]
        == expected
    )


def recorded_tyre_frames(session):
    path = Path(__file__).parent / "fixtures/issue1096_delayed_tyre_changes.json"
    records = json.loads(path.read_text())[session]["frames"]
    return [ReplayFrame(row["t"], row["s"], row["p"]) for row in records]


def driver_tyres(harness):
    return snapshot(harness)["drivers"][0]


@pytest.mark.parametrize(
    "session,unknown_at,known_at,compound,first_lap,last_on_announcement,last_in_excerpt",
    [
        pytest.param("miami", 6_294_789, 6_429_820, "HARD", 28, 28, 31, id="miami-ham"),
        pytest.param(
            "china", 4_104_655, 4_159_696, "SOFT", 14, None, 19, id="china-rus"
        ),
    ],
)
async def test_recorded_delayed_tyre_change_from_live_messages_and_seeks(
    tyre_replay,
    session,
    unknown_at,
    known_at,
    compound,
    first_lap,
    last_on_announcement,
    last_in_excerpt,
):
    frames = recorded_tyre_frames(session)

    def verify(expected_compound, last_lap):
        row = driver_tyres(tyre_replay)
        assert row["compound"] == expected_compound
        stints = row["stints"]
        if expected_compound == "MEDIUM":
            assert [stint["compound"] for stint in stints] == ["MEDIUM"]
            return
        assert [stint["compound"] for stint in stints] == ["MEDIUM", compound]
        assert stints[0]["last_lap"] == first_lap - 1
        assert (stints[1]["first_lap"], stints[1]["last_lap"]) == (first_lap, last_lap)

    for frame in frames:
        tyre_replay.bus.inject_message(frame.stream, frame.payload)
        if frame.timestamp_ms == unknown_at:
            verify("MEDIUM", None)
        elif frame.timestamp_ms == known_at:
            verify(compound, last_on_announcement)
    verify(compound, last_in_excerpt)

    # Rebuild after the last recorded update, then rewind into the unconfirmed stop.
    for target, expected, last in (
        (frames[-1].timestamp_ms, compound, last_in_excerpt),
        (unknown_at, "MEDIUM", None),
    ):
        accumulator = tyre_replay.manager._new_seek_checkpoint_accumulator()
        for frame in frames:
            if frame.timestamp_ms <= target:
                tyre_replay.manager._accumulate_seek_checkpoint_frame(
                    accumulator, frame
                )
        state = tyre_replay.manager._seek_checkpoint_state(accumulator)
        tyre_replay.coordinator.reset_for_replay()
        tyre_replay.controller._inject_initial_state(state)
        verify(expected, last)

    # The pending change must still be recognized when playback resumes.
    for frame in frames:
        if frame.timestamp_ms > unknown_at:
            tyre_replay.bus.inject_message(frame.stream, frame.payload)
    verify(compound, last_in_excerpt)


async def test_recorded_mexico_prestart_row_does_not_replace_the_race_tyres(
    tyre_replay,
):
    frames = recorded_tyre_frames("mexico")
    for frame in frames:
        tyre_replay.bus.inject_message(frame.stream, frame.payload)
    row = driver_tyres(tyre_replay)
    assert row["compound"] == "MEDIUM"
    assert [stint["compound"] for stint in row["stints"]] == ["MEDIUM"]


async def test_compound_correction_retracts_inferred_change_after_replay_seek(
    tyre_replay,
):
    # Start from HAM's actual provisional HARD. Model a subsequent source correction.
    harness = tyre_replay
    accumulator = harness.manager._new_seek_checkpoint_accumulator()
    for frame in recorded_tyre_frames("miami"):
        if frame.timestamp_ms > 6_429_820:
            break
        harness.bus.inject_message(frame.stream, frame.payload)
        harness.manager._accumulate_seek_checkpoint_frame(accumulator, frame)
    assert driver_tyres(harness)["compound"] == "HARD"

    frame = ReplayFrame(
        6_430_000,
        "TimingAppData",
        {"Lines": {"44": {"Stints": {"1": {"Compound": "MEDIUM"}}}}},
    )
    harness.bus.inject_message(frame.stream, frame.payload)
    harness.manager._accumulate_seek_checkpoint_frame(accumulator, frame)
    corrected = driver_tyres(harness)
    assert corrected["compound"] == "MEDIUM"
    assert [stint["compound"] for stint in corrected["stints"]] == ["MEDIUM"]

    harness.coordinator.reset_for_replay()
    harness.controller._inject_initial_state(
        harness.manager._seek_checkpoint_state(accumulator)
    )
    assert driver_tyres(harness) == corrected

    # A later explicit confirmation with conflicting counters cannot prove a start lap.
    harness.bus.inject_message("TimingData", {"Lines": {"44": {"NumberOfLaps": 31}}})
    harness.bus.inject_message(
        "TimingAppData",
        {"Lines": {"44": {"Stints": {"1": {"TyresNotChanged": "0", "TotalLaps": 2}}}}},
    )
    first, second = driver_tyres(harness)["stints"]
    assert first["last_lap"] is None
    assert second["first_lap"] is None


@pytest.mark.parametrize(
    "session,first_lap",
    [("abu_dhabi", 23), ("bahrain", 46)],
)
async def test_real_pit_stop_reuses_a_previously_confirmed_stint_index(
    tyre_replay, session, first_lap
):
    harness = tyre_replay
    frames = recorded_tyre_frames(session)
    for frame in frames:
        harness.bus.inject_message(frame.stream, frame.payload)

    def verify_first_completed_lap_on_mediums():
        driver = driver_tyres(harness)
        (current,) = [stint for stint in driver["stints"] if stint["is_current"]]
        assert driver["compound"] == current["compound"] == "MEDIUM"
        assert (current["first_lap"], current["last_lap"]) == (first_lap, first_lap)

    verify_first_completed_lap_on_mediums()
    harness.coordinator.reset_for_replay()
    state = harness.manager._build_initial_state(frames, frames[-1].timestamp_ms)
    harness.controller._inject_initial_state(state)
    verify_first_completed_lap_on_mediums()


async def test_rewritten_bahrain_stint_does_not_inflate_twelve_laps_to_forty_three(
    tyre_replay,
):
    for frame in recorded_tyre_frames("bahrain"):
        tyre_replay.bus.inject_message(frame.stream, frame.payload)
    previous = driver_tyres(tyre_replay)["stints"][-2]
    assert previous["total_laps"] == previous["stint_laps"] == 12
    assert (previous["first_lap"], previous["last_lap"]) == (None, None)


async def test_delayed_confirmation_on_reset_stint_cannot_reuse_old_lap_range(
    tyre_replay,
):
    harness = tyre_replay
    for frame in recorded_tyre_frames("bahrain"):
        harness.bus.inject_message(frame.stream, frame.payload)
        if frame.timestamp_ms == 13_963_919:
            break

    # Unlike the recording, the replacement MEDIUM is only confirmed two laps
    # later, with an age that cannot be matched to the observed lap-45 pit exit.
    harness.bus.inject_message("TimingData", {"Lines": {"81": {"NumberOfLaps": 47}}})
    harness.bus.inject_message(
        "TimingAppData",
        {
            "Lines": {
                "81": {
                    "Stints": {
                        "4": {
                            "Compound": "MEDIUM",
                            "TyresNotChanged": "0",
                            "StartLaps": 0,
                            "TotalLaps": 1,
                        }
                    }
                }
            }
        },
    )
    row = driver_tyres(harness)
    (current,) = [stint for stint in row["stints"] if stint["is_current"]]
    assert current["compound"] == "MEDIUM"
    assert (current["first_lap"], current["last_lap"]) == (None, None)


@pytest.mark.parametrize("builder", ["initial", "checkpoint"])
@pytest.mark.parametrize(
    "race,compound,best,soft",
    [
        pytest.param("2026-05-03_Race", "MEDIUM", "1:36.607", "2:08.700", id="miami"),
        pytest.param(
            "2026-05-24_Race", "INTERMEDIATE", "1:27.677", "1:22.238", id="canada"
        ),
    ],
)
async def test_seek_preserves_completed_sets_and_excludes_previous_in_lap(
    tyre_replay, builder, race, compound, best, soft
):
    """The last completed lap at a pit exit belongs to the previous set."""
    harness = tyre_replay
    source = Path(__file__).parent / "fixtures/replay_stint_bests.json"
    rows = json.loads(source.read_text())[race]["frames"]
    frames = [ReplayFrame(row["t"], row["s"], row["p"]) for row in rows]
    mount = next(
        i
        for i, frame in enumerate(frames, 1)
        if frame.stream == "TimingAppData"
        and "1" in frame.payload["Lines"]["77"]["Stints"]
    )

    def verify(expected_soft):
        stats = harness.coordinator.data["tyre_statistics"]["compounds"]
        assert [(r["time"], r["stint_index"]) for r in stats["SOFT"]["best_times"]] == (
            [(expected_soft, 1)] if expected_soft else []
        )
        assert [
            (r["time"], r["stint_index"]) for r in stats[compound]["best_times"]
        ] == [(best, 0)]

    for frame in frames[:mount]:
        harness.bus.inject_message(frame.stream, frame.payload)
    verify(None)
    for frame in frames[mount:]:
        harness.bus.inject_message(frame.stream, frame.payload)
    verify(soft)
    for limit, expected in ((len(frames), soft), (mount, None)):
        if builder == "initial":
            state = harness.manager._build_initial_state(
                frames, frames[limit - 1].timestamp_ms
            )
        else:
            acc = harness.manager._new_seek_checkpoint_accumulator()
            for frame in frames[:limit]:
                harness.manager._accumulate_seek_checkpoint_frame(acc, frame)
            state = harness.manager._seek_checkpoint_state(acc)
        harness.coordinator.reset_for_replay()
        harness.controller._inject_initial_state(state)
        verify(expected)
    for frame in frames[mount:]:
        harness.bus.inject_message(frame.stream, frame.payload)
    verify(soft)


async def test_seek_keeps_explicit_app_times_when_multiple_stints_arrive_together(
    tyre_replay,
):
    """The app feed can report a previous set's best after a later set starts."""
    harness = tyre_replay
    frames = [
        ReplayFrame(0, "SessionInfo", {"Key": 1, "Type": "Race"}),
        ReplayFrame(
            1,
            "TimingAppData",
            {
                "Lines": {
                    "77": {
                        "Stints": [
                            {"Compound": "MEDIUM", "TyresNotChanged": "0"},
                            {"Compound": "HARD", "TyresNotChanged": "0"},
                        ]
                    }
                }
            },
        ),
        ReplayFrame(
            2,
            "TimingAppData",
            {
                "Lines": {
                    "77": {
                        "Stints": {
                            "0": {"LapNumber": 2, "LapTime": "1:30.000"},
                            "1": {"LapNumber": 5, "LapTime": "1:31.000"},
                        }
                    }
                }
            },
        ),
    ]
    for frame in frames:
        harness.bus.inject_message(frame.stream, frame.payload)
    stats = harness.coordinator.data["tyre_statistics"]
    assert stats["fastest_compound"] == "MEDIUM"
    assert stats["compounds"]["HARD"]["best_times"][0]["time"] == "1:31.000"
    state = harness.manager._build_initial_state(frames, 2)
    harness.coordinator.reset_for_replay()
    harness.controller._inject_initial_state(state)
    assert harness.coordinator.data["tyre_statistics"] == stats
