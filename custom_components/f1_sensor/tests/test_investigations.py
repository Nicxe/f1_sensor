from __future__ import annotations

from types import SimpleNamespace

import pytest

from custom_components.f1_sensor.sensor import F1InvestigationsSensor


def _build_sensor() -> F1InvestigationsSensor:
    return F1InvestigationsSensor(
        SimpleNamespace(data_list=[], available=True),
        "test_investigations",
        "test_entry",
        "F1",
    )


def _process_messages(
    sensor: F1InvestigationsSensor, messages: list[dict[str, object]]
) -> None:
    for message in messages:
        sensor._process_message(message)
    sensor._update_attributes()


def test_stop_and_go_penalty_is_cleared_after_served() -> None:
    sensor = _build_sensor()

    _process_messages(
        sensor,
        [
            {
                "Utc": "2026-03-08T04:01:21",
                "Lap": 1,
                "Category": "Other",
                "Message": "INCIDENT INVOLVING CAR 43 (COL) NOTED - STARTING PROCEDURE INFRINGEMENT",
            },
            {
                "Utc": "2026-03-08T04:03:53",
                "Lap": 1,
                "Category": "Other",
                "Message": "FIA STEWARDS: INCIDENT INVOLVING CAR 43 (COL) UNDER INVESTIGATION - STARTING PROCEDURE INFRINGEMENT",
            },
            {
                "Utc": "2026-03-08T04:14:16",
                "Lap": 8,
                "Category": "Other",
                "Message": "FIA STEWARDS: STOP-AND-GO PENALTY FOR CAR 43 (COL) - STARTING PROCEDURE INFRINGEMENT",
            },
            {
                "Utc": "2026-03-08T04:21:13",
                "Lap": 13,
                "Category": "Other",
                "Message": "FIA STEWARDS: PENALTY SERVED - STOP-AND-GO PENALTY FOR CAR 43 (COL) - STARTING PROCEDURE INFRINGEMENT",
            },
        ],
    )

    assert sensor.state == 0
    assert sensor.extra_state_attributes["under_investigation"] == []
    assert sensor.extra_state_attributes["penalties"] == []


def test_timed_stop_and_go_penalty_replaces_under_investigation() -> None:
    sensor = _build_sensor()

    _process_messages(
        sensor,
        [
            {
                "Utc": "2026-03-08T04:01:21",
                "Lap": 1,
                "Category": "Other",
                "Message": "INCIDENT INVOLVING CAR 43 (COL) NOTED - STARTING PROCEDURE INFRINGEMENT",
            },
            {
                "Utc": "2026-03-08T04:03:53",
                "Lap": 1,
                "Category": "Other",
                "Message": "FIA STEWARDS: INCIDENT INVOLVING CAR 43 (COL) UNDER INVESTIGATION - STARTING PROCEDURE INFRINGEMENT",
            },
            {
                "Utc": "2026-03-08T04:14:16",
                "Lap": 8,
                "Category": "Other",
                "Message": "FIA STEWARDS: 10 SECOND STOP AND GO PENALTY FOR CAR 43 (COL) - STARTING PROCEDURE INFRINGEMENT",
            },
        ],
    )

    assert sensor.state == 1
    assert sensor.extra_state_attributes["under_investigation"] == []
    assert sensor.extra_state_attributes["penalties"] == [
        {
            "driver": "COL",
            "racing_number": "43",
            "penalty": "10 SECOND STOP AND GO PENALTY",
            "reason": "STARTING PROCEDURE INFRINGEMENT",
            "utc": "2026-03-08T04:14:16",
            "lap": 8,
        }
    ]


@pytest.mark.parametrize(
    ("session", "reason"),
    [
        ("SESSION", "IMPEDING (22:10:13)"),
        ("SPRINT", "CAUSING A COLLISION (17:38:19)"),
        ("SESSION", "TRACK LIMITS (SQ1)"),
        ("RACE", "TRACK LIMITS"),
    ],
)
def test_after_session_investigation_replaces_noted_incident(session, reason) -> None:
    sensor = _build_sensor()

    _process_messages(
        sensor,
        [
            {
                "Utc": "2026-10-10T14:17:16",
                "Category": "Other",
                "Message": f"TURN 5 INCIDENT INVOLVING CARS 27 (HUL) AND 55 (SAI) NOTED - {reason}",
            },
            {
                "Utc": "2026-10-10T14:18:34",
                "Category": "Other",
                "Message": f"FIA STEWARDS: TURN 5 INCIDENT INVOLVING CARS 27 (HUL) AND 55 (SAI) WILL BE INVESTIGATED AFTER THE {session} - {reason}",
            },
        ],
    )

    assert sensor.state == 1
    assert sensor.extra_state_attributes["noted"] == []
    assert sensor.extra_state_attributes["under_investigation"] == [
        {
            "utc": "2026-10-10T14:17:16",
            "lap": None,
            "drivers": ["HUL", "SAI"],
            "racing_numbers": ["27", "55"],
            "location": "TURN 5",
            "reason": reason,
            "after_race": True,
        }
    ]


def test_sprint_review_without_a_prior_note_keeps_the_stated_reason() -> None:
    sensor = _build_sensor()
    _process_messages(
        sensor,
        [
            {
                "Message": "FIA STEWARDS: LAP 1 TURN 9 INCIDENT INVOLVING CAR 27 (HUL) "
                "WILL BE INVESTIGATED AFTER THE SPRINT - LEAVING THE TRACK AND GAINING AN ADVANTAGE",
            }
        ],
    )
    assert sensor.state == 1
    (review,) = sensor.extra_state_attributes["under_investigation"]
    assert review["after_race"] is True
    assert review["reason"] == "LEAVING THE TRACK AND GAINING AN ADVANTAGE"


@pytest.mark.parametrize(
    ("issued", "served", "remaining", "uncertain"),
    [
        (
            ["5 SECOND TIME PENALTY", "10 SECOND TIME PENALTY"],
            "5 SECOND TIME PENALTY",
            ["10 SECOND TIME PENALTY"],
            False,
        ),
        (
            ["5 SECOND TIME PENALTY", "DRIVE THROUGH PENALTY"],
            "5 SECOND TIME PENALTY",
            ["DRIVE THROUGH PENALTY"],
            False,
        ),
        (
            ["10 SECOND STOP AND GO PENALTY", "10 SECOND TIME PENALTY"],
            "10 SECOND STOP/GO PENALTY",
            ["10 SECOND TIME PENALTY"],
            False,
        ),
        (
            ["5 SECOND TIME PENALTY", "5 SECOND TIME PENALTY"],
            "5 SECOND TIME PENALTY",
            ["5 SECOND TIME PENALTY"] * 2,
            True,
        ),
        (
            ["5 SECOND TIME PENALTY", "DRIVE THROUGH PENALTY"],
            None,
            ["5 SECOND TIME PENALTY", "DRIVE THROUGH PENALTY"],
            True,
        ),
        (
            ["5 SECOND TIME PENALTY", "REPRIMAND (DRIVING)"],
            None,
            ["REPRIMAND (DRIVING)"],
            False,
        ),
        (["5 SECOND TIME PENALTY"], None, [], False),
        (["REPRIMAND (DRIVING)"], None, ["REPRIMAND (DRIVING)"], False),
        (
            ["5 SECOND TIME PENALTY"],
            "5 SECONDS TIME PENALTY",
            ["5 SECOND TIME PENALTY"],
            True,
        ),
        (
            ["5 SECOND TIME PENALTY"],
            "10 SECOND TIME PENALTY",
            ["5 SECOND TIME PENALTY"],
            False,
        ),
    ],
)
def test_served_message_resolves_only_an_unambiguous_matching_penalty(
    issued, served, remaining, uncertain
) -> None:
    """A served notice must not silently erase other outstanding sanctions."""
    sensor = _build_sensor()
    messages = [
        {
            "Utc": f"2026-11-07T12:{index:02d}:00",
            "Lap": index + 1,
            "Message": f"FIA STEWARDS: {penalty} FOR CAR 63 (RUS) - INCIDENT {index}",
        }
        for index, penalty in enumerate(issued)
    ]
    messages.append(
        {
            "Utc": "2026-11-07T12:10:00",
            "Message": "FIA STEWARDS: 5 SECOND TIME PENALTY FOR CAR 1 (VER) - TRACK LIMITS",
        }
    )
    _process_messages(sensor, messages)
    other_driver = dict(sensor.extra_state_attributes["penalties"][-1])
    typed = f" - {served}" if served else ""
    _process_messages(
        sensor,
        [
            {
                "Utc": "2026-11-07T12:20:00",
                "Message": f"FIA STEWARDS: PENALTY SERVED{typed} FOR CAR 63 (RUS)",
            }
        ],
    )

    russell = [
        item
        for item in sensor.extra_state_attributes["penalties"]
        if item["racing_number"] == "63"
    ]
    assert [item["penalty"] for item in russell] == remaining
    assert all(
        (item.get("service_status") == "unknown") == uncertain for item in russell
    )
    assert sensor.extra_state_attributes["penalties"][-1] == other_driver


def test_ambiguous_served_status_persists_until_a_specific_notice() -> None:
    sensor = _build_sensor()
    _process_messages(
        sensor,
        [
            {
                "Utc": "2026-11-07T12:00:00",
                "Message": "FIA STEWARDS: 5 SECOND TIME PENALTY FOR CAR 63 (RUS)",
            },
            {
                "Utc": "2026-11-07T12:01:00",
                "Message": "FIA STEWARDS: DRIVE THROUGH PENALTY FOR CAR 63 (RUS)",
            },
            {
                "Utc": "2026-11-07T12:05:00",
                "Message": "FIA STEWARDS: PENALTY SERVED FOR CAR 63 (RUS)",
            },
        ],
    )
    assert all(
        item["service_status"] == "unknown"
        for item in sensor.extra_state_attributes["penalties"]
    )
    _process_messages(
        sensor,
        [
            {
                "Utc": "2026-11-07T12:06:00",
                "Message": "FIA STEWARDS: PENALTY SERVED - DRIVE THROUGH PENALTY FOR CAR 63 (RUS)",
            }
        ],
    )
    assert [
        (item["penalty"], item["service_status"])
        for item in sensor.extra_state_attributes["penalties"]
    ] == [("5 SECOND TIME PENALTY", "unknown")]


def test_served_reason_does_not_clear_a_mentioned_second_drivers_penalty() -> None:
    sensor = _build_sensor()
    _process_messages(
        sensor,
        [
            {
                "Utc": "2026-11-07T12:00:00",
                "Message": "FIA STEWARDS: 5 SECOND TIME PENALTY FOR CAR 63 (RUS)",
            },
            {
                "Utc": "2026-11-07T12:01:00",
                "Message": "FIA STEWARDS: 5 SECOND TIME PENALTY FOR CAR 1 (VER)",
            },
            {
                "Utc": "2026-11-07T12:05:00",
                "Message": "FIA STEWARDS: PENALTY SERVED - 5 SECOND TIME PENALTY FOR CAR 63 (RUS) - COLLISION WITH CAR 1 (VER)",
            },
        ],
    )
    assert [
        (item["racing_number"], item.get("service_status"))
        for item in sensor.extra_state_attributes["penalties"]
    ] == [("1", None)]


def test_penalty_resolves_only_the_matching_incident_for_the_same_driver():
    """Monaco 2026 kept an earlier practice-start case open after the race start."""
    sensor = _build_sensor()
    _process_messages(
        sensor,
        [
            {
                "Utc": "2026-06-07T12:22:10",
                "Message": "INCIDENT INVOLVING CAR 11 (PER) NOTED - PRACTICE START INFRINGEMENT (14:20:23)",
            },
            {
                "Utc": "2026-06-07T12:33:08",
                "Message": "FIA STEWARDS: INCIDENT INVOLVING CAR 11 (PER) WILL BE INVESTIGATED AFTER THE RACE - PRACTICE START INFRINGEMENT (14:20:23)",
            },
            {
                "Utc": "2026-06-07T13:10:09",
                "Message": "INCIDENT INVOLVING CAR 11 (PER) NOTED - FALSE START - OUT OF POSITION (15:03:08)",
            },
            {
                "Utc": "2026-06-07T13:10:20",
                "Message": "FIA STEWARDS: INCIDENT INVOLVING CAR 11 (PER) UNDER INVESTIGATION - FALSE START - OUT OF POSITION (15:03:08)",
            },
            {
                "Utc": "2026-06-07T13:14:10",
                "Message": "FIA STEWARDS: DRIVE THROUGH PENALTY FOR CAR 11 (PER) - FALSE START - OUT OF POSITION (15:03:08)",
            },
        ],
    )
    assert sensor.state == 2
    (remaining,) = sensor.extra_state_attributes["under_investigation"]
    assert remaining["utc"] == "2026-06-07T12:22:10"
    assert remaining["after_race"] is True


def test_separate_notices_and_decisions_on_two_turns():
    """Austria 2026, two decisions for Antonelli at different corners."""
    sensor = _build_sensor()
    _process_messages(
        sensor,
        [
            {
                "Message": f"TURN {turn} INCIDENT INVOLVING CAR 12 (ANT) NOTED - LEAVING THE TRACK AND GAINING AN ADVANTAGE (15:03:{second})"
            }
            for turn, second in [(1, 28), (3, 42)]
        ],
    )
    assert sensor.state == 2
    _process_messages(
        sensor,
        [
            {
                "Message": "FIA STEWARDS: TURN 1 INCIDENT INVOLVING CAR 12 (ANT) NO FURTHER INVESTIGATION - LEAVING THE TRACK AND GAINING AN ADVANTAGE (15:03:28)"
            }
        ],
    )
    assert [case["location"] for case in sensor.extra_state_attributes["noted"]] == [
        "TURN 3"
    ]


def test_deferred_investigation_preserves_original_lap_and_publication_time():
    sensor = _build_sensor()
    _process_messages(
        sensor,
        [
            {
                "Utc": "2026-11-29T16:20:55",
                "Lap": 12,
                "Message": "INCIDENT INVOLVING CAR 18 (STR) NOTED - UNSAFE RELEASE",
            },
            {
                "Utc": "2026-11-29T16:21:46",
                "Lap": 13,
                "Message": "FIA STEWARDS: INCIDENT INVOLVING CAR 18 (STR) UNDER INVESTIGATION - UNSAFE RELEASE (19:16:24)",
            },
            {
                "Utc": "2026-11-29T16:25:14",
                "Lap": 15,
                "Message": "FIA STEWARDS: INCIDENT INVOLVING CAR 18 (STR) WILL BE INVESTIGATED AFTER THE RACE - UNSAFE RELEASE (19:16:24)",
            },
        ],
    )
    (case,) = sensor.extra_state_attributes["under_investigation"]
    assert (case["utc"], case["lap"], case["after_race"]) == (
        "2026-11-29T16:20:55",
        12,
        True,
    )


def test_ambiguous_penalty_leaves_both_possible_cases_open():
    sensor = _build_sensor()
    _process_messages(
        sensor,
        [
            {
                "Message": "TURN 4 INCIDENT INVOLVING CARS 12 (ANT) AND 31 (OCO) NOTED - COLLISION"
            },
            {
                "Message": "FIA STEWARDS: TURN 8 INCIDENT INVOLVING CAR 12 (ANT) UNDER INVESTIGATION - LEAVING THE TRACK"
            },
            {"Message": "FIA STEWARDS: 5 SECOND TIME PENALTY FOR CAR 12 (ANT)"},
        ],
    )
    assert len(sensor.extra_state_attributes["noted"]) == 1
    assert len(sensor.extra_state_attributes["under_investigation"]) == 1
    assert len(sensor.extra_state_attributes["penalties"]) == 1


def test_served_penalty_selects_the_stated_offence():
    """Silverstone 2026, the same driver serves three five-second penalties."""
    sensor = _build_sensor()
    penalty = "5 SECOND TIME PENALTY FOR CAR 18 (STR) - TRACK LIMITS"
    _process_messages(
        sensor,
        [
            {"Message": f"FIA STEWARDS: {penalty}{suffix}", "Lap": lap}
            for lap, suffix in [
                (30, ""),
                (35, " (5TH OFFENCE)"),
                (40, " (6TH OFFENCE)"),
            ]
        ],
    )
    for suffix, remaining in [
        (" (5TH OFFENCE)", [30, 40]),
        ("", [40]),
        (" (6TH OFFENCE)", []),
    ]:
        _process_messages(
            sensor, [{"Message": f"FIA STEWARDS: PENALTY SERVED - {penalty}{suffix}"}]
        )
        penalties = sensor.extra_state_attributes["penalties"]
        assert [p["lap"] for p in penalties] == remaining
        assert all("service_status" not in p and "_detail" not in p for p in penalties)


def test_corrected_notice_can_remove_a_participant_at_the_same_turn():
    sensor = _build_sensor()
    _process_messages(
        sensor,
        [
            {
                "Utc": "2026-05-23T20:05:59",
                "Message": "TURN 13 INCIDENT INVOLVING CARS 11 (PER) AND 14 (ALO) NOTED (16:03:41)",
            },
            {
                "Utc": "2026-05-23T20:11:16",
                "Message": "UPDATE: TURN 13 INCIDENT INVOLVING CAR 11 (PER) NOTED - FAILING TO FOLLOW RACE DIRECTORS INSTRUCTIONS (16:03:41)",
            },
        ],
    )
    (case,) = sensor.extra_state_attributes["noted"]
    assert case["drivers"] == ["PER"]
    assert case["utc"] == "2026-05-23T20:05:59"


@pytest.mark.asyncio
async def test_specific_served_message_after_restart():
    from unittest.mock import AsyncMock

    sensor = _build_sensor()
    penalty = "5 SECOND TIME PENALTY FOR CAR 18 (STR) - TRACK LIMITS"
    _process_messages(
        sensor,
        [
            {"Message": f"FIA STEWARDS: {penalty}{suffix}", "Lap": lap}
            for lap, suffix in [
                (30, ""),
                (35, " (5TH OFFENCE)"),
                (40, " (6TH OFFENCE)"),
            ]
        ],
    )
    restored = _build_sensor()
    restored._async_get_session_restore = AsyncMock(
        return_value=SimpleNamespace(
            state=str(sensor.state), attributes=dict(sensor.extra_state_attributes)
        )
    )
    await restored._restore_from_last()
    for remaining, suffix in enumerate(("", " (5TH OFFENCE)", " (6TH OFFENCE)")):
        _process_messages(
            restored, [{"Message": f"FIA STEWARDS: PENALTY SERVED - {penalty}{suffix}"}]
        )
        assert restored.state == 2 - remaining


@pytest.mark.asyncio
async def test_two_undated_incidents_at_same_turn_survive_restart():
    from unittest.mock import AsyncMock

    sensor = _build_sensor()
    _process_messages(
        sensor,
        [
            {
                "Utc": f"2026-03-15T07:{lap}:00",
                "Lap": lap,
                "Message": "TURN 6 INCIDENT INVOLVING CARS 10 (GAS) AND 3 (VER) NOTED - CAUSING A COLLISION",
            }
            for lap in (19, 22)
        ],
    )
    restored = _build_sensor()
    restored._async_get_session_restore = AsyncMock(
        return_value=SimpleNamespace(
            state=str(sensor.state), attributes=dict(sensor.extra_state_attributes)
        )
    )
    await restored._restore_from_last()
    _process_messages(
        restored,
        [
            {
                "Message": "FIA STEWARDS: TURN 6 INCIDENT INVOLVING CARS 10 (GAS) AND 3 (VER) NO FURTHER INVESTIGATION - CAUSING A COLLISION"
            }
        ],
    )
    assert [row["lap"] for row in restored.extra_state_attributes["noted"]] == [22]


def test_unrelated_track_limits_penalty_preserves_deferred_case():
    sensor = _build_sensor()
    _process_messages(
        sensor,
        [
            {
                "Message": "FIA STEWARDS: INCIDENT INVOLVING CAR 11 (PER) WILL BE INVESTIGATED AFTER THE RACE - PRACTICE START INFRINGEMENT (14:20:23)"
            },
            {
                "Message": "FIA STEWARDS: 5 SECOND TIME PENALTY FOR CAR 11 (PER) - TRACK LIMITS"
            },
        ],
    )
    assert sensor.state == 2


@pytest.mark.asyncio
async def test_restart_repeated_notices_and_receipts_belong_to_one_session():
    """Reconnect before and after each of Silverstone's three receipts."""
    import json
    from unittest.mock import AsyncMock

    from homeassistant.helpers.restore_state import RestoredExtraData

    sensor = _build_sensor()
    sensor._session_key = "race"
    penalty = "5 SECOND TIME PENALTY FOR CAR 18 (STR) - TRACK LIMITS"
    for minute, (prefix, suffix, remaining) in enumerate(
        [
            ("", "", 1),
            ("", " (5TH OFFENCE)", 2),
            ("", " (6TH OFFENCE)", 3),
            ("PENALTY SERVED - ", "", 2),
            ("PENALTY SERVED - ", " (5TH OFFENCE)", 1),
            ("PENALTY SERVED - ", " (6TH OFFENCE)", 0),
        ]
    ):
        msg = {
            "Utc": f"2026-07-05T15:{minute:02d}:00",
            "Message": f"FIA STEWARDS: {prefix}{penalty}{suffix}",
        }
        _process_messages(sensor, [msg])
        saved = SimpleNamespace(
            state=str(sensor.state), attributes=dict(sensor.extra_state_attributes)
        )
        extra = sensor.extra_restore_state_data
        restored = _build_sensor()
        restored._session_key = "race"
        restored._async_get_session_restore = AsyncMock(return_value=saved)
        restored.async_get_last_extra_data = AsyncMock(
            return_value=RestoredExtraData(json.loads(json.dumps(extra.as_dict())))
            if extra
            else None
        )
        await restored._restore_from_last()
        _process_messages(restored, [msg])
        assert restored.state == remaining
        assert (
            restored.extra_state_attributes["penalties"]
            == saved.attributes["penalties"]
        )
        assert "processed_ids" not in restored.extra_state_attributes
        assert restored._session_time == sensor._session_time
        sensor = restored
    restored._clear_state()
    assert not restored._processed_ids


def test_corrected_driver_and_warning_resolve_one_incident():
    """Monza FP3: the correction and ruling share the original incident time."""
    sensor = _build_sensor()
    reason = "ESCAPE ROAD INSTRUCTIONS (12:41:57)"
    for index, (text, driver) in enumerate(
        (
            ("TURN 4 INCIDENT INVOLVING CAR 22 (TSU) NOTED", "TSU"),
            ("UPDATE: TURN 4 INCIDENT INVOLVING CAR 23 (ALB) NOTED", "ALB"),
            (
                "FIA STEWARDS: UPDATE: TURN 4 INCIDENT INVOLVING CAR 23 (ALB) UNDER INVESTIGATION",
                "ALB",
            ),
        )
    ):
        _process_messages(
            sensor,
            [{"Message": f"{text} - {reason}", "Utc": f"2026-09-05T10:4{index}:00"}],
        )
        attrs = sensor.extra_state_attributes
        (active,) = attrs["noted"] + attrs["under_investigation"]
        assert active["drivers"] == [driver]
        assert active["utc"] == "2026-09-05T10:40:00"
    warning = {"Message": f"FIA STEWARDS: WARNING FOR CAR 23 (ALB) - {reason}"}
    _process_messages(sensor, [warning, warning])
    assert sensor.state == 0
    assert sensor.extra_state_attributes["no_further_action"] == []
    assert sensor.extra_state_attributes["penalties"] == []


@pytest.mark.parametrize(
    "second",
    [
        "TURN 4 INCIDENT INVOLVING CAR 23 (ALB) NOTED - SPEEDING (12:41:57)",
        "UPDATE: TURN 4 INCIDENT INVOLVING CAR 23 (ALB) NOTED - SPEEDING (12:41:58)",
        "UPDATE: TURN 4 INCIDENT INVOLVING CAR 23 (ALB) NOTED - COLLISION (12:41:57)",
        "UPDATE: TURN 5 INCIDENT INVOLVING CAR 23 (ALB) NOTED - SPEEDING (12:41:57)",
    ],
)
def test_distinct_incidents_remain_separate(second):
    sensor = _build_sensor()
    _process_messages(
        sensor,
        [
            {
                "Message": "TURN 4 INCIDENT INVOLVING CAR 22 (TSU) NOTED - SPEEDING (12:41:57)"
            },
            {"Message": second},
            {
                "Message": "FIA STEWARDS: WARNING FOR CAR 22 (TSU) - COLLISION (12:41:57)"
            },
            {"Message": "FIA STEWARDS: WARNING FOR CAR 22 (TSU) - SPEEDING (12:41:58)"},
        ],
    )
    assert sensor.state == 2


def test_warning_concludes_a_shared_case_only_with_matching_evidence():
    sensor = _build_sensor()
    _process_messages(
        sensor,
        [
            {
                "Message": "INCIDENT INVOLVING CARS 55 (SAI) AND 77 (BOT) NOTED - STARTING PROCEDURE (12:02:45)"
            },
            {
                "Message": "FIA STEWARDS: INCIDENT INVOLVING CARS 55 (SAI) AND 77 (BOT) UNDER INVESTIGATION - STARTING PROCEDURE (12:02:45)"
            },
            {"Message": "FIA STEWARDS: WARNING FOR CAR 55 (SAI) - STARTING PROCEDURE"},
        ],
    )
    assert sensor.state == 1
    _process_messages(
        sensor,
        [
            {
                "Message": "FIA STEWARDS: WARNING FOR CAR 55 (SAI) - STARTING PROCEDURE (12:02:45)"
            }
        ],
    )
    assert sensor.state == 0
