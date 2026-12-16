"""Exercise optional teammate duel entities and dashboard consumers through HA."""

import asyncio
from copy import deepcopy

from homeassistant.helpers import entity_registry as er
import pytest

from custom_components.f1_sensor.const import API_URL, DOMAIN, SUPPORTED_SENSOR_KEYS
from custom_components.f1_sensor.tests.ha_helpers import MockConfigEntry

_KEY = "teammate_duels"


def _results(year="2026"):
    rows = [
        {
            "position": str(position),
            "positionText": str(position),
            "Driver": {"driverId": driver, "code": code, "familyName": surname},
            "Constructor": {"constructorId": "mercedes", "name": "Mercedes"},
        }
        for position, driver, code, surname in (
            (1, "russell", "RUS", "Russell"),
            (2, "antonelli", "ANT", "Antonelli"),
        )
    ]
    race = {
        "season": year,
        "round": "1",
        "raceName": "Australian Grand Prix",
        "Results": rows,
    }
    return {
        "MRData": {
            "limit": "100",
            "offset": "0",
            "total": "2",
            "RaceTable": {"season": year, "Races": [race]},
        }
    }


def _register_routes(transport):
    results = _results()
    probe = deepcopy(results)
    probe["MRData"]["limit"] = "1"
    probe["MRData"]["RaceTable"]["Races"][0]["Results"].pop()
    for season in ("current", "2026"):
        url = f"https://api.jolpi.ca/ergast/f1/{season}/results.json"
        transport.get(url + "?limit=1&offset=0", json=probe)
        transport.get(url + "?limit=100&offset=0", json=results)
    calendar = deepcopy(results)
    calendar["MRData"]["total"] = "1"
    calendar["MRData"]["RaceTable"]["Races"][0].pop("Results")
    transport.get(API_URL + "?limit=100", json=calendar)


async def _settle(hass, entry):
    await hass.async_block_till_done()
    sources = hass.data[DOMAIN][entry.entry_id]["card_data_sources"]
    if task := sources._task:
        await task
    await hass.async_block_till_done()
    return sources


async def _setup(hass, transport, sensor):
    _register_routes(transport)
    selected = {_KEY} if sensor else set()
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=4,
        minor_version=6,
        data={"sensor_name": "F1", "operation_mode": "live"},
        options={
            "disabled_sensors": sorted(SUPPORTED_SENSOR_KEYS - selected),
            "enable_race_control": False,
            "install_dashboard_cards": False,
        },
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await _settle(hass, entry)
    return entry


async def _ready(client, entry, key=_KEY):
    await client.send_json(
        {
            "id": 1,
            "type": "f1_sensor/data/subscribe",
            "entry_id": entry.entry_id,
            "protocol_version": 1,
            "data_keys": [key],
        }
    )
    async with asyncio.timeout(5):
        assert (await client.receive_json())["success"]
        while True:
            event = (await client.receive_json())["event"]
            if event["status"] == "ready" and event["dataset"] == key:
                return event["payload"]


async def _details(client, entry, ident, pair, **overrides):
    await client.send_json(
        {
            "id": ident,
            "type": "f1_sensor/teammate_duels/details",
            "entry_id": entry.entry_id,
            "season": 2026,
            "constructor_id": pair["constructor_id"],
            "driver_ids": [driver["id"] for driver in pair["drivers"]],
            "revision": pair["revision"],
            **overrides,
        }
    )
    async with asyncio.timeout(5):
        while True:
            message = await client.receive_json()
            if message["id"] == ident:
                return message


@pytest.mark.parametrize("sensor", [False, True])
async def test_shared_dashboard_source_and_optional_entity(
    hass, enable_custom_integrations, aioclient_mock, hass_ws_client, sensor
):
    entry = await _setup(hass, aioclient_mock, sensor)
    registry = er.async_get(hass)
    entity_id = registry.async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_{_KEY}"
    )
    assert bool(entity_id) == sensor
    # An opted-in sensor also uses the shared calendar to scope the results URL.
    assert aioclient_mock.call_count == (3 if sensor else 0)
    first, second = await hass_ws_client(hass), await hass_ws_client(hass)
    try:
        if not sensor:
            # Looking up an old selection cannot warm a dormant source.
            old = {
                "constructor_id": "mercedes",
                "drivers": [{"id": "antonelli"}, {"id": "russell"}],
                "revision": "old",
            }
            probe = await hass_ws_client(hass)
            try:
                assert (await _details(probe, entry, 1, old))["error"][
                    "code"
                ] == "unavailable"
                assert aioclient_mock.call_count == 0
            finally:
                await probe.close()
        summary, duplicate = await asyncio.gather(
            _ready(first, entry), _ready(second, entry)
        )
        assert summary == duplicate
        assert summary["state"] == 1
        assert summary["attributes"]["season"] == 2026
        (pair,) = summary["attributes"]["pairs"]
        assert pair["wins"] == [0, 1] and "results" not in pair
        if sensor:
            state = hass.states.get(entity_id)
            assert state.state == "1"
            assert state.attributes["pairs"] == [pair]
        total = 3
        assert aioclient_mock.call_count == total
        details = await _details(first, entry, 2, pair)
        assert details["result"]["revision"] == pair["revision"]
        assert details["result"]["results"][0]["winner"] == "russell"
        assert (await _details(first, entry, 3, pair, season=2027))["error"][
            "code"
        ] == "changed"
        assert (await _details(first, entry, 4, pair, revision="old"))["error"][
            "code"
        ] == "changed"
        assert aioclient_mock.call_count == total
        await first.close()
        sources = await _settle(hass, entry)
        assert "season_results_coordinator" in sources.required
        await second.close()
        await _settle(hass, entry)
        assert not entry.runtime_data.card_data._unsubs
        assert ("season_results_coordinator" in sources.required) == sensor
        # Simultaneous warm reconnects reuse the same local season and release their leases.
        first, second = await hass_ws_client(hass), await hass_ws_client(hass)
        assert await asyncio.gather(_ready(first, entry), _ready(second, entry)) == [
            summary,
            summary,
        ]
        assert aioclient_mock.call_count == total
    finally:
        await first.close()
        await second.close()
        assert await hass.config_entries.async_unload(entry.entry_id)


async def test_spoiler_failure_and_season_change_hide_previous_results(
    hass, enable_custom_integrations, aioclient_mock, hass_ws_client
):
    entry = await _setup(hass, aioclient_mock, True)
    client = await hass_ws_client(hass)
    try:
        store = entry.runtime_data.card_data
        source = store.data["season_results_coordinator"]
        entity_id = er.async_get(hass).async_get_entity_id(
            "sensor", DOMAIN, f"{entry.entry_id}_{_KEY}"
        )
        (pair,) = (await _ready(client, entry))["attributes"]["pairs"]
        corrected = _results()
        corrected["MRData"]["RaceTable"]["Races"][0]["raceName"] = "Australian GP"
        source.async_set_updated_data(corrected)
        (new_pair,) = store.snapshot(_KEY)["payload"]["attributes"]["pairs"]
        assert (
            new_pair["wins"] == pair["wins"]
            and new_pair["revision"] != pair["revision"]
        )
        assert (await _details(client, entry, 2, pair))["error"]["code"] == "changed"
        pair = new_pair
        manager = hass.data[DOMAIN]["no_spoiler_manager"]
        await manager.async_set_active(True)
        assert hass.states.get(entity_id).state == "unavailable"
        assert "pairs" not in hass.states.get(entity_id).attributes
        assert store.snapshot(_KEY)["status"] == "blocked"
        assert (await _details(client, entry, 3, pair))["error"]["code"] == "blocked"
        await manager.async_set_active(False)
        await _settle(hass, entry)
        source.async_set_update_error(RuntimeError("Results unavailable"))
        assert hass.states.get(entity_id).state == "unavailable"
        assert store.snapshot(_KEY)["payload"] is None
        assert (await _details(client, entry, 4, pair))["error"][
            "code"
        ] == "unavailable"

        # A known new season rejects old results even if a stale route serves a valid old table.
        source.async_set_updated_data(_results())
        assert hass.states.get(entity_id).state == "1"
        store.data["race_coordinator"].async_set_updated_data(
            {"MRData": {"RaceTable": {"season": "2027", "Races": []}}}
        )
        assert hass.states.get(entity_id).state == "unavailable"
        source.async_set_updated_data(_results())
        assert hass.states.get(entity_id).state == "unavailable"
        assert store.snapshot(_KEY)["payload"] is None
        assert (await _details(client, entry, 5, pair))["error"]["code"] == "changed"
        empty = {
            "MRData": {
                "total": "0",
                "limit": "1",
                "offset": "0",
                "RaceTable": {"season": "2027", "Races": []},
            }
        }
        aioclient_mock.get(
            "https://api.jolpi.ca/ergast/f1/2027/results.json?limit=1&offset=0",
            json=empty,
        )
        before = aioclient_mock.call_count
        await source.async_refresh()
        assert aioclient_mock.call_count == before + 1
        assert hass.states.get(entity_id).state == "0"
        assert store.snapshot(_KEY)["payload"]["attributes"]["season"] == 2027

        source.async_set_updated_data({"MRData": {"RaceTable": {"Races": []}}})
        assert store.snapshot(_KEY)["payload"] is None

        source.async_set_updated_data(_results("2027"))
        summary = store.snapshot(_KEY)["payload"]
        assert summary["attributes"]["season"] == 2027
        assert hass.states.get(entity_id).state == "1"
        assert (
            await _details(
                client, entry, 6, summary["attributes"]["pairs"][0], season=2027
            )
        )["success"]
    finally:
        await client.close()
        assert await hass.config_entries.async_unload(entry.entry_id)


@pytest.mark.parametrize("renamed", [False, True])
async def test_options_toggle_exposure_and_leave_dashboard_available(
    hass, enable_custom_integrations, aioclient_mock, hass_ws_client, renamed
):
    """The same entity checkbox controls exposure through ordinary option reloads."""
    entry = await _setup(hass, aioclient_mock, False)
    flow = hass.config_entries.options
    registry = er.async_get(hass)
    unique_id = f"{entry.entry_id}_{_KEY}"
    unrelated = registry.async_get_or_create(
        "sensor",
        DOMAIN,
        f"{entry.entry_id}_driver_standings",
        config_entry=entry,
        suggested_object_id="my_driver_standings",
        disabled_by=er.RegistryEntryDisabler.USER,
    )
    registry.async_update_entity(unrelated.entity_id, name="Custom standings")
    try:
        form = await flow.async_init(entry.entry_id)
        selector = next(
            key for key in form["data_schema"].schema if key == "enabled_sensors"
        )
        assert _KEY not in selector.default()
        assert _KEY in form["data_schema"].schema[selector].options
        updated = await flow.async_configure(
            form["flow_id"], {"enabled_sensors": [_KEY]}
        )
        assert updated["type"] == "create_entry"
        await _settle(hass, entry)
        assert _KEY not in entry.options["disabled_sensors"]
        entity_id = registry.async_get_entity_id("sensor", DOMAIN, unique_id)
        assert hass.states.get(entity_id).state == "1"
        if renamed:
            record = registry.async_update_entity(
                entity_id, new_entity_id="sensor.my_teammate_duels"
            )
            entity_id = record.entity_id
            await hass.async_block_till_done()
        form = await flow.async_init(entry.entry_id)
        selector = next(
            key for key in form["data_schema"].schema if key == "enabled_sensors"
        )
        assert _KEY in selector.default()
        review = await flow.async_configure(form["flow_id"], {"enabled_sensors": []})
        assert review["step_id"] == "sensor_review"
        assert "Teammate duels" in review["description_placeholders"]["removed_sensors"]
        updated = await flow.async_configure(form["flow_id"], {"confirm": True})
        assert updated["type"] == "create_entry"
        await _settle(hass, entry)
        assert _KEY in entry.options["disabled_sensors"]
        assert registry.async_get_entity_id("sensor", DOMAIN, unique_id) is None
        assert hass.states.get(entity_id) is None
        preserved = registry.async_get(unrelated.entity_id)
        assert preserved.name == "Custom standings"
        assert preserved.disabled_by == er.RegistryEntryDisabler.USER
        assert (
            "season_results_coordinator"
            not in entry.runtime_data.legacy["card_data_sources"].required
        )
        client = await hass_ws_client(hass)
        try:
            assert (await _ready(client, entry))["state"] == 1
        finally:
            await client.close()
    finally:
        assert await hass.config_entries.async_unload(entry.entry_id)


def _register_section(transport, route, collection, *, broken=False, year="2026"):
    """Offer the same pair on a separate season feed, with no GP classification in qualifying."""
    results = _results(year)
    race = results["MRData"]["RaceTable"]["Races"][0]
    rows = race.pop("Results")
    race[collection] = rows
    for index, row in enumerate(rows):
        if collection == "QualifyingResults":
            del row["positionText"]
            row["Q1"] = f"1:22.{index}00"
            row["Q2"] = f"1:21.{index}00"
            row["Q3"] = f"1:20.{index}00"
        else:
            row.update(status="Finished", points=str(8 - index), laps="19")
    probe = deepcopy(results)
    probe["MRData"]["limit"] = "1"
    probe["MRData"]["RaceTable"]["Races"][0][collection].pop()
    if broken:
        rows.pop()  # A page with fewer drivers than the probe promised.
    url = f"https://api.jolpi.ca/ergast/f1/{year}/{route}.json"
    transport.get(url + "?limit=1&offset=0", json=probe)
    transport.get(url + "?limit=100&offset=0", json=results)


@pytest.mark.parametrize(
    ("key", "source", "measure", "expected"),
    [
        ("teammate_gp_stats", "season_results_coordinator", "victories", [0, 1]),
        ("teammate_qualifying", "qualifying_results_coordinator", "gap_seconds", 0.1),
        ("teammate_sprint", "sprint_results_coordinator", "points", [7, 8]),
    ],
)
async def test_independent_section_demand_and_season_guard(
    hass,
    enable_custom_integrations,
    aioclient_mock,
    hass_ws_client,
    key,
    source,
    measure,
    expected,
):
    _register_section(aioclient_mock, "qualifying", "QualifyingResults")
    _register_section(aioclient_mock, "sprint", "SprintResults")
    entry = await _setup(hass, aioclient_mock, False)
    first, second = await hass_ws_client(hass), await hass_ws_client(hass)
    try:
        assert aioclient_mock.call_count == 0
        store = entry.runtime_data.card_data
        a, b = await asyncio.gather(
            _ready(first, entry, key), _ready(second, entry, key)
        )
        assert a == b
        (pair,) = a["attributes"]["pairs"]
        assert pair["stats"][measure] == expected
        if key == "teammate_qualifying":
            assert pair["stats"]["gap_percent"] == 0.125
        assert pair["wins"] == [0, 1]
        assert aioclient_mock.call_count == 3
        assert (await _settle(hass, entry)).required == {"race_coordinator", source}

        manager = hass.data[DOMAIN]["no_spoiler_manager"]
        await manager.async_set_active(True)
        assert store.snapshot(key)["status"] == "blocked"
        assert store.snapshot(key)["payload"] is None
        await manager.async_set_active(False)
        await _settle(hass, entry)
        assert store.snapshot(key)["status"] == "ready"
        store.data["race_coordinator"].async_set_updated_data(
            {"MRData": {"RaceTable": {"season": "2027", "Races": []}}}
        )
        assert store.snapshot(key)["payload"] is None
        await first.close()
        await second.close()
        assert not (await _settle(hass, entry)).required
    finally:
        await first.close()
        await second.close()
        assert await hass.config_entries.async_unload(entry.entry_id)


async def test_reopening_qualifying_refreshes_after_calendar_rollover(
    hass, enable_custom_integrations, aioclient_mock
):
    """Reuse warm data until the calendar changes while qualifying is idle."""
    for year in ("2026", "2027"):
        _register_section(aioclient_mock, "qualifying", "QualifyingResults", year=year)
    entry = await _setup(hass, aioclient_mock, True)
    store = entry.runtime_data.card_data
    key = "teammate_qualifying"

    async def open_qualifying():
        stop = store.subscribe([key], lambda _event: None)
        try:
            await _settle(hass, entry)
            result = store.snapshot(key)
            assert result["status"] == "ready"
            return result["payload"]["attributes"]["season"]
        finally:
            stop()

    try:
        assert await open_qualifying() == 2026
        assert await open_qualifying() == 2026
        assert aioclient_mock.call_count == 5
        store.data["race_coordinator"].async_set_updated_data(
            {"MRData": {"RaceTable": {"season": "2027", "Races": []}}}
        )
        assert aioclient_mock.call_count == 5
        assert await open_qualifying() == 2027
        assert aioclient_mock.call_count == 7
    finally:
        assert await hass.config_entries.async_unload(entry.entry_id)


async def test_partial_qualifying_keeps_gp_and_sprint_available(
    hass,
    enable_custom_integrations,
    aioclient_mock,
):
    _register_section(aioclient_mock, "qualifying", "QualifyingResults", broken=True)
    _register_section(aioclient_mock, "sprint", "SprintResults")
    entry = await _setup(hass, aioclient_mock, True)
    store = entry.runtime_data.card_data
    keys = [
        _KEY,
        "teammate_gp_stats",
        "teammate_qualifying",
        "teammate_sprint",
        "team_gp_stats",
        "team_qualifying",
        "team_sprint_stats",
    ]
    stop = store.subscribe(keys, lambda _event: None)
    try:
        await _settle(hass, entry)
        for key in (
            _KEY,
            "teammate_gp_stats",
            "teammate_sprint",
            "team_gp_stats",
            "team_sprint_stats",
        ):
            assert store.snapshot(key)["status"] == "ready"
        for key in ("teammate_qualifying", "team_qualifying"):
            failed = store.snapshot(key)
            assert failed["status"] == "unavailable"
            assert failed["payload"] is None
        assert aioclient_mock.call_count == 7
        assert "stats" not in store.snapshot(_KEY)["payload"]["attributes"]["pairs"][0]
    finally:
        stop()
        assert await hass.config_entries.async_unload(entry.entry_id)


@pytest.mark.parametrize(
    ("key", "duel_key", "source"),
    [
        ("team_gp_stats", "teammate_gp_stats", "season_results_coordinator"),
        ("team_qualifying", "teammate_qualifying", "qualifying_results_coordinator"),
        ("team_sprint_stats", "teammate_sprint", "sprint_results_coordinator"),
    ],
)
async def test_team_cards_share_duel_sources_without_entities_or_duplicate_storage(
    hass,
    enable_custom_integrations,
    aioclient_mock,
    hass_ws_client,
    key,
    duel_key,
    source,
):
    _register_section(aioclient_mock, "qualifying", "QualifyingResults")
    _register_section(aioclient_mock, "sprint", "SprintResults")
    entry = await _setup(hass, aioclient_mock, False)
    first, second = await hass_ws_client(hass), await hass_ws_client(hass)
    store = entry.runtime_data.card_data
    try:
        assert aioclient_mock.call_count == 0
        assert key not in SUPPORTED_SENSOR_KEYS
        team, duel = await asyncio.gather(
            _ready(first, entry, key), _ready(second, entry, duel_key)
        )
        assert (await _settle(hass, entry)).required == {"race_coordinator", source}
        assert aioclient_mock.call_count == 3
        assert team["attributes"]["season"] == duel["attributes"]["season"] == 2026
        (race,) = team["attributes"]["rounds"]
        (constructor,) = race["teams"]
        assert constructor["id"] == "mercedes"
        assert [car["position"] for car in constructor["cars"]] == [1, 2]
        if key == "team_gp_stats":
            assert race["sprint_scheduled"] is False
        assert key not in store._persisted

        manager = hass.data[DOMAIN]["no_spoiler_manager"]
        await manager.async_set_active(True)
        assert store.snapshot(key)["status"] == "blocked"
        assert store.snapshot(key)["payload"] is None
        await manager.async_set_active(False)
        await _settle(hass, entry)
        assert store.snapshot(key)["status"] == "ready"
        store.data[source].async_set_update_error(RuntimeError("Results unavailable"))
        assert store.snapshot(key)["status"] == "unavailable"
        assert store.snapshot(key)["payload"] is None
        await first.close()
        await second.close()
        assert not (await _settle(hass, entry)).required
    finally:
        await first.close()
        await second.close()
        assert await hass.config_entries.async_unload(entry.entry_id)
