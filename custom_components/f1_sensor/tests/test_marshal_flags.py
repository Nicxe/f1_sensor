"""Source-order checks for the shared marshal flag model."""

from datetime import UTC, datetime

import pytest

from custom_components.f1_sensor.marshal_flags import MarshalFlags

START = datetime(2026, 11, 6, tzinfo=UTC)
SESSION = "SessionStatus"
TRACK = "TrackStatus"
RC = "RaceControlMessages"
GREEN = {"Status": "1"}
RUNNING = {"Status": "Started"}


def flag(sector, value="YELLOW", utc="2026-11-06T16:09:40"):
    return {
        "Category": "Flag",
        "Scope": "Sector" if sector is not None else "Track",
        "Flag": value,
        "Sector": sector,
        "Utc": utc,
    }


@pytest.fixture
def model():
    flags = MarshalFlags("11405", not_before=START, start_position_ms=0)
    flags.observe(SESSION, RUNNING, position_ms=0)
    flags.observe(TRACK, GREEN, position_ms=1)
    return flags


def test_sao_paulo_fp1_independent_sectors_and_same_second_clears(model):
    # Source ids 33–37. Same-second rows must not overwrite one another.
    messages = {
        "34": flag(12, utc="2026-11-06T16:09:41"),
        "33": flag(13),
        "35": flag(13, "DOUBLE YELLOW", "2026-11-06T16:09:46"),
    }
    model.observe(RC, {"Messages": messages}, position_ms=2)
    first = model.snapshot
    assert first.status == "active"
    assert first.flags == ((12, "YELLOW"), (13, "DOUBLE YELLOW"))
    model.observe(RC, {"Messages": messages}, position_ms=3)
    assert model.snapshot == first
    clear = flag(13, "CLEAR", "2026-11-06T16:10:06")
    model.observe(RC, {"Messages": {"36": clear}}, position_ms=4)
    assert model.snapshot.flags == ((12, "YELLOW"),)
    model.observe(RC, {"Messages": [{**clear, "Sector": 12}]}, position_ms=5)
    assert model.snapshot.status == "clear"
    assert first.flags == ((12, "YELLOW"), (13, "DOUBLE YELLOW"))


def test_stale_all_clear_does_not_veto_baku_and_fresh_clear_retires_sao_paulo(model):
    model.observe(RC, {"Messages": [flag(6), flag(5)]}, position_ms=2)
    assert model.snapshot.flags == ((5, "YELLOW"), (6, "YELLOW"))
    model.observe(TRACK, {"Status": "2"}, position_ms=3)
    model.observe(RC, flag(5, "CLEAR"), position_ms=4)
    assert model.snapshot.flags == ((6, "YELLOW"),)
    model.observe(TRACK, GREEN, position_ms=5)
    assert model.snapshot.status == "clear"
    model.observe(RC, {"Messages": [flag(6), flag(5)]}, position_ms=6)
    assert not model.snapshot.flags


def test_monza_pit_exit_green_and_safety_car_do_not_clear_local_flags(model):
    model.observe(TRACK, {"Status": "6"}, position_ms=2)
    model.observe(
        RC,
        {
            "Messages": [
                flag(1, "DOUBLE YELLOW"),
                {**flag(None, "GREEN"), "Message": "GREEN LIGHT - PIT EXIT OPEN"},
            ]
        },
        position_ms=3,
    )
    for code in ("4", "6", "7"):
        model.observe(TRACK, {"Status": code}, position_ms=4)
        assert model.snapshot.flags == ((1, "DOUBLE YELLOW"),)
    model.observe(RC, flag(None, "CLEAR"), position_ms=5)
    assert model.snapshot.status == "clear"


def test_same_second_index_order_and_redelivery(model):
    rows = {"8": flag(30, "DOUBLE YELLOW"), "9": flag(30), "10": flag(1)}
    model.observe(RC, {"Messages": rows}, position_ms=2)
    model.observe(RC, {"Messages": {"8": rows["8"]}}, position_ms=3)
    assert model.snapshot.flags == ((1, "YELLOW"), (30, "YELLOW"))
    model.observe(RC, {"Messages": {"11": flag(30, "DOUBLE YELLOW")}}, position_ms=3)
    assert model.snapshot.flags == ((1, "YELLOW"), (30, "DOUBLE YELLOW"))


@pytest.mark.parametrize(
    "phase", ["Inactive", "Aborted", "Finished", "Finalised", "Ends"]
)
def test_no_activity_outside_started_or_after_terminal_phase(model, phase):
    model.observe(RC, flag(10), position_ms=2)
    model.observe(SESSION, {"Status": phase, "Started": "Started"}, position_ms=3)
    model.observe(RC, flag(4), position_ms=4)
    assert model.snapshot.status == "unknown"
    assert not model.snapshot.flags
    model.observe(SESSION, RUNNING, position_ms=5)
    model.observe(RC, flag(6, utc="2026-11-06T16:10:40"), position_ms=6)
    assert model.snapshot.flags == (
        ((6, "YELLOW"),) if phase in ("Aborted", "Inactive", "Finished") else ()
    )


def test_china_q3_after_q2_finish_with_late_track_status(model):
    model.observe(RC, flag(19, "DOUBLE YELLOW"), position_ms=2)
    model.observe(SESSION, {"Status": "Finished"}, position_ms=3)
    model.observe(SESSION, {"Status": "Inactive"}, position_ms=4)
    model.observe(SESSION, RUNNING, position_ms=5)
    model.observe(
        RC,
        {
            "Messages": {
                "28": flag(4, utc="2026-11-06T16:10:44"),
                "29": flag(4, "DOUBLE YELLOW", "2026-11-06T16:10:44"),
            }
        },
        position_ms=6,
    )
    assert model.snapshot.flags == ((4, "DOUBLE YELLOW"),)


def test_track_red_suppresses_flags_until_resumption(model):
    model.observe(RC, flag(1), position_ms=2)
    model.observe(TRACK, {"Status": "5"}, position_ms=3)
    model.observe(RC, flag(2), position_ms=4)
    assert model.snapshot.status == "unknown"
    assert not model.snapshot.flags
    model.observe(TRACK, GREEN, position_ms=5)
    assert model.snapshot.status == "clear"


def test_previous_day_stale_and_unrelated_messages(model):
    model.observe(RC, flag(7, utc="2026-11-05T16:10:00"), position_ms=2)
    assert model.snapshot.status == "clear"
    model.observe(RC, flag(7), position_ms=3)
    model.observe(RC, flag(7, "CLEAR", "2026-11-06T16:09:39Z"), position_ms=4)
    model.observe(
        RC,
        {
            "Messages": [
                {},
                {"Scope": "Driver", "Flag": "BLUE"},
                {"Category": "Other", "Message": "CLEAR IN TRACK SECTOR 7"},
            ]
        },
        position_ms=5,
    )
    assert model.snapshot.flags == ((7, "YELLOW"),)


def test_late_subscription_disconnect_and_rewind():
    f = MarshalFlags("11405", not_before=START, start_position_ms=0)
    frames = [
        (0, SESSION, RUNNING),
        (1, TRACK, {"Status": "2"}),
        (2, RC, {"Messages": [flag(12), flag(13, "DOUBLE YELLOW")]}),
        (3, RC, flag(13, "CLEAR", "2026-11-06T16:10:06")),
        (4, TRACK, GREEN),
    ]
    assert f.snapshot.status == "unknown"
    f.rebuild(frames[:2])
    assert f.snapshot.status == "unknown"
    f.rebuild(frames[:3])
    both = f.snapshot
    assert len(both.flags) == 2
    f.invalidate()
    f.observe(RC, flag(5), position_ms=3)
    assert f.snapshot.status == "unknown"
    assert not f.snapshot.flags
    f.rebuild(frames)
    assert f.snapshot.status == "clear"
    f.rebuild(frames[:3])
    assert f.snapshot == both
    f.observe(RC, frames[3][-1], position_ms=3)
    assert f.snapshot.flags == ((12, "YELLOW"),)
    f.observe(TRACK, GREEN, position_ms=1)
    assert f.snapshot.status == "unknown"


@pytest.mark.parametrize("sector", [None, False, 0, -1, 1.5, "13x", 999999])
def test_bad_sector_cannot_clear_a_different_sector(model, sector):
    model.observe(RC, flag(13), position_ms=2)
    model.observe(RC, {**flag(13, "CLEAR"), "Sector": sector}, position_ms=3)
    assert model.snapshot.status == "unknown"
    assert not model.snapshot.flags


def test_snapshot_is_not_history_and_session_identity_is_never_reused(model):
    model.observe(RC, flag(6), position_ms=2)
    model.observe(RC, {"_f1_snapshot": True, "Messages": [flag(3)]}, position_ms=3)
    assert model.snapshot.status == "unknown"
    model.rebuild([(0, SESSION, RUNNING), (2, RC, flag(2))])
    assert model.snapshot.flags == ((2, "YELLOW"),)
    model.observe("SessionInfo", {"Key": 11406}, position_ms=3)
    model.observe(RC, flag(6), position_ms=4)
    assert model.snapshot.session_key == "11405"
    assert model.snapshot.status == "unknown"
    assert not model.snapshot.flags


def test_mexico_previous_day_status_cannot_report_clear_or_prime_the_race():
    flags = MarshalFlags(
        "11404",
        not_before=datetime(2026, 11, 1, 20, 3, 25, tzinfo=UTC),
        start_position_ms=96051858,
    )
    for ms, feed, payload in (
        (0, TRACK, GREEN),
        (618756, SESSION, RUNNING),
        (1222396, TRACK, GREEN),
        (92786819, SESSION, {"Status": "Inactive"}),
        (96051858, SESSION, RUNNING),
    ):
        flags.observe(feed, payload, position_ms=ms)
        assert flags.snapshot.status == "unknown"
    flags.observe(RC, flag(6, utc="2026-11-01T20:04:18"), position_ms=96104721)
    assert flags.snapshot.flags == ((6, "YELLOW"),)
    flags.observe(TRACK, GREEN, position_ms=96109272)
    assert flags.snapshot.status == "clear"


def test_complete_list_preserves_same_second_reactivation_and_repetition(model):
    rows = [flag(5), flag(5, "CLEAR"), flag(5)]
    for ms in (2, 3):
        model.observe(RC, {"Messages": rows}, position_ms=ms)
        assert model.snapshot.flags == ((5, "YELLOW"),)


def test_delayed_local_clear_does_not_depend_on_another_sectors_timestamp(model):
    model.observe(RC, flag(8), position_ms=2)
    model.observe(RC, flag(6, utc="2026-11-06T16:09:42"), position_ms=3)
    model.observe(RC, flag(8, "CLEAR", "2026-11-06T16:09:41"), position_ms=4)
    assert model.snapshot.flags == ((6, "YELLOW"),)


def test_missing_start_and_interrupted_history_fail_closed(model):
    model.rebuild([(12, SESSION, RUNNING), (13, TRACK, GREEN)])
    assert model.snapshot.status == "unknown"

    def interrupted():
        yield 0, SESSION, RUNNING
        yield 2, RC, flag(6)
        raise OSError("history interrupted")

    with pytest.raises(OSError):
        model.rebuild(interrupted())
    assert model.snapshot.status == "unknown"
    model.rebuild([(0, SESSION, RUNNING), (2, TRACK, GREEN)])
    assert model.snapshot.status == "clear"


def test_missing_index_could_have_cleared_a_sector(model):
    model.observe(RC, {"Messages": {"12": flag(3)}}, position_ms=2)
    model.observe(RC, {"Messages": {"14": flag(4)}}, position_ms=3)
    assert model.snapshot.status == "unknown"
    assert not model.snapshot.flags
    model.rebuild(
        [
            (0, SESSION, RUNNING),
            (
                2,
                RC,
                {"Messages": {"12": flag(3), "13": flag(3, "CLEAR"), "14": flag(4)}},
            ),
        ]
    )
    assert model.snapshot.flags == ((4, "YELLOW"),)


def test_previous_session_key_is_rejected_even_before_start():
    flags = MarshalFlags("11405", not_before=START, start_position_ms=1)
    flags.rebuild(
        [(0, "SessionInfo", {"Key": 11404}), (1, SESSION, RUNNING), (2, RC, flag(6))]
    )
    assert flags.snapshot.status == "unknown"


@pytest.mark.parametrize(
    "bad",
    [
        {"Messages": None},
        {"Messages": {"timestamp": flag(6)}},
        {"Messages": [None]},
        {**flag(1, "CLEAR"), "Utc": "not-a-time"},
        {**flag(1), "Flag": None},
    ],
)
def test_incomplete_sector_evidence_cannot_be_trusted(model, bad):
    model.observe(RC, flag(1), position_ms=2)
    model.observe(RC, bad, position_ms=3)
    assert model.snapshot.status == "unknown"
    assert not model.snapshot.flags


def test_repeat_after_global_clear_does_not_restore_an_old_flag(model):
    model.observe(RC, flag(1), position_ms=2)
    model.observe(TRACK, GREEN, position_ms=3)
    model.observe(RC, flag(1), position_ms=4)
    assert not model.snapshot.flags


@pytest.mark.parametrize("global_flag", ["CLEAR", "RED"])
def test_delayed_global_decision_cannot_leave_preceding_flags_active(
    model, global_flag
):
    rows = {
        "1": flag(8),
        "2": flag(6, utc="2026-11-06T16:09:42"),
        "3": flag(None, global_flag, "2026-11-06T16:09:41"),
    }
    model.observe(RC, {"Messages": rows}, position_ms=2)
    if global_flag == "RED":
        assert model.snapshot.status == "unknown"
    else:
        assert model.snapshot.flags == ((6, "YELLOW"),)
        model.observe(RC, {"Messages": rows}, position_ms=3)
        assert model.snapshot.flags == ((6, "YELLOW"),)
