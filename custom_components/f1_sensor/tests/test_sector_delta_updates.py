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
