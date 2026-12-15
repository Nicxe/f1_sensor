const version = new URL(import.meta.url).searchParams.get('v');
const { mergeEvents } = await import(`./data.js${version ? `?v=${encodeURIComponent(version)}` : ''}`);

const connections = new WeakMap();
const cancel = cleanup => { try { Promise.resolve(cleanup?.()).catch(() => {}); } catch { /* An obsolete connection can already be closed. */ } };

// One resource per connection/query, independent of how many cards consume it.
// Factories only subscribe/read. They never own backend replay or live windows.
export function watchShared(hass, key, factory, listener, expanded = false) {
  const connection = hass?.connection;
  if (!connection) throw new Error('Home Assistant connection is unavailable');
  let resources = connections.get(connection);
  if (!resources) { resources = new Map(); connections.set(connection, resources); }
  let resource = resources.get(key);
  if (!resource) {
    resource = { listeners: new Set(), expanded: 0, state: { status: 'loading', data: null, error: null }, generation: 0, cleanups: [], retry: null, attempt: 0 };
    resources.set(key, resource);
    resource.publish = (update, expandedOnly = false) => {
      resource.state = { ...resource.state, ...update };
      for (const consumer of resource.listeners) {
        if (!expandedOnly || consumer.expanded) consumer.listener(resource.state);
      }
    };
    resource.stop = () => {
      resource.generation++;
      clearTimeout(resource.retry); resource.retry = null;
      for (const cleanup of resource.cleanups.splice(0)) cancel(cleanup);
    };
    resource.start = () => {
      resource.stop();
      const generation = resource.generation;
      const previous = resource.state.status === 'ready' ? resource.state.data : null;
      const active = () => resource.generation === generation && resource.listeners.size > 0;
      resource.publish({ status: resource.state.data ? 'refreshing' : 'loading', error: null });
      const failed = error => {
        if (!active()) return;
        resource.stop();
        const retryGeneration = resource.generation;
        resource.publish({ status: 'error', error: error?.message ?? String(error) });
        const delay = Math.min(30_000, 1000 * 2 ** resource.attempt++);
        resource.retry = setTimeout(() => {
          if (resource.generation === retryGeneration && resource.listeners.size) resource.start();
        }, delay);
      };
      const scope = {
        active, previous, expanded: resource.expanded > 0,
        restart: () => { if (active()) resource.start(); },
        emit: (data, expandedOnly = false) => { if (active()) { resource.attempt = 0; resource.publish({ status: 'ready', data, error: null, received_at: new Date().toISOString() }, expandedOnly); } },
        refreshing: () => { if (active()) resource.publish({ status: 'refreshing', error: null }); },
        cleanup: fn => { if (active()) resource.cleanups.push(fn); else cancel(fn); },
        error: failed,
      };
      Promise.resolve().then(() => active() ? factory(scope) : undefined).catch(failed);
    };
    resource.onDisconnected = () => { resource.stop(); resource.publish({ status: 'disconnected' }); };
    resource.onReady = () => resource.start();
    connection.addEventListener?.('disconnected', resource.onDisconnected);
    connection.addEventListener?.('ready', resource.onReady);
  }
  const consumer = { listener, expanded };
  resource.listeners.add(consumer);
  // Keep the connection shared when only some cards need the optional data.
  if (expanded) resource.expanded++;
  listener(resource.state);
  if (resource.listeners.size === 1 || (expanded && resource.expanded === 1 && resource.state.status !== 'disconnected')) resource.start();
  let closed = false;
  return () => {
    if (closed) return; closed = true;
    resource.listeners.delete(consumer);
    if (expanded) resource.expanded--;
    if (resource.listeners.size) {
      if (expanded && !resource.expanded && resource.state.status !== 'disconnected') resource.start();
      return;
    }
    resource.stop();
    connection.removeEventListener?.('disconnected', resource.onDisconnected);
    connection.removeEventListener?.('ready', resource.onReady);
    resources.delete(key);
  };
}

// HA's generic event-bus API permits custom events only for administrators.
// This integration command exposes only the card's scoped, read-only events.
async function subscribeCardEvent(hass, callback, eventType, address = {}) {
  if (!hass.connection.subscribeMessage) throw new Error('Card event subscription is unavailable');
  return hass.connection.subscribeMessage(callback, { type: 'f1_sensor/events/subscribe', protocol_version: 1, event_type: eventType, ...address }, { resubscribe: false });
}

export function watchEntries(hass, callback) {
  return watchShared(hass, 'entities', async scope => {
    let request = 0;
    const load = async () => {
      const token = ++request;
      const entries = await hass.callWS({ type: 'f1_sensor/entities' });
      if (token !== request || !scope.active()) return;
      if (!Array.isArray(entries)) throw new Error('F1 Sensor entity discovery is unavailable');
      scope.emit(entries);
    };
    const refresh = event => {
      if (event?.status === 'closed') { scope.error(new Error('F1 Sensor entry was unloaded')); return; }
      // Discard overlapping responses, including updates without a registry mutation.
      load().catch(scope.error);
    };
    if (hass.connection.subscribeEvents) scope.cleanup(await hass.connection.subscribeEvents(refresh, 'entity_registry_updated'));
    scope.cleanup(await subscribeCardEvent(hass, refresh, 'f1_sensor_data_configuration'));
    if (scope.active()) await load();
  }, callback);
}

export function watchCardData(hass, entryId, key, callback) {
  return watchShared(hass, `card-data:${JSON.stringify([entryId, key])}`, async scope => {
    if (!entryId || !key || !hass.connection.subscribeMessage) throw new Error('Card data subscription is unavailable');
    let generation = null, revision = -1;
    const retired = new Set();
    const unsubscribe = await hass.connection.subscribeMessage(payload => {
      if (!scope.active() || payload?.entry_id !== entryId || payload?.dataset !== key) return;
      if (payload.protocol_version !== 1) { scope.error(new Error('Unsupported F1 card data protocol')); return; }
      if (payload.status === 'closed') { scope.error(new Error('F1 Sensor entry was unloaded')); return; }
      if (retired.has(payload.generation)) return;
      if (payload.generation !== generation) { if (generation !== null) retired.add(generation); generation = payload.generation; revision = -1; }
      if (!Number.isInteger(payload.revision) || payload.revision <= revision) return;
      revision = payload.revision;
      scope.emit(payload);
    }, { type: 'f1_sensor/data/subscribe', entry_id: entryId, protocol_version: 1, data_keys: [key] }, { resubscribe: false });
    scope.cleanup(unsubscribe);
  }, callback);
}

export function watchRaceControl(hass, address, callback) {
  const entryId = typeof address === 'object' ? address?.entry_id : null;
  const entityId = typeof address === 'string' ? address : null;
  const matches = data => entryId ? data?.entry_id === entryId : data?.entity_id === entityId;
  const eventType = entryId && address.event_type === 'f1_sensor_race_control_data' ? 'f1_sensor_race_control_data' : 'f1_sensor_race_control_event';
  return watchShared(hass, `race-control:${entryId ? `entry:${entryId}` : entityId}:${eventType}`, async scope => {
    let items = [], reset = 0;
    const address = entryId ? { entry_id: entryId } : { entity_id: entityId };
    const unsubscribe = await subscribeCardEvent(hass, event => {
      if (!scope.active()) return;
      if (event?.status === 'closed') { scope.error(new Error('F1 Sensor entry was unloaded')); return; }
      const data = event?.data;
      // Events without an entity cannot safely be assigned to one of several
      // integration entries. A later snapshot will recover valid persisted data.
      if (!matches(data)) return;
      items = mergeEvents(items, [data.log_item ?? data.message]); scope.emit(items);
    }, eventType, address);
    scope.cleanup(unsubscribe);
    if (!scope.active()) return;
    const resetUnsubscribe = await subscribeCardEvent(hass, event => {
      if (event?.status === 'closed') { scope.error(new Error('F1 Sensor entry was unloaded')); return; }
      if (!scope.active() || !matches(event?.data)) return;
      reset++; items = []; scope.emit(items);
    }, 'f1_sensor_race_control_log_reset_event', address);
    scope.cleanup(resetUnsubscribe);
    if (!scope.active()) return;
    // Subscribe before requesting history so messages during the request are
    // merged. A reset during that request invalidates the old snapshot.
    const before = reset;
    const response = await hass.callWS({ type: 'f1_sensor/race_control_log/get', ...(entryId ? { entry_id: entryId } : { entity_id: entityId }) });
    if (!scope.active() || reset !== before) return;
    items = mergeEvents(response?.items, items); scope.emit(items);
  }, callback);
}

export function watchAnalysis(hass, entryId, callback) {
  return watchShared(hass, `analysis:${entryId}`, async scope => {
    if (!entryId || !hass.connection.subscribeMessage) throw new Error('Analysis subscription is unavailable');
    const unsubscribe = await hass.connection.subscribeMessage(payload => {
      if (!scope.active()) return;
      if (payload?.protocol_version !== 1) { scope.error(new Error('Unsupported F1 analysis protocol')); return; }
      scope.emit(payload);
    }, { type: 'f1_sensor/analysis/subscribe', entry_id: entryId, protocol_version: 1, throttle_ms: 500 }, { resubscribe: false });
    // The subscription sends its own initial snapshot. A parallel GET could
    // arrive later and overwrite a newer correction or a replay seek.
    scope.cleanup(unsubscribe);
  }, callback);
}

export function watchMinisectors(hass, { entryId, source, sessionKey }, callback) {
  const key = `minisectors:${JSON.stringify([entryId, source, sessionKey])}`;
  return watchShared(hass, key, async scope => {
    if (!entryId || !['live', 'replay'].includes(source) || !sessionKey || !hass.connection.subscribeMessage) throw new Error('Minisector subscription is unavailable');
    const { MinisectorState } = await import(`./minisector-data.js${version ? `?v=${encodeURIComponent(version)}` : ''}`);
    if (!scope.active()) return;
    const state = new MinisectorState(entryId, source, sessionKey);
    const unsubscribe = await hass.connection.subscribeMessage(message => {
      if (!scope.active()) return;
      const outcome = state.accept(message);
      if (outcome === 'resync') { scope.error(new Error('Minisector sequence could not be recovered')); return; }
      scope.emit(state.value());
    }, { type: 'f1_sensor/minisectors/subscribe', protocol_version: 1, entry_id: entryId, source, session_key: sessionKey }, { resubscribe: false });
    scope.cleanup(unsubscribe);
  }, callback);
}

export function watchTrackMap(hass, entryId, callback, marshalFlags = false) {
  const notify = state => {
    if (marshalFlags || state.data?.snapshot?.marshal_flags === undefined) return callback(state);
    const { marshal_flags: ignored, ...snapshot } = state.data.snapshot;
    callback({ ...state, data: { ...state.data, snapshot } });
  };
  return watchShared(hass, `track-map:${entryId}`, async scope => {
    if (!entryId || !hass.connection.subscribeMessage) throw new Error('Track map subscription is unavailable');
    const { TrackMapState } = await import(`./map-data.js${version ? `?v=${encodeURIComponent(version)}` : ''}`);
    if (!scope.active()) return;
    const state = new TrackMapState(entryId);
    const request = { entry_id: entryId, protocol_version: 2, ...(scope.expanded ? { marshal_flags: true } : {}) };
    let pending = false, queue = [], overflow = false, attempts = 0;
    const emit = message => {
      // The shared decoder must accept every sequence. Without positions, a
      // flag-only replay frame may also change the reported source.
      const flagsOnly = scope.expanded && message?.type === 'delta' && Object.hasOwn(message.patch, 'marshal_flags')
        && !message.removed.length && !Object.keys(message.changes).length
        && Object.keys(message.patch).every(key => key === 'marshal_flags' || (key === 'source' && !state.snapshot.drivers.length));
      scope.emit({ snapshot: state.snapshot, sequence: state.sequence, geometry_revision: state.geometryRevision }, flagsOnly);
    };
    const buffer = message => { queue.push(message); if (queue.length > 128) { queue = queue.slice(-128); overflow = true; } };
    const resync = async () => {
      if (pending || !scope.active()) return;
      pending = true; scope.refreshing();
      try {
        let again = true;
        while (again && scope.active()) {
          if (++attempts > 3) throw new Error('Track map sequence could not be recovered');
          const response = await hass.callWS({ type: 'f1_sensor/track_map/resync', ...request });
          if (!scope.active()) return;
          const outcome = state.accept(response);
          if (!['updated', 'ignored'].includes(outcome) || !state.snapshot) throw new Error('Track map resynchronization failed');
          const buffered = queue; queue = []; again = overflow; overflow = false;
          for (let index = 0; index < buffered.length; index++) {
            const result = state.accept(buffered[index]);
            if (result === 'closed') throw new Error('Track map entry was unloaded');
            if (result === 'resync') { queue = buffered.slice(index); again = true; break; }
          }
        }
        if (scope.active()) { attempts = 0; emit(); }
      } finally { pending = false; }
    };
    const unsubscribe = await hass.connection.subscribeMessage(message => {
      if (!scope.active() || message?.entry_id !== entryId) return;
      if (message.status === 'closed') { scope.error(new Error('Track map entry was unloaded')); return; }
      if (pending) { buffer(message); return; }
      const outcome = state.accept(message);
      if (outcome === 'updated') { attempts = 0; emit(message); }
      else if (outcome === 'resync') { buffer(message); resync().catch(scope.error); }
    }, { type: 'f1_sensor/track_map/subscribe', ...request, throttle_ms: 500 }, { resubscribe: false });
    scope.cleanup(unsubscribe);
  }, notify, marshalFlags);
}

const groups = new WeakMap();
export function watchGroup(connection, { entry, dashboard, view, name }, listener) {
  if (!entry || !dashboard || !view || !name?.trim()) throw new Error('A control group needs an entry, dashboard, view and name');
  let contexts = groups.get(connection);
  if (!contexts) { contexts = new Map(); groups.set(connection, contexts); }
  const key = JSON.stringify([entry, dashboard, view, name.trim()]);
  let group = contexts.get(key);
  if (!group) { group = { value: {}, listeners: new Set() }; contexts.set(key, group); }
  group.listeners.add(listener); listener({ ...group.value });
  let closed = false;
  return {
    publish: patch => {
      if (closed) return;
      // Only local display focus is allowed here; integration controls cannot
      // accidentally be routed through a group message.
      const allowed = Object.fromEntries(['driver', 'team'].filter(key => typeof patch?.[key] === 'string').map(key => [key, patch[key]]));
      const eventFocus = patch?.event_focus;
      if (eventFocus === null) allowed.event_focus = null;
      else if (eventFocus?.version === 1 && typeof eventFocus.contextKey === 'string'
        && eventFocus.contextKey.length > 0 && eventFocus.contextKey.length <= 2048
        && typeof eventFocus.eventId === 'string' && eventFocus.eventId.length > 0 && eventFocus.eventId.length <= 256
        && Object.keys(eventFocus).every(key => ['version', 'contextKey', 'eventId'].includes(key))) {
        allowed.event_focus = { version: 1, contextKey: eventFocus.contextKey, eventId: eventFocus.eventId };
      }
      const selection = patch?.selection;
      const validFollow = selection?.mode === 'follow' && ['auto', 'live', 'replay'].includes(selection.source)
        && Object.keys(selection).every(key => ['mode', 'source'].includes(key));
      const validPinned = selection?.mode === 'pinned' && ['live', 'archive', 'replay'].includes(selection.source)
        && Number.isInteger(selection.season) && selection.season >= 1950 && selection.season <= 9999
        && ['meeting_key', 'session_key'].every(key => typeof selection[key] === 'string' && selection[key].trim())
        && Object.keys(selection).every(key => ['mode', 'source', 'season', 'meeting_key', 'session_key'].includes(key));
      if (validFollow || validPinned) allowed.selection = structuredClone(selection);
      group.value = { ...group.value, ...allowed };
      for (const callback of group.listeners) callback({ ...group.value });
    },
    close: () => { if (closed) return; closed = true; group.listeners.delete(listener); if (!group.listeners.size) contexts.delete(key); },
  };
}

export function connectionDiagnostics(connection) {
  const resources = connections.get(connection);
  return { resources: resources?.size ?? 0, consumers: [...(resources?.values() ?? [])].reduce((sum, item) => sum + item.listeners.size, 0), groups: groups.get(connection)?.size ?? 0 };
}

const PIT_HISTORY = 'f1_sensor/history/pit_stops';

// The backend owns the cache deadline. Keep one timer per shared read, paused
// while the dashboard is hidden. A 30-day archive TTL exceeds one JS timeout.
function schedulePitRefresh(scope, seconds) {
  const page = globalThis.document;
  const due = Date.now() + seconds * 1000;
  let timer;
  const schedule = () => {
    clearTimeout(timer);
    if (!scope.active() || page?.hidden) return;
    const remaining = due - Date.now();
    if (remaining <= 0) { scope.restart(); return; }
    timer = setTimeout(schedule, Math.min(remaining, 2_147_483_647));
    timer.unref?.();
  };
  page?.addEventListener?.('visibilitychange', schedule);
  scope.cleanup(() => { clearTimeout(timer); page?.removeEventListener?.('visibilitychange', schedule); });
  schedule();
}

// Other history sources still require an explicit retry or a new HA connection.
export class HistoryResources {
  constructor(changed) { this.changed = changed; this.resources = new Map(); }
  key(query) { return JSON.stringify(query); }
  read(query) { return this.resources.get(this.key(query))?.state ?? { status: 'loading', data: null }; }
  sync(hass, queries) {
    if (this.connection !== hass?.connection) { this.close(); this.connection = hass?.connection; }
    const wanted = new Map(queries.map(query => [this.key(query), query]));
    for (const [key, resource] of this.resources) if (!wanted.has(key)) { resource.stop?.(); this.resources.delete(key); }
    if (!this.connection) return;
    for (const [key, query] of wanted) {
      if (this.resources.has(key)) continue;
      const resource = { state: { status: 'loading', data: null } }; this.resources.set(key, resource);
      resource.stop = watchShared(hass, `history:${key}`, async scope => {
        const pit = query.type === PIT_HISTORY;
        if (pit && globalThis.document?.hidden) { schedulePitRefresh(scope, 0); return; }
        let result;
        try { result = { payload: await hass.callWS(query) }; }
        catch (error) {
          // A comparison needs a fresh lineup and spoiler check. Never reuse
          // it on error, or keep an archive after HA rejected the request.
          const saved = scope.previous?.payload;
          const keep = pit && !query.comparison && error instanceof Error && !error.code
            && saved?.provider === 'dhl' && saved.year === query.year && saved.published_races > 0;
          result = keep
            ? { payload: { ...saved, status: 'stale', stale_races: saved.published_races, refresh_after: 15 * 60 } }
            : { failed: true };
        }
        scope.emit(result);
        if (!pit || !scope.active() || result.payload?.status === 'unsupported') return;
        const seconds = result.payload?.refresh_after;
        if (Number.isFinite(seconds) && seconds > 0) schedulePitRefresh(scope, Math.max(1, seconds));
        else if (result.failed || result.payload?.status === 'unavailable') schedulePitRefresh(scope, 15 * 60);
      }, state => { resource.state = state; this.changed(); });
    }
  }
  retry(queries, { recheck = false } = {}) {
    const shared = connections.get(this.connection);
    for (const query of queries) {
      const resource = shared?.get(`history:${this.key(query)}`);
      if (!resource || ['loading', 'refreshing', 'disconnected'].includes(resource.state.status)) continue;
      const payload = resource.state.data?.payload;
      const canRecheck = recheck && payload?.coverage?.source === 'jolpica_alpha' && Date.parse(payload.retry_at) <= Date.now();
      if (query.type === PIT_HISTORY || canRecheck || resource.state.data?.failed || resource.state.status === 'error') resource.start();
    }
  }
  close() { for (const resource of this.resources.values()) resource.stop?.(); this.resources.clear(); this.connection = null; }
}


const entityCommands = new WeakMap();
// Concurrent cards share a write lock only until HA resolves the service call.
// Explicit values make a later repeated request idempotent; never use toggle.
export async function callEntityService(hass, command, lockKey) {
  const connection = hass?.connection;
  if (!connection || connection.connected === false || typeof hass.callService !== 'function') return false;
  let active = entityCommands.get(connection);
  if (!active) { active = new Set(); entityCommands.set(connection, active); }
  const target = lockKey ?? command.data.entity_id;
  if (active.has(target)) return false;
  active.add(target);
  try {
    if (command.returnResponse === true) await hass.callService(command.domain, command.service, command.data, command.target, true, true);
    else await hass.callService(command.domain, command.service, command.data);
    return true;
  }
  finally { active.delete(target); if (!active.size) entityCommands.delete(connection); }
}
