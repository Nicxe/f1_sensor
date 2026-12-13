from __future__ import annotations

import asyncio
import base64
from collections.abc import Callable, Mapping
from contextlib import suppress
from datetime import UTC, datetime, timedelta, timezone
from html.parser import HTMLParser
import json
from json import JSONDecodeError
import logging
import re
import time
from typing import Any
from urllib.parse import urlencode, urljoin, urlparse
import zlib

from aiohttp import ClientPayloadError, ClientResponseError
from homeassistant.const import __version__ as HA_VERSION
from homeassistant.helpers.storage import Store
from homeassistant.loader import async_get_integration
from homeassistant.util import dt as dt_util

from . import const
from .const import (
    CIRCUIT_IMAGE_CDN_BASE_URL,
    CIRCUIT_IMAGE_LEGACY_CDN_BASE_URL,
    CIRCUIT_MAP_LEGACY_CDN_PATH,
    CIRCUIT_OUTLINE_LEGACY_CDN_PATH,
    DOMAIN,
    F1_CIRCUIT_IMAGE_SLUGS,
    F1_CIRCUIT_TIME_ZONES,
    F1_COUNTRY_CODES,
    F1_LEGACY_CIRCUIT_MAP_NAMES,
    F1_LEGACY_CIRCUIT_OUTLINE_NAMES,
    FLAG_CDN_BASE_URL,
)

try:
    from tzfpy import get_tz as _tzfpy_get_tz
except ImportError:  # pragma: no cover - handled gracefully when dependency missing
    _tzfpy_get_tz = None

_LOGGER = logging.getLogger(__name__)

_ENTITY_NAME_ACRONYMS = {"f1": "F1", "fia": "FIA"}
CARDATA_MAX_LINE_BYTES = 256 * 1024
CARDATA_MAX_DECOMPRESSED_BYTES = 2 * 1024 * 1024
CARDATA_MAX_ENTRIES = 2048
POSITION_Z_MAX_LINE_BYTES = 512 * 1024
POSITION_Z_MAX_DECOMPRESSED_BYTES = 4 * 1024 * 1024
FIA_ALLOWED_DOCUMENT_HOSTS = frozenset({"fia.com", "www.fia.com"})
PERSISTENT_CACHE_MAX_BYTES = 24 * 1024 * 1024
PERSISTENT_CACHE_MAX_ENTRIES = 512


def normalize_live_timing_auth_header(value: object) -> str:
    """Normalize a user-provided live timing Authorization value.

    The stored value is the Authorization header value itself, typically
    ``Bearer <JWT>``. Legacy inputs that include an ``Authorization:`` prefix are
    accepted and normalized to the header value only.
    """
    normalized = str(value or "").strip()
    if not normalized:
        return ""

    if match := re.match(
        r"^authorization\s*:\s*(?P<header>.+)$", normalized, flags=re.IGNORECASE
    ):
        normalized = match.group("header").strip()

    return normalized


def _record_jolpica_miss(hass, key: str) -> None:
    """Dev-only: count Jolpica network MISS calls for periodic summary logging."""
    if not const.ENABLE_DEVELOPMENT_MODE_UI:
        return
    try:
        root = hass.data.setdefault(DOMAIN, {})
        stats = root.setdefault("__jolpica_stats__", {})
        counts = stats.setdefault("counts", {})
        counts[key] = int(counts.get(key, 0)) + 1
    except Exception:
        # Never let stats break normal operation
        return


def parse_racecontrol(text: str):
    last = None
    for line in text.splitlines():
        if "{" not in line:
            continue
        _, json_part = line.split("{", 1)
        obj = None
        try:
            obj = json.loads("{" + json_part)
        except JSONDecodeError:
            obj = None
        if obj is None:
            continue
        msgs = obj.get("Messages")
        if isinstance(msgs, list) and msgs:
            last = msgs[-1]
        elif isinstance(msgs, dict) and msgs:
            numeric_keys = [k for k in msgs.keys() if str(k).isdigit()]
            if numeric_keys:
                key = max(numeric_keys, key=lambda x: int(x))
                last = msgs[key]
                if isinstance(last, dict):
                    last.setdefault("id", int(key))
    return last


def normalize_track_status(raw: dict | None) -> str | None:
    """Map various TrackStatus payloads to canonical states.

    Canonical states: CLEAR, YELLOW, VSC, SC, RED.
    """
    if not raw:
        return None
    message = (raw.get("Message") or raw.get("TrackStatus") or "").upper()
    status = str(raw.get("Status") or "").strip()

    aliases = {
        "ALLCLEAR": "CLEAR",
        "CLEAR": "CLEAR",
        "YELLOW": "YELLOW",
        "DOUBLE YELLOW": "YELLOW",
        "DOUBLEYELLOW": "YELLOW",
        "VSC": "VSC",
        "VSCDEPLOYED": "VSC",
        "VSC ENDING": "VSC",
        "VSCENDING": "VSC",
        "SAFETY CAR": "SC",
        "SAFETYCAR": "SC",
        "SC": "SC",
        "SC DEPLOYED": "SC",
        "SC ENDING": "SC",
        "RED": "RED",
        "RED FLAG": "RED",
        "REDFLAG": "RED",
    }

    numeric = {
        "1": "CLEAR",
        "2": "YELLOW",
        "4": "SC",  # Säkrast stöd för Safety Car
        "5": "RED",
        "6": "VSC",
        # Code "7" represents VSC ending phase; map to canonical VSC
        "7": "VSC",
        "8": "CLEAR",  # Fallback, observerad som CLEAR i praktiken
        # "3": okänd/kontextberoende – logga och validera mot Race Control
    }

    # Prefer explicit message aliases when present to avoid wrong numeric overrides
    for key, val in aliases.items():
        if key in message:
            return val
    if status in numeric:
        return numeric[status]
    if message in {"CLEAR", "YELLOW", "VSC", "SC", "RED"}:
        return message
    return None


_TZFPY_WARNED = False


def get_timezone(lat: Any, lon: Any) -> str | None:
    """Return an IANA timezone name for coordinates via optional tzfpy."""
    if lat is None or lon is None:
        return None

    try:
        lat_f = float(lat)
        lon_f = float(lon)
    except (TypeError, ValueError):
        return None

    if _tzfpy_get_tz is None:
        global _TZFPY_WARNED
        if not _TZFPY_WARNED:
            _LOGGER.debug(
                "Optional tzfpy dependency missing; coordinate timezone lookups disabled"
            )
            _TZFPY_WARNED = True
        return None

    try:
        tz = _tzfpy_get_tz(lon_f, lat_f)
    except Exception as err:  # pragma: no cover - defensive guard
        if _LOGGER.isEnabledFor(logging.DEBUG):
            _LOGGER.debug(
                "tzfpy lookup failed for lat=%s lon=%s: %s", lat, lon, err, exc_info=err
            )
        return None
    return tz


def get_circuit_timezone(circuit_id: str | None) -> str | None:
    """Return the known IANA timezone name for an F1 circuit."""
    if not circuit_id:
        return None
    return F1_CIRCUIT_TIME_ZONES.get(circuit_id)


def get_country_code(country_name: str | None) -> str | None:
    """Return ISO 3166-1 alpha-2 code for F1 circuit country name."""
    if not country_name:
        return None
    return F1_COUNTRY_CODES.get(country_name)


def get_country_flag_url(country_name: str | None) -> str | None:
    """Return flag CDN URL for F1 circuit country name."""
    code = get_country_code(country_name)
    if not code:
        return None
    return f"{FLAG_CDN_BASE_URL}/{code}.png"


def get_circuit_map_url(
    circuit_id: str | None, season: str | int | None = None
) -> str | None:
    """Return the preferred F1 circuit map URL for a circuit and season."""
    if not circuit_id:
        return None

    season_key = str(season) if season is not None else None
    if season_key:
        detailed_maps = F1_CIRCUIT_IMAGE_SLUGS.get(season_key, {})
        detailed_slug = detailed_maps.get(circuit_id)
        if detailed_slug:
            return (
                f"{CIRCUIT_IMAGE_CDN_BASE_URL}/{season_key}/track/"
                f"{season_key}track{detailed_slug}detailed.webp"
            )

    legacy_name = F1_LEGACY_CIRCUIT_MAP_NAMES.get(circuit_id)
    if not legacy_name:
        return None
    return f"{CIRCUIT_IMAGE_LEGACY_CDN_BASE_URL}/{CIRCUIT_MAP_LEGACY_CDN_PATH}/{legacy_name}_Circuit.webp"


def get_circuit_outline_url(
    circuit_id: str | None, season: str | int | None = None
) -> str | None:
    """Return the preferred F1 circuit outline URL for a circuit and season."""
    if not circuit_id:
        return None

    season_key = str(season) if season is not None else None
    if season_key:
        detailed_maps = F1_CIRCUIT_IMAGE_SLUGS.get(season_key, {})
        detailed_slug = detailed_maps.get(circuit_id)
        if detailed_slug:
            return (
                f"{CIRCUIT_IMAGE_CDN_BASE_URL}/{season_key}/track/"
                f"{season_key}track{detailed_slug}whiteoutline.webp"
            )

    legacy_name = F1_LEGACY_CIRCUIT_OUTLINE_NAMES.get(circuit_id)
    if not legacy_name:
        return None
    return f"{CIRCUIT_IMAGE_LEGACY_CDN_BASE_URL}/{CIRCUIT_OUTLINE_LEGACY_CDN_PATH}/{legacy_name}.webp"


def format_entity_name(
    base_name: str | None, key: str | None, *, include_base: bool = True
) -> str:
    """Return a readable default entity name from a sensor key."""
    base = str(base_name or "").strip()
    raw_key = str(key or "").strip().replace("-", "_").lower()
    words = [part for part in raw_key.replace("_", " ").split() if part]
    formatted_words: list[str] = []
    for word in words:
        acronym = _ENTITY_NAME_ACRONYMS.get(word)
        if acronym:
            formatted_words.append(acronym)
            continue
        formatted_words.append(word.capitalize())

    label = " ".join(formatted_words).strip()
    if include_base and base and label:
        return f"{base} {label}"
    if not include_base and label:
        return label
    return base or label


async def build_user_agent(hass) -> str:
    """Return UA like 'HomeAssistantF1Sensor/<integration> HomeAssistant/<core>'."""
    integration = await async_get_integration(hass, DOMAIN)
    return f"HomeAssistantF1Sensor/{integration.version} HomeAssistant/{HA_VERSION}"


def _make_cache_key(url: str, params: dict[str, Any] | None = None) -> str:
    if params:
        try:
            # Stable ordering of query params
            qp = urlencode(sorted([(str(k), str(v)) for k, v in params.items()]))
            return f"{url}?{qp}"
        except Exception:
            return url
    return url


async def fetch_json(
    hass,
    session,
    url: str,
    *,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    ttl_seconds: int = 30,
    cache: dict[str, tuple[float, Any]] | None = None,
    inflight: dict[str, asyncio.Future] | None = None,
    persist_map: dict[str, Any] | None = None,
    persist_save: Callable[[], None] | None = None,
    force_refresh: bool = False,
    validator: Callable[[Any], None] | None = None,
) -> Any:
    """Fetch JSON with TTL cache and in-flight request de-duplication.

    - Only intended for regular HTTP GETs (Jolpica/Ergast). Do not use for live WS.
    - Returns parsed JSON (dict/list).
    """
    key = _make_cache_key(url, params)
    now = time.monotonic()
    cache_map: dict[str, tuple[float, Any]] = cache if isinstance(cache, dict) else {}
    inflight_map: dict[str, asyncio.Future] = (
        inflight if isinstance(inflight, dict) else {}
    )
    persist_store: dict[str, Any] = persist_map if isinstance(persist_map, dict) else {}

    if force_refresh:
        cache_map.pop(key, None)
        if persist_store.pop(key, None) is not None and callable(persist_save):
            persist_save()

    # Cache hit
    try:
        exp, data = cache_map.get(key, (0.0, None))
        if exp and now < exp:
            try:
                if callable(validator):
                    validator(data)
            except Exception:
                cache_map.pop(key, None)
                persist_store.pop(key, None)
                if callable(persist_save):
                    persist_save()
            else:
                if _LOGGER.isEnabledFor(logging.DEBUG):
                    is_jolpica = "api.jolpi.ca" in str(url) or "/ergast/" in str(url)
                    if not is_jolpica:
                        _LOGGER.debug(
                            "HTTP cache HIT key=%s ttl_left=%.1fs", key, exp - now
                        )
                return data
    except Exception:
        _LOGGER.debug("Cache lookup failed for key=%s", key, exc_info=True)

    # In-flight dedup
    fut = inflight_map.get(key)
    if fut is not None and not fut.done():
        if _LOGGER.isEnabledFor(logging.DEBUG):
            _LOGGER.debug("HTTP request COALESCED key=%s (awaiting in-flight)", key)
        data = await asyncio.shield(fut)
        try:
            if callable(validator):
                validator(data)
        except Exception:
            cache_map.pop(key, None)
            persist_store.pop(key, None)
            if callable(persist_save):
                persist_save()
            raise
        return data

    # First requester: perform network call
    loop = hass.loop
    fut = loop.create_future()
    inflight_map[key] = fut
    try:
        if _LOGGER.isEnabledFor(logging.DEBUG) and not (
            "api.jolpi.ca" in str(url) or "/ergast/" in str(url)
        ):
            _LOGGER.debug("HTTP cache MISS key=%s -> fetching", key)
        if "api.jolpi.ca" in str(url) or "/ergast/" in str(url):
            _record_jolpica_miss(hass, key)
        parsed_url = urlparse(str(url))
        if parsed_url.hostname == "api.jolpi.ca":
            from .jolpica import JOLPICA_CLIENT_KEY

            client = (hass.data.get(DOMAIN) or {}).get(JOLPICA_CLIENT_KEY)
            if client is None:
                raise RuntimeError("Shared Jolpica client is not initialized")
            data = await client.async_get_json(url, params=params, timeout=30)
        else:
            async with asyncio.timeout(30):
                async with session.get(url, params=params, headers=headers) as resp:
                    resp.raise_for_status()
                    text = await resp.text()
            data = json.loads(text.lstrip("\ufeff"))
        if callable(validator):
            validator(data)
        # Update cache
        try:
            cache_map[key] = (time.monotonic() + max(1, int(ttl_seconds)), data)
        except Exception:
            _LOGGER.debug("Failed to update cache for key=%s", key, exc_info=True)
        # Persist simplified record (data only). Validation headers are optional future work.
        try:
            persist_store[key] = {
                "data": data,
                "saved_at": time.time(),
                "ttl_seconds": max(1, int(ttl_seconds)),
            }
            if callable(persist_save):
                # Save debounced by caller; we just request a save
                persist_save()
        except Exception:
            _LOGGER.debug("Failed to persist data for key=%s", key, exc_info=True)
        fut.set_result(data)
        return data
    except asyncio.CancelledError:
        fut.cancel()
        raise
    except Exception as err:
        if not fut.done():
            fut.set_exception(err)
            # Mark the exception as retrieved so a lone producer does not emit
            # "Future exception was never retrieved" when no request was coalesced.
            with suppress(Exception):
                fut.exception()
        raise
    finally:
        # Allow future consumers to see completed future for a short while,
        # then remove to avoid unbounded growth in inflight map.
        try:

            async def _cleanup_later():
                await asyncio.sleep(0)  # next loop tick
                if inflight_map.get(key) is fut:
                    inflight_map.pop(key, None)

            loop.create_task(_cleanup_later())
        except Exception:
            with suppress(Exception):
                inflight_map.pop(key, None)


async def fetch_text(
    hass,
    session,
    url: str,
    *,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    ttl_seconds: int = 30,
    cache: dict[str, tuple[float, Any]] | None = None,
    inflight: dict[str, asyncio.Future] | None = None,
    persist_map: dict[str, Any] | None = None,
    persist_save: Callable[[], None] | None = None,
    force_refresh: bool = False,
    max_bytes: int | None = None,
) -> str:
    """Fetch text, optionally bounding same-endpoint responses before decoding."""
    base_key = _make_cache_key(url, params)
    key = f"text::{base_key}"
    if max_bytes is not None:
        key = f"bounded:{max_bytes}:{key}"
    now = time.monotonic()
    cache_map: dict[str, tuple[float, Any]] = cache if isinstance(cache, dict) else {}
    inflight_map: dict[str, asyncio.Future] = (
        inflight if isinstance(inflight, dict) else {}
    )
    persist_store: dict[str, Any] = persist_map if isinstance(persist_map, dict) else {}

    if force_refresh:
        cache_map.pop(key, None)
        if persist_store.pop(key, None) is not None and callable(persist_save):
            persist_save()

    try:
        exp, data = cache_map.get(key, (0.0, None))
        if exp and now < exp and isinstance(data, str):
            if _LOGGER.isEnabledFor(logging.DEBUG):
                is_jolpica = "api.jolpi.ca" in str(url) or "/ergast/" in str(url)
                if not is_jolpica:
                    _LOGGER.debug(
                        "HTTP text cache HIT key=%s ttl_left=%.1fs", key, exp - now
                    )
            return data
    except Exception:
        _LOGGER.debug("Text cache lookup failed for key=%s", key, exc_info=True)

    fut = inflight_map.get(key)
    if fut is not None and not fut.done():
        if _LOGGER.isEnabledFor(logging.DEBUG):
            _LOGGER.debug("HTTP text request COALESCED key=%s", key)
        return await asyncio.shield(fut)

    loop = hass.loop
    fut = loop.create_future()
    inflight_map[key] = fut
    try:
        if _LOGGER.isEnabledFor(logging.DEBUG) and not (
            "api.jolpi.ca" in str(url) or "/ergast/" in str(url)
        ):
            _LOGGER.debug("HTTP text cache MISS key=%s -> fetching", key)
        if "api.jolpi.ca" in str(url) or "/ergast/" in str(url):
            _record_jolpica_miss(hass, key)
        parsed_url = urlparse(str(url))
        if parsed_url.hostname == "api.jolpi.ca":
            from .jolpica import JOLPICA_CLIENT_KEY

            client = (hass.data.get(DOMAIN) or {}).get(JOLPICA_CLIENT_KEY)
            if client is None:
                raise RuntimeError("Shared Jolpica client is not initialized")
            text = await client.async_get_text(url, params=params, timeout=30)
        elif max_bytes is not None:
            async with asyncio.timeout(15):
                async with session.get(
                    url, params=params, headers=headers, allow_redirects=False
                ) as resp:
                    resp.raise_for_status()
                    if resp.status != 200:
                        # raise_for_status accepts redirects. Keep Retry-After
                        # available to the caller without following Location.
                        raise ClientResponseError(
                            resp.request_info,
                            resp.history,
                            status=resp.status,
                            headers=resp.headers,
                            message="Unexpected archive response",
                        )
                    body = bytearray()
                    async for chunk in resp.content.iter_chunked(65536):
                        if len(body) + len(chunk) > max_bytes:
                            raise ClientPayloadError("Archive response too large")
                        body.extend(chunk)
            text = body.decode("utf-8-sig")
        else:
            async with asyncio.timeout(30):
                async with session.get(url, params=params, headers=headers) as resp:
                    resp.raise_for_status()
                    text = await resp.text()
        try:
            cache_map[key] = (time.monotonic() + max(1, int(ttl_seconds)), text)
        except Exception:
            _LOGGER.debug("Failed to update text cache for key=%s", key, exc_info=True)
        try:
            persist_store[key] = {
                "data": text,
                "saved_at": time.time(),
                "ttl_seconds": max(1, int(ttl_seconds)),
            }
            if callable(persist_save):
                persist_save()
        except Exception:
            _LOGGER.debug("Failed to persist text data for key=%s", key, exc_info=True)
        fut.set_result(text)
        return text
    except asyncio.CancelledError:
        fut.cancel()
        raise
    except Exception as err:
        if not fut.done():
            fut.set_exception(err)
            # Mark the exception as retrieved so a lone producer does not emit
            # "Future exception was never retrieved" when no request was coalesced.
            with suppress(Exception):
                fut.exception()
        raise
    finally:
        try:

            async def _cleanup_later():
                await asyncio.sleep(0)
                if inflight_map.get(key) is fut:
                    inflight_map.pop(key, None)

            loop.create_task(_cleanup_later())
        except Exception:
            with suppress(Exception):
                inflight_map.pop(key, None)


class PersistentCache:
    """Versioned persistent cache using HA Store, per config-entry."""

    def __init__(
        self,
        hass,
        entry_id: str,
        version: int = 1,
        *,
        max_bytes: int = PERSISTENT_CACHE_MAX_BYTES,
        max_entries: int = PERSISTENT_CACHE_MAX_ENTRIES,
        finish_writes: bool = False,
    ) -> None:
        self._hass = hass
        self._entry_id = entry_id
        self._store = Store(hass, version, f"{DOMAIN}_{entry_id}_http_cache_v1")
        self._data: dict[str, Any] = {}
        self._save_task: asyncio.Task | None = None
        self._finish_writes = finish_writes
        self._max_bytes = max(1, int(max_bytes))
        self._max_entries = max(1, int(max_entries))
        self._estimated_bytes = 0
        self._pruned_entries = 0
        self._last_prune_at: float | None = None

    async def _async_save(self) -> None:
        """Optionally finish active file writes before propagating cancellation."""
        if not self._finish_writes:
            await self._store.async_save(self._data)
            return
        # A cancelled coroutine cannot stop a file write already in the
        # executor. It could otherwise undo a later flush or removal.
        write = self._hass.async_create_background_task(
            self._store.async_save(self._data), "F1 Sensor save persistent cache"
        )
        try:
            await asyncio.shield(write)
        except asyncio.CancelledError:
            with suppress(Exception):
                await write
            raise

    async def load(self) -> dict[str, Any]:
        try:
            data = await self._store.async_load()
            if isinstance(data, dict):
                self._data = data
            else:
                self._data = {}
        except Exception:
            self._data = {}
        removed = await self._async_prune()
        if removed:
            with suppress(Exception):
                await self._async_save()
        return self._data

    def map(self) -> dict[str, Any]:
        return self._data

    def schedule_save(self, delay: float = 0.1) -> None:
        try:
            if self._save_task and not self._save_task.done():
                return

            async def _save_later():
                with suppress(Exception):
                    await asyncio.sleep(delay)
                    await self._async_prune()
                    await self._async_save()

            self._save_task = self._hass.loop.create_task(_save_later())
        except Exception:
            # Fallback to immediate save
            with suppress(Exception):
                self._save_task = self._hass.loop.create_task(self._async_save())

    async def async_close(self) -> None:
        """Flush pending cache writes before config-entry unload completes."""
        task = self._save_task
        if task is not None and not task.done():
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
        await self._async_prune()
        with suppress(Exception):
            await self._async_save()

    async def async_remove(self) -> None:
        """Remove this entry's persistent cache."""
        task = self._save_task
        if task is not None and not task.done():
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
        self._data.clear()
        await self._store.async_remove()

    def diagnostics(self) -> dict[str, int | float | None]:
        """Return bounded, non-sensitive cache health metrics."""
        return {
            "entries": len(self._data),
            "estimated_bytes": self._estimated_bytes,
            "max_entries": self._max_entries,
            "max_bytes": self._max_bytes,
            "pruned_entries": self._pruned_entries,
            "last_prune_at": self._last_prune_at,
        }

    async def _async_prune(self) -> int:
        snapshot = list(self._data.items())
        now = time.time()
        remove_keys, estimated_bytes = await self._hass.async_add_executor_job(
            self._plan_prune,
            snapshot,
            now,
            self._max_entries,
            self._max_bytes,
        )
        removed = 0
        for key in remove_keys:
            if key in self._data:
                self._data.pop(key, None)
                removed += 1
        self._estimated_bytes = estimated_bytes
        self._pruned_entries += removed
        self._last_prune_at = now
        return removed

    @staticmethod
    def _plan_prune(
        items: list[tuple[str, Any]],
        now: float,
        max_entries: int,
        max_bytes: int,
    ) -> tuple[list[str], int]:
        """Plan expiry and LRU pruning outside the event loop."""
        retained: list[tuple[str, Any, float, int]] = []
        remove_keys: list[str] = []
        for key, value in items:
            saved_at = 0.0
            ttl_seconds: float | None = None
            if isinstance(value, dict):
                with suppress(TypeError, ValueError):
                    saved_at = float(value.get("saved_at") or 0.0)
                with suppress(TypeError, ValueError):
                    ttl_seconds = float(value.get("ttl_seconds"))
            if (
                saved_at > 0
                and ttl_seconds is not None
                and ttl_seconds > 0
                and saved_at + ttl_seconds <= now
            ):
                remove_keys.append(key)
                continue
            try:
                encoded = json.dumps(
                    {key: value}, separators=(",", ":"), default=str
                ).encode()
                size = len(encoded)
            except Exception:
                size = len(str(key).encode()) + len(str(value).encode())
            retained.append((key, value, saved_at, size))

        retained.sort(key=lambda item: (item[2], item[0]))
        total_bytes = sum(item[3] for item in retained)
        while retained and (len(retained) > max_entries or total_bytes > max_bytes):
            key, _value, _saved_at, size = retained.pop(0)
            remove_keys.append(key)
            total_bytes -= size
        return remove_keys, max(0, total_bytes)


_PDF_ANCHOR_RE = re.compile(
    r"<a[^>]*href=(['\"])(?P<href>[^'\"]+?\.pdf)\1[^>]*>(?P<label>[\s\S]*?)</a>",
    re.IGNORECASE,
)
_PUBLISHED_ON_RE = re.compile(
    r"Published on (\d{2})\.(\d{2})\.(\d{2}) (\d{2}):(\d{2})(?:\s*(CET|CEST|UTC))?",
    re.IGNORECASE,
)
_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")
_TZ_OFFSETS = {
    "CET": 1,
    "CEST": 2,
    "UTC": 0,
}


def _normalize_text(text: str) -> str:
    return _WS_RE.sub(" ", (text or "").replace("\xa0", " ")).strip()


def _parse_race_datetime(
    date_str: str | None,
    time_str: str | None,
    *,
    default_time: str,
) -> datetime | None:
    if not date_str:
        return None
    time_val = time_str or default_time
    dt_text = f"{date_str}T{time_val}"
    dt_val = dt_util.parse_datetime(dt_text)
    if dt_val is None:
        try:
            dt_val = datetime.fromisoformat(dt_text.replace("Z", "+00:00"))
        except ValueError:
            return None
    if dt_val.tzinfo is None:
        dt_val = dt_val.replace(tzinfo=UTC)
    return dt_val.astimezone(UTC)


def get_next_race(
    races: list[dict] | None,
    *,
    now: datetime | None = None,
    grace: timedelta,
    default_time: str = "00:00:00Z",
    fallback_last: bool = False,
) -> tuple[datetime | None, dict | None]:
    """Return (datetime_utc, race_dict) for the next/current race.

    If fallback_last is True and no future/current race is found, return the last race.
    """
    if not isinstance(races, list) or not races:
        return None, None
    now_utc = now or dt_util.utcnow()
    for race in races:
        if not isinstance(race, dict):
            continue
        dt_val = _parse_race_datetime(
            race.get("date"),
            race.get("time"),
            default_time=default_time,
        )
        if dt_val is None:
            continue
        if dt_val + grace > now_utc:
            return dt_val, race
    if not fallback_last:
        return None, None
    for race in reversed(races):
        if not isinstance(race, dict):
            continue
        dt_val = _parse_race_datetime(
            race.get("date"),
            race.get("time"),
            default_time=default_time,
        )
        return dt_val, race
    return None, None


def parse_cardata_line(
    line: str, parse_utc: Callable[[Any], datetime | None]
) -> list[datetime]:
    """Decode a CarData.z.jsonStream line into UTC datetimes."""
    data = decode_raw_deflate_json_payload(
        line,
        max_line_bytes=CARDATA_MAX_LINE_BYTES,
        max_decompressed_bytes=CARDATA_MAX_DECOMPRESSED_BYTES,
    )
    if data is None:
        return []
    entries = data.get("Entries") if isinstance(data, Mapping) else None
    if not isinstance(entries, list):
        return []
    if len(entries) > CARDATA_MAX_ENTRIES:
        return []
    utcs: list[datetime] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        dt_val = parse_utc(entry.get("Utc"))
        if dt_val is not None:
            utcs.append(dt_val)
    return utcs


def parse_cardata_lines(
    lines: list[str], parse_utc: Callable[[Any], datetime | None]
) -> list[datetime]:
    """Decode multiple CarData.z.jsonStream lines into UTC datetimes."""
    utcs: list[datetime] = []
    for line in lines:
        utcs.extend(parse_cardata_line(line, parse_utc))
    return utcs


def _extract_jsonstream_encoded_payload(line: str) -> str | None:
    if not line or line.startswith("URL:"):
        return None
    encoded = line
    if '"' in line:
        try:
            _, rest = line.split('"', 1)
            encoded = rest.split('"', 1)[0]
        except ValueError:
            return None
    encoded = encoded.strip()
    return encoded or None


def decode_raw_deflate_json_payload(
    line: str,
    *,
    max_line_bytes: int,
    max_decompressed_bytes: int,
    wbits: int = -15,
) -> Mapping[str, Any] | None:
    """Decode a base64 raw-deflate jsonStream payload with strict size limits."""
    if len(line.encode("utf-8", errors="ignore")) > max_line_bytes:
        return None
    encoded = _extract_jsonstream_encoded_payload(line)
    if not encoded:
        return None
    try:
        raw = base64.b64decode(encoded, validate=True)
        decompressor = zlib.decompressobj(wbits=wbits)
        payload = decompressor.decompress(raw, max_decompressed_bytes + 1)
        if decompressor.unconsumed_tail or len(payload) > max_decompressed_bytes:
            return None
        tail = decompressor.flush()
        if len(payload) + len(tail) > max_decompressed_bytes:
            return None
        decoded = json.loads(payload + tail)
    except Exception:  # noqa: BLE001
        return None
    return decoded if isinstance(decoded, Mapping) else None


def _strip_html(text: str) -> str:
    return _WS_RE.sub(
        " ",
        _TAG_RE.sub(" ", text or ""),
    ).strip()


def _extract_published(text: str) -> tuple[str | None, str]:
    if not text:
        return None, text
    match = _PUBLISHED_ON_RE.search(text)
    if not match:
        return None, text
    day, month, year_short, hour, minute, zone = match.groups()
    try:
        year = int(year_short)
        year += 2000 if year < 50 else 1900
        dt = datetime(
            year,
            int(month),
            int(day),
            int(hour),
            int(minute),
        )
        zone = (zone or "UTC").upper()
        offset = _TZ_OFFSETS.get(zone, 0)
        tzinfo = timezone(timedelta(hours=offset))
        dt = dt.replace(tzinfo=tzinfo)
        iso = dt.astimezone(UTC).isoformat()
    except Exception:
        iso = None
    cleaned = text.replace(match.group(0), "").strip()
    cleaned = _WS_RE.sub(" ", cleaned.replace(zone or "", "")).strip()
    return iso, cleaned


def _get_attr(attrs: list[tuple[str, str | None]], name: str) -> str | None:
    for key, value in attrs:
        if key.lower() == name:
            return value
    return None


def _is_doc_container(tag: str, attrs: list[tuple[str, str | None]] | None) -> bool:
    if tag in {"li", "tr"}:
        return True
    if tag in {"div", "article", "section"}:
        class_attr = _get_attr(attrs or [], "class")
        if class_attr and "document" in class_attr.lower():
            return True
    return False


class _FiaDocumentHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._documents: list[dict[str, str]] = []
        self._container_stack: list[tuple[int, list[str]]] = []
        self._tag_stack: list[str] = []
        self._current_href: str | None = None
        self._current_text: list[str] = []
        self._current_container: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        self._tag_stack.append(tag)
        if _is_doc_container(tag, attrs):
            self._container_stack.append((len(self._tag_stack), []))
        if tag == "a":
            href = _get_attr(attrs, "href")
            if href and ".pdf" in href.lower():
                self._current_href = href
                self._current_text = []
                self._current_container = (
                    self._container_stack[-1][1] if self._container_stack else None
                )

    def handle_data(self, data: str) -> None:
        if not data:
            return
        for _, buffer in self._container_stack:
            buffer.append(data)
        if self._current_href is not None:
            self._current_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag == "a" and self._current_href is not None:
            anchor_text = "".join(self._current_text)
            container_text = (
                "".join(self._current_container) if self._current_container else ""
            )
            self._documents.append(
                {
                    "href": self._current_href,
                    "anchor_text": anchor_text,
                    "container_text": container_text,
                }
            )
            self._current_href = None
            self._current_text = []
            self._current_container = None
        if self._tag_stack:
            self._tag_stack.pop()
        while self._container_stack and self._container_stack[-1][0] > len(
            self._tag_stack
        ):
            self._container_stack.pop()

    def close(self) -> None:
        super().close()
        if self._current_href is not None:
            anchor_text = "".join(self._current_text)
            container_text = (
                "".join(self._current_container) if self._current_container else ""
            )
            self._documents.append(
                {
                    "href": self._current_href,
                    "anchor_text": anchor_text,
                    "container_text": container_text,
                }
            )
            self._current_href = None
            self._current_text = []
            self._current_container = None

    def documents(self) -> list[dict[str, str]]:
        return list(self._documents)


def _safe_fia_document_url(href: str) -> str | None:
    href = str(href or "").strip()
    if ".pdf" not in href.lower():
        return None
    absolute = urljoin("https://www.fia.com", href)
    parsed = urlparse(absolute)
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or host not in FIA_ALLOWED_DOCUMENT_HOSTS:
        return None
    if ".pdf" not in parsed.path.lower():
        return None
    return absolute


def _build_fia_documents(entries: list[tuple[str, str]]) -> list[dict[str, Any]]:
    docs: list[dict[str, Any]] = []
    for href, text in entries:
        absolute = _safe_fia_document_url(href)
        if absolute is None:
            continue
        normalized = _normalize_text(text)
        published, clean_text = _extract_published(normalized)
        doc = {
            "name": clean_text or absolute,
            "url": absolute,
            "published": published,
        }
        docs.append(doc)
    return docs


def _parse_fia_documents_html(html: str) -> list[dict[str, Any]]:
    parser = _FiaDocumentHTMLParser()
    try:
        parser.feed(html)
        parser.close()
    except Exception:
        return []
    entries: list[tuple[str, str]] = []
    for item in parser.documents():
        href = item.get("href") or ""
        anchor_text = item.get("anchor_text") or ""
        container_text = item.get("container_text") or ""
        text = anchor_text
        if container_text and ("Published on" in container_text or not text.strip()):
            text = container_text
        entries.append((href, text))
    return _build_fia_documents(entries)


def _parse_fia_documents_regex(html: str) -> list[dict[str, Any]]:
    entries: list[tuple[str, str]] = []
    for match in _PDF_ANCHOR_RE.finditer(html):
        href = match.group("href")
        label = match.group("label") or ""
        text = _strip_html(label)
        entries.append((href, text))
    return _build_fia_documents(entries)


def parse_fia_documents(html: str) -> list[dict[str, Any]]:
    """Extract FIA PDF links from HTML."""
    if not isinstance(html, str) or not html:
        return []
    docs = _parse_fia_documents_html(html)
    if docs:
        return docs
    return _parse_fia_documents_regex(html)
