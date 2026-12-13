"""Read the DHL InMotion pit stop selectors and detailed race tables offline."""

from __future__ import annotations

from datetime import datetime
from html.parser import HTMLParser
import re
from typing import Any

_ELEMENT = re.compile(r"/api/f1-award-element-data/([1-9][0-9]{0,9})")
_HEADERS = ["Pos.", "Team", "Driver", "Time (sec)", "Lap", "Points"]


def _identifier(value: object) -> int:
    if not re.fullmatch(r"[1-9][0-9]{0,9}", str(value)):
        raise ValueError("Invalid award identifier")
    return int(str(value))


def _mapping(value: object) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError("Expected an award object")
    return value


class _SeasonPage(HTMLParser):
    """Match widgets by year and inputs by form, never by position."""

    def __init__(self) -> None:
        super().__init__()
        self.widgets: list[tuple[int | None, str, str]] = []
        self.forms: dict[str, list[tuple[str, str]]] = {}
        self.labels: dict[str, str] = {}
        self._year: int | None = None
        self._widget_tag = ""
        self._widget_depth = 0
        self._widget_url = ""
        self._widget_form = ""
        self._dialogs: dict[str, str] = {}
        self.closed_widgets: set[str] = set()
        self._season_years: set[int] = set()
        self._label = ""
        self._text: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == self._widget_tag:
            self._widget_depth += 1
        if tag in {"h1", "h2", "label"}:
            self._text = []
            self._label = attributes.get("for") or ""
        elif attributes.get("data-type") == "pit_stop":
            kind = attributes.get("data-statistic") or ""
            year = self._year
            suffix = re.fullmatch(
                r"element_event([0-9]{4})", attributes.get("id") or ""
            )
            if suffix:
                if year and year != int(suffix[1]):
                    raise ValueError("Inconsistent award season")
                year = int(suffix[1])
            url = attributes.get("data-url") or ""
            self.widgets.append((year, kind, url))
            if kind == "event_info":
                if self._widget_depth:
                    raise ValueError("Nested or unfinished race selector")
                self._widget_tag = tag
                self._widget_url = url
                self._widget_form = f"f1-award-form-{url.rsplit('/', 1)[-1]}"
                self._widget_depth = 1
                if widget := attributes.get("id"):
                    if widget in self._dialogs:
                        raise ValueError("Duplicate race selector")
                    self._dialogs[widget] = url
        elif tag == "modal-element":
            # DHL also renders the selector as a sibling of the race widget.
            # Bind it by both references and still require the exact form.
            widget = (attributes.get("id") or "").removesuffix("_modal")
            if (
                widget not in self._dialogs
                or attributes.get("id") != f"{widget}_modal"
                or attributes.get("data-target") != f"#event_container_{widget}"
            ):
                return
            url = self._dialogs[widget]
            form = f"f1-award-form-{url.rsplit('/', 1)[-1]}"
            if (
                self._widget_depth
                or url not in self.closed_widgets
                or form in self.forms
            ):
                raise ValueError("Ambiguous race selector")
            self.closed_widgets.remove(url)
            self._widget_tag = tag
            self._widget_url = url
            self._widget_form = form
            self._widget_depth = 1
        elif tag == "input" and attributes.get("type") == "radio":
            name = attributes.get("name") or ""
            if name != self._widget_form or not self._widget_depth:
                return
            self.forms.setdefault(name, []).append(
                (attributes.get("id") or "", attributes.get("value") or "")
            )

    def handle_data(self, data: str) -> None:
        if self._text is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == self._widget_tag:
            self._widget_depth -= 1
            if not self._widget_depth:
                self.closed_widgets.add(self._widget_url)
                self._widget_tag = ""
        if self._text is None or tag not in {"h1", "h2", "label"}:
            return
        text = " ".join("".join(self._text).split())
        self._text = None
        if tag == "label":
            if self._widget_depth and self._label.startswith(f"{self._widget_form}_"):
                if self._label in self.labels:
                    raise ValueError("Duplicate event label")
                self.labels[self._label] = text
        elif re.fullmatch(r"[0-9]{4}", text):
            # In the archive each year's heading precedes its widgets.
            self._year = int(text)
        elif match := re.fullmatch(r"([0-9]{4}) Season(?: Overview)?", text, re.I):
            # On the current page the season heading follows the race widget.
            self._season_years.add(int(match[1]))

    def element(self, year: int, kind: str) -> int:
        urls = [
            url
            for season, statistic, url in self.widgets
            if statistic == kind
            and (season == year or (season is None and self._season_years == {year}))
        ]
        if len(urls) != 1 or not (match := _ELEMENT.fullmatch(urls[0])):
            raise ValueError("Missing or ambiguous season widget")
        if sum(url == urls[0] for _, _, url in self.widgets) != 1:
            raise ValueError("Reused season widget identifier")
        return int(match[1])


def _page(html: str) -> _SeasonPage:
    if not isinstance(html, str):
        raise ValueError("Missing season page")
    parser = _SeasonPage()
    parser.feed(html)
    parser.close()
    return parser


def parse_season(html: str, year: int) -> tuple[int, list[tuple[int, str]]]:
    """Return the selected season's race widget and ordered event identifiers."""
    page = _page(html)
    element = page.element(year, "event_info")
    if f"/api/f1-award-element-data/{element}" not in page.closed_widgets:
        raise ValueError("Unfinished race selector")
    form = f"f1-award-form-{element}"
    events: dict[int, str] = {}
    for key, raw_id in page.forms.get(form, []):
        event_id = _identifier(raw_id)
        venue = page.labels.get(key)
        if key != f"{form}_{event_id}" or not venue or event_id in events:
            raise ValueError("Invalid race selector")
        events[event_id] = venue
    if not 1 <= len(events) <= 32:
        raise ValueError("Unexpected race count")
    return element, list(events.items())


def parse_average_id(html: str, year: int) -> int:
    """Locate the current calendar widget independently of the race table."""
    return _page(html).element(year, "season_average")


def parse_dates(payload: dict[str, Any], year: int) -> dict[int, str]:
    """Extract UTC event dates, not the per-team average durations."""
    data = _mapping(_mapping(payload).get("data"))
    events = _mapping(data.get("chart")).get("events")
    if not isinstance(events, list) or not 1 <= len(events) <= 32:
        raise ValueError("Missing event dates")
    dates: dict[int, str] = {}
    for item in events:
        event = _mapping(item)
        key = _identifier(event.get("id"))
        date = _mapping(event.get("date"))
        stamp = date.get("date")
        if date.get("timezone") != "UTC" or not isinstance(stamp, str):
            raise ValueError("Expected a UTC date")
        day = datetime.fromisoformat(stamp).date()
        if day.year != year or key in dates:
            raise ValueError("Inconsistent event calendar")
        dates[key] = day.isoformat()
    return dates


class _Table(HTMLParser):
    """Retain cell boundaries and text, including nested formatting tags."""

    def __init__(self) -> None:
        super().__init__()
        self.rows: list[list[str]] = []
        self.complete = False
        self._table = False
        self._row: list[str] | None = None
        self._cell: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "table":
            if self.complete or self._table:
                raise ValueError("Unexpected award table")
            self._table = True
        elif tag == "tr":
            if not self._table or self._row is not None:
                raise ValueError("Unexpected award row")
            self._row = []
        elif tag in {"td", "th"}:
            if self._row is None or self._cell is not None:
                raise ValueError("Unexpected award column")
            self._cell = []

    def handle_data(self, data: str) -> None:
        if self._cell is not None:
            self._cell.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in {"td", "th"}:
            if self._row is None or self._cell is None:
                raise ValueError("Incomplete award column")
            self._row.append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif tag == "tr":
            if self._row is None or self._cell is not None or len(self._row) != 6:
                raise ValueError("Incomplete award row")
            self.rows.append(self._row)
            self._row = None
        elif tag == "table":
            if not self._table or self._row is not None:
                raise ValueError("Incomplete award table")
            self.complete = True
            self._table = False


def _optional_number(text: str) -> int | None:
    if text in {"", "-", "—"}:
        return None
    if not re.fullmatch(r"[0-9]{1,3}", text):
        raise ValueError("Invalid numeric award field")
    return int(text)


def _milliseconds(value: str) -> int:
    if not re.fullmatch(r"[0-9]{1,4}(?:\.[0-9]{1,3})?", value):
        raise ValueError("Invalid stop duration")
    whole, _, fraction = value.partition(".")
    return int(whole) * 1000 + int(fraction.ljust(3, "0"))


def _chart_match(item: dict, duration: int, row: dict) -> bool:
    """Compare stationary seconds, allowing for rounding to hundredths."""
    ms = row["time_ms"]
    if duration != ms:
        rounded = duration % 10 == 0 or ms % 10 == 0
        if not rounded or abs(ms - duration) > 5:
            return False
    # Some leaderboards supply only times. When present, use the identity
    # to avoid letting a tied time from another service mask a missing row.
    for field, column in (("team", "team"), ("lastName", "driver")):
        name = item.get(field)
        if (
            isinstance(name, str)
            and name.strip()
            and (" ".join(name.split()).casefold() != row[column].casefold())
        ):
            return False
    lap = item.get("lap")
    return not lap or not row["lap"] or str(lap) == str(row["lap"])


def _check_chart(chart: list, stops: list[dict[str, Any]]) -> None:
    """Require a distinct table row for each timed leaderboard entry."""
    candidates = []
    for item in chart:
        if not isinstance(item, dict) or item.get("duration") is None:
            continue
        duration = _milliseconds(str(item["duration"]))
        candidates.append(
            [i for i, row in enumerate(stops) if _chart_match(item, duration, row)]
        )

    # Ties and rounded values can share candidates. Reassign an earlier match
    # when necessary so that neither leaderboard nor table order matters.
    owner: dict[int, int] = {}

    def assign(index: int, seen: set[int]) -> bool:
        for row in candidates[index]:
            if row in seen:
                continue
            seen.add(row)
            if row not in owner or assign(owner[row], seen):
                owner[row] = index
                return True
        return False

    for index in range(len(candidates)):
        if not assign(index, set()):
            raise ValueError("Chart stop missing from the race table")


def service_day(payload: dict) -> str | None:
    """Use a single day corroborated by the validated leaderboard stops."""
    days = set()
    for stop in payload["data"].get("chart") or ():
        if not isinstance(stop, dict) or stop.get("duration") is None:
            return None
        stamp = stop.get("startTime")
        if not isinstance(stamp, dict) or stamp.get("timezone") != "UTC":
            return None
        try:
            days.add(datetime.fromisoformat(stamp.get("date")).date().isoformat())
        except (ValueError, TypeError):
            return None
    return days.pop() if len(days) == 1 else None


def _check_positions(positions: list[tuple[int, int]]) -> None:
    """Allow dense or competition ranking, consistently across the table."""
    dense = competition = True
    distinct = previous_rank = previous_ms = 0
    for index, (rank, time_ms) in enumerate(sorted(positions), 1):
        if rank == previous_rank:
            if time_ms != previous_ms:
                raise ValueError("Conflicting times at the same position")
            continue
        distinct += 1
        dense = dense and rank == distinct
        competition = competition and rank == index
        if not (dense or competition):
            raise ValueError("Missing stop position")
        previous_rank, previous_ms = rank, time_ms


def parse_race(payload: dict[str, Any], event_id: int) -> list[dict[str, Any]]:
    """Read all published services, including those outside the points."""
    envelope = _mapping(payload)
    data = _mapping(envelope.get("data"))
    html = _mapping(envelope.get("htmlList")).get("table")
    if not isinstance(html, str):
        raise ValueError("Missing race table")
    if "event_id" in data and _identifier(data["event_id"]) != event_id:
        raise ValueError("Unexpected race identifier")

    table = _Table()
    if html.strip():
        table.feed(html)
        table.close()
        if not table.complete or not table.rows or table.rows[0] != _HEADERS:
            raise ValueError("Invalid race table")
    chart = data.get("chart")
    if len(table.rows) <= 1 and chart == []:
        return []
    if "event_id" not in data or not 1 < len(table.rows) <= 201:
        raise ValueError("Unverified race results")
    if chart is not None and (
        not isinstance(chart, list) or len(chart) > len(table.rows) - 1
    ):
        raise ValueError("Missing table rows")

    stops = []
    seen = set()
    positions = []
    for position, team, driver, duration, lap, points in table.rows[1:]:
        if any(value in {"", "-", "–", "—"} for value in (team, driver)):
            raise ValueError("Invalid timed stop")
        rank = _optional_number(position)
        if not rank:
            raise ValueError("Missing stop position")
        time_ms = _milliseconds(duration)
        lap_number = _optional_number(lap) or None
        # A conflicting team on the same driver/lap is ambiguous too. With
        # no lap, distinct durations can still represent different services.
        identity = (
            (driver.casefold(), lap_number)
            if lap_number is not None
            else (team.casefold(), driver.casefold(), time_ms)
        )
        if not time_ms or identity in seen:
            raise ValueError("Invalid or repeated stop")
        seen.add(identity)
        positions.append((rank, time_ms))
        stops.append(
            {
                "team": team,
                "driver": driver,
                "lap": lap_number,
                "time_ms": time_ms,
                "points": _optional_number(points),
            }
        )
    _check_positions(positions)
    if chart:
        _check_chart(chart, stops)
    return stops
