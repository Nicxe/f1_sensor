import asyncio
from contextlib import suppress
import json
from pathlib import Path

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    CONF_ENTITY_NAME_LANGUAGE,
    CONF_ENTITY_NAME_MODE,
    CONF_OPERATION_MODE,
    DEFAULT_ENTITY_NAME_LANGUAGE,
    DEFAULT_OPERATION_MODE,
    DOMAIN,
    ENTITY_NAME_MODE_LEGACY,
    ENTITY_NAME_MODE_LOCALIZED,
    OPERATION_MODE_DEVELOPMENT,
)
from .runtime import runtime_from_hass
from .stream_state import StreamStateMixin, has_recent_stream_activity, replay_is_active

_TRANSLATIONS_DIR = Path(__file__).parent / "translations"
_ENTRY_NAME_SETTINGS: dict[str, tuple[str, str]] = {}
_TRANSLATION_NAME_CACHE: dict[str, dict[str, str]] = {}
_REPLAY_ONLY_ACTIVE_REASONS = frozenset({"replay", "replay-mode"})
_NO_SPOILER_LIVE_STATE_REASON = "no-spoiler"


def entry_runtime_registry(
    hass: HomeAssistant | None, entry_id: str | None
) -> dict[str, object]:
    """Return the typed config-entry runtime compatibility mapping."""
    if hass is None or not entry_id:
        return {}
    runtime = runtime_from_hass(hass, entry_id)
    if runtime is not None:
        return runtime.legacy
    # Isolated platform tests and pre-v3 compatibility callers can still provide
    # the former mapping before a typed config-entry runtime exists. Production
    # setup always resolves the typed branch above.
    root = hass.data.get(DOMAIN)
    legacy = root.get(entry_id) if isinstance(root, dict) else None
    return legacy if isinstance(legacy, dict) else {}


def _normalize_language(language: str | None) -> str:
    """Normalize a stored language code for translation lookup."""
    if not language:
        return DEFAULT_ENTITY_NAME_LANGUAGE
    normalized = str(language).strip().replace("_", "-").lower()
    return normalized or DEFAULT_ENTITY_NAME_LANGUAGE


def _translation_language_candidates(language: str | None) -> tuple[str, ...]:
    """Return translation file candidates in priority order."""
    normalized = _normalize_language(language)
    candidates: list[str] = []
    for candidate in (
        normalized,
        normalized.split("-", 1)[0],
        DEFAULT_ENTITY_NAME_LANGUAGE,
    ):
        if candidate and candidate not in candidates:
            candidates.append(candidate)
    return tuple(candidates)


def _read_translation_names(language: str) -> dict[str, str]:
    """Read entity display names from a bundled translation file."""
    try:
        path = _TRANSLATIONS_DIR / f"{_normalize_language(language)}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        result: dict[str, str] = {}
        for entities in data.get("entity", {}).values():
            for key, attrs in entities.items():
                if isinstance(attrs, dict) and (n := attrs.get("name")):
                    result[key] = n
        return result
    except Exception:
        return {}


def _prime_translation_names(languages: tuple[str, ...]) -> None:
    """Load translation files into memory outside the event loop."""
    for language in languages:
        normalized = _normalize_language(language)
        if normalized in _TRANSLATION_NAME_CACHE:
            continue
        _TRANSLATION_NAME_CACHE[normalized] = _read_translation_names(normalized)


async def async_prepare_translation_names(
    hass: HomeAssistant, entry_id: str | None = None
) -> None:
    """Preload translation files that may be needed during entity setup."""
    mode, language = _entry_name_settings(entry_id)
    languages = list(_translation_language_candidates(DEFAULT_ENTITY_NAME_LANGUAGE))
    if mode == ENTITY_NAME_MODE_LOCALIZED:
        for candidate in _translation_language_candidates(language):
            if candidate not in languages:
                languages.append(candidate)
    await hass.async_add_executor_job(_prime_translation_names, tuple(languages))


def register_entry_name_settings(entry_id: str, data: dict) -> None:
    """Register naming settings for a config entry."""
    mode = data.get(CONF_ENTITY_NAME_MODE, ENTITY_NAME_MODE_LEGACY)
    if mode not in (ENTITY_NAME_MODE_LEGACY, ENTITY_NAME_MODE_LOCALIZED):
        mode = ENTITY_NAME_MODE_LEGACY
    language = _normalize_language(data.get(CONF_ENTITY_NAME_LANGUAGE))
    _ENTRY_NAME_SETTINGS[entry_id] = (mode, language)
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        languages = list(_translation_language_candidates(DEFAULT_ENTITY_NAME_LANGUAGE))
        if mode == ENTITY_NAME_MODE_LOCALIZED:
            for candidate in _translation_language_candidates(language):
                if candidate not in languages:
                    languages.append(candidate)
        _prime_translation_names(tuple(languages))


def unregister_entry_name_settings(entry_id: str) -> None:
    """Remove naming settings for a config entry."""
    _ENTRY_NAME_SETTINGS.pop(entry_id, None)


def clear_entry_name_settings() -> None:
    """Clear cached entry naming settings for tests."""
    _ENTRY_NAME_SETTINGS.clear()
    _TRANSLATION_NAME_CACHE.clear()


def _entry_name_settings(entry_id: str | None) -> tuple[str, str]:
    """Return the naming mode and language for an entry."""
    if not entry_id:
        return ENTITY_NAME_MODE_LEGACY, DEFAULT_ENTITY_NAME_LANGUAGE
    return _ENTRY_NAME_SETTINGS.get(
        entry_id,
        (ENTITY_NAME_MODE_LEGACY, DEFAULT_ENTITY_NAME_LANGUAGE),
    )


def _translated_entity_name(translation_key: str, language: str) -> str | None:
    """Return the first matching translated entity name for a language."""
    for candidate in _translation_language_candidates(language):
        if name := _TRANSLATION_NAME_CACHE.get(candidate, {}).get(translation_key):
            return name
    return None


def _default_object_id_from_translation_key(translation_key: str | None) -> str | None:
    """Return the stable default object_id for a translation key."""
    if not translation_key:
        return None
    normalized = str(translation_key).strip().replace("-", "_").lower()
    return f"f1_{normalized}" if normalized else None


def default_object_id(key: str | None) -> str | None:
    """Build a stable default object_id for a standard entity key."""
    return _default_object_id_from_translation_key(key)


def set_default_entity_id(
    entity: Entity, platform: Platform, object_id: str | None
) -> None:
    """Set the stable default entity ID for a newly registered entity.

    Home Assistant 2026.2 and later treats ``suggested_object_id`` as a base
    name and may prefix it with the device name. Setting a domain-correct
    ``entity_id`` keeps the integration's established defaults for new registry
    entries. Existing registry entries are still resolved by unique ID and keep
    their current entity IDs.
    """
    if object_id:
        entity._attr_suggested_object_id = object_id
        entity.entity_id = f"{platform}.{object_id}"


def _entity_name_from_key(
    translation_key: str | None, *, entry_id: str | None = None
) -> str | None:
    """Return a display name for a translation key without any device prefix."""
    if not translation_key:
        return None
    mode, language = _entry_name_settings(entry_id)
    if mode == ENTITY_NAME_MODE_LOCALIZED:
        if name := _translated_entity_name(translation_key, language):
            return name
    elif name := _translated_entity_name(translation_key, DEFAULT_ENTITY_NAME_LANGUAGE):
        return name
    parts = translation_key.replace("_", " ").split()
    if not parts:
        return None
    return " ".join([parts[0].capitalize()] + parts[1:])


DEVICE_CATEGORIES: dict[str, str] = {
    "race": "Race",
    "championship": "Championship",
    "session": "Session",
    "drivers": "Drivers",
    "officials": "Officials",
    "system": "System",
}


def _safe_write_ha_state(entity: Entity) -> None:
    """Thread-safe request to write entity state."""
    hass = getattr(entity, "hass", None)
    if hass is None:
        return

    try:
        loop = hass.loop
    except Exception:
        return

    try:
        running = asyncio.get_running_loop()
    except RuntimeError:
        running = None

    # `async_schedule_update_ha_state` is a @callback (not a coroutine) and will
    # perform the write on the loop safely.
    if running is loop:
        with suppress(Exception):
            entity.async_schedule_update_ha_state(False)
        return

    with suppress(Exception):
        loop.call_soon_threadsafe(entity.async_schedule_update_ha_state, False)


def is_replay_only_stream_active(
    hass: HomeAssistant | None, entry_id: str | None
) -> bool:
    """Return True when replay-only entities should expose live data."""
    if hass is None or not entry_id:
        return False
    reg = entry_runtime_registry(hass, entry_id)
    live_state = reg.get("live_state")
    if live_state is None:
        return False
    is_live = bool(getattr(live_state, "is_live", False))
    operation_mode = reg.get(CONF_OPERATION_MODE, DEFAULT_OPERATION_MODE)
    if operation_mode == OPERATION_MODE_DEVELOPMENT:
        return is_live
    reason = getattr(live_state, "reason", None)
    return bool(is_live and reason in _REPLAY_ONLY_ACTIVE_REASONS)


def is_auth_gated_stream_active(
    hass: HomeAssistant | None, entry_id: str | None, stream: str | None
) -> bool:
    """Return True when an auth-gated live stream should expose live data."""
    if hass is None or not entry_id or not stream:
        return False

    reg = entry_runtime_registry(hass, entry_id)
    if (
        reg.get(CONF_OPERATION_MODE, DEFAULT_OPERATION_MODE)
        == OPERATION_MODE_DEVELOPMENT
    ):
        return False

    live_state = reg.get("live_state")
    if live_state is None or not bool(getattr(live_state, "is_live", False)):
        return False

    if getattr(live_state, "reason", None) in _REPLAY_ONLY_ACTIVE_REASONS:
        return False

    capabilities = reg.get("signalr_stream_capabilities")
    if not isinstance(capabilities, dict) or not bool(capabilities.get("auth_enabled")):
        return False

    auth_gated_streams = capabilities.get("auth_gated_live_streams")
    if not isinstance(auth_gated_streams, (set, frozenset, tuple, list)):
        return False

    return stream in auth_gated_streams


def is_no_spoiler_live_state(reason: str | None) -> bool:
    """Return True when live availability changed because No Spoiler Mode is active."""
    return reason == _NO_SPOILER_LIVE_STATE_REASON


class F1LiveObservationEntity:
    """Expose scheduled idle as a missing observation in Home Assistant."""

    @property
    def _scheduled_idle(self) -> bool:
        registry = entry_runtime_registry(self.hass, self._entry_id)
        tracker = registry.get("live_state")
        return getattr(tracker, "is_scheduled_idle", False) is True

    @property
    def _live_feed_health(self) -> bool | None:
        """Return transport health only when live timing is expected."""
        registry = entry_runtime_registry(self.hass, self._entry_id)
        tracker = registry.get("live_state")
        if (
            getattr(tracker, "is_live", False) is not True
            or registry.get(CONF_OPERATION_MODE) == OPERATION_MODE_DEVELOPMENT
            or getattr(tracker, "reason", None) in _REPLAY_ONLY_ACTIVE_REASONS
            or replay_is_active(registry)
        ):
            return None
        return has_recent_stream_activity(registry.get("live_bus"))

    @property
    def _live_feed_healthy(self) -> bool:
        return self._live_feed_health is True

    @property
    def available(self) -> bool:
        if (
            getattr(getattr(self, "coordinator", None), "last_update_success", True)
            is False
        ):
            return False
        return self._scheduled_idle or (
            self._live_feed_health is not False and super().available
        )

    @property
    def extra_state_attributes(self):
        if self._scheduled_idle:
            return {}
        return super().extra_state_attributes

    def _handle_observation_live_state(self, is_live: bool, reason: str | None) -> None:
        """Discard the last session's observation before the next window opens."""
        if self._scheduled_idle and (
            clear_state := getattr(self, "_clear_state", None)
        ):
            clear_state()
        self._safe_write_ha_state()

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        registry = entry_runtime_registry(self.hass, self._entry_id)
        tracker = registry.get("live_state")
        if tracker is None:
            return
        with suppress(AttributeError, RuntimeError):
            self.async_on_remove(
                tracker.add_listener(self._handle_observation_live_state)
            )
        with suppress(AttributeError, RuntimeError):
            self.async_on_remove(
                tracker.add_feed_health_listener(self._safe_write_ha_state)
            )


class F1BaseEntity(StreamStateMixin, CoordinatorEntity):
    """Common base entity for F1 sensors."""

    _device_category: str = "system"

    def __init__(self, coordinator, unique_id, entry_id, device_name):
        super().__init__(coordinator)
        self._attr_unique_id = unique_id
        self._entry_id = entry_id
        self._device_name = device_name
        self._stream_last_active: bool | None = None

    @property
    def available(self) -> bool:
        """Keep cold static entities unavailable until their first payload."""
        return super().available and (
            not getattr(self.coordinator, "requires_initial_data", False)
            or self.coordinator.data is not None
        )

    @property
    def name(self) -> str | None:
        """Return entity name from translations, without device prefix."""
        return _entity_name_from_key(
            getattr(self, "_attr_translation_key", None),
            entry_id=self._entry_id,
        )

    @property
    def suggested_object_id(self) -> str | None:
        """Preserve stable object IDs when name is overridden for display."""
        if hasattr(self, "_attr_suggested_object_id"):
            return self._attr_suggested_object_id
        if object_id := _default_object_id_from_translation_key(
            getattr(self, "_attr_translation_key", None)
        ):
            return object_id
        return super().suggested_object_id

    @property
    def device_info(self):
        label = DEVICE_CATEGORIES.get(self._device_category, "System")
        return {
            "identifiers": {(DOMAIN, f"{self._entry_id}_{self._device_category}")},
            "name": f"{self._device_name} - {label}",
            "manufacturer": "Nicxe",
            "model": f"F1 Sensor - {label}",
            "entry_type": DeviceEntryType.SERVICE,
        }

    def _safe_write_ha_state(self, *_args) -> None:
        """Thread-safe request to write entity state.

        Some upstream libraries (e.g. SignalR clients) invoke callbacks from worker
        threads. Calling `async_write_ha_state` directly from those threads is not
        safe. This helper always schedules the write on Home Assistant's event loop.
        """
        _safe_write_ha_state(self)


class F1AuxEntity(Entity):
    """Helper base for entities that do not use a coordinator but share device info."""

    _device_category: str = "system"

    def __init__(self, unique_id: str, entry_id: str, device_name: str):
        super().__init__()
        self._attr_unique_id = unique_id
        self._entry_id = entry_id
        self._device_name = device_name
        self._stream_last_active: bool | None = None

    def _safe_write_ha_state(self, *_args) -> None:
        """Thread-safe request to write entity state (see F1BaseEntity)."""
        _safe_write_ha_state(self)

    def _is_stream_active(self) -> bool:
        reg = entry_runtime_registry(self.hass, self._entry_id)
        live_state = reg.get("live_state")
        if live_state is not None and bool(getattr(live_state, "is_live", False)):
            return True
        replay_controller = reg.get("replay_controller")
        if replay_controller is not None:
            try:
                from .replay_mode import ReplayState

                return replay_controller.state in (
                    ReplayState.PLAYING,
                    ReplayState.PAUSED,
                )
            except Exception:
                return False
        return False

    @property
    def name(self) -> str | None:
        """Return entity name from translations, without device prefix."""
        return _entity_name_from_key(
            getattr(self, "_attr_translation_key", None),
            entry_id=self._entry_id,
        )

    @property
    def suggested_object_id(self) -> str | None:
        """Preserve stable object IDs when name is overridden for display."""
        if hasattr(self, "_attr_suggested_object_id"):
            return self._attr_suggested_object_id
        if object_id := _default_object_id_from_translation_key(
            getattr(self, "_attr_translation_key", None)
        ):
            return object_id
        return super().suggested_object_id

    @property
    def device_info(self):
        label = DEVICE_CATEGORIES.get(self._device_category, "System")
        return {
            "identifiers": {(DOMAIN, f"{self._entry_id}_{self._device_category}")},
            "name": f"{self._device_name} - {label}",
            "manufacturer": "Nicxe",
            "model": f"F1 Sensor - {label}",
            "entry_type": DeviceEntryType.SERVICE,
        }
