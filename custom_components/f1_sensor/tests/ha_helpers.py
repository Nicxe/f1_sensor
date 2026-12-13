"""Share helpers across the official and minimum Home Assistant test profiles."""

import os

if os.environ.get("TEST_PROFILE") == "minimum":
    from pytest_homeassistant_custom_component.common import (
        MockConfigEntry,
        async_fire_time_changed,
        mock_restore_cache,
    )
else:
    from pytest_homeassistant.common import (
        MockConfigEntry,
        async_fire_time_changed,
        mock_restore_cache,
    )

__all__ = ["MockConfigEntry", "async_fire_time_changed", "mock_restore_cache"]
