"""Cross-check the optional comparison against individual DHL services."""

import asyncio
from copy import deepcopy
from datetime import UTC, datetime
import json
from pathlib import Path

import pytest

from custom_components.f1_sensor import dhl_archive as archive
from custom_components.f1_sensor.const import DOMAIN
from custom_components.f1_sensor.dhl_comparison import comparison
from custom_components.f1_sensor.history_websocket import HISTORY_PIT_STOPS_WS_TYPE
from custom_components.f1_sensor.tests import (
    test_dhl_archive,
    test_teammate_duels_integration as duels,
)
from custom_components.f1_sensor.tests.test_dhl_archive import _dates, _page, _race

source = test_dhl_archive.source
_METADATA = {"year": 2026, "provider": "dhl", "attribution": "DHL InMotion"}
_AUSTRALIA = Path(__file__).parent / "fixtures" / "jolpica_2026_australia_results.json"


def _event(*rows, date="2026-03-08", venue="Albert Park Grand Prix Circuit", event=1):
    return {
        "id": event,
        "date": date,
        "venue": venue,
        "state": "ready",
        "rows": list(rows),
    }


def _row(team="Racing Bulls", driver="Lawson", lap=27):
    return {"driver": driver, "team": team, "time_ms": 2378, "points": 0, "lap": lap}


@pytest.fixture
def race():
    return json.loads(_AUSTRALIA.read_text())["MRData"]["RaceTable"]["Races"][0]


def test_two_sources_use_this_rounds_constructor_and_named_drivers(race):
    """Accent differences, substitute drivers and empty lists do not create times."""
    event = _event(_row(), _row("Audi", "Hulkenberg"), _row("Cadillac", "Perez", None))
    result = comparison(_METADATA, [event], {1: race})
    assert result["status"] == "ready"
    teams = result["rounds"][0]["teams"]
    assert teams["rb"] == {
        "lawson": [{"time_ms": 2378, "lap": 27, "points": 0}],
        "arvid_lindblad": [],
    }
    assert teams["audi"]["hulkenberg"] == teams["rb"]["lawson"]
    assert teams["cadillac"]["perez"][0]["lap"] is None
    assert teams["mercedes"] == {"russell": [], "antonelli": []}


def test_lineup_changes_and_races_in_reverse_order(race):
    """Use event dates for repeat venues and attribute driver swaps at the race."""
    swapped = deepcopy(race)
    swapped["date"] = "2026-03-15"
    drivers = {row["Driver"]["driverId"]: row for row in swapped["Results"]}
    lawson, hadjar = drivers["lawson"], drivers["hadjar"]
    lawson["Constructor"], hadjar["Constructor"] = (
        hadjar["Constructor"],
        lawson["Constructor"],
    )
    events = [
        _event(_row("Red Bull Racing"), event=2, date="2026-03-15"),
        _event(_row()),
    ]
    result = comparison(_METADATA, events, {2: swapped, 1: race})
    first, second = result["rounds"]
    assert first["teams"]["rb"]["lawson"] == second["teams"]["red_bull"]["lawson"]
    assert "lawson" not in second["teams"]["rb"]
    events[1]["date"] = events[0]["date"] = None
    for tables in (events, events[:1]):
        ambiguous = comparison(_METADATA, tables, {1: race, 2: swapped})
        assert ambiguous["unmatched_races"] == 2
        assert ambiguous["published_races"] == 0


@pytest.mark.parametrize("date", ["2026-11-21", "2026-11-22", None])
def test_vegas_matches_the_local_or_utc_start_day_or_unique_archived_venue(race, date):
    race.update(
        date="2026-11-22",
        time="04:00:00Z",
        Circuit={"circuitId": "vegas", "circuitName": "Las Vegas Strip Street Circuit"},
    )
    table = _event(_row(), venue="Las Vegas Strip Circuit", date=date)
    assert comparison(_METADATA, [table], {21: race})["published_races"] == 1


@pytest.mark.parametrize(
    "table",
    [
        _event(_row(), venue="Other Circuit"),
        _event(_row(), date="2026-03-09"),
        _event(_row(), _row("Red Bull", "Lawson")),
        _event(_row(), _row("RB", "Liam Lawson")),
        _event(_row(), _row(driver="Law")),
        _event(_row(), _row(driver=None)),
        _event(_row(lap=[])),
        _event({**_row(), "points": False}),
    ],
)
def test_bad_event_or_stop_never_leaves_a_partial_winner(race, table):
    result = comparison(_METADATA, [table], {1: race})
    assert result["status"] == "unavailable"
    assert result["unmatched_races"] == 1
    assert result["rounds"][0]["teams"]["rb"]["lawson"] == []


@pytest.mark.parametrize(
    "defect", ["empty", "duplicate", "car", "driver", "circuit", "ambiguous", "surname"]
)
def test_ambiguous_lineup_is_not_a_comparison(race, defect):
    rows = race["Results"]
    if defect == "empty":
        rows[0] = None
    elif defect == "duplicate":
        rows.append(rows[1])
    elif defect == "car":
        rows[0]["number"] = rows[1]["number"]
    elif defect == "driver":
        del rows[0]["Driver"]
    elif defect == "circuit":
        del race["Circuit"]
    else:
        for row in rows:
            if row["Constructor"]["constructorId"] == "rb":
                row["Driver"]["familyName"] = (
                    "Lawson" if defect == "ambiguous" else None
                )
    assert comparison(_METADATA, [_event(_row())], {1: race})["unmatched_races"] == 1


def _mercedes_table():
    table = _race(843, "2.50", "2.61")
    table["htmlList"]["table"] = (
        table["htmlList"]["table"]
        .replace("Green", "Mercedes")
        .replace("Driver</td>", "Russell</td>", 1)
        .replace("Driver</td>", "Antonelli</td>")
    )
    return table


@pytest.mark.parametrize(
    ("second", "state"),
    [
        ("2026-09-06", "ready"),
        ("2026-09-05", "unmatched"),
        ("2026-09-13", "unmatched"),
        ("bad date", "unmatched"),
        (None, "unmatched"),
    ],
)
async def test_weekend_start_needs_consistent_stop_dates(source, race, second, state):
    """DHL dates Monza 2026 to Friday but timestamps its services on Sunday."""
    race.update(
        date="2026-09-06",
        Circuit={"circuitId": "monza", "circuitName": "Autodromo Nazionale di Monza"},
    )
    table = _mercedes_table()
    table["data"]["chart"] = [
        {"duration": "2.50", "startTime": {"date": "2026-09-06", "timezone": "UTC"}},
        {"duration": "2.61", "startTime": {"date": second, "timezone": "UTC"}},
    ]
    source.replies = [
        _page(2026, [843]).replace("Raceway", "Autodromo Nazionale Monza"),
        _dates("2026-09-04"),
        table,
    ]
    for _ in range(2):
        result = await source.client.async_get(2026, results={13: race})
        assert result["rounds"][0]["state"] == state
    assert len(source.calls) == 3


@pytest.mark.parametrize("day", [None, "0021-09-06", "2026-09-04", "2026-09-05"])
async def test_service_day_preserves_verified_weekend_until_recovery(
    hass, source, race, day
):
    """Losing a timestamp must not drop a published round from the comparison."""
    hass.data[archive._KEY] = source.client
    source.now = datetime(2026, 9, 6, 16, tzinfo=UTC).timestamp()
    race.update(date="2026-09-06", Circuit={"circuitName": "Raceway"})
    table = _mercedes_table()
    table["data"]["chart"] = [
        {"duration": "2.50", "startTime": {"date": "2026-09-06", "timezone": "UTC"}},
        {"duration": "2.61", "startTime": {"date": "2026-09-06", "timezone": "UTC"}},
    ]
    broken = deepcopy(table)
    if day is None:
        del broken["data"]["chart"][1]["startTime"]
    else:
        for stop in broken["data"]["chart"]:
            stop["startTime"]["date"] = day
    source.replies = [_page(2026, [843]), _dates("2026-09-04"), table, broken, table]

    async def read():
        return await archive.async_pit_stop_statistics(hass, 2026, results={13: race})

    first = await read()
    assert first["status"] == "ready"
    source.now += 21600
    stale = await read()
    assert stale["status"] == "stale"
    assert stale["rounds"][0]["teams"] == first["rounds"][0]["teams"]
    source.now += 840
    assert (await read())["refresh_after"] == 60
    source.now += 60
    assert await read() == first
    assert len(source.calls) == 5


async def test_corrected_weekend_day_requires_matching_dates_and_rows(source, race):
    """Allow a bad first timestamp to recover after a confirmed correction."""
    source.now = datetime(2026, 9, 6, 16, tzinfo=UTC).timestamp()
    race.update(date="2026-09-06", Circuit={"circuitName": "Raceway"})
    saturday = _mercedes_table()
    saturday["data"]["chart"] = [
        {"duration": value, "startTime": {"date": "2026-09-05", "timezone": "UTC"}}
        for value in ("2.50", "2.61")
    ]
    sunday = deepcopy(saturday)
    for stop in sunday["data"]["chart"]:
        stop["startTime"]["date"] = "2026-09-06"
    source.replies = [
        _page(2026, [843]),
        _dates("2026-09-04"),
        saturday,
        sunday,
        sunday,
    ]

    async def read():
        result = await source.client.async_get(2026, results={13: race})
        return result["rounds"][0]["state"]

    assert await read() == "unmatched"
    source.now += 21600
    assert await read() == "unmatched"
    source.now += 900
    assert await read() == "ready"


async def test_shared_cache_retains_stale_rows_and_unpublished_entrants(
    hass, source, race, freezer
):
    freezer.move_to("2026-12-06 18:00:00+00:00")
    second = {**race, "date": "2026-12-06"}
    races = {1: race, 2: second}
    source.replies = [
        _page(2026).replace("Raceway", "Albert Park Grand Prix Circuit"),
        _dates("2026-03-08", "2026-12-06"),
        _mercedes_table(),
        test_dhl_archive.EMPTY,
    ]
    first, second_view, regular = await asyncio.gather(
        source.client.async_get(2026, results=races),
        source.client.async_get(2026, results=races),
        source.client.async_get(2026),
    )
    assert first == second_view
    assert first["status"] == "partial"
    assert first["pending_races"] == first["published_races"] == 1
    assert first["rounds"][1]["teams"]["mercedes"] == {"russell": [], "antonelli": []}
    assert regular["completed_races"] == 2 and "rounds" not in regular
    assert len(source.calls) == 4
    await source.client._async_close(None)
    restored = archive.PitStopArchive(hass, clock=lambda: source.now)
    try:
        assert await restored.async_get(2026, results=races) == first
        assert len(source.calls) == 4
        source.now += 31 * 86400
        # The original season moves into the archive. Keep the dated calendar
        # and saved rows when the newly requested archive is unavailable.
        source.replies = [TimeoutError()]
        stale = await restored.async_get(2026, results={1: race})
        assert stale["status"] == "stale"
        assert stale["rounds"][0]["teams"] == first["rounds"][0]["teams"]
    finally:
        await restored._async_close(None)


async def _request(client, entry, mid, **options):
    await client.send_json(
        {
            "id": mid,
            "type": HISTORY_PIT_STOPS_WS_TYPE,
            "entry_id": entry.entry_id,
            "year": 2026,
            "comparison": True,
            **options,
        }
    )
    async with asyncio.timeout(4):
        while True:
            msg = await client.receive_json()
            if msg["id"] == mid:
                return msg


async def test_websocket_uses_loaded_gp_lineup_and_respects_spoilers(
    hass,
    aioclient_mock,
    enable_custom_integrations,
    hass_ws_client,
    source,
    monkeypatch,
):
    """The existing GP subscription supplies entrants without extra Jolpica reads."""
    original = duels._results

    def results():
        payload = original()
        payload["MRData"]["RaceTable"]["Races"][0].update(
            date="2026-03-08", Circuit={"circuitName": "Raceway"}
        )
        return payload

    monkeypatch.setattr(duels, "_results", results)
    entry = await duels._setup(hass, aioclient_mock, False)
    hass.data[archive._KEY] = source.client
    first, second = await hass_ws_client(hass), await hass_ws_client(hass)
    try:
        assert not (await _request(second, entry, 1))["success"]
        assert aioclient_mock.call_count == 0
        await duels._ready(first, entry, "team_gp_stats")
        assert not (await _request(second, entry, 2, year=2025))["success"]
        assert source.calls == []
        source.replies = [_page(2026, [843]), _dates("2026-03-08"), _mercedes_table()]
        result = (await _request(second, entry, 3, round_count=1))["result"]
        assert result["rounds"] == [
            {
                "round": 1,
                "state": "ready",
                "teams": {
                    "mercedes": {
                        "russell": [{"lap": 1, "points": 0, "time_ms": 2500}],
                        "antonelli": [{"lap": 2, "points": 0, "time_ms": 2610}],
                    }
                },
            }
        ]
        plain = (await _request(second, entry, 4, comparison=False))["result"]
        assert "rounds" not in plain and plain["teams"][0]["stops"] == 2
        assert plain["refresh_after"] == result["refresh_after"] == 86400
        assert len(source.calls) == 3 and aioclient_mock.call_count == 3
        manager = hass.data[DOMAIN]["no_spoiler_manager"]
        await manager.async_set_active(True)
        assert not (await _request(second, entry, 5))["success"]
        await manager.async_set_active(False)
        await duels._settle(hass, entry)
        assert (await _request(second, entry, 6))["result"] == result
        assert not (await _request(second, entry, 7, round_count=2))["success"]
        assert len(source.calls) == 3
    finally:
        await first.close()
        await second.close()
        assert await hass.config_entries.async_unload(entry.entry_id)


async def test_spoilers_enabled_while_waiting_discard_the_comparison(
    hass,
    aioclient_mock,
    enable_custom_integrations,
    hass_ws_client,
    source,
    monkeypatch,
):
    """The ordinary archive may finish, but waiting comparisons must recheck access."""
    entry = await duels._setup(hass, aioclient_mock, False)
    hass.data[archive._KEY] = source.client
    first, second = await hass_ws_client(hass), await hass_ws_client(hass)
    started, release = asyncio.Event(), asyncio.Event()
    read = source.client._text

    async def delayed(url):
        started.set()
        await release.wait()
        return await read(url)

    monkeypatch.setattr(source.client, "_text", delayed)
    source.replies = [_page(2026, [843]), _dates("2026-03-08"), _mercedes_table()]
    try:
        await duels._ready(first, entry)
        waiting = asyncio.create_task(_request(second, entry, 1))
        await asyncio.wait_for(started.wait(), 3)
        await hass.data[DOMAIN]["no_spoiler_manager"].async_set_active(True)
        release.set()
        assert not (await waiting)["success"]
        regular = await _request(second, entry, 2, comparison=False)
        assert regular["result"]["status"] == "ready"
        assert len(source.calls) == 3
    finally:
        release.set()
        await first.close()
        await second.close()
        assert await hass.config_entries.async_unload(entry.entry_id)
