"""Offline checks for season discovery and stationary pit stop times."""

import pytest

from custom_components.f1_sensor.dhl_tables import (
    parse_average_id,
    parse_dates,
    parse_race,
    parse_season,
)

# Reduced examples from the 4 December 2026 archive investigation (#1076).
# Keep the HTML structure used for lookup, not the original pages or full tables.
_CURRENT = """
<h1>FORMULA 1 QATAR AIRWAYS QATAR GRAND PRIX 2026</h1>
<label for="other">Unrelated form</label>
<section id="element_event" data-type="pit_stop" data-statistic="event_info"
         data-url="/api/f1-award-element-data/7373">
  <input type="radio" name="f1-award-form-7373" id="f1-award-form-7373_1167"
         value="1167" />
  <label for="f1-award-form-7373_1167">
    <span title="AU"></span><span>Albert Park Grand Prix Circuit</span>
  </label>
  <input type="radio" name="f1-award-form-7373" id="f1-award-form-7373_1190"
         value="1190" />
  <label for="f1-award-form-7373_1190"><span>Yas Marina Circuit</span></label>
</section>
<section data-type="pit_stop" data-statistic="season_overview"
         data-url="/api/f1-award-element-data/7374">
  <h2>2026 Season</h2>
</section>
<section id="element_average" data-type="pit_stop" data-statistic="season_average"
         data-url="/api/f1-award-element-data/7375"></section>
"""

_ARCHIVE = """
<h2>2025</h2>
<section id="element_event" data-type="pit_stop" data-statistic="event_info"
         data-url="/api/f1-award-element-data/7588">
  <input type="radio" name="f1-award-form-7588" id="f1-award-form-7588_1108"
         value="1108" />
  <label for="f1-award-form-7588_1108">Lusail International Circuit</label>
</section>
<h2>2025 Season Overview</h2>
<h2>2023</h2>
<section id="element_event2023" data-type="pit_stop" data-statistic="event_info"
         data-url="/api/f1-award-element-data/7594">
  <h1>Formula 1 Etihad Airways Abu Dhabi Grand Prix 2023</h1>
  <input type="radio" name="f1-award-form-7594" id="f1-award-form-7594_855"
         value="855" />
  <label for="f1-award-form-7594_855"><span>Lusail International Circuit</span></label>
</section>
<h2>2023 Season Overview</h2>
"""

_HEADERS = """
<tr><th>Pos.</th><th>Team</th><th>Driver</th>
<th>Time (sec)</th><th>Lap</th><th>Points</th></tr>
"""


def _race(body: str, event: int = 855) -> dict:
    return {
        "data": {"event_id": event, "chart": [{"duration": 1.80}]},
        "htmlList": {"table": f"<table>{_HEADERS}{body}</table>"},
    }


def _row(
    time: str = "2.14", lap: str = "44", points: str = "0", *, pos: int = 1
) -> str:
    return (
        f"<tr><td>{pos}</td><td>McLaren</td><td>Norris</td>"
        f"<td>{time}</td><td>{lap}</td><td><strong>{points}</strong></td></tr>"
    )


def test_current_widgets_match_their_own_radio_groups() -> None:
    """One season page provides two independent identifiers and ordered races."""
    assert parse_season(_CURRENT, 2026) == (
        7373,
        [(1167, "Albert Park Grand Prix Circuit"), (1190, "Yas Marina Circuit")],
    )
    assert parse_average_id(_CURRENT, 2026) == 7375


@pytest.mark.parametrize(
    ("year", "element", "event"), [(2025, 7588, 1108), (2023, 7594, 855)]
)
def test_archive_uses_exact_season(year: int, element: int, event: int) -> None:
    """The first archived year has no year suffix on its HTML element."""
    assert parse_season(_ARCHIVE, year) == (
        element,
        [(event, "Lusail International Circuit")],
    )


@pytest.mark.parametrize(
    ("html", "year"),
    [
        (_CURRENT, 2025),
        (_ARCHIVE, 2024),
        (_CURRENT.replace("2026 Season", "Other"), 2026),
        (_CURRENT.replace("7373", "../7373"), 2026),
        (_CURRENT.replace("pit_stop", "fastest_lap"), 2026),
        (_CURRENT.replace("radio", "hidden"), 2026),
        (_CURRENT.replace("1190", "1167"), 2026),
        (_CURRENT.replace("1190", "0"), 2026),
        (_CURRENT.replace('value="1190"', 'value="1189"'), 2026),
        (_CURRENT.replace("Yas Marina Circuit", ""), 2026),
        (_CURRENT + _CURRENT, 2026),
        (_ARCHIVE.replace("element_event2023", "element_event2024"), 2023),
        (_ARCHIVE.replace("7594", "7588"), 2023),
    ],
)
def test_wrong_or_ambiguous_widget_is_rejected(html: str, year: int) -> None:
    with pytest.raises(ValueError):
        parse_season(html, year)


def _events(*dates: tuple[int, str]) -> dict:
    return {
        "data": {
            "chart": {
                "events": [
                    {
                        "id": key,
                        "date": {"date": stamp, "timezone_type": 3, "timezone": "UTC"},
                    }
                    for key, stamp in dates
                ]
            }
        }
    }


def test_dates_use_event_identity() -> None:
    """The season average chart carries event dates separately from the times."""
    data = _events(
        (1190, "2026-12-06 00:00:00.000000"), (1167, "2026-03-08 00:00:00.000000")
    )
    assert parse_dates(data, 2026) == {1167: "2026-03-08", 1190: "2026-12-06"}


@pytest.mark.parametrize(
    "data",
    [
        {},
        {"data": []},
        {"data": {"chart": []}},
        _events(),
        _events((1190, "2025-12-06")),
        _events((1190, "2026-02-29")),
        _events((1190, "2026-12-06"), (1190, "2026-12-07")),
        _events((0, "2026-12-06")),
        _events((True, "2026-12-06")),
        {
            "data": {
                "chart": {
                    "events": [
                        {"id": 1190, "date": {"date": "2026-12-06", "timezone": "CET"}}
                    ]
                }
            }
        },
    ],
)
def test_bad_event_calendar_is_rejected(data: dict) -> None:
    with pytest.raises(ValueError):
        parse_dates(data, 2026)


def test_all_published_times_including_zero_points_and_unknown_laps() -> None:
    """Qatar 2023 included zero-point services alongside the award-winning stop."""
    rows = (
        "<tr><td><strong>1</strong></td><td>McLaren</td><td>Norris</td>"
        "<td>1.80</td><td>27</td><td><strong>25</strong></td></tr>"
        + _row(pos=2)
        + "<tr><td>3</td><td>Alfa Romeo</td><td>Zhou</td>"
        "<td>3.00</td><td>0</td><td>0</td></tr>"
    )
    assert parse_race(_race(rows), 855) == [
        {
            "team": "McLaren",
            "driver": "Norris",
            "time_ms": 1800,
            "lap": 27,
            "points": 25,
        },
        {
            "team": "McLaren",
            "driver": "Norris",
            "time_ms": 2140,
            "lap": 44,
            "points": 0,
        },
        {
            "team": "Alfa Romeo",
            "driver": "Zhou",
            "time_ms": 3000,
            "lap": None,
            "points": 0,
        },
    ]


def test_optional_fields_and_escaped_text() -> None:
    body = _row("2.001", "", "-").replace("McLaren", "A &amp; B")
    response = _race(body)
    response["data"]["chart"] = [{"duration": 2.001}]
    assert parse_race(response, 855) == [
        {
            "team": "A & B",
            "driver": "Norris",
            "time_ms": 2001,
            "lap": None,
            "points": None,
        }
    ]


@pytest.mark.parametrize("table", ["", f"<table>{_HEADERS}</table>"])
def test_empty_chart_and_no_rows_can_mean_awaiting_publication(table: str) -> None:
    assert parse_race({"data": {"chart": []}, "htmlList": {"table": table}}, 1190) == []


@pytest.mark.parametrize(
    "data",
    [
        {},
        {"data": {"chart": []}},
        {"data": {}, "htmlList": {"table": ""}},
        {"data": {"chart": []}, "htmlList": {"table": "<h1>Unavailable</h1>"}},
        {"data": {"chart": [], "event_id": 321}, "htmlList": {"table": ""}},
        {"data": {"chart": []}, "htmlList": _race(_row())["htmlList"]},
        _race(_row(), event=856),
        _race(""),
        _race(_row() + _row()),
        _race(_row().replace("Norris", "")),
        _race(_row().replace("</tr>", "")),
        _race(_row(lap="3.7")),
        _race("<table></table>"),
        _race("<tr><tr>"),
        _race("<td>"),
        _race("</td>"),
        _race("<tr>"),
        {
            "data": {"event_id": 855, "chart": [{}, {}]},
            "htmlList": _race(_row())["htmlList"],
        },
        _race("<tr><td>Missing data</td></tr>"),
        {
            "data": {"event_id": 855},
            "htmlList": {
                "table": _race(_row())["htmlList"]["table"].replace(
                    "Time (sec)", "Pit lane"
                )
            },
        },
    ],
)
def test_invalid_or_incomplete_response_does_not_replace_valid_data(data: dict) -> None:
    with pytest.raises(ValueError):
        parse_race(data, 855)


@pytest.mark.parametrize("duration", ["", "0", "NaN", "-1", "1.0001", "Inf", "1e90"])
def test_unusable_stationary_time_rejects_the_refresh(duration: str) -> None:
    with pytest.raises(ValueError):
        parse_race(_race(_row(duration)), 855)


def test_interrupted_widget_is_invalid_even_after_a_complete_label():
    broken = _ARCHIVE.split("</label>", 1)[0] + "</label>"
    with pytest.raises(ValueError):
        parse_season(broken, 2025)
    assert parse_season(_ARCHIVE, 2025)[0] == 7588


def test_chart_is_a_subset_of_the_detailed_times():
    body = "".join(_row(f"2.{i:02}", str(i), pos=i) for i in range(1, 12))
    race = _race(body + _row("47.700", "55", pos=12))
    chart = [{"duration": 2 + i / 100} for i in range(1, 11)]
    race["data"]["chart"] = chart
    rows = parse_race(race, 855)
    assert len(rows) == 12 and rows[-1]["time_ms"] == 47700
    assert all(row["points"] == 0 for row in rows)
    # The table still has eleven rows for a top ten after losing the fastest.
    remaining = "".join(_row(f"2.{i:02}", str(i), pos=i - 1) for i in range(2, 12))
    race["htmlList"] = _race(remaining + _row("47.700", "55", pos=11))["htmlList"]
    with pytest.raises(ValueError, match="Chart stop"):
        parse_race(race, 855)


def _modal_page(page, widget, element):
    """The live selector follows the widget in a separate, linked dialog."""
    return page.replace(
        f'{element}">',
        f'{element}"></section><modal-element id="{widget}_modal" '
        f'data-target="#event_container_{widget}">',
        1,
    ).replace("</label>\n</section>", "</label>\n</modal-element>", 1)


def test_separate_race_dialog_uses_its_widgets_season_and_form():
    current = _modal_page(_CURRENT, "element_event", 7373)
    archive = _modal_page(_ARCHIVE, "element_event", 7588)
    archive = _modal_page(archive, "element_event2023", 7594)
    assert parse_season(current, 2026) == parse_season(_CURRENT, 2026)
    assert parse_average_id(current, 2026) == 7375
    for year in (2023, 2025):
        assert parse_season(archive, year) == parse_season(_ARCHIVE, year)


@pytest.mark.parametrize(
    ("before", "after"),
    [
        ("element_event_modal", "element_event2023_modal"),
        ("#event_container_element_event", "#event_container_other"),
        ("f1-award-form-7373", "f1-award-form-7374"),
        ("</modal-element>", ""),
    ],
)
def test_unrelated_or_incomplete_race_dialog_is_rejected(before, after):
    page = _modal_page(_CURRENT, "element_event", 7373)
    with pytest.raises(ValueError):
        parse_season(page.replace(before, after), 2026)


def test_selector_cannot_use_inputs_from_outside_its_closed_widget():
    moved = _ARCHIVE.replace('7588">', '7588"></section>', 1).replace(
        "</label>\n</section>", "</label>", 1
    )
    with pytest.raises(ValueError):
        parse_season(moved, 2025)


def test_tied_time_cannot_hide_a_missing_driver():
    winner = _row("1.91", "16", "25")
    other = _row("1.91", "31").replace("Norris", "Piastri")
    race = _race(winner + other + _row("2.83", pos=2))
    race["data"]["chart"] = [
        {"team": "McLaren", "lastName": "Norris", "lap": 16, "duration": 1.91}
    ]
    assert len(parse_race(race, 855)) == 3
    race["htmlList"]["table"] = race["htmlList"]["table"].replace(winner, "")
    with pytest.raises(ValueError):
        parse_race(race, 855)


def test_different_precision_and_tied_times_match_once_in_any_order():
    race = _race(_row("2.00", "12") + _row("2.004", "13", pos=2))
    chart = [{"duration": 2.00}, {"duration": 1.999}]
    race["data"]["chart"] = chart
    assert len(parse_race(race, 855)) == 2
    chart.reverse()
    assert len(parse_race(race, 855)) == 2
    chart[1] = {"duration": 1.999}
    with pytest.raises(ValueError):
        parse_race(race, 855)


@pytest.mark.parametrize(("third", "fourth"), [(2, 3), (3, 4)])
def test_tied_positions_allow_dense_or_competition_ranking(third, fourth):
    tied = _row("1.80", "11") + _row("1.80", "22")
    body = _row("2.00", "33", pos=third) + tied + _row("2.40", pos=fourth)
    assert len(parse_race(_race(body), 855)) == 4


def test_tied_positions_cannot_hide_a_later_gap():
    tied = _row("1.80", "11") + _row("1.80", "22")
    with pytest.raises(ValueError):
        parse_race(_race(tied + _row("2.00", "33", pos=2) + _row("2.40", pos=4)), 855)


@pytest.mark.parametrize("field", ["McLaren", "Norris"])
def test_missing_identity_is_not_a_name(field):
    with pytest.raises(ValueError):
        parse_race(_race(_row("1.80").replace(field, "—")), 855)


def test_positions_and_laps_must_describe_distinct_stops():
    first = _row("1.80", "11")
    for bad in [
        _row("2.00", "12", pos=3),
        _row("2.00", "11", pos=2),
        _row("2.00", "11", pos=2).replace("McLaren", "Ferrari"),
        _row("2.00", "12"),
    ]:
        with pytest.raises(ValueError):
            parse_race(_race(first + bad), 855)
    unknown = _row("1.80", "0") + _row("2.00", "-", pos=2)
    assert [row["lap"] for row in parse_race(_race(unknown), 855)] == [None, None]
