import assert from 'node:assert/strict';
import test from 'node:test';
import { watchShared, watchRaceControl, watchEntries, watchGroup, connectionDiagnostics } from '../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/connection.js';

const turn = () => new Promise(resolve => setImmediate(resolve));
const deferred = () => { let resolve, reject; const promise = new Promise((yes, no) => { resolve = yes; reject = no; }); return { promise, resolve, reject }; };
function harness(callWS = async () => ({ items: [] }), { admin = true } = {}) {
  const handlers = new Map(), connectionHandlers = new Map();
  const counts = { subscriptions: 0, unsubscribe: 0, requests: 0, services: 0 };
  const nativeSubscriptions = [], messages = [];
  const subscribe = (callback, type) => {
    counts.subscriptions++;
    if (!handlers.has(type)) handlers.set(type, new Set()); handlers.get(type).add(callback);
    return () => { counts.unsubscribe++; handlers.get(type).delete(callback); };
  };
  const connection = {
    addEventListener: (type, callback) => { if (!connectionHandlers.has(type)) connectionHandlers.set(type, new Set()); connectionHandlers.get(type).add(callback); },
    removeEventListener: (type, callback) => connectionHandlers.get(type)?.delete(callback),
    subscribeEvents: async (callback, type) => {
      nativeSubscriptions.push(type);
      if (!admin && type !== 'entity_registry_updated') throw { code: 'unauthorized', message: 'Unauthorized' };
      return subscribe(callback, type);
    },
    subscribeMessage: async (callback, message, options) => {
      assert.equal(message.type, 'f1_sensor/events/subscribe');
      assert.equal(message.protocol_version, 1);
      assert.equal(options.resubscribe, false);
      messages.push(message);
      return subscribe(callback, message.event_type);
    },
  };
  return { connection, counts, nativeSubscriptions, messages,
    hass: { connection, callWS: async message => { counts.requests++; return callWS(message); }, callService: () => { counts.services++; } },
    emit: (type, data) => { for (const callback of handlers.get(type) ?? []) callback({ event_type: type, data }); },
    close: type => { for (const callback of [...handlers.get(type) ?? []]) callback({ event_type: type, status: 'closed', data: {} }); },
    lifecycle: type => { for (const callback of connectionHandlers.get(type) ?? []) callback(); },
    active: () => [...handlers.values()].reduce((n, set) => n + set.size, 0),
  };
}

test('ten cards share one snapshot and two event subscriptions, with final cleanup and no service calls', async () => {
  const h = harness(), snapshots = [];
  const stops = Array.from({ length: 10 }, () => watchRaceControl(h.hass, 'sensor.rc', value => snapshots.push(value)));
  await turn();
  assert.equal(h.counts.requests, 1);
  assert.equal(h.counts.subscriptions, 2);
  stops.slice(0, 9).forEach(stop => stop());
  assert.equal(h.active(), 2);
  stops[9](); stops[9]();
  assert.equal(h.active(), 0);
  assert.deepEqual(connectionDiagnostics(h.connection), { resources: 0, consumers: 0, groups: 0 });
  assert.equal(h.counts.services, 0);
});

test('messages arriving before history resolves are merged, reset invalidates in-flight history', async () => {
  const history = deferred(), h = harness(() => history.promise);
  let latest;
  const stop = watchRaceControl(h.hass, 'sensor.rc', state => { latest = state; });
  await turn();
  const event = { utc: '2026-09-13T13:30:00Z', message: 'YELLOW FLAG', category: 'Flag' };
  h.emit('f1_sensor_race_control_event', { entity_id: 'sensor.other', log_item: event });
  assert.equal(latest.data, null);
  h.emit('f1_sensor_race_control_event', { entity_id: 'sensor.rc', log_item: event });
  assert.equal(latest.data.length, 1);
  h.emit('f1_sensor_race_control_log_reset_event', { entity_id: 'sensor.rc' });
  history.resolve({ items: [event] }); await turn();
  assert.deepEqual(latest.data, []);
  stop();
});

test('a late subscribe resolution after removal is immediately unsubscribed', async () => {
  const subscription = deferred(), h = harness(); let removed = 0;
  h.connection.subscribeMessage = () => subscription.promise;
  const stop = watchRaceControl(h.hass, 'sensor.rc', () => {});
  await turn(); stop(); subscription.resolve(() => { removed++; }); await turn();
  assert.equal(removed, 1);
  assert.equal(h.counts.requests, 0);
});

test('reconnect obtains new history and ignores responses from a prior connection generation', async () => {
  const first = deferred(); let call = 0, latest;
  const h = harness(() => ++call === 1 ? first.promise : { items: [{ message: 'New session', utc: '2026-09-13T14:00:00Z' }] });
  const stop = watchRaceControl(h.hass, 'sensor.rc', state => { latest = state; });
  await turn(); h.lifecycle('disconnected');
  assert.equal(latest.status, 'disconnected');
  assert.equal(h.active(), 0);
  h.lifecycle('ready'); await turn();
  first.resolve({ items: [{ message: 'Old session' }] }); await turn();
  assert.deepEqual(latest.data.map(item => item.message), ['New session']);
  assert.equal(h.active(), 2);
  assert.equal(h.counts.requests, 2);
  stop();
});

test('partial subscription failure cleans up and does not leave a retry after final removal', async () => {
  const h = harness(); const original = h.connection.subscribeMessage; let calls = 0, latest;
  h.connection.subscribeMessage = (callback, message, options) => ++calls === 2 ? Promise.reject(new Error('Denied')) : original(callback, message, options);
  const stop = watchRaceControl(h.hass, 'sensor.rc', state => { latest = state; });
  await turn();
  assert.equal(latest.status, 'error');
  assert.equal(h.active(), 0);
  stop();
  assert.equal(connectionDiagnostics(h.connection).resources, 0);
});

test('discovery is shared and refreshes after registry changes', async () => {
  let entries = [{ entry_id: 'one', entities: { driver_list: 'sensor.old' } }], latest;
  const h = harness(() => entries);
  const a = watchEntries(h.hass, state => { latest = state; }); const b = watchEntries(h.hass, () => {});
  await turn(); assert.equal(h.counts.requests, 1);
  entries = [{ entry_id: 'one', entities: { driver_list: 'sensor.renamed' } }];
  h.emit('entity_registry_updated', {}); await turn();
  assert.equal(latest.data[0].entities.driver_list, 'sensor.renamed');
  a(); b();
});

for (const admin of [false, true]) {
  test(`${admin ? 'admin' : 'non-admin'} users discover installations and receive complete Race Control history without custom bus subscriptions`, async () => {
    let entries = [{ entry_id: 'one', entities: {} }], discovery, raceControl;
    const first = { event_id: 'first', utc: '2026-10-20T13:00:00Z', message: 'YELLOW FLAG' };
    const second = { event_id: 'second', utc: '2026-10-20T13:00:01Z', message: 'GREEN FLAG' };
    let items = [first];
    const h = harness(message => message.type === 'f1_sensor/entities' ? entries : { items }, { admin });
    const stops = [
      watchEntries(h.hass, state => { discovery = state; }),
      watchRaceControl(h.hass, { entry_id: 'one', event_type: 'f1_sensor_race_control_data' }, state => { raceControl = state; }),
    ];
    try {
      await turn();
      assert.equal(discovery.status, 'ready');
      assert.equal(discovery.data[0].entry_id, 'one');
      assert.deepEqual(raceControl.data.map(item => item.event_id), ['first']);
      assert.deepEqual(h.nativeSubscriptions, ['entity_registry_updated']);
      assert.deepEqual(h.messages.map(({ event_type, entry_id, entity_id }) => ({ event_type, entry_id, entity_id })).sort((a, b) => a.event_type.localeCompare(b.event_type)), [
        { event_type: 'f1_sensor_data_configuration', entry_id: undefined, entity_id: undefined },
        { event_type: 'f1_sensor_race_control_data', entry_id: 'one', entity_id: undefined },
        { event_type: 'f1_sensor_race_control_log_reset_event', entry_id: 'one', entity_id: undefined },
      ]);
      entries = [{ entry_id: 'one', entities: { driver_list: 'sensor.renamed' } }];
      h.emit('f1_sensor_data_configuration', { entry_id: 'one' }); await turn();
      assert.equal(discovery.data[0].entities.driver_list, 'sensor.renamed');
      h.emit('f1_sensor_race_control_data', { entry_id: 'one', log_item: second });
      assert.deepEqual(raceControl.data.map(item => item.event_id), ['second', 'first']);
      h.emit('f1_sensor_race_control_log_reset_event', { entry_id: 'one' });
      assert.deepEqual(raceControl.data, []);
      items = [second];
      h.lifecycle('disconnected'); h.lifecycle('ready'); await turn();
      assert.equal(discovery.status, 'ready');
      assert.deepEqual(raceControl.data.map(item => item.event_id), ['second']);
      assert.equal(h.active(), 4);
    } finally { stops.forEach(stop => stop()); }
    assert.equal(h.active(), 0);
    assert.equal(h.counts.services, 0);
    assert.equal(connectionDiagnostics(h.connection).resources, 0);
  });
}

test('closing an entry releases Race Control listeners and keeps its snapshot until reconnect', async () => {
  const h = harness(), values = [];
  const stop = watchRaceControl(h.hass, { entry_id: 'one', event_type: 'f1_sensor_race_control_data' }, state => values.push(state));
  try {
    await turn();
    h.close('f1_sensor_race_control_data');
    assert.equal(values.at(-1).status, 'error');
    assert.equal(h.active(), 0);
    h.lifecycle('ready'); await turn();
    assert.equal(values.at(-1).status, 'ready');
    assert.equal(h.active(), 2);
  } finally { stop(); }
});

test('control groups isolate entry, dashboard, view and connection and never share integration commands', () => {
  const connection = {}, address = { entry: 'one', dashboard: 'racing', view: 'live', name: 'focus' };
  let peer, other;
  const first = watchGroup(connection, address, () => {});
  const second = watchGroup(connection, address, value => { peer = value; });
  const isolated = watchGroup(connection, { ...address, entry: 'two' }, value => { other = value; });
  first.publish({ driver: '16', selection: { mode: 'follow', source: 'replay' }, replay: 'stop', no_spoiler: false });
  assert.deepEqual(peer, { driver: '16', selection: { mode: 'follow', source: 'replay' } }); assert.deepEqual(other, {});
  first.publish({ selection: { mode: 'pinned', source: 'live', season: 2026, meeting_key: '', session_key: 'race' } });
  assert.deepEqual(peer.selection, { mode: 'follow', source: 'replay' });
  for (const change of [{ dashboard: 'elsewhere' }, { view: 'archive' }, { name: 'other' }]) {
    const group = watchGroup(connection, { ...address, ...change }, value => assert.deepEqual(value, {})); group.close();
  }
  const separate = watchGroup({}, address, value => assert.deepEqual(value, {})); separate.close();
  first.close(); second.close(); isolated.close();
  assert.equal(connectionDiagnostics(connection).groups, 0);
});

test('unsubscribed shared resource cannot publish stale results to a new consumer', async () => {
  const pending = deferred(), h = harness(); let latest;
  const stop = watchShared(h.hass, 'query', async scope => { await pending.promise; scope.emit('old'); }, () => {});
  await turn(); stop();
  const next = watchShared(h.hass, 'query', scope => scope.emit('new'), state => { latest = state; });
  await turn(); pending.resolve(); await turn();
  assert.equal(latest.data, 'new'); next();
});

test('analysis consumers share one pushed snapshot stream and discard an obsolete generation after reconnect', async () => {
  const { watchAnalysis } = await import('../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/connection.js');
  const h = harness(), handlers = []; let removed = 0, latest;
  h.connection.subscribeMessage = async (callback, message, options) => {
    assert.equal(message.type, 'f1_sensor/analysis/subscribe'); assert.equal(message.entry_id, 'one'); assert.equal(options.resubscribe, false);
    handlers.push(callback); return () => removed++;
  };
  const stops = Array.from({ length: 10 }, () => watchAnalysis(h.hass, 'one', state => { latest = state; }));
  await turn(); assert.equal(handlers.length, 1);
  handlers[0]({ protocol_version: 1, session_id: 'old' }); assert.equal(latest.data.session_id, 'old'); assert.ok(latest.received_at);
  h.lifecycle('disconnected'); h.lifecycle('ready'); await turn();
  handlers[1]({ protocol_version: 1, session_id: 'new' }); handlers[0]({ protocol_version: 1, session_id: 'old-late' });
  assert.equal(latest.data.session_id, 'new'); assert.equal(h.counts.requests, 0);
  stops.forEach(stop => stop()); assert.equal(removed, 2); assert.equal(h.counts.services, 0);
  assert.equal(connectionDiagnostics(h.connection).resources, 0);
});

test('late analysis subscription cleanup cannot stop backend replay or publish after removal', async () => {
  const { watchAnalysis } = await import('../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/connection.js');
  const h = harness(), pending = deferred(); let callback, removed = 0, latest;
  h.connection.subscribeMessage = fn => { callback = fn; return pending.promise; };
  const stop = watchAnalysis(h.hass, 'one', state => { latest = state; }); await turn(); stop();
  pending.resolve(() => removed++); await turn(); callback({ protocol_version: 1, session_id: 'late' });
  assert.equal(removed, 1); assert.equal(latest.data, null); assert.equal(h.counts.services, 0);
});

test('map consumers share a stream and resync merges buffered deltas without publishing an older snapshot', async () => {
  const { watchTrackMap } = await import('../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/connection.js');
  const pending = deferred(), subscribed = deferred(), h = harness(() => pending.promise); let receive, calls = 0, latest;
  h.connection.subscribeMessage = async callback => { receive = callback; calls++; subscribed.resolve(); return () => {}; };
  const stops = [watchTrackMap(h.hass, 'one', state => { latest = state; }), watchTrackMap(h.hass, 'one', () => {})];
  // The map decoder is loaded only when the first map subscription is requested.
  await subscribed.promise;
  assert.equal(calls, 1);
  const full = sequence => ({ protocol_version: 2, type: 'snapshot', entry_id: 'one', sequence, snapshot: { entry_id: 'one', drivers: [] } });
  const delta = (sequence, base_sequence) => ({ protocol_version: 2, type: 'delta', entry_id: 'one', sequence, base_sequence, patch: {}, changes: { 16: { racing_number: '16', x: sequence, y: 1 } }, removed: [] });
  receive(full(1)); receive(delta(4, 3)); await turn(); receive(delta(5, 4));
  assert.equal(h.counts.requests, 1); assert.equal(latest.data.sequence, 1);
  assert.equal(latest.status, 'refreshing');
  pending.resolve(full(3)); await turn();
  assert.equal(latest.data.sequence, 5); assert.equal(latest.data.snapshot.drivers[0].x, 5);
  stops.forEach(stop => stop()); assert.equal(h.counts.services, 0); assert.equal(connectionDiagnostics(h.connection).resources, 0);
});

test('automatic Race Control data uses its advertised entry channel without enabling public automation events', async () => {
  const h = harness(); let latest;
  const stop = watchRaceControl(h.hass, { entry_id: 'one', event_type: 'f1_sensor_race_control_data' }, state => { latest = state; });
  await turn();
  assert.equal(h.counts.requests, 1);
  assert.equal(h.counts.subscriptions, 2);
  const item = { utc: '2026-10-20T13:00:00Z', message: 'YELLOW FLAG', category: 'Flag' };
  h.emit('f1_sensor_race_control_event', { entry_id: 'one', log_item: item });
  h.emit('f1_sensor_race_control_data', { entry_id: 'other', log_item: item });
  assert.deepEqual(latest.data, []);
  h.emit('f1_sensor_race_control_data', { entry_id: 'one', log_item: item });
  assert.equal(latest.data.length, 1);
  h.emit('f1_sensor_race_control_log_reset_event', { entry_id: 'one' });
  assert.deepEqual(latest.data, []);
  stop();
  assert.equal(h.active(), 0);
});

test('event focus group shares only bounded versioned selection and clears independently', () => {
  const connection = {}, address = { entry: 'one', dashboard: 'racing', view: 'live', name: 'focus' };
  let peer, other;
  const first = watchGroup(connection, address, () => {});
  const second = watchGroup(connection, address, value => { peer = value; });
  const isolated = watchGroup(connection, { ...address, view: 'other' }, value => { other = value; });
  const event_focus = { version: 1, contextKey: 'safe-context', eventId: 'event' };
  first.publish({ event_focus, replay: 'seek' });
  assert.deepEqual(peer.event_focus, event_focus); assert.deepEqual(other, {}); assert.equal(peer.replay, undefined);
  first.publish({ event_focus: { ...event_focus, replay: 'seek' } }); assert.deepEqual(peer.event_focus, event_focus);
  first.publish({ event_focus: null }); assert.equal(peer.event_focus, null);
  first.close(); second.close(); isolated.close(); assert.equal(connectionDiagnostics(connection).groups, 0);
});

test('map flags follow the first and last interested card through resync and reconnection', async () => {
  const { watchTrackMap } = await import('../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/connection.js');
  const pending = deferred(), requests = [], streams = [], subscribed = deferred();
  const h = harness(query => { requests.push(query); return pending.promise; });
  h.connection.subscribeMessage = async (send, query, options) => {
    assert.equal(options.resubscribe, false);
    const stream = { send, query, active: true };
    streams.push(stream); subscribed.resolve();
    return () => { stream.active = false; };
  };
  const full = sequence => ({ type: 'snapshot', protocol_version: 2, entry_id: 'one', sequence, snapshot: { entry_id: 'one', drivers: [] } });
  const active = () => streams.filter(stream => stream.active).map(stream => stream.query);
  const base = { type: 'f1_sensor/track_map/subscribe', entry_id: 'one', protocol_version: 2, throttle_ms: 500 };
  let latest;
  const plain = watchTrackMap(h.hass, 'one', state => { latest = state; });
  await subscribed.promise; await turn();
  assert.deepEqual(active(), [base]);
  streams[0].send(full(10));
  const first = watchTrackMap(h.hass, 'one', () => {}, true);
  await turn();
  assert.deepEqual(active(), [{ ...base, marshal_flags: true }]);
  const second = watchTrackMap(h.hass, 'one', () => {}, true);
  first(); first(); await turn();
  assert.equal(streams.length, 2);
  streams[1].send(full(1));
  streams[0].send(full(20));
  assert.equal(latest.data.sequence, 1);
  streams[1].send({ type: 'delta', entry_id: 'one', sequence: 4, base_sequence: 3, protocol_version: 2 });
  await turn();
  assert.deepEqual(requests, [{ type: 'f1_sensor/track_map/resync', entry_id: 'one', protocol_version: 2, marshal_flags: true }]);
  second(); await turn();
  assert.deepEqual(active(), [base]);
  streams[2].send(full(2)); pending.resolve(full(3)); await turn();
  assert.equal(latest.data.sequence, 2);
  h.lifecycle('disconnected');
  const third = watchTrackMap(h.hass, 'one', () => {}, true);
  await turn();
  assert.deepEqual(active(), []);
  h.lifecycle('ready'); await turn();
  assert.deepEqual(active(), [{ ...base, marshal_flags: true }]);
  streams[3].send(full(0)); streams[2].send(full(30));
  assert.equal(latest.data.sequence, 0);
  plain(); third(); await turn();
  assert.deepEqual(active(), []);
  assert.equal(streams.length, 4);
  assert.equal(connectionDiagnostics(h.connection).resources, 0);
});

test('a late map subscription is released after the requested layers change', async () => {
  const { watchTrackMap } = await import('../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/connection.js');
  const h = harness(), pending = deferred(), started = deferred(), callbacks = [];
  let latest, closed = 0;
  h.connection.subscribeMessage = (send, query) => {
    callbacks.push(send);
    if (query.marshal_flags) return Promise.resolve(() => closed++);
    started.resolve();
    return pending.promise;
  };
  const plain = watchTrackMap(h.hass, 'one', state => { latest = state; });
  await started.promise;
  const flags = watchTrackMap(h.hass, 'one', () => {}, true);
  await turn();
  assert.equal(callbacks.length, 2);
  pending.resolve(() => closed++); await turn();
  assert.equal(closed, 1);
  const full = { type: 'snapshot', protocol_version: 2, entry_id: 'one', sequence: 1, snapshot: { entry_id: 'one', drivers: [] } };
  callbacks[0](full);
  assert.equal(latest.data, null);
  callbacks[1](full);
  assert.equal(latest.data.sequence, 1);
  plain(); flags();
  assert.equal(closed, 2);
});

test('a shared map only wakes interested cards for standalone marshal updates', async () => {
  const { watchTrackMap } = await import('../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/connection.js');
  const h = harness(), started = deferred(), plain = [], flagged = [];
  h.connection.subscribeMessage = async (send, query) => {
    h.messages.push(query); started.resolve(send);
    return () => h.counts.unsubscribe++;
  };
  const record = frames => state => { if (state.status === 'ready') frames.push(state.data); };
  const stopPlain = watchTrackMap(h.hass, 'one', record(plain));
  const stopFlags = watchTrackMap(h.hass, 'one', record(flagged), true);
  const send = await started.promise; await turn();
  const frame = { protocol_version: 2, entry_id: 'one', geometry_revision: 1 };
  const active = { status: 'active', sectors: [[13, 'YELLOW', 6800, 7380]] };
  const delta = (sequence, patch, changes = {}, removed = []) => send({ ...frame, type: 'delta', base_sequence: sequence - 1, sequence, patch, changes, removed });
  send({ ...frame, type: 'snapshot', sequence: 0, snapshot: { entry_id: 'one', source: 'replay', drivers: [], marshal_flags: active } });
  delta(1, { marshal_flags: null, source: 'live' });
  delta(2, { replay_state: 'paused' });
  delta(3, { marshal_flags: active, source: 'replay' });
  assert.deepEqual(plain.map(data => data.sequence), [0, 2]);
  assert.deepEqual(flagged.map(data => data.sequence), [0, 1, 2, 3]);
  const late = [], stopLate = watchTrackMap(h.hass, 'one', record(late));
  assert.equal(late[0].sequence, 3);
  assert.ok(!('marshal_flags' in late[0].snapshot));
  delta(4, { marshal_flags: null }, { 1: { racing_number: '1', x: 10 } });
  delta(5, { marshal_flags: active });
  delta(6, { marshal_flags: null }, {}, ['1']);
  assert.deepEqual(plain.map(data => data.sequence), [0, 2, 4, 6]);
  assert.deepEqual(late.map(data => data.sequence), [3, 4, 6]);
  assert.equal(plain[2].snapshot.drivers[0].x, 10);
  assert.deepEqual(plain[3].snapshot.drivers, []);
  assert.ok(plain.every(data => !('marshal_flags' in data.snapshot)));
  assert.equal(flagged[5].snapshot.marshal_flags, active);
  assert.equal(h.messages.length, 1);
  assert.equal(h.counts.requests, 0);
  stopLate(); stopPlain(); stopFlags();
  assert.equal(h.counts.unsubscribe, 1);
});
