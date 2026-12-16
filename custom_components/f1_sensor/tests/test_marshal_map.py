"""The optional overlay must follow the exact v2 map generation."""

from unittest.mock import Mock

import pytest

from custom_components.f1_sensor.marshal_flags import MarshalSnapshot
from custom_components.f1_sensor.track_map import TrackMapStore
from custom_components.f1_sensor.track_map_annotation_contract import (
    load_annotation_catalog,
)
from custom_components.f1_sensor.track_map_websocket import (
    _TrackMapBroadcastHub,
    _TrackMapSnapshotSubscription,
    _v2_map_snapshot,
    _ws_resync_track_map_snapshot,
    _ws_subscribe_track_map_snapshot,
)

# Meeting key, race key and GP directory from the corresponding SessionInfo.
_RACES = {
    "63": (1257, "10014", "2025-04-13_Bahrain_Grand_Prix"),
    "149": (1258, "10022", "2025-04-20_Saudi_Arabian_Grand_Prix"),
    "10": (1279, "11234", "2026-03-08_Australian_Grand_Prix"),
    "49": (1280, "11245", "2026-03-15_Chinese_Grand_Prix"),
    "46": (1281, "11253", "2026-03-29_Japanese_Grand_Prix"),
    "151": (1284, "11280", "2026-05-03_Miami_Grand_Prix"),
    "23": (1285, "11291", "2026-05-24_Canadian_Grand_Prix"),
    "22": (1286, "11299", "2026-06-07_Monaco_Grand_Prix"),
    "19": (1288, "11315", "2026-06-28_Austrian_Grand_Prix"),
    "2": (1289, "11326", "2026-07-05_British_Grand_Prix"),
    "7": (1290, "11334", "2026-07-19_Belgian_Grand_Prix"),
    "4": (1291, "11342", "2026-07-26_Hungarian_Grand_Prix"),
    "39": (1293, "11361", "2026-09-06_Italian_Grand_Prix"),
    "153": (1294, "11369", "2026-09-13_Spanish_Grand_Prix"),
    "144": (1295, "11377", "2026-09-26_Azerbaijan_Grand_Prix"),
    "61": (1296, "11388", "2026-10-11_Singapore_Grand_Prix"),
    "9": (1297, "11396", "2026-10-25_United_States_Grand_Prix"),
    "65": (1298, "11404", "2026-11-01_Mexico_City_Grand_Prix"),
    "14": (1299, "11412", "2026-11-08_São_Paulo_Grand_Prix"),
    "152": (1300, "11420", "2026-11-21_Las_Vegas_Grand_Prix"),
    "150": (1301, "11428", "2026-11-29_Qatar_Grand_Prix"),
    "70": (1302, "11436", "2026-12-06_Abu_Dhabi_Grand_Prix"),
}


def _session_info(circuit, key):
    meeting, _, gp = _RACES[circuit]
    session = "2026-11-06_Practice_1" if key == "11405" else f"{gp[:10]}_Race"
    return {
        "Key": key,
        "Path": f"{gp[:4]}/{gp}/{session}/",
        "StartDate": f"{session[:10]}T00:00:00",
        "Meeting": {"Circuit": {"Key": circuit}, "Key": meeting},
    }


def _replay(circuit: str, key: str, year: int = 2026):
    store = TrackMapStore("entry", source="replay")
    store.annotation_records = tuple(load_annotation_catalog())
    store.update_replay_state("playing", session_key=key, session_year=year)
    store.update_session_info(_session_info(circuit, key))
    return store


@pytest.mark.parametrize(
    ("circuit", "key", "year", "count", "wrap", "last", "first"),
    [
        ("61", "11388", 2026, 16, 9, 4091, 4739),
        ("14", "11412", 2026, 16, 6, 5484, 6270),
        ("63", "10014", 2025, 18, 18, 9628, 184),
        ("10", "11234", 2026, 20, 8, 5898, 6932),
        ("2", "11326", 2026, 17, 16, 164, 544),
        ("65", "11404", 2026, 16, 1, 9111, 9503),
        ("39", "11361", 2026, 17, 3, 7726, 8288),
        ("23", "11291", 2026, 15, 1, 8704, 9530),
        ("19", "11315", 2026, 16, 8, 4807, 5558),
        ("144", "11377", 2026, 21, 1, 8809, 9775),
        ("7", "11334", 2026, 21, 21, 9971, 200),
        ("9", "11396", 2026, 20, 1, 9581, 9935),
        ("152", "11420", 2026, 21, 3, 8432, 8869),
        ("150", "11428", 2026, 20, 19, 177, 347),
    ],
)
def test_marshal_map_covers_whole_lap_and_only_reports_bound_replay(
    circuit, key, year, count, wrap, last, first
):
    store = _replay(circuit, key, year)
    store.update_marshal_snapshot(
        MarshalSnapshot(
            key, "active", tuple((number, "YELLOW") for number in range(1, count + 1))
        )
    )
    raw = store.snapshot()
    assert "marshal_flags" not in raw
    frame = _v2_map_snapshot(store, raw, 7)
    overlay = frame["marshal_flags"]
    assert overlay["session_generation"] == 7
    ranges = overlay["sectors"]
    assert len(ranges) == count
    assert ranges[-1] == [count, "YELLOW", last, first]
    assert [n for n, _, a, b in ranges if b < a] == [wrap]
    assert sum((b - a) % 10000 for _, _, a, b in ranges) == 10000
    assert all(ranges[i - 1][3] == row[2] for i, row in enumerate(ranges))
    for field, value in (
        ("source", "live"),
        ("replay_state", "seeking"),
        ("stale", True),
    ):
        assert (
            _v2_map_snapshot(store, {**raw, field: value}, 7)["marshal_flags"] is None
        )
    if circuit in ("63", "152"):
        assert frame["annotations"] is None
        assert frame["session"]["marshal_generation"] == overlay["session_generation"]
        assert overlay["season"] == year and overlay["circuit_key"] == circuit
        assert overlay["geometry_fingerprint"] == frame["track"]["geometry_fingerprint"]
    else:
        store.annotation_records = ()
        assert _v2_map_snapshot(store, raw, 7)["marshal_flags"] is None
        store.annotation_records = tuple(load_annotation_catalog())
    store.update_marshal_snapshot(
        MarshalSnapshot(key, "active", ((count + 1, "YELLOW"),))
    )
    assert _v2_map_snapshot(store, raw, 7)["marshal_flags"] is None


@pytest.mark.parametrize("source", ["runtime", "live", "replay"])
def test_static_map_before_first_position_uses_bound_replay_only(source):
    store = _replay("14", "11405")
    store.mark_positions_unavailable(source=source)
    raw = store.snapshot()
    assert raw["source"] == source and not raw["drivers"]
    # Missing flag data must show as unavailable on a supported static replay.
    unavailable = _v2_map_snapshot(store, raw, 9)
    assert unavailable["source"] == "replay"
    assert unavailable["marshal_flags"] is None
    assert _v2_map_snapshot(store, raw, 9, marshal_flags=False)["source"] == source
    store.update_marshal_snapshot(MarshalSnapshot("11405", "active", ((12, "YELLOW"),)))
    frame = _v2_map_snapshot(store, raw, 9)
    assert frame["source"] == "replay"
    assert frame["marshal_flags"]["status"] == "active"
    assert raw["source"] == source
    store.update_marshal_snapshot(None)
    lost = _v2_map_snapshot(store, store.snapshot(), 9)
    assert lost["source"] == "replay" and lost["marshal_flags"] is None
    store.update_replay_state("idle")
    idle = _v2_map_snapshot(store, store.snapshot(), 10)
    assert idle["source"] == source and idle["marshal_flags"] is None


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("meeting_key", "1256"),
        ("path", "2025/Testing/"),
        ("session_key", "10010"),
        ("path", "2026/GP/"),
        ("circuit_key", "12"),
    ],
)
def test_sakhir_requires_the_reviewed_gp(field, value):
    store = _replay("63", "10014", 2025)
    store.update_marshal_snapshot(MarshalSnapshot("10014", "active", ((3, "YELLOW"),)))
    raw = store.snapshot()
    raw["session"][field] = value
    assert _v2_map_snapshot(store, raw, 7)["marshal_flags"] is None


@pytest.mark.parametrize(
    ("circuit", "key", "year", "start", "end"),
    [("63", "10014", 2025, 2027, 2780), ("152", "11420", 2026, 9606, 76)],
)
@pytest.mark.asyncio
async def test_unannotated_map_updates_and_withdraws_on_changed_rotation(
    hass, circuit, key, year, start, end
):
    store = _replay(circuit, key, year)
    hub = _TrackMapBroadcastHub(hass, store)
    client = Mock(_protocol_version=2, marshal_flags=True)
    unsubscribe = hub.add(client)
    try:
        initial = hub.full_payload(2, marshal_flags=True)["snapshot"]
        assert initial["annotations"] is None
        store.update_marshal_snapshot(
            MarshalSnapshot(key, "active", ((3, "DOUBLE YELLOW"),))
        )
        report = client.receive.call_args.args[1]["patch"]["marshal_flags"]
        assert report["sectors"] == [[3, "DOUBLE YELLOW", start, end]]
        assert report["session_generation"] == initial["session"]["marshal_generation"]
        assert (
            report["geometry_fingerprint"] == initial["track"]["geometry_fingerprint"]
        )
        store.update_replay_state("paused", session_key=key, session_year=year)
        store.update_marshal_snapshot(MarshalSnapshot(key, "clear"))
        patch = client.receive.call_args.args[1]["patch"]
        assert patch["marshal_flags"]["status"] == "clear"
        assert (
            patch["marshal_flags"]["session_generation"] == report["session_generation"]
        )
        raw = store.snapshot()
        raw["track"]["rotation"] += 1
        assert _v2_map_snapshot(store, raw, 9)["marshal_flags"] is None
        store.update_replay_state("paused", session_key=key, session_year=year + 1)
        assert (
            hub.full_payload(2, marshal_flags=True)["snapshot"]["marshal_flags"] is None
        )
    finally:
        unsubscribe()


@pytest.mark.parametrize(
    ("circuit", "key", "year", "sector"),
    [
        ("22", "11299", 2026, 19),
        ("153", "11369", 2026, 26),
        ("149", "10022", 2025, 22),
        ("151", "11280", 2026, 21),
        ("49", "11245", 2026, 20),
        ("46", "11253", 2026, 29),
        ("4", "11342", 2026, 20),
        ("70", "11436", 2026, 30),
    ],
)
def test_sensor_only_circuits_do_not_draw_marshal_spans(circuit, key, year, sector):
    store = _replay(circuit, key, year)
    flags = MarshalSnapshot(key, "active", ((sector, "YELLOW"),))
    store.update_marshal_snapshot(flags)
    assert store.marshal_snapshot == flags
    assert _v2_map_snapshot(store, store.snapshot(), 8)["marshal_flags"] is None


def test_lusail_uses_one_number_for_both_panel_eight_labels():
    store = _replay("150", "11428")
    store.update_marshal_snapshot(
        MarshalSnapshot("11428", "active", ((8, "DOUBLE YELLOW"), (9, "YELLOW")))
    )
    assert _v2_map_snapshot(store, store.snapshot(), 1)["marshal_flags"]["sectors"] == [
        [8, "DOUBLE YELLOW", 4121, 4935],
        [9, "YELLOW", 4935, 5444],
    ]


@pytest.mark.parametrize("circuit", _RACES)
@pytest.mark.parametrize("directory", ["Testing", "Other_Grand_Prix"])
def test_conflicting_gp_withdraws_flags_until_recovery(circuit, directory):
    _, key, gp = _RACES[circuit]
    store = _replay(circuit, key, int(gp[:4]))
    info = _session_info(circuit, key)
    flags = MarshalSnapshot(key, "active", ((4, "DOUBLE YELLOW"),))
    store.update_marshal_snapshot(flags)
    assert store.marshal_snapshot == flags
    original = _v2_map_snapshot(store, store.snapshot(), 1)["marshal_flags"]

    store.update_session_info({**info, "Path": info["Path"].replace(gp, directory)})
    store.update_marshal_snapshot(flags)
    assert store.marshal_snapshot is None
    assert _v2_map_snapshot(store, store.snapshot(), 1)["marshal_flags"] is None

    store.update_session_info(info)
    assert store.marshal_snapshot is None
    store.update_marshal_snapshot(flags)
    assert store.marshal_snapshot == flags
    assert _v2_map_snapshot(store, store.snapshot(), 1)["marshal_flags"] == original


def test_missing_or_unreviewed_layout_does_not_inherit_the_pilot():
    store = _replay("14", "11405")
    store.update_marshal_snapshot(
        MarshalSnapshot("11405", "active", ((13, "DOUBLE YELLOW"),))
    )
    raw = store.snapshot()
    assert _v2_map_snapshot(store, raw, 8)["marshal_flags"]["sectors"] == [
        [13, "DOUBLE YELLOW", 3615, 4402]
    ]
    for track in (None, {**raw["track"], "rotation": 0}):
        assert (
            _v2_map_snapshot(store, {**raw, "track": track}, 8)["marshal_flags"] is None
        )
    store.update_replay_state("paused", session_key="11405", session_year=2025)
    assert _v2_map_snapshot(store, store.snapshot(), 9)["marshal_flags"] is None


@pytest.mark.asyncio
async def test_hub_sends_only_changed_flags_and_retires_them_on_seek(hass):
    store = _replay("14", "11405")
    hub = _TrackMapBroadcastHub(hass, store)
    client = Mock(_protocol_version=2, marshal_flags=True)
    unsubscribe = hub.add(client)
    try:
        initial = hub.full_payload(2, marshal_flags=True)["snapshot"]
        generation = initial["annotations"]["binding"]["session_generation"]
        store.update_marshal_snapshot(
            MarshalSnapshot("11405", "active", ((12, "YELLOW"), (13, "DOUBLE YELLOW")))
        )
        patch = client.receive.call_args.args[1]["patch"]
        assert "annotations" not in patch and "track" not in patch
        assert patch["marshal_flags"]["session_generation"] == generation
        assert patch["marshal_flags"]["sectors"] == [
            [12, "YELLOW", 3013, 3615],
            [13, "DOUBLE YELLOW", 3615, 4402],
        ]
        store.update_replay_state("paused", session_key="11405", session_year=2026)
        assert "marshal_flags" not in client.receive.call_args.args[1]["patch"]
        store.update_marshal_snapshot(MarshalSnapshot("11405", "clear"))
        patch = client.receive.call_args.args[1]["patch"]
        assert patch["marshal_flags"]["status"] == "clear"
        assert not patch["marshal_flags"]["sectors"]
        store.reset_for_replay()
        assert client.receive.call_args.args[1]["patch"]["marshal_flags"] is None
        assert (
            hub.full_payload(2, marshal_flags=True)["snapshot"]["marshal_flags"] is None
        )
    finally:
        unsubscribe()


@pytest.mark.asyncio
async def test_v2_late_request_and_resync_with_active_sensor(hass):
    store = _replay("14", "11405")
    hass.data["f1_sensor"] = {"entry": {"track_map_store": store}}
    stop_sensor = store.add_marshal_listener(lambda: None)
    store.update_marshal_snapshot(MarshalSnapshot("11405", "active", ((12, "YELLOW"),)))
    client = Mock(subscriptions={})
    request = {"entry_id": "entry", "protocol_version": 2, "id": 1}
    _ws_subscribe_track_map_snapshot(hass, client, {**request, "throttle_ms": 0})
    assert "marshal_flags" not in client.send_event.call_args.args[1]["snapshot"]
    enabled = {**request, "id": 2, "marshal_flags": True}
    _ws_subscribe_track_map_snapshot(hass, client, {**enabled, "throttle_ms": 0})
    assert (
        client.send_event.call_args.args[1]["snapshot"]["marshal_flags"]["status"]
        == "active"
    )
    store.update_marshal_snapshot(MarshalSnapshot("11405", "clear"))
    assert client.send_event.call_args.args[0] == 2
    _ws_resync_track_map_snapshot(hass, client, enabled)
    full = client.send_result.call_args.args[1]
    assert full["snapshot"]["marshal_flags"]["status"] == "clear"
    assert full["sequence"] == client.send_event.call_args.args[1]["sequence"]
    _ws_resync_track_map_snapshot(hass, client, request)
    assert "marshal_flags" not in client.send_result.call_args.args[1]["snapshot"]
    client.subscriptions[2]()
    client.subscriptions[1]()
    assert store.marshal_requested
    stop_sensor()
    assert not store.marshal_requested


@pytest.mark.asyncio
async def test_mixed_map_clients_keep_independent_sequences(hass):
    """A plain v2 or v1 card must neither start a scan nor wake on a flag change."""
    store = _replay("14", "11405")
    hub = _TrackMapBroadcastHub(hass, store)
    received = {1: [], 2: [], 3: []}
    connection = Mock()
    connection.send_event = lambda key, data: received[key].append(data)
    plain = _TrackMapSnapshotSubscription(hass, connection, 1, hub, 2, 0)
    legacy = _TrackMapSnapshotSubscription(hass, connection, 2, hub, 1, 0)
    plain.async_send_initial()
    legacy.async_send_initial()
    assert not store.marshal_requested
    flags = _TrackMapSnapshotSubscription(
        hass, connection, 3, hub, 2, 0, marshal_flags=True
    )
    flags.async_send_initial()
    assert store.marshal_requested
    store.update_marshal_snapshot(MarshalSnapshot("11405", "active", ((12, "YELLOW"),)))
    assert [len(r) for r in received.values()] == [1, 1, 2]
    assert received[3][-1]["patch"]["marshal_flags"]["status"] == "active"
    store.update_replay_state("paused", session_key="11405", session_year=2026)
    assert [len(r) for r in received.values()] == [2, 2, 3]
    for key in (1, 3):
        assert received[key][-1]["base_sequence"] == received[key][-2]["sequence"]
        assert (
            received[key][-1]["sequence"]
            == hub.full_payload(2, marshal_flags=key == 3)["sequence"]
        )
    assert "marshal_flags" not in hub.full_payload(2)["snapshot"]
    assert "marshal_flags" not in received[1][-1]["patch"]
    flags.unsubscribe()
    assert not store.marshal_requested
    store.update_marshal_snapshot(MarshalSnapshot("11405", "clear"))
    assert [len(r) for r in received.values()] == [2, 2, 3]
    plain.unsubscribe()
    legacy.unsubscribe()
    assert hub.closed
