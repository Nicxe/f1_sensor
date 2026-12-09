"""Verify Grand Prix podium identity, safeguards and durable delivery."""

import asyncio
from copy import deepcopy
from datetime import timedelta
import json
from pathlib import Path
from unittest.mock import patch

from homeassistant.core import callback
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util.file import WriteError
import pytest
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.f1_sensor.podium import RACE_SUMMARY_EVENT, RaceSummaryTracker


@pytest.fixture
def classification():
    path = Path(__file__).parent / "fixtures" / "jolpica_2026_australia_results.json"
    return json.loads(path.read_text())


def _race(data):
    return data["MRData"]["RaceTable"]["Races"][0]


@pytest.fixture
def schedule(classification):
    schedule = deepcopy(classification)
    _race(schedule).pop("Results")
    return schedule


@pytest.fixture
def next_classification(classification):
    """Keep the Australian podium to exercise race identity across two rounds."""
    second = deepcopy(classification)
    second["MRData"]["RaceTable"]["round"] = "2"
    _race(second).update(
        round="2", raceName="Chinese Grand Prix", date="2026-03-15", time="07:00:00Z"
    )
    return second


@pytest.fixture
def two_race_schedule(schedule, next_classification):
    calendar = deepcopy(schedule)
    next_race = dict(_race(next_classification))
    next_race.pop("Results")
    calendar["MRData"]["RaceTable"].pop("round", None)
    calendar["MRData"]["RaceTable"]["Races"].append(next_race)
    calendar["MRData"]["total"] = "2"
    return calendar


@pytest.fixture
def guard():
    return {"blocked": False, "delay": 0}


@pytest.fixture
def create_tracker(hass, guard):
    return lambda: RaceSummaryTracker(
        hass,
        "test_entry",
        is_blocked=lambda: guard["blocked"],
        get_delay=lambda: guard["delay"],
    )


@pytest.fixture
def events(hass):
    received = []

    @callback
    def receive(event):
        received.append(event)

    unsubscribe = hass.bus.async_listen(RACE_SUMMARY_EVENT, receive)
    yield received
    unsubscribe()


async def test_real_podium_survives_repeated_callbacks_and_restart(
    hass, freezer, create_tracker, schedule, classification, events
):
    freezer.move_to("2026-03-07T09:00:00Z")
    tracker = create_tracker()
    await tracker.async_start()
    freezer.move_to("2026-03-08T06:00:00Z")
    _race(classification)["Results"].reverse()
    await asyncio.gather(
        *(tracker.async_observe(schedule, classification) for _ in range(3))
    )
    await tracker.async_close()
    tracker = create_tracker()
    await tracker.async_start()
    await tracker.async_observe(schedule, classification)
    await hass.async_block_till_done()
    assert len(events) == 1
    payload = events[0].data
    assert payload["race_id"] == "2026-1"
    assert payload["entry_id"] == "test_entry"
    assert payload["winner"] == payload["podium"][0]
    assert payload["winner"]["driver_name"] == "George Russell"
    assert [row["position"] for row in payload["podium"]] == [1, 2, 3]
    assert [(row["driver_id"], row["driver_code"]) for row in payload["podium"]] == [
        ("russell", "RUS"),
        ("antonelli", "ANT"),
        ("leclerc", "LEC"),
    ]
    await tracker.async_close()


@pytest.mark.parametrize("calendar_available", [True, False])
async def test_first_activation_after_known_result_is_a_silent_baseline(
    hass, freezer, create_tracker, schedule, classification, events, calendar_available
):
    freezer.move_to("2026-03-08T07:00:00Z")
    tracker = create_tracker()
    await tracker.async_start()
    calendar = schedule if calendar_available else None
    await tracker.async_observe(calendar, classification)
    await tracker.async_close()
    tracker = create_tracker()
    await tracker.async_start()
    await tracker.async_observe(calendar, classification)
    await hass.async_block_till_done()
    assert not events
    await tracker.async_close()


async def test_pending_delay_survives_restart(
    hass, freezer, guard, create_tracker, schedule, classification, events
):
    guard["delay"] = 50
    freezer.move_to("2026-03-07T09:00:00Z")
    tracker = create_tracker()
    await tracker.async_start()
    freezer.move_to("2026-03-08T06:00:00Z")
    await tracker.async_observe(schedule, classification)
    await tracker.async_close()
    freezer.tick(timedelta(seconds=35))
    tracker = create_tracker()
    await tracker.async_start()
    await tracker.async_observe(schedule, classification)
    await hass.async_block_till_done()
    assert not events
    freezer.tick(timedelta(seconds=16))
    async_fire_time_changed(hass, dt_util.utcnow())
    await hass.async_block_till_done()
    assert len(events) == 1
    await tracker.async_close()


async def test_older_round_preserves_the_pending_podium_and_its_deadline(
    hass, freezer, guard, create_tracker, classification, next_classification, events
):
    freezer.move_to("2026-03-06T12:00:00Z")
    guard["delay"] = 300
    tracker = create_tracker()
    await tracker.async_start()
    try:
        freezer.move_to("2026-03-15T10:00:00Z")
        await tracker.async_observe(None, next_classification)

        freezer.tick(timedelta(seconds=240))
        await tracker.async_observe(None, classification)
        freezer.tick(timedelta(seconds=59))
        async_fire_time_changed(hass, dt_util.utcnow())
        await hass.async_block_till_done()
        assert not events

        freezer.tick(timedelta(seconds=2))
        async_fire_time_changed(hass, dt_util.utcnow())
        await hass.async_block_till_done()
        assert [event.data["race_id"] for event in events] == ["2026-2"]
    finally:
        await tracker.async_close()


@pytest.mark.parametrize("calendar_available", [True, False])
async def test_mid_race_partial_classification_is_completed_after_restart(
    hass, freezer, create_tracker, schedule, classification, events, calendar_available
):
    freezer.move_to("2026-03-08T05:30:00Z")
    tracker = create_tracker()
    await tracker.async_start()
    calendar = schedule if calendar_available else None
    partial = deepcopy(classification)
    _race(partial)["Results"] = _race(partial)["Results"][:1]
    await tracker.async_observe(
        calendar, partial, result_fetched_at=dt_util.utcnow().timestamp()
    )
    await tracker.async_close()
    tracker = create_tracker()
    await tracker.async_start()
    freezer.move_to("2026-03-10T08:00:00Z")
    await tracker.async_observe(calendar, classification)
    await hass.async_block_till_done()
    assert len(events) == 1
    await tracker.async_close()


@pytest.mark.parametrize(
    "invalid",
    [
        "missing",
        "sprint",
        "duplicate_position",
        "duplicate_driver",
        "nonclassified",
        "no_identity",
        "no_time",
        "previous_year",
        "future",
        "different_round",
        "different_date",
    ],
)
async def test_wrong_or_incomplete_rows_wait_for_a_current_confirmed_podium(
    hass, freezer, create_tracker, schedule, classification, events, invalid
):
    freezer.move_to("2026-03-07T04:00:00Z")
    tracker = create_tracker()
    await tracker.async_start()
    freezer.move_to("2026-03-08T06:00:00Z")
    bad = deepcopy(classification)
    race = _race(bad)
    rows = race["Results"]
    if invalid == "missing":
        rows.pop(1)
    elif invalid == "sprint":
        race["SprintResults"] = race.pop("Results")
    elif invalid == "duplicate_position":
        rows.append(rows[0])
    elif invalid == "duplicate_driver":
        rows[1]["Driver"] = rows[0]["Driver"]
    elif invalid == "nonclassified":
        rows[1]["positionText"] = "D"
    elif invalid == "no_identity":
        rows[0]["Driver"].pop("driverId")
    elif invalid == "no_time":
        _race(schedule).pop("time")
    elif invalid == "previous_year":
        race["season"] = "2025"
    elif invalid == "future":
        _race(schedule)["time"] = "23:00:00Z"
    elif invalid == "different_round":
        race["round"] = "2"
    elif invalid == "different_date":
        race["date"] = "2026-03-01"
    await tracker.async_observe(schedule, bad)
    await hass.async_block_till_done()
    assert not events
    await tracker.async_close()


@pytest.mark.parametrize(
    "suppressed",
    ["before_result", "during_delay", "restored_pending", "protected_restart"],
)
async def test_protection_silently_consumes_the_race(
    hass, freezer, guard, create_tracker, classification, schedule, events, suppressed
):
    freezer.move_to("2026-03-07T04:00:00Z")
    tracker = create_tracker()
    await tracker.async_start()
    guard["delay"] = 20
    freezer.move_to("2026-03-08T06:00:00Z")
    if suppressed == "before_result":
        guard["blocked"] = True
        tracker.context_changed()
    await tracker.async_observe(schedule, classification)
    if suppressed in {"restored_pending", "protected_restart"}:
        await tracker.async_close()
        guard["blocked"] = suppressed == "protected_restart"
        tracker = create_tracker()
        await tracker.async_start()
    guard["blocked"] = True
    tracker.context_changed()
    guard["blocked"] = False
    tracker.context_changed()
    await tracker.async_close()
    tracker = create_tracker()
    await tracker.async_start()
    freezer.tick(timedelta(minutes=2))
    await tracker.async_observe(schedule, classification)
    async_fire_time_changed(hass, dt_util.utcnow())
    await hass.async_block_till_done()
    assert not events
    await tracker.async_close()


async def test_extended_delay_and_withdrawn_result_cancel_premature_delivery(
    hass, freezer, guard, create_tracker, classification, schedule, events
):
    freezer.move_to("2026-03-07T04:00:00Z")
    tracker = create_tracker()
    await tracker.async_start()
    freezer.move_to("2026-03-08T06:00:00Z")
    guard["delay"] = 10
    await tracker.async_observe(schedule, classification)
    guard["delay"] = 45
    tracker.context_changed()
    await hass.async_block_till_done()
    freezer.tick(timedelta(seconds=12))
    async_fire_time_changed(hass, dt_util.utcnow())
    await hass.async_block_till_done()
    assert not events
    await tracker.async_observe(schedule, {})
    freezer.tick(timedelta(seconds=40))
    async_fire_time_changed(hass, dt_util.utcnow())
    await hass.async_block_till_done()
    assert not events
    await tracker.async_observe(schedule, classification)
    await hass.async_block_till_done()
    assert len(events) == 1
    await tracker.async_close()


async def test_storage_read_and_write_failures_require_success_before_delivery(
    hass, freezer, create_tracker, classification, schedule, events
):
    freezer.move_to("2026-03-07T04:00:00Z")
    tracker = create_tracker()
    with patch.object(tracker._store, "async_load", side_effect=OSError):
        await tracker.async_start()
    await tracker.async_observe(schedule, {})
    freezer.move_to("2026-03-08T06:00:00Z")
    # Store.async_save can log a disk error and return normally.
    with patch.object(tracker._store, "async_save", return_value=None):
        await tracker.async_observe(schedule, classification)
    await hass.async_block_till_done()
    assert not events
    await tracker.async_observe(schedule, classification)
    await hass.async_block_till_done()
    assert len(events) == 1
    await tracker.async_close()


async def test_two_races_with_the_same_winner_emit_once_each(
    hass,
    freezer,
    create_tracker,
    classification,
    next_classification,
    two_race_schedule,
    events,
):
    freezer.move_to("2026-03-07T04:00:00Z")
    tracker = create_tracker()
    await tracker.async_start()
    freezer.move_to("2026-03-08T06:00:00Z")
    await tracker.async_observe(two_race_schedule, classification)
    freezer.move_to("2026-03-15T10:00:00Z")
    await tracker.async_observe(two_race_schedule, classification)
    await tracker.async_observe(two_race_schedule, next_classification)
    await tracker.async_observe(two_race_schedule, next_classification)
    await hass.async_block_till_done()
    assert [event.data["race_id"] for event in events] == ["2026-1", "2026-2"]
    assert all(event.data["winner"]["driver_id"] == "russell" for event in events)
    await tracker.async_close()


@pytest.mark.parametrize(
    "restart", [False, True], ids=["uninterrupted", "after-restart"]
)
async def test_older_result_after_a_partial_new_round_without_calendar(
    hass, freezer, create_tracker, classification, next_classification, events, restart
):
    freezer.move_to("2026-03-06T12:00:00Z")
    tracker = create_tracker()
    await tracker.async_start()
    freezer.move_to("2026-03-15T10:00:00Z")
    partial = deepcopy(next_classification)
    _race(partial)["Results"] = _race(partial)["Results"][:1]
    partial["MRData"]["total"] = "1"
    await tracker.async_observe(None, partial)
    if restart:
        await tracker.async_close()
        tracker = create_tracker()
        await tracker.async_start()

    await tracker.async_observe(None, classification)
    await hass.async_block_till_done()
    assert not events
    await tracker.async_observe(None, next_classification)
    await hass.async_block_till_done()
    assert [event.data["race_id"] for event in events] == ["2026-2"]
    await tracker.async_close()


async def test_protected_result_stays_silent_after_calendar_catches_up(
    hass,
    freezer,
    guard,
    create_tracker,
    schedule,
    two_race_schedule,
    next_classification,
    events,
):
    freezer.move_to("2026-03-06T12:00:00Z")
    tracker = create_tracker()
    await tracker.async_start()
    freezer.move_to("2026-03-15T10:00:00Z")
    guard["blocked"] = True
    tracker.context_changed()
    await tracker.async_observe(schedule, next_classification)
    await hass.async_block_till_done()
    assert not events
    guard["blocked"] = False
    tracker.context_changed()
    await tracker.async_close()

    tracker = create_tracker()
    await tracker.async_start()
    await tracker.async_observe(two_race_schedule, next_classification)
    await hass.async_block_till_done()
    assert not events
    await tracker.async_close()


async def test_failed_opt_out_write_does_not_backfill_a_podium(
    hass,
    freezer,
    create_tracker,
    two_race_schedule,
    classification,
    next_classification,
    events,
):
    freezer.move_to("2026-03-06T12:00:00Z")
    tracker = create_tracker()
    await tracker.async_start()
    await tracker.async_close()

    # Store.async_save logs this disk failure and returns normally.
    with patch.object(
        Store, "_async_write_data", side_effect=WriteError("disk full")
    ) as write:
        await RaceSummaryTracker.async_deactivate(hass, "test_entry")
    write.assert_awaited()

    freezer.move_to("2026-03-08T08:30:00Z")
    tracker = create_tracker()
    await tracker.async_start()
    await tracker.async_observe(two_race_schedule, classification)
    await hass.async_block_till_done()
    assert not events
    await tracker.async_close()

    freezer.move_to("2026-03-15T10:00:00Z")
    tracker = create_tracker()
    await tracker.async_start()
    await tracker.async_observe(two_race_schedule, next_classification)
    await hass.async_block_till_done()
    assert [event.data["race_id"] for event in events] == ["2026-2"]
    await tracker.async_close()


async def test_new_race_start_during_checkpoint_write_supersedes_old_podium(
    hass,
    freezer,
    create_tracker,
    two_race_schedule,
    classification,
    next_classification,
    events,
):
    freezer.move_to("2026-03-06T12:00:00Z")
    tracker = create_tracker()
    await tracker.async_start()
    real_save = tracker._store.async_save

    async def save_across_start(state):
        await real_save(state)
        if state.get("handled") == [2026, 1]:
            freezer.move_to("2026-03-15T07:00:00.001Z")

    freezer.move_to("2026-03-15T06:59:59.999Z")
    with patch.object(tracker._store, "async_save", side_effect=save_across_start):
        await tracker.async_observe(two_race_schedule, classification)
    await hass.async_block_till_done()
    assert not events

    freezer.move_to("2026-03-15T10:00:00Z")
    await tracker.async_observe(two_race_schedule, next_classification)
    await hass.async_block_till_done()
    assert [event.data["race_id"] for event in events] == ["2026-2"]
    await tracker.async_close()


async def test_clean_unload_during_delivery_checkpoint_restores_unsent_result(
    hass, freezer, create_tracker, classification, schedule, events
):
    freezer.move_to("2026-03-07T04:00:00Z")
    tracker = create_tracker()
    await tracker.async_start()
    freezer.move_to("2026-03-08T06:00:00Z")
    entered, release = asyncio.Event(), asyncio.Event()
    real_save = tracker._store.async_save

    async def delayed_save(state):
        if "handled" in state:
            entered.set()
            await release.wait()
        await real_save(state)

    with patch.object(tracker._store, "async_save", side_effect=delayed_save):
        observe = asyncio.create_task(tracker.async_observe(schedule, classification))
        await entered.wait()
        close = asyncio.create_task(tracker.async_close())
        await asyncio.sleep(0)
        release.set()
        await asyncio.gather(observe, close)
    await hass.async_block_till_done()
    assert not events
    tracker = create_tracker()
    await tracker.async_start()
    await tracker.async_observe(schedule, classification)
    await hass.async_block_till_done()
    assert len(events) == 1
    await tracker.async_close()


@pytest.mark.parametrize(
    "bad",
    [
        {"handled": "broken"},
        {"pending": [2026, 1], "observed_at": "not a timestamp"},
        {"activated_at": None},
    ],
)
async def test_corrupt_storage_fails_closed_and_recovers_after_repair(
    hass, freezer, create_tracker, classification, schedule, events, bad
):
    freezer.move_to("2026-03-08T06:00:00Z")
    tracker = create_tracker()
    saved = {"activated_at": "2026-03-07T04:00:00Z"}
    await tracker._store.async_save({**saved, **bad})
    await tracker.async_start()
    await tracker.async_observe(schedule, classification)
    await hass.async_block_till_done()
    assert not events
    await tracker._store.async_save(saved)
    await tracker.async_observe(schedule, classification)
    await hass.async_block_till_done()
    assert len(events) == 1
    await tracker.async_close()


@pytest.mark.parametrize(
    "calendar_wait", [10, 40], ids=["delay-remains", "delay-elapsed"]
)
async def test_calendar_recovery_keeps_first_podium_time_across_restart(
    hass,
    freezer,
    guard,
    create_tracker,
    schedule,
    classification,
    events,
    calendar_wait,
):
    freezer.move_to("2026-03-07T04:00:00Z")
    tracker = create_tracker()
    await tracker.async_start()
    guard["delay"] = 30
    freezer.move_to("2026-03-08T06:00:00Z")
    await tracker.async_observe({}, classification)
    await tracker.async_close()

    tracker = create_tracker()
    await tracker.async_start()
    freezer.tick(timedelta(seconds=calendar_wait))
    await tracker.async_observe({}, classification)
    async_fire_time_changed(hass, dt_util.utcnow())
    await hass.async_block_till_done()
    assert not events

    await tracker.async_observe(schedule, classification)
    await hass.async_block_till_done()
    if calendar_wait < 30:
        assert not events
        freezer.tick(timedelta(seconds=30 - calendar_wait))
        async_fire_time_changed(hass, dt_util.utcnow())
        await hass.async_block_till_done()
    assert [event.data["race_id"] for event in events] == ["2026-1"]
    await tracker.async_close()


async def test_protection_while_a_complete_podium_awaits_the_calendar(
    hass,
    freezer,
    guard,
    create_tracker,
    schedule,
    two_race_schedule,
    next_classification,
    events,
):
    freezer.move_to("2026-03-06T04:00:00Z")
    tracker = create_tracker()
    await tracker.async_start()
    freezer.move_to("2026-03-15T10:00:00Z")
    await tracker.async_observe(schedule, next_classification)
    await tracker.async_close()
    tracker = create_tracker()
    await tracker.async_start()
    guard["blocked"] = True
    tracker.context_changed()
    guard["blocked"] = False
    tracker.context_changed()
    await tracker.async_observe(two_race_schedule, next_classification)
    await hass.async_block_till_done()
    assert not events
    await tracker.async_close()


@pytest.mark.parametrize(
    ("latest", "write_error"),
    [("complete", False), ("complete", True), ("partial", False), ("withdrawn", False)],
)
async def test_opt_out_retires_only_a_still_complete_podium(
    hass,
    freezer,
    guard,
    create_tracker,
    classification,
    next_classification,
    events,
    latest,
    write_error,
):
    freezer.move_to("2026-03-08T08:30:00Z")
    tracker = create_tracker()
    await tracker.async_start()
    await tracker.async_observe(None, classification)
    freezer.move_to("2026-03-15T10:00:00Z")
    guard["delay"] = 60
    if latest != "partial":
        await tracker.async_observe(None, next_classification)
    if latest != "complete":
        partial = deepcopy(next_classification)
        _race(partial)["Results"] = _race(partial)["Results"][:1]
        await tracker.async_observe(None, partial)
    await tracker.async_close()
    if write_error:
        with patch.object(
            Store, "_async_write_data", side_effect=WriteError("disk full")
        ):
            await RaceSummaryTracker.async_deactivate(hass, "test_entry")
    else:
        await RaceSummaryTracker.async_deactivate(hass, "test_entry")

    freezer.tick(timedelta(minutes=2))
    guard["delay"] = 0
    tracker = create_tracker()
    await tracker.async_start()
    # Jolpica still returns Australia on a fresh read after re-enabling.
    await tracker.async_observe(
        None, classification, result_fetched_at=dt_util.utcnow().timestamp()
    )
    await tracker.async_observe(
        None, next_classification, result_fetched_at=dt_util.utcnow().timestamp()
    )
    await hass.async_block_till_done()
    expected = [] if latest == "complete" else ["2026-2"]
    assert [event.data["race_id"] for event in events] == expected

    third = deepcopy(next_classification)
    third["MRData"]["RaceTable"]["round"] = "3"
    _race(third).update(round="3", raceName="Japanese Grand Prix", date="2026-03-29")
    freezer.move_to("2026-03-29T10:00:00Z")
    await tracker.async_observe(None, third)
    await hass.async_block_till_done()
    assert [event.data["race_id"] for event in events] == [*expected, "2026-3"]
    await tracker.async_close()


@pytest.mark.parametrize(
    "withdrawal", ["partial", "explicit-empty", "explicit-empty-and-restart"]
)
async def test_calendar_recovery_after_a_withdrawn_podium_waits_for_republication(
    hass, freezer, guard, create_tracker, schedule, classification, events, withdrawal
):
    freezer.move_to("2026-03-07T04:00:00Z")
    tracker = create_tracker()
    await tracker.async_start()
    guard["delay"] = 30
    freezer.move_to("2026-03-08T06:00:00Z")
    await tracker.async_observe({}, classification)
    freezer.tick(timedelta(seconds=20))
    withdrawn = deepcopy(classification)
    if withdrawal == "partial":
        _race(withdrawn)["Results"] = _race(withdrawn)["Results"][:1]
    else:
        withdrawn["MRData"].update(
            url="https://api.jolpi.ca/ergast/f1/current/last/results.json", total="0"
        )
        withdrawn["MRData"]["RaceTable"]["Races"] = []
    fetched_at = dt_util.utcnow().timestamp()
    await tracker.async_observe({}, withdrawn, result_fetched_at=fetched_at)
    if withdrawal == "explicit-empty-and-restart":
        await tracker.async_close()
        tracker = create_tracker()
        await tracker.async_start()
    freezer.tick(timedelta(seconds=20))
    await tracker.async_observe(schedule, withdrawn, result_fetched_at=fetched_at)
    await tracker.async_observe(schedule, classification)
    await hass.async_block_till_done()
    assert not events
    freezer.tick(timedelta(seconds=31))
    async_fire_time_changed(hass, dt_util.utcnow())
    await hass.async_block_till_done()
    assert [event.data["race_id"] for event in events] == ["2026-1"]
    await tracker.async_close()


async def test_protection_while_complete_observation_waits_for_storage(
    hass, freezer, guard, create_tracker, schedule, classification, events
):
    freezer.move_to("2026-03-07T04:00:00Z")
    tracker = create_tracker()
    await tracker.async_start()
    freezer.move_to("2026-03-08T06:00:00Z")
    partial = deepcopy(classification)
    _race(partial)["Results"] = _race(partial)["Results"][:1]
    writing, release = asyncio.Event(), asyncio.Event()
    real_save = tracker._store.async_save

    async def hold_partial_write(checkpoint):
        if not writing.is_set():
            writing.set()
            await release.wait()
        await real_save(checkpoint)

    with patch.object(tracker._store, "async_save", side_effect=hold_partial_write):
        first = asyncio.create_task(tracker.async_observe({}, partial))
        await writing.wait()
        complete = asyncio.create_task(tracker.async_observe({}, classification))
        await asyncio.sleep(0)
        guard["blocked"] = True
        tracker.context_changed()
        guard["blocked"] = False
        tracker.context_changed()
        release.set()
        await asyncio.gather(first, complete)
    await tracker.async_observe(schedule, classification)
    await hass.async_block_till_done()
    assert not events
    await tracker.async_close()


@pytest.mark.parametrize("current_round", [1, 2], ids=["australia", "china"])
async def test_requested_calendar_changes_during_delivery_reservation(
    hass,
    freezer,
    classification,
    next_classification,
    two_race_schedule,
    events,
    current_round,
):
    """A newly requested calendar can defer an in-flight reservation and resume it."""
    freezer.move_to("2026-03-07T04:00:00Z")
    calendar = None
    tracker = RaceSummaryTracker(
        hass,
        "test_entry",
        is_blocked=lambda: False,
        get_delay=lambda: 0,
        get_calendar=lambda: calendar,
    )
    await tracker.async_start()
    freezer.move_to("2026-03-08T06:00:00Z")
    saved, release = asyncio.Event(), asyncio.Event()
    real_save = tracker._store.async_save

    async def hold_reservation(state):
        await real_save(state)
        if state.get("handled") == [2026, 1]:
            saved.set()
            await release.wait()

    with patch.object(tracker._store, "async_save", side_effect=hold_reservation):
        observation = asyncio.create_task(tracker.async_observe(None, classification))
        await saved.wait()
        calendar = {}
        release.set()
        await observation
    await hass.async_block_till_done()
    assert not events

    if current_round == 2:
        freezer.move_to("2026-03-15T10:00:00Z")
    calendar = two_race_schedule
    await tracker.async_observe(calendar, classification)
    if current_round == 2:
        # Releasing the calendar cannot revive the superseded Australian result.
        calendar = None
        await tracker.async_observe(None, classification)
        await tracker.async_observe(None, next_classification)
    await hass.async_block_till_done()
    assert [event.data["race_id"] for event in events] == [f"2026-{current_round}"]
    await tracker.async_close()
