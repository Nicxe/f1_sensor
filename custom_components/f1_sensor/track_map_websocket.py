"""Websocket API for shared F1 track map snapshots and deltas."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from contextlib import suppress
from copy import deepcopy
from itertools import count
from typing import Any

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
import voluptuous as vol

from .const import DOMAIN
from .feature_plan import TRACK_MAP_STREAMS
from .marshal_map import DIRECT_MARSHAL_MAPS, map_marshal_flags
from .runtime import runtime_from_hass
from .track_map import TRACK_MAP_STATUS_ACTIVE, TrackMapStore
from .track_map_annotation_contract import (
    annotation_context,
    bind_annotation_layers,
    geometry_fingerprint,
)

TRACK_MAP_WS_MARKER = "__track_map_ws_registered__"
TRACK_MAP_WS_GET_TYPE = f"{DOMAIN}/track_map/get"
TRACK_MAP_WS_SUBSCRIBE_TYPE = f"{DOMAIN}/track_map/subscribe"
TRACK_MAP_WS_RESYNC_TYPE = f"{DOMAIN}/track_map/resync"
TRACK_MAP_API_STATUS_NOT_LOADED = "not_loaded"
TRACK_MAP_API_STATUS_NO_GEOMETRY = "no_geometry"
TRACK_MAP_WS_ERROR_NOT_LOADED = "not_loaded"
TRACK_MAP_PROTOCOL_V1 = 1
TRACK_MAP_PROTOCOL_V2 = 2
DEFAULT_TRACK_MAP_THROTTLE_MS = 500

_ENTRY_ID_SCHEMA = vol.Optional("entry_id")
_THROTTLE_MS_SCHEMA = vol.Optional(
    "throttle_ms",
    default=DEFAULT_TRACK_MAP_THROTTLE_MS,
)
_PROTOCOL_VERSION_SCHEMA = vol.Optional(
    "protocol_version",
    default=TRACK_MAP_PROTOCOL_V1,
)
_TRACK_MAP_HUBS: dict[TrackMapStore, _TrackMapBroadcastHub] = {}
_ANNOTATION_GENERATIONS = count(1)

_ANNOTATION_ITEM_FIELDS = (
    "id",
    "kind",
    "anchor",
    "start",
    "end",
    "label",
    "label_offset",
    "direction",
    "wraps_start_finish",
)


def _wire_annotations(bound: dict[str, Any] | None) -> dict[str, Any] | None:
    """Keep validated layers compact while retaining their source provenance."""
    if bound is None:
        return None
    layers = []
    for record in bound["layers"]:
        items = record["items"]
        columns = [
            field
            for field in _ANNOTATION_ITEM_FIELDS
            if any(field in item for item in items)
        ]
        layers.append(
            {
                "layer": record["layer"],
                "source": record["source"],
                "columns": columns,
                "items": [[item.get(field) for field in columns] for item in items],
            }
        )
    return {**bound, "layers": layers}


def _annotation_mode(
    store: TrackMapStore, snapshot: dict[str, Any]
) -> tuple[str, int | None]:
    """Use the selected transport, even before it supplies car positions."""
    state = snapshot.get("replay_state")
    session = snapshot.get("session")
    session_key = session.get("session_key") if isinstance(session, dict) else None
    if state in {"ready", "playing", "paused"}:
        if store._replay_session_key == session_key:
            return "replay", store._replay_session_year
        return "unknown", None
    if state in {None, "idle"}:
        return "live", None
    return "unknown", None


def _bind_marshal_flags(
    store: TrackMapStore,
    frame: dict[str, Any],
    generation: int,
    replay_year: int | None,
) -> None:
    """Keep the map independent of the last session's position source."""
    flags = store.marshal_snapshot
    if (
        replay_year is not None
        and frame["replay_state"] in {"playing", "paused"}
        and not frame["drivers"]
        and frame["source"] == store.source
    ):
        # A bound replay remains the source even if its flags are unavailable.
        # Never relabel a frame containing live driver data.
        frame["source"] = "replay"
    frame["marshal_flags"] = map_marshal_flags(
        frame, flags, generation=generation, replay_year=replay_year
    )


def _v2_map_snapshot(
    store: TrackMapStore,
    snapshot: dict[str, Any],
    generation: int,
    *,
    marshal_flags: bool = True,
) -> dict[str, Any]:
    """Bind optional annotations to the exact session and geometry in this frame."""
    session = snapshot.get("session")
    track = snapshot.get("track")
    v2_session = (
        {**session, "start_date": store.session.start_date}
        if isinstance(session, dict) and store.session is not None
        else session
    )
    if track is None:
        return {
            **snapshot,
            "session": v2_session,
            "annotations": None,
            **({"marshal_flags": None} if marshal_flags else {}),
        }
    fingerprint = geometry_fingerprint(track)
    v2_track = {**track, "geometry_fingerprint": fingerprint}
    source, replay_year = _annotation_mode(store, snapshot)
    if (
        v2_session
        and (v2_session.get("circuit_key"), replay_year) in DIRECT_MARSHAL_MAPS
    ):
        # These events have no annotation binding to carry the session generation.
        v2_session["marshal_generation"] = generation
    context = annotation_context(
        entry_id=store.entry_id,
        session=v2_session,
        track=track,
        source=source,
        session_generation=generation,
        replay_year=replay_year,
    )
    bound = bind_annotation_layers(
        store.annotation_records,
        context,
        segment_count=max(0, len(track.get("points", [])) - 1),
    )
    frame = {
        **snapshot,
        "session": v2_session,
        "track": v2_track,
        "annotations": _wire_annotations(bound),
    }
    if marshal_flags:
        _bind_marshal_flags(store, frame, generation, replay_year)
    return frame


def async_register_track_map_websocket(hass: HomeAssistant) -> None:
    """Register track map websocket commands once per Home Assistant runtime."""
    root = hass.data.setdefault(DOMAIN, {})
    if root.get(TRACK_MAP_WS_MARKER):
        return
    websocket_api.async_register_command(hass, _ws_get_track_map_snapshot)
    websocket_api.async_register_command(hass, _ws_subscribe_track_map_snapshot)
    websocket_api.async_register_command(hass, _ws_resync_track_map_snapshot)
    root[TRACK_MAP_WS_MARKER] = True


@websocket_api.websocket_command(
    {
        vol.Required("type"): TRACK_MAP_WS_GET_TYPE,
        _ENTRY_ID_SCHEMA: str,
    }
)
@websocket_api.async_response
async def _ws_get_track_map_snapshot(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> None:
    """Return the current track map snapshot using the v1 contract."""
    connection.send_result(
        msg["id"],
        _track_map_payload(hass, msg.get("entry_id")),
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): TRACK_MAP_WS_RESYNC_TYPE,
        vol.Optional("marshal_flags"): bool,
        _ENTRY_ID_SCHEMA: str,
        _PROTOCOL_VERSION_SCHEMA: vol.In(
            (TRACK_MAP_PROTOCOL_V1, TRACK_MAP_PROTOCOL_V2)
        ),
    }
)
@websocket_api.async_response
async def _ws_resync_track_map_snapshot(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> None:
    """Return a full state snapshot after a client detects a sequence gap."""
    store = _resolve_track_map_store(hass, msg.get("entry_id"))
    if store is None:
        connection.send_error(
            msg["id"],
            TRACK_MAP_WS_ERROR_NOT_LOADED,
            "Track map data is not loaded yet; retry the subscription",
        )
        return
    hub = _TRACK_MAP_HUBS.get(store)
    if hub is None:
        snapshot = store.snapshot()
        payload = (
            _v2_snapshot_payload(
                store,
                _v2_map_snapshot(
                    store,
                    snapshot,
                    next(_ANNOTATION_GENERATIONS),
                    marshal_flags=msg.get("marshal_flags", False),
                ),
                sequence=0,
                geometry_revision=int(snapshot.get("track") is not None),
            )
            if msg.get("protocol_version", TRACK_MAP_PROTOCOL_V1)
            == TRACK_MAP_PROTOCOL_V2
            else _v1_payload(store, snapshot)
        )
    else:
        payload = hub.full_payload(
            msg.get("protocol_version", TRACK_MAP_PROTOCOL_V1),
            marshal_flags=msg.get("marshal_flags", False),
        )
    connection.send_result(
        msg["id"],
        payload,
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): TRACK_MAP_WS_SUBSCRIBE_TYPE,
        vol.Optional("marshal_flags"): bool,
        _ENTRY_ID_SCHEMA: str,
        _THROTTLE_MS_SCHEMA: vol.All(vol.Coerce(int), vol.Range(min=0, max=5000)),
        _PROTOCOL_VERSION_SCHEMA: vol.In(
            (TRACK_MAP_PROTOCOL_V1, TRACK_MAP_PROTOCOL_V2)
        ),
    }
)
@callback
def _ws_subscribe_track_map_snapshot(
    hass: HomeAssistant,
    connection: Any,
    msg: dict[str, Any],
) -> None:
    """Subscribe to shared track map snapshot or delta updates."""
    store = _resolve_track_map_store(hass, msg.get("entry_id"))
    if store is None:
        connection.send_error(
            msg["id"],
            TRACK_MAP_WS_ERROR_NOT_LOADED,
            "Track map data is not loaded yet; retry the subscription",
        )
        return

    subscription = _TrackMapSnapshotSubscription(
        hass,
        connection,
        msg["id"],
        _track_map_hub(hass, store),
        msg.get("protocol_version", TRACK_MAP_PROTOCOL_V1),
        msg["throttle_ms"] / 1000,
        marshal_flags=msg.get("marshal_flags", False),
    )
    connection.subscriptions[msg["id"]] = subscription.unsubscribe
    connection.send_result(msg["id"])
    subscription.async_send_initial()


def _track_map_payload(
    hass: HomeAssistant,
    entry_id: str | None = None,
) -> dict[str, Any]:
    store = _resolve_track_map_store(hass, entry_id)
    if store is None:
        return _not_loaded_payload(entry_id)
    snapshot = store.snapshot()
    return _v1_payload(store, snapshot)


def _not_loaded_payload(entry_id: str | None = None) -> dict[str, Any]:
    return {
        "entry_id": entry_id,
        "status": TRACK_MAP_API_STATUS_NOT_LOADED,
        "snapshot": None,
    }


def _resolve_track_map_store(
    hass: HomeAssistant,
    entry_id: str | None = None,
) -> TrackMapStore | None:
    if entry_id:
        runtime = runtime_from_hass(hass, entry_id)
        store = runtime.track_map_store if runtime is not None else None
        if isinstance(store, TrackMapStore) and not store._closed:
            return store
        root = hass.data.get(DOMAIN)
        legacy = root.get(entry_id) if isinstance(root, dict) else None
        legacy_store = (
            legacy.get("track_map_store") if isinstance(legacy, dict) else None
        )
        return (
            legacy_store
            if isinstance(legacy_store, TrackMapStore) and not legacy_store._closed
            else None
        )

    stores = [
        runtime.track_map_store
        for entry in hass.config_entries.async_entries(DOMAIN)
        if (runtime := runtime_from_hass(hass, entry.entry_id)) is not None
        and isinstance(runtime.track_map_store, TrackMapStore)
        and not runtime.track_map_store._closed
    ]
    if len(stores) == 1:
        return stores[0]
    if stores:
        return None
    root = hass.data.get(DOMAIN)
    legacy_stores = (
        [
            store
            for value in root.values()
            if isinstance(root, dict) and isinstance(value, dict)
            if isinstance((store := value.get("track_map_store")), TrackMapStore)
            and not store._closed
        ]
        if isinstance(root, dict)
        else []
    )
    return legacy_stores[0] if len(legacy_stores) == 1 else None


def _track_map_hub(
    hass: HomeAssistant,
    store: TrackMapStore,
) -> _TrackMapBroadcastHub:
    hub = _TRACK_MAP_HUBS.get(store)
    if hub is None or hub.closed:
        hub = _TrackMapBroadcastHub(hass, store)
        _TRACK_MAP_HUBS[store] = hub
    return hub


class _TrackMapBroadcastHub:
    """Build each store snapshot and delta once for all websocket clients."""

    def __init__(self, hass: HomeAssistant, store: TrackMapStore) -> None:
        self._hass = hass
        self._store = store
        self._runtime = runtime_from_hass(hass, store.entry_id)
        self._subscribers: set[_TrackMapSnapshotSubscription] = set()
        self._snapshot = store.snapshot()
        self._v2_geometry = store.geometry
        self._annotation_generation = next(_ANNOTATION_GENERATIONS)
        self._replay_identity = _annotation_mode(store, self._snapshot)
        self._session_start_date = (
            store.session.start_date if store.session is not None else None
        )
        self._v2_snapshot = _v2_map_snapshot(
            store, self._snapshot, self._annotation_generation, marshal_flags=False
        )
        self._sequence = 0
        # A flag-only update must not leave a gap for ordinary map subscribers.
        self._marshal_sequence = 0
        self._marshal_frame: dict[str, Any] | None = None
        self._unsub_marshal: Callable[[], None] | None = None
        self._geometry_revision = int(self._snapshot.get("track") is not None)
        self._unsub_store = store.add_listener(self._broadcast_update)
        self._unsubscribe_close = store.add_close_listener(self.async_close)
        self._demand_tasks: set[asyncio.Task] = set()
        self.closed = False

    def add(self, subscription: _TrackMapSnapshotSubscription) -> Callable[[], None]:
        """Add a client and return its shared-hub unsubscribe callback."""
        first_subscriber = not self._subscribers
        self._subscribers.add(subscription)
        if subscription._protocol_version != TRACK_MAP_PROTOCOL_V2:
            self._v2_geometry = None
        if first_subscriber:
            self._set_track_map_demand(active=True)
        if subscription.marshal_flags and self._unsub_marshal is None:
            self._unsub_marshal = self._store.add_marshal_listener(
                self._broadcast_marshal
            )
            self._marshal_frame = self._with_flags()

        @callback
        def _unsubscribe() -> None:
            if self.closed:
                return
            self._subscribers.discard(subscription)
            if subscription.marshal_flags and not any(
                s.marshal_flags for s in self._subscribers
            ):
                self._release_marshal()
            if self._subscribers or self.closed:
                return
            self.closed = True
            self._unsub_store()
            _TRACK_MAP_HUBS.pop(self._store, None)
            self._set_track_map_demand(active=False)
            self._release_close_listener()

        return _unsubscribe

    def _release_marshal(self) -> None:
        if self._unsub_marshal is not None:
            self._unsub_marshal()
            self._unsub_marshal = None
            self._marshal_frame = None

    def _with_flags(self) -> dict[str, Any]:
        frame = self._v2_snapshot.copy()
        _bind_marshal_flags(
            self._store, frame, self._annotation_generation, self._replay_identity[1]
        )
        return frame

    @callback
    def _broadcast_marshal(self) -> None:
        """Publish only to opted-in v2 clients, reusing geometry and driver data."""
        previous = self._marshal_frame
        if self.closed or previous is None:
            return
        current = self._with_flags()
        if current == previous:
            return
        self._marshal_frame = current
        self._marshal_sequence += 1
        delta = _v2_delta_payload(
            self._store,
            previous,
            current,
            self._marshal_sequence,
            self._geometry_revision,
        )
        for subscriber in tuple(self._subscribers):
            if subscriber.marshal_flags:
                subscriber.receive(None, delta)

    def _set_track_map_demand(self, *, active: bool, apply: bool = True) -> None:
        """Add or remove transient Track Map streams from the shared bus."""
        runtime = self._runtime
        live = runtime.live if runtime is not None else None
        bus = live.bus if live is not None else None
        update_streams = getattr(bus, "async_update_streams", None)
        if runtime is None or not callable(update_streams):
            return
        requested = set(runtime.capabilities.requested_streams)
        if active:
            requested.update(TRACK_MAP_STREAMS)
            for stream in TRACK_MAP_STREAMS:
                reasons = set(runtime.capabilities.stream_reasons.get(stream, ()))
                reasons.add("track_map_card")
                runtime.capabilities.stream_reasons[stream] = tuple(sorted(reasons))
        else:
            for stream in TRACK_MAP_STREAMS:
                reasons = set(runtime.capabilities.stream_reasons.get(stream, ()))
                reasons.discard("track_map_card")
                if reasons:
                    runtime.capabilities.stream_reasons[stream] = tuple(sorted(reasons))
                    continue
                runtime.capabilities.stream_reasons.pop(stream, None)
                requested.discard(stream)
        runtime.capabilities.requested_streams = frozenset(requested)
        if not apply:
            return

        async def _async_apply_demand() -> None:
            requested = set(runtime.capabilities.requested_streams)
            await update_streams(requested)
            if self._store._closed or requested != set(
                runtime.capabilities.requested_streams
            ):
                return
            availability = live.availability if live is not None else None
            should_run = bool(getattr(availability, "is_live", False))
            if requested and should_run:
                await bus.start()
            else:
                await bus.async_close()
            runtime.capabilities.active_streams = bus.active_streams
            legacy_capabilities = runtime.get("signalr_stream_capabilities")
            if isinstance(legacy_capabilities, dict):
                legacy_capabilities["requested_streams"] = frozenset(requested)
                legacy_capabilities["active_live_streams"] = bus.active_streams
                legacy_capabilities["stream_reasons"] = dict(
                    runtime.capabilities.stream_reasons
                )

        task = self._hass.async_create_task(_async_apply_demand())
        self._demand_tasks.add(task)
        task.add_done_callback(self._demand_done)

    def _demand_done(self, task: asyncio.Task) -> None:
        self._demand_tasks.discard(task)
        self._release_close_listener()

    def _release_close_listener(self) -> None:
        if self.closed and not self._demand_tasks:
            self._unsubscribe_close()

    async def async_close(self) -> None:
        """Release all clients and tasks before the store is discarded."""
        self.closed = True
        self._unsub_store()
        self._release_marshal()
        if _TRACK_MAP_HUBS.get(self._store) is self:
            _TRACK_MAP_HUBS.pop(self._store, None)
        self._snapshot = self._store.snapshot()
        self._v2_snapshot = _v2_map_snapshot(
            self._store,
            self._snapshot,
            next(_ANNOTATION_GENERATIONS),
            marshal_flags=False,
        )
        for subscriber in tuple(self._subscribers):
            payload = {
                **self.full_payload(
                    subscriber._protocol_version, marshal_flags=subscriber.marshal_flags
                ),
                "status": "closed",
                "retryable": True,
                "reason": "entry_unloaded",
            }
            with suppress(Exception):
                subscriber.terminate(payload)
        self._subscribers.clear()
        self._set_track_map_demand(active=False, apply=False)
        tasks = tuple(self._demand_tasks)
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        self._demand_tasks.clear()
        self._unsubscribe_close()

    def full_payload(
        self, protocol_version: int, *, marshal_flags: bool = False
    ) -> dict[str, Any]:
        """Return the latest full state for one protocol version."""
        if protocol_version == TRACK_MAP_PROTOCOL_V2:
            return _v2_snapshot_payload(
                self._store,
                (self._marshal_frame or self._with_flags())
                if marshal_flags
                else self._v2_snapshot,
                self._marshal_sequence if marshal_flags else self._sequence,
                self._geometry_revision,
            )
        return _v1_payload(self._store, self._snapshot)

    @callback
    def _broadcast_update(self) -> None:
        if self.closed:
            return
        previous = self._snapshot
        previous_v2 = self._v2_snapshot
        subscribers = tuple(self._subscribers)
        needs_v1 = any(
            subscriber._protocol_version != TRACK_MAP_PROTOCOL_V2
            for subscriber in subscribers
        )
        geometry = self._store.geometry
        if not needs_v1 and geometry is not None and geometry is self._v2_geometry:
            current = self._store._snapshot_with_geometry(previous["track"])
        else:
            current = self._store.snapshot()
        self._v2_geometry = None if needs_v1 else geometry
        replay_identity = _annotation_mode(self._store, current)
        start_date = (
            self._store.session.start_date if self._store.session is not None else None
        )
        self._sequence += 1
        if previous.get("track") != current.get("track"):
            self._geometry_revision += 1
        context_changed = (
            previous.get("session") != current.get("session")
            or previous.get("track") != current.get("track")
            or self._replay_identity != replay_identity
            or self._session_start_date != start_date
        )
        if context_changed:
            self._annotation_generation = next(_ANNOTATION_GENERATIONS)
        self._replay_identity = replay_identity
        self._session_start_date = start_date
        self._snapshot = current
        if context_changed:
            self._v2_snapshot = _v2_map_snapshot(
                self._store, current, self._annotation_generation, marshal_flags=False
            )
        else:
            self._v2_snapshot = {
                **current,
                "session": previous_v2["session"],
                "track": previous_v2["track"],
                "annotations": previous_v2["annotations"],
            }
        v1_payload = _v1_payload(self._store, current) if needs_v1 else None
        v2_payload = None
        flagged_payload = None
        if self._marshal_frame is not None:
            previous_flags = self._marshal_frame
            self._marshal_frame = self._with_flags()
            self._marshal_sequence += 1
            flagged_payload = _v2_delta_payload(
                self._store,
                previous_flags,
                self._marshal_frame,
                self._marshal_sequence,
                self._geometry_revision,
            )
        for subscriber in subscribers:
            if subscriber.marshal_flags:
                subscriber.receive(None, flagged_payload)
                continue
            if v2_payload is None:
                v2_payload = _v2_delta_payload(
                    self._store,
                    previous_v2,
                    self._v2_snapshot,
                    self._sequence,
                    self._geometry_revision,
                )
            subscriber.receive(v1_payload, v2_payload)


class _TrackMapSnapshotSubscription:
    """Per-client throttle around a shared track map broadcast hub."""

    def __init__(
        self,
        hass: HomeAssistant,
        connection: Any,
        msg_id: int,
        hub: _TrackMapBroadcastHub,
        protocol_version: int,
        throttle_seconds: float,
        *,
        marshal_flags: bool = False,
    ) -> None:
        self._hass = hass
        self._connection = connection
        self._msg_id = msg_id
        self._hub = hub
        self._protocol_version = protocol_version
        self.marshal_flags = protocol_version == TRACK_MAP_PROTOCOL_V2 and marshal_flags
        self._throttle_seconds = throttle_seconds
        self._last_sent = 0.0
        self._pending_handle: asyncio.TimerHandle | None = None
        self._pending_payload: dict[str, Any] | None = None
        self._closed = False
        self._unsub_hub = hub.add(self)

    @callback
    def async_send_initial(self) -> None:
        """Send a full initial state to the websocket connection."""
        self._send(
            self._hub.full_payload(
                self._protocol_version, marshal_flags=self.marshal_flags
            )
        )

    @callback
    def receive(
        self,
        v1_payload: dict[str, Any] | None,
        v2_payload: dict[str, Any],
    ) -> None:
        """Receive the already-built shared payload for this protocol."""
        if self._closed:
            return
        if self._protocol_version == TRACK_MAP_PROTOCOL_V2:
            self._pending_payload = _merge_v2_deltas(
                self._pending_payload,
                v2_payload,
            )
        else:
            self._pending_payload = v1_payload
        if self._pending_handle is not None:
            return
        if self._throttle_seconds <= 0:
            self._send_pending()
            return
        elapsed = self._hass.loop.time() - self._last_sent
        delay = max(0.0, self._throttle_seconds - elapsed)
        if delay == 0:
            self._send_pending()
            return
        self._pending_handle = self._hass.loop.call_later(delay, self._send_pending)

    @callback
    def _send_pending(self) -> None:
        self._pending_handle = None
        payload = self._pending_payload
        self._pending_payload = None
        if payload is not None:
            self._send(payload)

    @callback
    def _send(self, payload: dict[str, Any]) -> None:
        self._last_sent = self._hass.loop.time()
        self._connection.send_event(self._msg_id, payload)

    @callback
    def unsubscribe(self) -> None:
        """Unsubscribe from the hub and cancel pending sends."""
        if self._closed:
            return
        self._closed = True
        self._unsub_hub()
        if self._pending_handle is not None:
            self._pending_handle.cancel()
            self._pending_handle = None
        self._pending_payload = None

    def terminate(self, payload: dict[str, Any]) -> None:
        """Deliver a terminal full snapshot before removing the binding."""
        if self._closed:
            return
        try:
            self._send(payload)
        finally:
            self.unsubscribe()
            if self._connection.subscriptions.get(self._msg_id) == self.unsubscribe:
                self._connection.subscriptions.pop(self._msg_id, None)


def _v1_payload(store: TrackMapStore, snapshot: dict[str, Any]) -> dict[str, Any]:
    return {
        "entry_id": store.entry_id,
        "status": _snapshot_api_status(snapshot),
        "snapshot": snapshot,
    }


def _v2_snapshot_payload(
    store: TrackMapStore,
    snapshot: dict[str, Any],
    sequence: int,
    geometry_revision: int,
) -> dict[str, Any]:
    return {
        "protocol_version": TRACK_MAP_PROTOCOL_V2,
        "type": "snapshot",
        "entry_id": store.entry_id,
        "sequence": sequence,
        "geometry_revision": geometry_revision,
        "status": _snapshot_api_status(snapshot),
        "snapshot": {**snapshot, "track": deepcopy(snapshot.get("track"))},
    }


def _v2_delta_payload(
    store: TrackMapStore,
    previous: dict[str, Any],
    current: dict[str, Any],
    sequence: int,
    geometry_revision: int,
) -> dict[str, Any]:
    previous_drivers = {
        str(driver.get("racing_number")): driver
        for driver in previous.get("drivers", [])
        if isinstance(driver, dict) and driver.get("racing_number") is not None
    }
    current_drivers = {
        str(driver.get("racing_number")): driver
        for driver in current.get("drivers", [])
        if isinstance(driver, dict) and driver.get("racing_number") is not None
    }
    changes = {
        racing_number: driver
        for racing_number, driver in current_drivers.items()
        if previous_drivers.get(racing_number) != driver
    }
    removed = sorted(set(previous_drivers) - set(current_drivers))
    patch = {
        key: value
        for key, value in current.items()
        if key != "drivers" and previous.get(key) != value
    }
    if "track" in patch:
        patch["track"] = deepcopy(patch["track"])
    return {
        "protocol_version": TRACK_MAP_PROTOCOL_V2,
        "type": "delta",
        "entry_id": store.entry_id,
        "base_sequence": sequence - 1,
        "sequence": sequence,
        "geometry_revision": geometry_revision,
        "status": _snapshot_api_status(current),
        "changes": changes,
        "removed": removed,
        "patch": patch,
    }


def _merge_v2_deltas(
    pending: dict[str, Any] | None,
    incoming: dict[str, Any],
) -> dict[str, Any]:
    """Coalesce throttled deltas without losing their original base sequence."""
    if pending is None or pending.get("type") != "delta":
        return incoming
    changes = dict(pending.get("changes", {}))
    removed = set(pending.get("removed", []))
    for racing_number, driver in incoming.get("changes", {}).items():
        changes[racing_number] = driver
        removed.discard(racing_number)
    for racing_number in incoming.get("removed", []):
        changes.pop(racing_number, None)
        removed.add(racing_number)
    return {
        **incoming,
        "base_sequence": pending.get("base_sequence", incoming["base_sequence"]),
        "changes": changes,
        "removed": sorted(removed),
        "patch": {**pending.get("patch", {}), **incoming.get("patch", {})},
    }


def _snapshot_api_status(snapshot: dict[str, Any]) -> str:
    if snapshot["status"] == TRACK_MAP_STATUS_ACTIVE and snapshot.get("track") is None:
        return TRACK_MAP_API_STATUS_NO_GEOMETRY
    return snapshot["status"]
