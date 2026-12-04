from __future__ import annotations

from collections.abc import Callable
from typing import Any
from unittest.mock import Mock

import pytest

from custom_components.f1_sensor.const import DOMAIN
from custom_components.f1_sensor.favorite_driver import (
    FAVORITE_DRIVER_EVENT,
    FAVORITE_DRIVER_NONE,
    FavoriteDriverController,
    _position,
)
from custom_components.f1_sensor.live_window import LiveAvailabilityTracker
from custom_components.f1_sensor.select import F1FavoriteDriverSelect
from custom_components.f1_sensor.sensor import F1FavoriteDriverSensor


class _Coordinator:
    def __init__(self, data: dict[str, Any]) -> None:
        self.data = data
        self.available = True
        self._listeners: list[Callable[[], None]] = []

    def async_add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(listener)

        def remove() -> None:
            self._listeners.remove(listener)

        return remove

    def update(self, data: dict[str, Any]) -> None:
        self.data = data
        for listener in tuple(self._listeners):
            listener()


def _driver(
    *,
    position: int,
    in_pit: bool = False,
    retired: bool = False,
) -> dict[str, Any]:
    return {
        "drivers": {
            "1": {
                "identity": {
                    "racing_number": "1",
                    "tla": "VER",
                    "name": "Max Verstappen",
                    "team": "Red Bull Racing",
                    "team_color": "3671C6",
                },
                "timing": {
                    "position": position,
                    "gap_to_leader": "LEADER" if position == 1 else "+1.234",
                    "interval": "+1.234",
                    "in_pit": in_pit,
                    "retired": retired,
                },
                "tyres": {"compound": "MEDIUM", "stint_laps": 8, "new": False},
                "lap_history": {"grid_position": 2},
            }
        }
    }


@pytest.mark.asyncio
async def test_favorite_driver_selection_is_persisted_and_projected(hass) -> None:
    coordinator = _Coordinator(_driver(position=2))
    controller = FavoriteDriverController(hass, "entry-one", coordinator)
    await controller.async_load()
    controller.start()

    await controller.async_set_driver("ver")

    assert controller.selected_tla == "VER"
    assert controller.options == ["VER"]
    assert controller.snapshot == {
        "racing_number": "1",
        "tla": "VER",
        "name": "Max Verstappen",
        "team": "Red Bull Racing",
        "team_color": "#3671C6",
        "team_color_rgb": [54, 113, 198],
        "position": 2,
        "grid_position": 2,
        "gap_to_leader": "+1.234",
        "interval_to_position_ahead": "+1.234",
        "last_lap": None,
        "best_lap": None,
        "in_pit": False,
        "pit_out": False,
        "pit_stops": None,
        "retired": False,
        "stopped": False,
        "status_code": None,
        "compound": "MEDIUM",
        "stint_laps": 8,
        "new_tyres": False,
    }

    reloaded = FavoriteDriverController(hass, "entry-one", coordinator)
    await reloaded.async_load()
    assert reloaded.selected_tla == "VER"
    assert reloaded.snapshot["position"] == 2

    await controller.async_shutdown()


@pytest.mark.asyncio
async def test_favorite_driver_emits_position_pit_and_retirement_events(hass) -> None:
    coordinator = _Coordinator(_driver(position=3))
    controller = FavoriteDriverController(hass, "entry-events", coordinator)
    await controller.async_load()
    await controller.async_set_driver("VER")
    controller.start()
    events: list[dict[str, Any]] = []

    def capture_event(
        event_type: str, previous: dict[str, Any], current: dict[str, Any]
    ) -> None:
        events.append(
            {"event_type": event_type, "previous": previous, "current": current}
        )

    controller._fire = capture_event

    coordinator.update(_driver(position=2, in_pit=True))
    await hass.async_block_till_done()
    coordinator.update(_driver(position=4, in_pit=False))
    await hass.async_block_till_done()
    coordinator.update(_driver(position=4, retired=True))
    await hass.async_block_till_done()

    assert [event["event_type"] for event in events] == [
        "position_gained",
        "entered_pits",
        "position_lost",
        "exited_pits",
        "retired",
    ]
    assert events[0]["current"]["tla"] == "VER"
    await controller.async_shutdown()


@pytest.mark.asyncio
async def test_favorite_driver_sensor_and_select_project_controller_state(hass) -> None:
    coordinator = _Coordinator(_driver(position=1))
    controller = FavoriteDriverController(hass, "entry-entities", coordinator)
    await controller.async_load()
    await controller.async_set_driver("VER")
    sensor = F1FavoriteDriverSensor(
        controller, "entry-entities_favorite_driver", "entry-entities", "F1"
    )
    select = F1FavoriteDriverSelect(
        controller, "entry-entities_favorite_driver_select", "entry-entities", "F1"
    )

    assert sensor.available is True
    assert sensor.native_value == 1
    assert sensor.extra_state_attributes["team_color_rgb"] == [54, 113, 198]
    assert select.options == ["No driver", "VER"]
    assert select.current_option == "VER"

    await select.async_select_option("No driver")

    assert select.current_option == "No driver"
    assert sensor.available is True
    assert sensor.native_value is None


async def test_favorite_driver_known_idle_masks_old_position_and_preserves_selection(
    hass,
) -> None:
    tracker = LiveAvailabilityTracker()
    coordinator = _Coordinator(_driver(position=1))
    entry_id = "selected-driver-availability"
    hass.data[DOMAIN] = {
        entry_id: {
            "live_state": tracker,
            "live_bus": Mock(last_stream_activity_age=lambda: 0.0),
        }
    }
    controller = FavoriteDriverController(hass, entry_id, coordinator)
    await controller.async_set_driver("VER")
    sensor = F1FavoriteDriverSensor(controller, "favorite", entry_id, "F1")
    sensor.hass = hass
    tracker.set_state(False, "waiting-Practice 1", scheduled_idle=True)
    assert sensor.available
    assert sensor.native_value is None
    assert sensor.extra_state_attributes == {"selected": "VER"}
    tracker.set_state(True, "live-Practice 1")
    hass.data[DOMAIN][entry_id]["live_bus"].last_stream_activity_age = lambda: 95.0
    assert not sensor.available
    await controller.async_shutdown()


async def test_favorite_driver_exact_scalar_listener_and_bus_paths(hass) -> None:
    assert _position({"timing": {"position": {"Value": "3"}}}) == 3
    assert _position({"timing": {"position": "bad"}}) is None
    coordinator = _Coordinator("bad")  # type: ignore[arg-type]
    controller = FavoriteDriverController(hass, "entry-exact", coordinator)
    assert controller._drivers() == []
    calls = []
    remove = controller.add_listener(lambda: calls.append(True))
    controller._notify_listeners()
    assert calls == [True]
    remove()
    remove()
    await controller.async_set_driver("VER")
    await controller.async_set_driver(FAVORITE_DRIVER_NONE)
    assert controller.selected_tla is None

    events = []
    remove_event = hass.bus.async_listen(
        FAVORITE_DRIVER_EVENT, lambda event: events.append(event.data)
    )
    controller._fire(
        "position_gained",
        {"position": 2},
        {"position": 1, "tla": "VER"},
    )
    await hass.async_block_till_done()
    assert events[0]["event_type"] == "position_gained"
    remove_event()
