from __future__ import annotations

from pathlib import Path
import sys
import types
from unittest.mock import Mock

import pytest

from custom_components.f1_sensor.tests.ha_helpers import MockConfigEntry

ROOT = Path(__file__).resolve().parents[3]
CUSTOM_COMPONENTS = ROOT / "custom_components"
BUNDLED_CARD_PATH = (
    CUSTOM_COMPONENTS / "f1_sensor" / "www" / "f1-sensor-live-data-card" / "register.js"
)
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Ensure our local custom_components package wins over any site-packages module.
if str(CUSTOM_COMPONENTS) not in sys.path:
    sys.path.insert(0, str(CUSTOM_COMPONENTS))
if "custom_components" not in sys.modules:
    namespace = types.ModuleType("custom_components")
    namespace.__path__ = [str(CUSTOM_COMPONENTS)]
    sys.modules["custom_components"] = namespace


@pytest.fixture
def schedule_reload(hass, monkeypatch) -> Mock:
    """Check the requested entry without starting an integration in a flow test."""
    reload_entry = Mock()
    monkeypatch.setattr(hass.config_entries, "async_schedule_reload", reload_entry)
    return reload_entry


@pytest.fixture(scope="session")
def bundled_card_path() -> Path:
    """Return the release card fixture used by frontend regression tests."""
    return BUNDLED_CARD_PATH


@pytest.fixture(scope="session", autouse=True)
def require_bundled_frontend_release_copy(bundled_card_path: Path) -> None:
    """Fail the suite when the card shipped by the integration is missing."""
    if not bundled_card_path.is_file():
        pytest.fail(f"Bundled frontend release copy is missing: {bundled_card_path}")


@pytest.fixture(autouse=True)
def clear_f1_entry_name_settings() -> None:
    from custom_components.f1_sensor.entity import clear_entry_name_settings

    clear_entry_name_settings()
    yield
    clear_entry_name_settings()


@pytest.fixture
async def cleanup_test_entity_components(hass) -> None:
    """Remove standalone entity components created by unit tests."""
    yield
    components = hass.data.pop("_f1_sensor_test_entity_components", [])
    for component in reversed(components):
        await component._async_reset()


@pytest.fixture
def replay_file(tmp_path: Path) -> str:
    path = tmp_path / "replay.txt"
    path.write_text("00:00:00.000{}", encoding="utf-8")
    return str(path)


@pytest.fixture
def mock_config_entry(hass, replay_file: str) -> MockConfigEntry:
    from custom_components.f1_sensor.const import (
        CONF_LIVE_DELAY_REFERENCE,
        CONF_OPERATION_MODE,
        CONF_RACE_WEEK_START_DAY,
        CONF_REPLAY_FILE,
        CONF_REPLAY_START_REFERENCE,
        DEFAULT_LIVE_DELAY_REFERENCE,
        DEFAULT_REPLAY_START_REFERENCE,
        DOMAIN,
        OPERATION_MODE_DEVELOPMENT,
        RACE_WEEK_START_MONDAY,
    )

    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "sensor_name": "F1",
            "enable_race_control": False,
            CONF_OPERATION_MODE: OPERATION_MODE_DEVELOPMENT,
            CONF_REPLAY_FILE: replay_file,
            CONF_RACE_WEEK_START_DAY: RACE_WEEK_START_MONDAY,
            CONF_LIVE_DELAY_REFERENCE: DEFAULT_LIVE_DELAY_REFERENCE,
            CONF_REPLAY_START_REFERENCE: DEFAULT_REPLAY_START_REFERENCE,
        },
    )
    entry.add_to_hass(hass)
    return entry
