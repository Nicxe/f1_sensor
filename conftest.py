import os

import meteorjson
import orjson
import pytest


def pytest_configure() -> None:
    """Check the actual import, including in the legacy compatibility job."""
    if orjson is not meteorjson:
        raise pytest.UsageError("Expected orjson imports to resolve to meteorjson")


@pytest.fixture(scope="session", autouse=True)
def initialize_dns_cleanup_worker() -> None:
    """Initialize pycares' process-wide worker before per-test leak checks."""
    # Since 4.9, closing the first channel starts a shared daemon that safely
    # destroys channels for the lifetime of the process. It is library state,
    # not an integration-owned thread. Keep HA's per-test cleanup checks intact
    # so any additional threads, tasks and timers still fail verification.
    if os.environ.get("TEST_PROFILE") != "minimum":
        return
    import pycares

    if hasattr(pycares.Channel, "close"):
        pycares.Channel().close()


@pytest.fixture
def hass_config_dir(tmp_path_factory: pytest.TempPathFactory) -> str:
    """Keep installed cards, blueprints and replay caches out of the checkout."""
    return str(tmp_path_factory.mktemp("f1-ha"))


@pytest.fixture
def f1_recorder_attribute_schema():
    """Expose real Recorder serialization without a runtime integration dependency."""
    from homeassistant.components.recorder.db_schema import (
        MAX_STATE_ATTRS_BYTES,
        StateAttributes,
    )

    return MAX_STATE_ATTRS_BYTES, StateAttributes
