"""Regressions for split sector times and flags from Mexico qualifying (#971)."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from custom_components.f1_sensor.__init__ import LiveDriversCoordinator
from custom_components.f1_sensor.replay_mode import ReplayFrame, ReplaySessionManager
from custom_components.f1_sensor.sector_bests import SectorBests
from custom_components.f1_sensor.sensor import F1DriverPositionsSensor


def _make_coord(hass) -> LiveDriversCoordinator:
    return LiveDriversCoordinator(
        hass,
        SimpleNamespace(),
        delay_seconds=0,
        bus=None,
        config_entry=None,
        delay_controller=None,
        live_state=None,
    )


def _merge_sector(coord, rn: str, idx: int, sector: dict, **timing) -> None:
    coord._merge_timingdata({"Lines": {rn: {**timing, "Sectors": {str(idx): sector}}}})


class _SnapshotCoordinator(SimpleNamespace):
    def async_add_listener(self, _listener):
        return lambda: None


def _driver_attributes(hass, coord, rn: str) -> dict:
    sensor = F1DriverPositionsSensor(
        _SnapshotCoordinator(data=coord._state), "uid", "entry", "F1"
    )
    sensor.hass = hass
    sensor._session_info_coordinator = SimpleNamespace(
        data={"Type": "Qualifying", "Name": "Qualifying"}
    )
    sensor._update_from_coordinator(initial=True)
    return next(
        driver
        for driver in sensor._attr_extra_state_attributes["drivers"]
        if driver["racing_number"] == rn
    )


def _assert_best(
    driver: dict, idx: int, time: float, lap: int, part: int | None
) -> None:
    name = f"sector_{idx + 1}"
    assert driver[f"best_{name}"] == pytest.approx(time)
    assert driver[f"best_{name}_lap"] == lap
    assert driver[f"best_{name}_session_part"] == part
    best = driver["sectors"]["personal_best"][name]
    assert best["time"] == pytest.approx(time)
    assert best["lap"] == lap
    assert best["session_part"] == part
    assert best["personal_fastest"] is True
    assert best["source"] == "personal_best"


@pytest.mark.parametrize(
    ("split", "total"), [("42.398", "1:36.968"), ("42.397", "1:36.967")]
)
async def test_repeated_or_corrected_finish_keeps_its_lap_after_seek(
    hass, split, total
):
    coord = _make_coord(hass)
    coord._handle_live_state(True, "replay")
    rows = [
        {"NumberOfLaps": 2},
        {"Sectors": {"0": {"Value": "25.381"}}},
        {"Sectors": {"1": {"Value": "29.189"}}},
        *[
            {
                "NumberOfLaps": 3,
                "LastLapTime": {"Value": t},
                "Sectors": {"2": {"Value": v, "PersonalFastest": True}},
            }
            for v, t in [("42.398", "1:36.968"), (split, total)]
        ],
    ]
    frames = [
        ReplayFrame(i * 1000, "TimingData", {"Lines": {"77": row}})
        for i, row in enumerate(rows)
    ]
    for frame in frames:
        coord._merge_timingdata(frame.payload)
    for seek in (False, True):
        if seek:
            coord.reset_for_replay()
            state = ReplaySessionManager(
                hass, "entry", SimpleNamespace()
            )._build_initial_state(frames, 4000)
            coord._merge_timingdata(json.loads(json.dumps(state["TimingData"])))
        driver = _driver_attributes(hass, coord, "77")
        assert driver["sector_3_lap"] == driver["best_sector_3_lap"] == 3
        assert driver["sector_3"] == float(split)
    await coord.async_close()


@pytest.mark.parametrize(
    "invalidate",
    [
        {"Sectors": {"2": {"Value": "54.360"}, "1": {"Stopped": True}}},
        {"Sectors": {"1": {"Stopped": True}, "2": {"Value": "54.360"}}},
        {"Sectors": {"2": {"Value": "54.360"}, "1": {"Value": ""}}},
        {"LastLapTime": {"Value": ""}},
        {"LastLapTime": {"Deleted": True}},
    ],
)
def test_invalidated_pending_total_cannot_move_delayed_split(invalidate):
    bests = SectorBests()
    rows = [
        {"NumberOfLaps": 3, "LastLapTime": {"Value": "1:36.968"}},
        {"Sectors": {"0": {"Value": "27.893"}}},
        {"Sectors": {"1": {"Value": "32.831"}}},
        {"InPit": True, "LastLapTime": {"Value": "1:55.084"}},
        invalidate,
    ]
    if "Sectors" not in invalidate:
        rows.append({"Sectors": {"2": {"Value": "54.360"}}})
    for row in rows:
        bests.observe("TimingData", {"Lines": {"77": row}})
    assert bests.raw["77"][2]["candidate"]["lap"] == 3


async def test_pit_entry_can_clear_s3_before_pit_exit(hass):
    """Miami qualifying car 81 clears S3 and then separately S1/S2."""
    coord = _make_coord(hass)
    _merge_sector(
        coord,
        "81",
        2,
        {"Value": "25.209", "PersonalFastest": True},
        NumberOfLaps=3,
        LastLapTime={"Value": "1:30.040"},
    )
    _merge_sector(coord, "81", 0, {"Value": "39.596"})
    _merge_sector(coord, "81", 1, {"Value": "42.242"})
    _merge_sector(
        coord,
        "81",
        2,
        {"Value": "68.383", "PersonalFastest": False},
        InPit=True,
        LastLapTime={"Value": "2:30.221"},
    )
    _merge_sector(coord, "81", 2, {"PersonalFastest": False})
    assert _driver_attributes(hass, coord, "81")["sector_3_lap"] == 4
    _merge_sector(coord, "81", 2, {"Value": ""}, LastLapTime={"Value": "1:38.575"})
    assert _driver_attributes(hass, coord, "81")["sector_3"] is None
    coord._merge_timingdata(
        {
            "Lines": {
                "81": {
                    "InPit": False,
                    "PitOut": True,
                    "NumberOfLaps": 4,
                    "Sectors": {"0": {"Value": ""}, "1": {"Value": ""}},
                }
            }
        }
    )
    driver = _driver_attributes(hass, coord, "81")
    assert driver["sector_3"] is None
    assert driver["best_sector_3"] == 25.209
    coord._merge_timingdata(
        {"Lines": {"81": {"PitOut": False, "LastLapTime": {"Value": "2:30.221"}}}}
    )
    _merge_sector(coord, "81", 2, {"Value": "68.383"})
    assert _driver_attributes(hass, coord, "81")["sector_3_lap"] == 4
    await coord.async_close()


@pytest.mark.parametrize("seek_at", [1465993, 1561231, 1593185])
async def test_pit_exit_checkpoint_never_reuses_previous_finish(hass, seek_at):
    """Miami Q1 car 81 has no S1 on lap 5 and finishes 158 ms after the counter."""
    coord = _make_coord(hass)
    coord._handle_live_state(True, "replay")
    frames = [
        ReplayFrame(ms, "TimingData", {"Lines": {"81": row}})
        for ms, row in [
            (1216731, {"NumberOfLaps": 3, "LastLapTime": {"Value": "1:30.040"}}),
            (1256481, {"Sectors": {"0": {"Value": "39.596"}}}),
            (1298673, {"Sectors": {"1": {"Value": "42.242"}}}),
            (1333303, {"InPit": True}),
            (
                1367456,
                {
                    "LastLapTime": {"Value": "2:30.221"},
                    "Sectors": {"2": {"Value": "68.383"}},
                },
            ),
            (
                1465993,
                {"LastLapTime": {"Value": "1:38.575"}, "Sectors": {"2": {"Value": ""}}},
            ),
            (
                1478877,
                {
                    "NumberOfLaps": 4,
                    "PitOut": True,
                    "InPit": False,
                    "Sectors": {"0": {"Value": ""}, "1": {"Value": ""}},
                },
            ),
            (1516829, {"PitOut": False, "LastLapTime": {"Value": "2:30.221"}}),
            (1527030, {"Sectors": {"2": {"Value": "68.383"}}}),
            (1561231, {"Sectors": {"1": {"Value": "44.486"}}}),
            (1593185, {"NumberOfLaps": 5, "LastLapTime": {"Value": "3:46.120"}}),
            (1593343, {"Sectors": {"2": {"Value": "31.931"}}}),
        ]
    ]
    state = ReplaySessionManager(hass, "entry", SimpleNamespace())._build_initial_state(
        frames, seek_at
    )
    coord._merge_timingdata(json.loads(json.dumps(state["TimingData"])))
    for frame in frames:
        if frame.timestamp_ms < seek_at:
            continue
        if frame.timestamp_ms > seek_at:
            coord._merge_timingdata(frame.payload)
        driver = _driver_attributes(hass, coord, "81")
        if frame.timestamp_ms == 1527030:
            assert (driver["sector_3"], driver["sector_3_lap"]) == (68.383, 4)
        elif frame.timestamp_ms == 1593343:
            assert (driver["sector_3"], driver["sector_3_lap"]) == (31.931, 5)
        else:
            assert driver["sector_3"] is None
            if frame.timestamp_ms == 1561231:
                assert (driver["sector_2"], driver["sector_current_lap"]) == (44.486, 5)
            else:
                assert driver["sector_current_lap"] is None
    await coord.async_close()


async def test_stint_echo_cannot_move_pit_split_to_the_previous_lap(hass):
    """Australia FP3 car 87 repeats the in-lap time before pit-exit increments."""
    coord = _make_coord(hass)
    _merge_sector(
        coord,
        "87",
        2,
        {"Value": "52.296"},
        NumberOfLaps=12,
        LastLapTime={"Value": "2:20.368"},
    )
    _merge_sector(coord, "87", 0, {"Value": "30.041"})
    _merge_sector(coord, "87", 1, {"Value": "20.752"})
    coord._merge_timingdata({"Lines": {"87": {"InPit": True}}})
    _merge_sector(
        coord, "87", 2, {"Value": "53.520"}, LastLapTime={"Value": "1:44.313"}
    )
    assert _driver_attributes(hass, coord, "87")["sector_3_lap"] == 13
    coord._merge_timingapp(
        {"Lines": {"87": {"Stints": {"2": {"LapNumber": 12, "LapTime": "1:44.313"}}}}}
    )
    driver = _driver_attributes(hass, coord, "87")
    assert driver["completed_laps"] == 12
    assert driver["sector_current_lap"] == driver["sector_3_lap"] == 13
    assert coord._sector_bests.lap_times["87"][12] == "2:20.368"
    await coord.async_close()


async def test_pit_exit_explicitly_clears_all_current_splits(hass):
    """The empty values on pit exit leave bests intact, as after a seek."""
    coord = _make_coord(hass)
    _merge_sector(
        coord,
        "77",
        2,
        {"Value": "42.398", "PersonalFastest": True},
        NumberOfLaps=3,
        LastLapTime={"Value": "1:36.968"},
    )
    coord._merge_timingdata({"Lines": {"77": {"InPit": True}}})
    coord._merge_timingdata(
        {
            "Lines": {
                "77": {
                    "InPit": False,
                    "PitOut": True,
                    "NumberOfLaps": 4,
                    "Sectors": {str(i): {"Value": ""} for i in range(3)},
                }
            }
        }
    )
    driver = _driver_attributes(hass, coord, "77")
    assert driver["sector_3"] is None
    assert driver["sector_3_lap"] is None
    assert driver["sector_current_lap"] is None
    assert driver["sector_state"] == "awaiting_s1"
    assert driver["best_sector_3_lap"] == 3
    await coord.async_close()


@pytest.mark.parametrize(
    "delta",
    [
        {"2": {"Value": ""}},  # Barcelona FP2, car 30
        {"0": {"PersonalFastest": False}, "1": {"Value": ""}, "2": {"Value": ""}},
    ],
)
async def test_partial_pit_exit_clear_keeps_best_but_no_current_finish(hass, delta):
    """S3 can be cleared without a corresponding S1 value on pit exit."""
    coord = _make_coord(hass)
    _merge_sector(
        coord,
        "30",
        2,
        {"Value": "32.837", "PersonalFastest": True},
        NumberOfLaps=4,
        LastLapTime={"Value": "1:36.200"},
    )
    _merge_sector(coord, "30", 2, {"OverallFastest": False}, InPit=True)
    assert _driver_attributes(hass, coord, "30")["sector_3"] == 32.837
    row = {"InPit": False, "PitOut": True, "NumberOfLaps": 5, "Sectors": delta}
    coord._merge_timingdata({"Lines": {"30": row}})
    driver = _driver_attributes(hass, coord, "30")
    assert driver["sector_3"] is driver["sector_3_lap"] is None
    assert driver["sector_current_lap"] is driver["last_completed_sector"] is None
    _assert_best(driver, 2, 32.837, 4, None)
    await coord.async_close()


@pytest.mark.parametrize("mode", ["live", "stint_first", "initial", "checkpoint"])
async def test_impossible_pit_finish_clears_until_corrected(hass, mode):
    """Miami FP1, car 81. A pit correction exceeds its own lap time."""
    coord = _make_coord(hass)
    rows = [
        {"NumberOfLaps": 24, "LastLapTime": {"Value": "1:33.121"}},
        {"Sectors": {"0": {"Value": "32.531"}}},
        {"Sectors": {"1": {"Value": "34.906"}}},
        {"InPit": True},
        {
            "Sectors": {"2": {"Value": "31.171", "PersonalFastest": True}},
            "LastLapTime": {"Value": "1:38.608"},
        },
        {"Sectors": {"2": {"Value": "92.812"}}, "LastLapTime": {"Value": "1:01.641"}},
    ]
    frames = [
        ReplayFrame(i, "TimingData", {"Lines": {"81": row}})
        for i, row in enumerate(rows)
    ]
    echo = {"Lines": {"81": {"Stints": {"2": {"LapTime": "1:01.641"}}}}}
    if mode == "stint_first":
        # A numbered stint update can arrive before the timing correction.
        for frame in frames[:-1]:
            coord._merge_timingdata(frame.payload)
        echo["Lines"]["81"]["Stints"]["2"]["LapNumber"] = 24
        coord._merge_timingapp(echo)
        coord._merge_timingapp(echo)  # Retransmission before the timing update
        coord._merge_timingdata(frames[-1].payload)
    elif mode == "live":
        for frame in frames:
            coord._merge_timingdata(frame.payload)
        coord._merge_timingapp(echo)
    else:
        coord._handle_live_state(True, "replay")
        manager = ReplaySessionManager(hass, "entry", SimpleNamespace())
        frames.append(ReplayFrame(len(rows), "TimingAppData", echo))
        if mode == "initial":
            state = manager._build_initial_state(frames, len(rows))
        else:
            acc = manager._new_seek_checkpoint_accumulator()
            for frame in frames:
                manager._accumulate_seek_checkpoint_frame(acc, frame)
            state = manager._seek_checkpoint_state(acc)
        coord._merge_timingdata(json.loads(json.dumps(state["TimingData"])))
    assert rows[-1]["Sectors"]["2"]["Value"] == "92.812"
    _merge_sector(coord, "81", 2, {"PersonalFastest": True})
    driver = _driver_attributes(hass, coord, "81")
    assert driver["sector_3"] is driver["sector_3_lap"] is None
    assert driver["sector_current_lap"] is driver["last_completed_sector"] is None
    _assert_best(driver, 2, 31.171, 25, None)
    _merge_sector(
        coord, "81", 2, {"Value": "31.171"}, LastLapTime={"Value": "1:38.608"}
    )
    driver = _driver_attributes(hass, coord, "81")
    assert (driver["sector_3"], driver["sector_3_lap"]) == (31.171, 25)
    _assert_best(driver, 2, 31.171, 25, None)
    await coord.async_close()


async def test_mixed_snapshot_keeps_the_individual_lap_of_each_split(hass):
    """A missing new S1 must not relabel S2/S3 at a replay checkpoint."""
    coord = _make_coord(hass)
    coord._handle_live_state(True, "replay")
    manager = ReplaySessionManager(hass, "entry", SimpleNamespace())
    rows = [
        {
            "NumberOfLaps": 2,
            "LastLapTime": {"Value": "1:33.242"},
            "Sectors": [{"Value": value} for value in ("27.581", "33.950", "31.711")],
        },
        {"Sectors": {"1": {"Value": "33.041"}}},
        {
            "NumberOfLaps": 3,
            "LastLapTime": {"Value": "1:20.153"},
            "Sectors": {"2": {"Value": "21.001"}},
        },
    ]
    frames = [
        ReplayFrame(i * 1000, "TimingData", {"Lines": {"5": r}})
        for i, r in enumerate(rows)
    ]
    state = manager._build_initial_state(frames, 2000)
    coord._merge_timingdata(json.loads(json.dumps(state["TimingData"])))
    driver = _driver_attributes(hass, coord, "5")
    assert [driver[f"sector_{i}_lap"] for i in (1, 2, 3)] == [2, 3, 3]
    assert driver["sector_current_lap"] == 3
    await coord.async_close()


@pytest.mark.parametrize(
    ("rn", "number", "previous", "splits", "last"),
    [
        ("77", 3, "1:36.968", ("27.893", "32.831", "54.360"), "1:55.084"),
        ("30", 9, "1:20.890", ("34.730", "23.201", "54.803"), "1:52.734"),
        ("27", 16, None, ("60.578", "21.242", "51.150"), "2:12.970"),
    ],
)
async def test_pit_entry_finishes_the_same_sector_sequence(
    hass, rn, number, previous, splits, last
):
    """China Q1 and Australia FP3 report S3 before the pit-exit count."""
    coord = _make_coord(hass)
    coord._handle_live_state(True, "replay")
    manager = ReplaySessionManager(hass, "entry", SimpleNamespace())
    rows = [
        {
            "NumberOfLaps": number,
            **({"LastLapTime": {"Value": previous}} if previous else {}),
        },
        {
            "Sectors": {
                "0": {"Value": splits[0]},
                "1": {"Value": ""},
                "2": {"Value": ""},
            }
        },
        {"Sectors": {"1": {"Value": splits[1]}}},
        {"InPit": True},
        {"LastLapTime": {"Value": last}, "Sectors": {"2": {"Value": splits[2]}}},
        {"NumberOfLaps": number + 1, "InPit": False, "PitOut": True},
    ]
    frames = [
        ReplayFrame(idx * 1000, "TimingData", {"Lines": {rn: row}})
        for idx, row in enumerate(rows, start=1)
    ]
    for frame in frames[:4]:
        coord._merge_timingdata(frame.payload)
    before = _driver_attributes(hass, coord, rn)
    assert before["sector_1_lap"] == before["sector_2_lap"] == number + 1
    coord._merge_timingdata(frames[4].payload)

    def check_finish():
        driver = _driver_attributes(hass, coord, rn)
        assert driver["sector_3"] == float(splits[2])
        assert driver["sector_3_lap"] == before["sector_2_lap"]
        assert driver["sector_current_lap"] == number + 1
        assert driver["completed_laps"] == number
        assert coord._sector_bests.completed[rn] == number

    check_finish()
    coord._merge_timingdata(frames[5].payload)
    assert _driver_attributes(hass, coord, rn)["sector_3_lap"] == number + 1
    coord.reset_for_replay()
    state = manager._build_initial_state(frames, 5000)
    coord._merge_timingdata(json.loads(json.dumps(state["TimingData"])))
    check_finish()
    await coord.async_close()


@pytest.mark.parametrize("seek", [False, True])
async def test_separate_pit_finish_time_precedes_s3(hass, seek):
    """Miami qualifying sends the unnumbered time 166 ms before S3."""
    coord = _make_coord(hass)
    coord._handle_live_state(True, "replay")
    frames = [
        ReplayFrame(ms, "TimingData", {"Lines": {"12": row}})
        for ms, row in (
            (
                4184552,
                {
                    "NumberOfLaps": 15,
                    "LastLapTime": {"Value": "1:27.798"},
                    "Sectors": {"2": {"Value": "24.624"}},
                },
            ),
            (
                4218596,
                {
                    "Sectors": {
                        "0": {"Value": "33.955"},
                        "1": {"Value": ""},
                        "2": {"Value": ""},
                    }
                },
            ),
            (4255822, {"Sectors": {"1": {"Value": "37.286"}}}),
            (4286963, {"InPit": True}),
            (4293527, {"LastLapTime": {"Value": "1:48.971"}}),
        )
    ]
    if seek:
        state = ReplaySessionManager(
            hass, "entry", SimpleNamespace()
        )._build_initial_state(frames, 4293527)
        coord._merge_timingdata(json.loads(json.dumps(state["TimingData"])))
    else:
        for frame in frames:
            coord._merge_timingdata(frame.payload)
    coord._merge_timingdata(
        {
            "Lines": {
                "12": {
                    "Sectors": {
                        "0": {"PersonalFastest": False},
                        "2": {"Value": "37.730"},
                    }
                }
            }
        }
    )
    driver = _driver_attributes(hass, coord, "12")
    assert driver["sector_3_lap"] == driver["sector_current_lap"] == 16
    assert driver["completed_laps"] == 15
    await coord.async_close()


@pytest.mark.parametrize("clear_finish", [False, True])
async def test_new_s1_does_not_restore_s2_from_the_prior_finish(hass, clear_finish):
    coord = _make_coord(hass)
    coord._handle_live_state(True, "replay")
    delta = {"0": {"Value": "31.111"}}
    if clear_finish:
        delta["2"] = {"Value": ""}
    rows = [
        {"NumberOfLaps": 2},
        {"Sectors": {"0": {"Value": "25.381"}}},
        {"Sectors": {"1": {"Value": "29.189"}}},
        {
            "Sectors": {"2": {"Value": "42.398", "PersonalFastest": True}},
            "NumberOfLaps": 3,
            "LastLapTime": {"Value": "1:36.968"},
        },
        {"Sectors": delta},
    ]
    frames = [
        ReplayFrame(i * 1000, "TimingData", {"Lines": {"77": row}})
        for i, row in enumerate(rows)
    ]
    state = ReplaySessionManager(hass, "entry", SimpleNamespace())._build_initial_state(
        frames, 4000
    )
    coord._merge_timingdata(json.loads(json.dumps(state["TimingData"])))
    driver = _driver_attributes(hass, coord, "77")
    assert driver["sector_current_lap"] == driver["sector_1_lap"] == 4
    assert driver["sector_2"] is driver["sector_3"] is None
    assert driver["best_sector_3_lap"] == 3
    _merge_sector(coord, "77", 2, {"Value": "42.398"})
    assert _driver_attributes(hass, coord, "77")["sector_3_lap"] == 4
    await coord.async_close()


async def test_out_lap_s3_arrives_after_count_without_last_lap_time(hass):
    """China Q1 car 77 receives the count 156 ms before the split."""
    coord = _make_coord(hass)
    coord._handle_live_state(True, "replay")
    manager = ReplaySessionManager(hass, "entry", SimpleNamespace())
    frames = [
        ReplayFrame(ms, "TimingData", {"Lines": {"77": row}})
        for ms, row in (
            (893367, {"NumberOfLaps": 1, "PitOut": True}),
            (954928, {"Sectors": {"1": {"Value": "32.060"}}}),
            (1004576, {"NumberOfLaps": 2}),
            (1004732, {"Sectors": {"2": {"Value": "49.592"}}}),
        )
    ]
    for frame in frames:
        coord._merge_timingdata(frame.payload)
        if frame.timestamp_ms == 1004576:
            driver = _driver_attributes(hass, coord, "77")
            assert driver["sector_2_lap"] == driver["sector_current_lap"] == 2
            assert driver["sector_3"] is None
    for seek in (False, True):
        if seek:
            coord.reset_for_replay()
            state = manager._build_initial_state(frames, 1004732)
            coord._merge_timingdata(json.loads(json.dumps(state["TimingData"])))
        driver = _driver_attributes(hass, coord, "77")
        assert driver["sector_3"] == 49.592
        assert driver["sector_3_lap"] == driver["sector_current_lap"] == 2
    await coord.async_close()


@pytest.mark.parametrize(
    ("change", "invalidate"),
    [
        ({"LastLapTime": {"Value": "1:55.085"}}, None),
        ({"NumberOfLaps": 3}, None),
        ({"LastLapTime": {"Value": "1:55.084", "Deleted": True}}, None),
        ({}, {"Value": ""}),
        ({}, {"Stopped": True}),
    ],
)
async def test_no_pit_lap_override_without_consistent_splits(hass, change, invalidate):
    coord = _make_coord(hass)
    coord._handle_live_state(True, "replay")
    rows = [
        {"NumberOfLaps": 3, "LastLapTime": {"Value": "1:36.968"}},
        {"Sectors": {"0": {"Value": "27.893"}}},
        {"Sectors": {"1": {"Value": "32.831"}}},
    ]
    if invalidate:
        rows.append({"Sectors": {"1": invalidate}})
    rows.append(
        {
            "LastLapTime": {"Value": "1:55.084"},
            "Sectors": {"2": {"Value": "54.360"}},
            "InPit": True,
            **change,
        }
    )
    frames = [
        ReplayFrame(i * 1000, "TimingData", {"Lines": {"77": row}})
        for i, row in enumerate(rows)
    ]
    for frame in frames:
        coord._merge_timingdata(frame.payload)
    assert _driver_attributes(hass, coord, "77")["sector_3_lap"] == 3
    state = ReplaySessionManager(hass, "entry", SimpleNamespace())._build_initial_state(
        frames, 5000
    )
    coord.reset_for_replay()
    coord._merge_timingdata(json.loads(json.dumps(state["TimingData"])))
    assert _driver_attributes(hass, coord, "77")["sector_3_lap"] == 3
    await coord.async_close()


async def test_delayed_out_lap_split_across_yellow(hass):
    """Singapore SQ car 3 finishes 27 ms after the count, back under green."""
    coord = _make_coord(hass)
    coord._merge_timingdata({"Lines": {"3": {"NumberOfLaps": 1, "PitOut": True}}})
    _merge_sector(coord, "3", 1, {"Value": "44.184", "PersonalFastest": True})
    coord._on_trackstatus({"Status": "2"})
    coord._on_trackstatus({"Status": "1"})
    coord._merge_timingdata({"Lines": {"3": {"NumberOfLaps": 2}}})
    assert _driver_attributes(hass, coord, "3")["sector_2"] is None
    _merge_sector(coord, "3", 2, {"Value": "51.133", "PersonalFastest": True})
    driver = _driver_attributes(hass, coord, "3")
    assert driver["sector_3_lap"] == driver["best_sector_3_lap"] == 2
    await coord.async_close()


async def test_explicit_finish_count_overrides_a_gap_in_the_counter(hass):
    """Japan FP2 car 30 jumps from 23 to 25, confirmed in LapSeries."""
    coord = _make_coord(hass)
    coord._merge_timingdata({"Lines": {"30": {"NumberOfLaps": 23}}})
    _merge_sector(coord, "30", 0, {"Value": "37.782"})
    _merge_sector(coord, "30", 1, {"Value": "42.816"})
    _merge_sector(
        coord,
        "30",
        2,
        {"Value": "23.850"},
        NumberOfLaps=25,
        LastLapTime={"Value": "1:44.448"},
    )
    assert _driver_attributes(hass, coord, "30")["sector_3_lap"] == 25
    await coord.async_close()


@pytest.mark.parametrize(
    ("rn", "lap", "last", "splits", "bests"),
    [
        ("5", 2, "1:33.242", ("27.581", "33.950", "31.711"), (0, 1)),
        ("18", 3, "1:29.772", ("31.264", "36.251", "22.257"), (0, 2)),
    ],
)
@pytest.mark.parametrize("indexed", [False, True])
@pytest.mark.parametrize("partial_first", [False, True])
async def test_completed_lap_in_first_timing_row(
    hass, rn, lap, last, splits, bests, indexed, partial_first
):
    """Mexico FP3 starts mid-session with all three splits of a completed lap."""
    coord = _make_coord(hass)
    sectors = [
        {"Value": value, "PersonalFastest": idx in bests}
        for idx, value in enumerate(splits)
    ]
    row = {
        "InPit": rn == "5",
        "NumberOfLaps": lap,
        "LastLapTime": {"Value": last},
        "Sectors": {str(i): s for i, s in enumerate(sectors)} if indexed else sectors,
    }
    data = {"Lines": {rn: row}}
    checkpoint = SectorBests()
    if partial_first:
        partial = {"Lines": {rn: {**row, "Sectors": sectors[:2]}}}
        coord._merge_timingdata(partial)
        checkpoint.observe("TimingData", partial)
    coord._merge_timingdata(data)
    current = coord._state["drivers"][rn]["sectors"]["current"]
    assert [current[i]["lap"] for i in range(3)] == [lap] * 3
    coord._merge_timingapp(
        {"Lines": {rn: {"Stints": {"0": {"LapNumber": lap, "LapTime": last}}}}}
    )
    driver = _driver_attributes(hass, coord, rn)
    checkpoint.observe("TimingData", data)
    restored = SectorBests()
    restored.restore(json.loads(json.dumps(checkpoint.snapshot())))
    for idx in bests:
        _assert_best(driver, idx, float(splits[idx]), lap, None)
        assert restored.best(rn, idx)["lap"] == lap

    _merge_sector(coord, rn, 0, {"Value": "25.123", "PersonalFastest": True})
    _assert_best(_driver_attributes(hass, coord, rn), 0, 25.123, lap + 1, None)


async def test_seek_across_finish_line_preserves_split_laps(hass):
    """Hülkenberg's Mexico FP3 lap 10 is assembled from separate updates."""
    coord = _make_coord(hass)
    coord._handle_live_state(True, "replay")
    manager = ReplaySessionManager(hass, "entry", SimpleNamespace())
    frames = [
        ReplayFrame(ms, "TimingData", {"Lines": {"27": line}})
        for ms, line in (
            (7201, {"NumberOfLaps": 9, "LastLapTime": {"Value": "1:34.461"}}),
            (10082, {"Sectors": {"0": {"Value": "28.384"}}}),
            (42664, {"Sectors": {"1": {"Value": "32.506"}}}),
            (
                63598,
                {
                    "NumberOfLaps": 10,
                    "LastLapTime": {"Value": "1:21.941"},
                    "Sectors": {"2": {"Value": "21.051"}},
                },
            ),
        )
    ]
    for now, expected in ((63598, [10, 10, 10]), (42664, [10, 10, None])):
        coord.reset_for_replay()
        state = manager._build_initial_state(frames, now)
        coord._merge_timingdata(json.loads(json.dumps(state["TimingData"])))
        driver = _driver_attributes(hass, coord, "27")
        assert [driver[f"sector_{i}_lap"] for i in (1, 2, 3)] == expected


@pytest.mark.parametrize("delivery", ["separate", "s2_and_s3", "all_splits"])
async def test_next_lap_after_complete_row(hass, delivery):
    """A missing S1 must not leave the next S3 on the completed lap."""
    coord = _make_coord(hass)
    prior = {
        "NumberOfLaps": 2,
        "LastLapTime": {"Value": "1:33.242"},
        "Sectors": [{"Value": value} for value in ("27.581", "33.950", "31.711")],
    }
    coord._merge_timingdata({"Lines": {"5": prior}})
    s2 = {"Value": "33.041", "PersonalFastest": True}
    s3 = {"Value": "21.001", "PersonalFastest": True}
    if delivery != "separate":
        splits = {"1": s2, "2": s3}
        if delivery == "all_splits":
            splits["0"] = {"Value": "26.111", "PersonalFastest": True}
        coord._merge_timingdata({"Lines": {"5": {"Sectors": splits}}})
    else:
        _merge_sector(coord, "5", 1, s2)
        current = coord._state["drivers"]["5"]["sectors"]
        assert current["current_lap"] == 3
        assert current["state"] == "s2_done"
        _merge_sector(coord, "5", 2, s3)
    coord._merge_timingdata(
        {"Lines": {"5": {"NumberOfLaps": 3, "LastLapTime": {"Value": "1:20.153"}}}}
    )
    driver = _driver_attributes(hass, coord, "5")
    _assert_best(driver, 1, 33.041, 3, None)
    _assert_best(driver, 2, 21.001, 3, None)


@pytest.mark.parametrize("s3", [None, "31.710", "1e306"])
async def test_partial_or_mixed_splits_do_not_belong_to_finished_lap(hass, s3):
    """Do not move a new split back based on stale or incomplete timing data."""
    coord = _make_coord(hass)
    data = {
        "NumberOfLaps": 2,
        "LastLapTime": {"Value": "1:33.242"},
        "Sectors": [
            {"Value": "27.581", "PersonalFastest": True},
            {"Value": "33.950"},
            {"Value": s3},
        ],
    }
    coord._merge_timingdata({"Lines": {"5": data}})
    _assert_best(_driver_attributes(hass, coord, "5"), 0, 27.581, 3, None)


@pytest.mark.asyncio
@pytest.mark.parametrize("idx", [0, 1, 2], ids=["s1", "s2", "s3"])
async def test_split_personal_fastest_updates_best_and_keeps_inherited_flag(
    hass, idx
) -> None:
    """ANT Q2 values at 46:52.300, 48:19.077/.226 and 49:36.439."""
    coord = _make_coord(hass)
    coord._merge_timingdata({"Lines": {}, "SessionPart": 2})
    _merge_sector(
        coord,
        "12",
        idx,
        {"Value": "22.336", "OverallFastest": True, "PersonalFastest": True},
        NumberOfLaps=11,
    )
    _merge_sector(
        coord,
        "12",
        idx,
        {"Value": "21.707", "PersonalFastest": False},
        NumberOfLaps=12,
    )
    _merge_sector(coord, "12", idx, {"PersonalFastest": True})

    flagged = _driver_attributes(hass, coord, "12")
    _assert_best(flagged, idx, 21.707, flagged[f"sector_{idx + 1}_lap"], 2)

    _merge_sector(coord, "12", idx, {"Value": "19.759"}, NumberOfLaps=13)
    inherited = _driver_attributes(hass, coord, "12")
    _assert_best(inherited, idx, 19.759, inherited[f"sector_{idx + 1}_lap"], 2)
    assert inherited[f"sector_{idx + 1}_personal_fastest"] is True


@pytest.mark.asyncio
@pytest.mark.parametrize("idx", [0, 1, 2], ids=["s1", "s2", "s3"])
async def test_fastest_flag_before_value_survives_empty_sector_delta(hass, idx) -> None:
    """ANT's 48:46.179 clear and 49:07.048 flag precede the faster time."""
    coord = _make_coord(hass)
    coord._merge_timingdata({"Lines": {}, "SessionPart": 2})
    _merge_sector(coord, "12", idx, {"Value": "22.336", "PersonalFastest": True})
    _merge_sector(coord, "12", idx, {"Value": "21.707", "PersonalFastest": False})
    _merge_sector(coord, "12", idx, {"Value": "", "PersonalFastest": False})
    _merge_sector(coord, "12", idx, {"PersonalFastest": True})
    # A flag before the next time must not reclassify a cleared old candidate.
    driver = _driver_attributes(hass, coord, "12")
    assert driver[f"best_sector_{idx + 1}"] == pytest.approx(22.336)

    _merge_sector(coord, "12", idx, {"Value": "19.759"}, NumberOfLaps=13)
    driver = _driver_attributes(hass, coord, "12")
    _assert_best(driver, idx, 19.759, driver[f"sector_{idx + 1}_lap"], 2)


@pytest.mark.asyncio
async def test_explicit_non_personal_faster_time_does_not_replace_best(hass) -> None:
    """Keep the feed's fastest marking instead of taking an unqualified minimum."""
    coord = _make_coord(hass)
    coord._merge_timingdata({"Lines": {}, "SessionPart": 1})
    _merge_sector(coord, "16", 2, {"Value": "22.336", "PersonalFastest": True})
    _merge_sector(coord, "16", 2, {"Value": "19.860", "PersonalFastest": False})
    _merge_sector(coord, "16", 2, {"OverallFastest": True})
    driver = _driver_attributes(hass, coord, "16")
    assert driver["best_sector_3"] == pytest.approx(22.336)


@pytest.mark.asyncio
async def test_previous_value_flag_promotes_leclerc_completed_sector(hass) -> None:
    """LEC Q1's Value and PreviousValue/flag are separate real feed frames."""
    coord = _make_coord(hass)
    coord._merge_timingdata({"Lines": {}, "SessionPart": 1})
    _merge_sector(coord, "16", 2, {"Value": "30.518", "PersonalFastest": True})
    _merge_sector(
        coord,
        "16",
        2,
        {"Value": "19.860", "PersonalFastest": False},
        NumberOfLaps=5,
        LastLapTime={"Value": "1:17.532", "PersonalFastest": True},
    )
    _merge_sector(coord, "16", 2, {"PreviousValue": "19.860", "PersonalFastest": True})

    driver = _driver_attributes(hass, coord, "16")
    _assert_best(driver, 2, 19.860, 5, 1)
    assert driver["sector_3_lap"] == 5


@pytest.mark.asyncio
@pytest.mark.parametrize("idx", [0, 1], ids=["s1_flag", "s2_flag"])
async def test_flag_only_message_keeps_other_current_sector_and_progress(
    hass, idx
) -> None:
    coord = _make_coord(hass)
    coord._merge_timingdata({"Lines": {}, "SessionPart": 1})
    coord._merge_timingdata(
        {
            "Lines": {
                "16": {
                    "NumberOfLaps": 4,
                    "Sectors": {
                        "0": {"Value": "27.000", "PersonalFastest": False},
                        "1": {"Value": "31.000", "PersonalFastest": False},
                    },
                }
            }
        }
    )
    before = _driver_attributes(hass, coord, "16")
    _merge_sector(coord, "16", idx, {"PersonalFastest": True})
    after = _driver_attributes(hass, coord, "16")

    assert after["sector_1"] == before["sector_1"]
    assert after["sector_2"] == before["sector_2"]
    assert after["sector_1_lap"] == before["sector_1_lap"]
    assert after["sector_2_lap"] == before["sector_2_lap"]
    assert after["sector_state"] == "s2_done"
    assert after["sector_current_lap"] == before["sector_current_lap"]
    _assert_best(after, idx, (27.0, 31.0)[idx], 5, 1)


@pytest.mark.asyncio
@pytest.mark.parametrize("idx", [0, 1], ids=["s1_flag", "s2_flag"])
async def test_late_flag_after_s3_does_not_restore_cleared_current_sectors(
    hass, idx
) -> None:
    coord = _make_coord(hass)
    coord._merge_timingdata({"Lines": {}, "SessionPart": 1})
    _merge_sector(
        coord,
        "16",
        0,
        {"Value": "27.000", "PersonalFastest": False},
        NumberOfLaps=4,
    )
    _merge_sector(coord, "16", 1, {"Value": "31.000", "PersonalFastest": False})
    _merge_sector(coord, "16", 2, {"Value": "19.860", "PersonalFastest": False})
    _merge_sector(coord, "16", idx, {"PersonalFastest": True})

    driver = _driver_attributes(hass, coord, "16")
    _assert_best(driver, idx, (27.0, 31.0)[idx], 5, 1)
    assert driver["sector_1"] is None
    assert driver["sector_2"] is None
    assert driver["sector_3"] == pytest.approx(19.860)
    assert driver["sector_state"] == "lap_complete"
    assert driver["last_completed_sector"]["number"] == 3


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "invalid_delta",
    [{"Value": ""}, {"Value": "invalid"}, {"Status": 2048}, {"Stopped": True}],
    ids=["empty_value", "invalid_value", "no_time_status", "stopped"],
)
async def test_invalidated_candidate_is_not_promoted_by_later_flag(
    hass, invalid_delta
) -> None:
    coord = _make_coord(hass)
    coord._merge_timingdata({"Lines": {}, "SessionPart": 1})
    _merge_sector(coord, "16", 2, {"Value": "22.336", "PersonalFastest": True})
    _merge_sector(coord, "16", 2, {"Value": "19.860", "PersonalFastest": False})
    _merge_sector(coord, "16", 2, invalid_delta)
    _merge_sector(coord, "16", 2, {"PersonalFastest": True})
    driver = _driver_attributes(hass, coord, "16")
    assert driver["best_sector_3"] == pytest.approx(22.336)

    # A new valid time need not repeat Status or the already true fastest flag.
    _merge_sector(coord, "16", 2, {"Value": "19.759"}, NumberOfLaps=5)
    driver = _driver_attributes(hass, coord, "16")
    _assert_best(driver, 2, 19.759, driver["sector_3_lap"], 1)


@pytest.mark.asyncio
async def test_late_flag_keeps_new_lap_and_pending_completed_sector(hass) -> None:
    """A best flag for an older S3 must not consume the next pending S3."""
    coord = _make_coord(hass)
    coord._merge_timingdata({"Lines": {}, "SessionPart": 1})
    _merge_sector(
        coord,
        "16",
        2,
        {"Value": "30.518", "PersonalFastest": False},
        NumberOfLaps=28,
    )
    # LastLapTime corrects S3's initial next-lap attribution from 29 to 28.
    coord._merge_timingdata(
        {"Lines": {"16": {"NumberOfLaps": 28, "LastLapTime": {"Value": "1:30.0"}}}}
    )
    _merge_sector(coord, "16", 0, {"Value": "27.000"})
    coord._merge_timingdata(
        {"Lines": {"16": {"NumberOfLaps": 29, "LastLapTime": {"Value": "1:29.0"}}}}
    )
    _merge_sector(coord, "16", 0, {"Value": "26.500"})
    _merge_sector(coord, "16", 2, {"PersonalFastest": True})

    driver = _driver_attributes(hass, coord, "16")
    assert driver["sector_1"] == pytest.approx(26.5)
    assert driver["sector_1_lap"] == 30
    assert driver["sector_3"] is None
    assert driver["sector_state"] == "s1_done"
    assert driver["sector_current_lap"] == 30
    _assert_best(driver, 2, 30.518, 28, 1)

    _merge_sector(coord, "16", 2, {"Value": "25.000", "PersonalFastest": False})
    driver = _driver_attributes(hass, coord, "16")
    assert driver["sector_3"] == pytest.approx(25.0)
    assert driver["sector_3_lap"] == 29


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "reset", ["qualifying_part", "replay", "safety_car", "session"]
)
async def test_resets_do_not_revive_old_sector_from_flag_only_message(
    hass, reset
) -> None:
    coord = _make_coord(hass)
    coord._on_sessioninfo({"Key": 11400})
    coord._merge_timingdata({"Lines": {}, "SessionPart": 1})
    _merge_sector(coord, "16", 2, {"Value": "19.860", "PersonalFastest": False})
    if reset == "qualifying_part":
        coord._merge_timingdata({"Lines": {}, "SessionPart": 2})
    elif reset == "replay":
        coord.reset_for_replay()
    elif reset == "session":
        coord._on_sessioninfo({"Key": 11401})
    else:
        coord._on_trackstatus({"Status": "4"})
        coord._on_trackstatus({"Status": "1"})

    _merge_sector(coord, "16", 2, {"PersonalFastest": True})
    driver = _driver_attributes(hass, coord, "16")
    assert driver["sector_3"] is None
    assert driver["best_sector_3"] is None
    assert driver["sectors"]["personal_best"]["sector_3"]["time"] is None
    assert driver["sector_state"] == "awaiting_s1"


@pytest.mark.parametrize("status", ["2", "4", "5", "6", "7"])
async def test_personal_best_during_interruption_does_not_restore_live_sector(
    hass, status
):
    coord = _make_coord(hass)
    coord._merge_timingdata({"SessionPart": 2, "Lines": {}})
    _merge_sector(
        coord, "1", 0, {"Value": "24.308", "PersonalFastest": True}, NumberOfLaps=13
    )
    coord._on_trackstatus({"Status": status})
    _merge_sector(coord, "1", 0, {"Value": "24.209", "PersonalFastest": True})
    driver = _driver_attributes(hass, coord, "1")
    _assert_best(driver, 0, 24.209, 14, 2)
    assert driver["sector_1"] is None
    assert driver["sector_state"] == "awaiting_s1"
    coord._on_trackstatus({"Status": "1"})
    _merge_sector(coord, "1", 0, {"OverallFastest": True})
    assert _driver_attributes(hass, coord, "1")["sector_1"] is None
    await coord.async_close()


async def test_interrupted_s3_keeps_inherited_flag_and_completed_lap(hass):
    coord = _make_coord(hass)
    _merge_sector(coord, "5", 2, {"Value": "23.342", "PersonalFastest": True})
    coord._on_trackstatus({"Status": "2"})
    _merge_sector(
        coord,
        "5",
        2,
        {"Value": "23.106"},
        NumberOfLaps=17,
        LastLapTime={"Value": "1:20.360", "PersonalFastest": True},
    )
    driver = _driver_attributes(hass, coord, "5")
    _assert_best(driver, 2, 23.106, 17, None)
    assert driver["sector_3"] is None
    coord._on_trackstatus({"Status": "1"})
    _merge_sector(coord, "5", 2, {"Value": "23.002", "PersonalFastest": False})
    assert _driver_attributes(hass, coord, "5")["best_sector_3"] == 23.106
    await coord.async_close()


async def test_inherited_flag_after_yellow_and_new_part_same_frame(hass):
    coord = _make_coord(hass)
    coord._merge_timingdata({"SessionPart": 1, "Lines": {}})
    _merge_sector(
        coord, "11", 0, {"Value": "32.012", "PersonalFastest": True}, NumberOfLaps=3
    )
    coord._on_trackstatus({"Status": "2"})
    coord._on_trackstatus({"Status": "1"})
    _merge_sector(coord, "11", 0, {"Value": "31.774"})
    _assert_best(_driver_attributes(hass, coord, "11"), 0, 31.774, 4, 1)
    coord._merge_timingdata(
        {
            "SessionPart": 2,
            "Lines": {
                "11": {"Sectors": {"0": {"Value": "33.005", "PersonalFastest": True}}}
            },
        }
    )
    _assert_best(_driver_attributes(hass, coord, "11"), 0, 33.005, 4, 2)
    await coord.async_close()


async def test_pit_lap_deletion_uses_driver_lap_and_restores_previous_sector(hass):
    coord = _make_coord(hass)
    _merge_sector(
        coord, "77", 0, {"Value": "39.042", "PersonalFastest": True}, NumberOfLaps=4
    )
    coord._on_trackstatus({"Status": "4"})
    _merge_sector(
        coord, "77", 0, {"Value": "38.604", "PersonalFastest": True}, NumberOfLaps=5
    )
    assert _driver_attributes(hass, coord, "77")["best_sector_1"] == 38.604
    coord._on_push_lap_race_control(
        {
            "Messages": {
                "119": {
                    "Lap": 7,
                    "Message": "CAR 77 (BOT) LAP DELETED - TRACK LIMITS AT TURN 16 LAP 6 17:51:26 (PIT)",
                }
            }
        }
    )
    assert _driver_attributes(hass, coord, "77")["best_sector_1"] == 39.042
    await coord.async_close()


@pytest.mark.parametrize(
    "invalid",
    [
        {"Status": 2048},
        {"Stopped": True},
        {"Deleted": True},
        {"Value": ""},
        {"Value": "nan"},
        {"Value": "-1"},
    ],
)
async def test_invalid_sector_during_yellow_cannot_be_promoted_later(hass, invalid):
    coord = _make_coord(hass)
    coord._on_trackstatus({"Status": "2"})
    _merge_sector(
        coord, "5", 2, {"Value": "19.001", "PersonalFastest": True, **invalid}
    )
    _merge_sector(coord, "5", 2, {"PersonalFastest": True})
    assert _driver_attributes(hass, coord, "5")["best_sector_3"] is None
    await coord.async_close()


@pytest.mark.parametrize("target", ["LAP 9", "TIME 1:31.451"])
async def test_sector_reinstated_after_full_race_control_notice(hass, target):
    coord = _make_coord(hass)
    coord._on_trackstatus({"Status": "2"})
    _merge_sector(coord, "11", 0, {"Value": "29.038"}, NumberOfLaps=8)
    _merge_sector(coord, "11", 0, {"PersonalFastest": True})
    coord._merge_timingdata(
        {"Lines": {"11": {"NumberOfLaps": 9, "LastLapTime": {"Value": "1:31.451"}}}}
    )
    coord._merge_timingdata({"Lines": {"11": {"LastLapTime": {"Value": "1:46.929"}}}})

    def notice(text):
        coord._on_push_lap_race_control(
            {"Messages": [{"Lap": 10, "Message": f"CAR 11 (PER) {text}"}]}
        )

    notice("TIME 1:31.451 DELETED - TRACK LIMITS")
    assert _driver_attributes(hass, coord, "11")["best_sector_1"] is None
    notice(f"{target} WILL BE REINSTATED")
    driver = _driver_attributes(hass, coord, "11")
    _assert_best(driver, 0, 29.038, 9, None)
    assert driver["sector_1"] is None
    await coord.async_close()


@pytest.mark.parametrize(
    "lap_time,expected", [("1:18.393", 27.709), ("1:18.392", None)]
)
async def test_deleted_best_replaced_only_by_complete_matching_timed_lap(
    hass, lap_time, expected
):
    coord = _make_coord(hass)
    coord._merge_timingdata({"SessionPart": 2})
    _merge_sector(
        coord, "12", 0, {"Value": "27.602", "PersonalFastest": True}, NumberOfLaps=10
    )
    coord._merge_timingdata(
        {
            "Lines": {
                "12": {
                    "NumberOfLaps": 11,
                    "LastLapTime": {"Value": "1:18.178", "Deleted": True},
                }
            }
        }
    )
    _merge_sector(
        coord, "12", 0, {"Value": "27.709", "PersonalFastest": False}, NumberOfLaps=13
    )
    _merge_sector(coord, "12", 1, {"Value": "28.207"})
    _merge_sector(
        coord,
        "12",
        2,
        {"Value": "22.477", "PersonalFastest": True},
        NumberOfLaps=14,
        LastLapTime={"Value": lap_time, "PersonalFastest": True},
        BestLapTime={"Value": lap_time},
    )
    assert _driver_attributes(hass, coord, "12")["best_sector_1"] == expected
    await coord.async_close()


async def test_old_race_control_batch_cannot_predelete_future_race_laps(hass):
    """The Mexico race archive repeats the previous day's notices before lap 1."""
    coord = _make_coord(hass)
    coord._on_push_lap_race_control(
        {
            "Messages": [
                {
                    "Message": "CAR 10 (GAS) LAP DELETED - TRACK LIMITS AT TURN 12 LAP 2 11:35:28"
                },
                {
                    "Message": "CAR 10 (GAS) TIME 1:20.820 DELETED - TRACK LIMITS AT TURN 12 LAP 3 11:36:50"
                },
            ]
        }
    )
    _merge_sector(
        coord, "10", 2, {"Value": "21.808", "PersonalFastest": True}, NumberOfLaps=1
    )
    _assert_best(_driver_attributes(hass, coord, "10"), 2, 21.808, 1, None)
    _merge_sector(coord, "10", 0, {"Value": "28.249", "PersonalFastest": True})
    _assert_best(_driver_attributes(hass, coord, "10"), 0, 28.249, 2, None)
    await coord.async_close()


async def test_pit_exit_without_s1_cannot_reuse_deleted_in_lap(hass):
    coord = _make_coord(hass)
    _merge_sector(
        coord, "87", 1, {"Value": "46.687", "PersonalFastest": True}, NumberOfLaps=1
    )
    _merge_sector(coord, "87", 2, {"Value": "31.259"})
    coord._on_push_lap_race_control(
        {
            "Messages": [
                {
                    "Message": "CAR 87 (BEA) LAP DELETED - TRACK LIMITS AT TURN 3 LAP 2 16:01:31 (PIT)"
                }
            ]
        }
    )
    assert _driver_attributes(hass, coord, "87")["best_sector_2"] is None
    _merge_sector(
        coord,
        "87",
        1,
        {"Value": "", "PersonalFastest": False},
        NumberOfLaps=2,
        PitOut=True,
    )
    _merge_sector(coord, "87", 1, {"Value": "35.669", "PersonalFastest": True})
    _assert_best(_driver_attributes(hass, coord, "87"), 1, 35.669, 3, None)
    await coord.async_close()


async def test_replacement_sector_confirmed_after_lap_time_delta(hass):
    """Spain Q1 confirms the replacement S3 and best time in a later frame."""
    coord = _make_coord(hass)
    coord._merge_timingdata({"SessionPart": 1})
    _merge_sector(
        coord, "12", 1, {"Value": "33.589", "PersonalFastest": True}, NumberOfLaps=5
    )
    coord._on_push_lap_race_control(
        {
            "Messages": [
                {
                    "Message": "CAR 12 (ANT) LAP DELETED - TRACK LIMITS AT TURN 17 LAP 6 16:09:12 (PIT)"
                }
            ]
        }
    )
    _merge_sector(
        coord, "12", 0, {"Value": "28.763", "PersonalFastest": True}, NumberOfLaps=7
    )
    _merge_sector(coord, "12", 1, {"Value": "33.595", "PersonalFastest": False})
    coord._merge_timingdata(
        {"Lines": {"12": {"NumberOfLaps": 8, "LastLapTime": {"Value": "1:33.267"}}}}
    )
    _merge_sector(
        coord,
        "12",
        2,
        {"Value": "30.909", "PersonalFastest": True},
        BestLapTime={"Value": "1:33.267"},
        LastLapTime={"PersonalFastest": True},
    )
    _assert_best(_driver_attributes(hass, coord, "12"), 1, 33.595, 8, 1)
    await coord.async_close()


async def test_s3_at_finish_without_lap_time_survives_next_pit_deletion(hass):
    """Spain FP2 sends the lap 2 finish count before deleting pit lap 3."""
    coord = _make_coord(hass)
    _merge_sector(coord, "1", 1, {"Value": "38.241"}, NumberOfLaps=1)
    _merge_sector(
        coord, "1", 2, {"Value": "44.431", "PersonalFastest": True}, NumberOfLaps=2
    )
    coord._on_push_lap_race_control(
        {
            "Messages": [
                {
                    "Message": "CAR 1 (NOR) LAP DELETED - TRACK LIMITS AT TURN 1 LAP 3 (PIT)"
                }
            ]
        }
    )
    _assert_best(_driver_attributes(hass, coord, "1"), 2, 44.431, 2, None)
    await coord.async_close()


@pytest.mark.parametrize("when", ["early", "late", "replay"])
async def test_verified_fallback_after_sector_record_is_deleted(hass, when):
    """Gasly, Australia. The valid next best S2 need not be a best lap."""
    coord = _make_coord(hass)
    _merge_sector(
        coord, "10", 1, {"Value": "17.697", "PersonalFastest": True}, NumberOfLaps=3
    )
    _merge_sector(
        coord, "10", 1, {"Value": "17.647", "PersonalFastest": True}, NumberOfLaps=4
    )
    coord._merge_timingdata(
        {"Lines": {"10": {"NumberOfLaps": 5, "LastLapTime": {"Value": "1:27.040"}}}}
    )

    def remove():
        coord._on_push_lap_race_control(
            {
                "Messages": [
                    {
                        "Message": "CAR 10 (GAS) TIME 1:27.040 DELETED - TRACK LIMITS AT TURN 10 LAP 5 15:10:17"
                    }
                ]
            }
        )

    if when == "early":
        remove()
    _merge_sector(coord, "10", 0, {"Value": "30.052"}, NumberOfLaps=8)
    _merge_sector(coord, "10", 1, {"Value": "17.651", "PersonalFastest": False})
    _merge_sector(
        coord,
        "10",
        2,
        {"Value": "37.738"},
        NumberOfLaps=9,
        LastLapTime={"Value": "1:25.441", "PersonalFastest": False},
    )
    if when != "early":
        assert _driver_attributes(hass, coord, "10")["best_sector_2"] == 17.647
        if when == "replay":
            coord._sector_bests.restore(coord._sector_bests.snapshot())
        remove()
    _assert_best(_driver_attributes(hass, coord, "10"), 1, 17.651, 9, None)
    coord._on_push_lap_race_control(
        {"Messages": [{"Message": "CAR 10 (GAS) TIME 1:27.040 WILL BE REINSTATED"}]}
    )
    _assert_best(_driver_attributes(hass, coord, "10"), 1, 17.647, 5, None)
    await coord.async_close()


@pytest.mark.parametrize("seek", [True, False])
async def test_flag_mid_lap_keeps_proof_but_cannot_promote_an_old_sector(hass, seek):
    """Monaco FP1. The faster replacement S1 was set before the yellow."""
    coord = _make_coord(hass)
    _merge_sector(
        coord, "23", 0, {"Value": "20.096", "PersonalFastest": True}, NumberOfLaps=24
    )
    _merge_sector(
        coord, "23", 0, {"Value": "19.947", "PersonalFastest": True}, NumberOfLaps=28
    )
    coord._merge_timingdata(
        {"Lines": {"23": {"NumberOfLaps": 29, "LastLapTime": {"Value": "1:24.872"}}}}
    )
    coord._on_push_lap_race_control(
        {
            "Messages": [
                {
                    "Message": "CAR 23 (ALB) TIME 1:24.872 DELETED - TRACK LIMITS AT TURN 10 LAP 29 14:23:44"
                }
            ]
        }
    )
    _merge_sector(
        coord, "23", 0, {"Value": "20.076", "PersonalFastest": False}, NumberOfLaps=29
    )
    _merge_sector(coord, "23", 1, {"Value": "47.524"})
    coord._on_trackstatus({"Status": "2"})
    if seek:
        coord._sector_bests.restore(coord._sector_bests.snapshot())
    _merge_sector(coord, "23", 0, {"PersonalFastest": True})
    assert _driver_attributes(hass, coord, "23")["best_sector_1"] == 20.096
    _merge_sector(
        coord,
        "23",
        2,
        {"Value": "22.867"},
        NumberOfLaps=30,
        LastLapTime={"Value": "1:30.467"},
    )
    driver = _driver_attributes(hass, coord, "23")
    _assert_best(driver, 0, 20.076, 30, None)
    assert driver["sector_1"] is None
    await coord.async_close()
