import assert from 'node:assert/strict';
import test from 'node:test';
import { readFileSync } from 'node:fs';
import { normalizeConfig } from '../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/config.js';
import { archiveModel, archivePlan } from '../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/season-data.js';
import { HistoryResources, connectionDiagnostics } from '../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/connection.js';
import { fieldDefinition, moduleFields } from '../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/catalog.js';
import { makeDemo } from '../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/demo.js';
const module = (options = {}, extra = {}) => normalizeConfig({ modules: [{ type: 'archive', options: { year: 2024, ...options }, ...extra }] }).modules[0];
const demo = makeDemo('race'), read = demo.preview.history;
const turn = () => new Promise(resolve => setImmediate(resolve));
const deferred = () => { let resolve; const promise = new Promise(yes => { resolve = yes; }); return { promise, resolve }; };

test('season pit stops use one independent query, including with saved classification filters', () => {
  const options = { content: 'pit_stop_statistics', round: '2', session_key: 'demo:2024:2:race', selected: ['demo-driver-16'] };
  const config = module(options);
  const query = { type: 'f1_sensor/history/pit_stops', entry_id: 'one', year: 2024 };
  assert.deepEqual(archivePlan(config, 'one', read).requests, [query]);
  assert.deepEqual(archivePlan(module(options, { enabled: false }), 'one', read).requests, []);
  const selection = { mode: 'pinned', source: 'archive', season: 2023, meeting_key: 'meeting', session_key: 'session' };
  assert.deepEqual(archivePlan(module(options, { selection }), 'one', read).requests, [{ ...query, year: 2023 }]);
  for (const content of ['classification', 'lap_time', 'lap_position']) {
    assert.ok(!archivePlan(module({ content }), 'one', read).requests.some(item => item.type === query.type));
  }
  const model = archiveModel(config, 'one', read);
  assert.equal(model.rows.length, 2);
  assert.equal(model.rows[0].median, 2.515);
  assert.equal(model.rows[1].races, 2);
  assert.equal(fieldDefinition(config, 'median').source, 'history/pit_stops');
  assert.equal(fieldDefinition(config, 'median').unit, 's');
});

test('season pit stops never show another year, provider or missing publication as current', () => {
  const config = module({ content: 'pit_stop_statistics' });
  const model = (changes, status = 'ready') => archiveModel(config, 'one', query => ({
    status, data: { payload: { ...read(query).data.payload, ...changes } },
  }));
  for (const changes of [{ year: 2025 }, { provider: 'jolpica' }, { status: 'invalid' }]) {
    assert.equal(model(changes).error, true);
    assert.deepEqual(model(changes).rows, []);
  }
  for (const status of ['pending', 'unsupported', 'unavailable']) {
    assert.equal(model({ status }).statistics.status, status);
    assert.deepEqual(model({ status }).rows, []);
  }
  assert.equal(model({ status: 'stale', stale_races: 3 }).rows.length, 2);
  assert.deepEqual(model({}, 'disconnected').rows, []);
});

test('season requests are shared and explicit rechecks do not bypass the backend cache', async () => {
  const { requests } = archivePlan(module({ content: 'pit_stop_statistics' }), 'one', read);
  const calls = [], hass = { connection: {}, callWS: async query => {
    calls.push(query);
    return { ...read(query).data.payload, status: 'pending', teams: [] };
  } };
  const stores = [new HistoryResources(() => {}), new HistoryResources(() => {})];
  stores.forEach(store => store.sync(hass, requests));
  await turn();
  assert.equal(calls.length, 1);
  stores.forEach(store => store.retry(requests));
  await turn();
  assert.deepEqual(calls, [requests[0], requests[0]]);
  assert.ok(calls.every(query => !Object.hasOwn(query, 'force_refresh')));
  stores.forEach(store => store.close());
});

test('open pit views share one refresh at the backend deadline, without overlapping reads', async context => {
  context.mock.timers.enable({ apis: ['Date', 'setTimeout'] });
  const query = { type: 'f1_sensor/history/pit_stops', entry_id: 'one', year: 2026 };
  const pending = deferred(), calls = [];
  const hass = { connection: {}, async callWS(request) {
    calls.push(request);
    if (calls.length === 2) return pending.promise;
    return { provider: 'dhl', year: 2026, status: 'pending', refresh_after: 300 };
  } };
  const first = new HistoryResources(() => {}), second = new HistoryResources(() => {});
  first.sync(hass, [query]); second.sync(hass, [query]); await turn();
  first.close();
  context.mock.timers.tick(299_999); await turn(); assert.equal(calls.length, 1);
  context.mock.timers.tick(1); await turn(); assert.equal(second.read(query).status, 'refreshing');
  second.retry([query]); context.mock.timers.tick(900_000); await turn();
  assert.deepEqual(calls, [query, query]);
  pending.resolve({ provider: 'dhl', year: 2026, status: 'ready', refresh_after: 3600 }); await turn();
  assert.equal(second.read(query).data.payload.status, 'ready');
  context.mock.timers.tick(3_600_000); await turn(); assert.equal(calls.length, 3);
  second.sync(hass, []); context.mock.timers.tick(300_000); await turn();
  assert.equal(calls.length, 3);
  assert.deepEqual(connectionDiagnostics(hass.connection), { resources: 0, consumers: 0, groups: 0 });
});

test('pit comparisons recover from WebSocket errors and retire timers on changes and disconnects', async context => {
  context.mock.timers.enable({ apis: ['Date', 'setTimeout'] });
  const query = { type: 'f1_sensor/history/pit_stops', entry_id: 'one', year: 2026, comparison: true, round_count: 2 };
  const next = { ...query, round_count: 3 }, calls = [];
  const hass = { connection: new EventTarget(), async callWS(request) {
    calls.push(request);
    if (calls.length === 1) throw new Error('offline');
    return { provider: 'dhl', year: 2026, status: 'ready', refresh_after: 600 };
  } };
  const store = new HistoryResources(() => {});
  store.sync(hass, [query]); await turn(); assert.equal(store.read(query).data.failed, true);
  context.mock.timers.tick(899_999); await turn(); assert.equal(calls.length, 1);
  context.mock.timers.tick(1); await turn(); assert.equal(store.read(query).data.payload?.status, 'ready');
  store.sync(hass, [next]); await turn();
  context.mock.timers.tick(600_000); await turn();
  assert.deepEqual(calls, [query, query, next, next]);
  hass.connection.dispatchEvent(new Event('disconnected'));
  context.mock.timers.tick(600_000); await turn(); assert.equal(calls.length, 4);
  hass.connection.dispatchEvent(new Event('ready')); await turn(); assert.equal(calls.length, 5);
  store.close(); context.mock.timers.tick(600_000); await turn(); assert.equal(calls.length, 5);
});

test('a failed archive refresh keeps saved times only for a temporary transport error', async context => {
  context.mock.timers.enable({ apis: ['Date', 'setTimeout'] });
  const query = { type: 'f1_sensor/history/pit_stops', entry_id: 'one', year: 2026 };
  const saved = { provider: 'dhl', year: 2026, status: 'ready', refresh_after: 300, published_races: 5, teams: [{ team: 'McLaren', stops: 10 }] };
  let calls = 0;
  const hass = { connection: {}, async callWS() {
    if (++calls === 2) throw new Error('Temporary interruption');
    if (calls === 4) throw Object.assign(new Error('Entry removed'), { code: 'not_loaded' });
    return saved;
  } };
  const store = new HistoryResources(() => {});
  store.sync(hass, [query]); await turn();
  context.mock.timers.tick(300_000); await turn();
  assert.deepEqual(store.read(query).data.payload, { ...saved, status: 'stale', stale_races: 5, refresh_after: 900 });
  context.mock.timers.tick(900_000); await turn();
  assert.equal(store.read(query).data.payload.status, 'ready');
  context.mock.timers.tick(300_000); await turn();
  assert.deepEqual(store.read(query).data, { failed: true });
  store.close();
});

test('hidden dashboards defer overdue pit refreshes and leave other history untouched', async context => {
  context.mock.timers.enable({ apis: ['Date', 'setTimeout'] });
  const page = new EventTarget(), calls = [];
  globalThis.document = page;
  context.after(() => { delete globalThis.document; });
  const query = { type: 'f1_sensor/history/pit_stops', entry_id: 'one', year: 2024 };
  const catalog = { ...query, type: 'f1_sensor/history/catalog' };
  const hass = { connection: {}, async callWS(request) {
    calls.push(request);
    return { provider: 'dhl', year: 2024, status: 'ready', refresh_after: 30 * 86400 };
  } };
  const store = new HistoryResources(() => {});
  store.sync(hass, [query, catalog]); await turn();
  context.mock.timers.tick(29 * 86_400_000); await turn(); assert.deepEqual(calls, [query, catalog]);
  page.hidden = true; page.dispatchEvent(new Event('visibilitychange'));
  context.mock.timers.tick(2 * 86_400_000); await turn(); assert.equal(calls.length, 2);
  page.hidden = false; page.dispatchEvent(new Event('visibilitychange')); await turn();
  assert.deepEqual(calls, [query, catalog, query]);
  store.close();
});

test('GP best laps preserve classification order and depend on the published rank', () => {
  const raw = JSON.parse(readFileSync(new URL('../../custom_components/f1_sensor/tests/fixtures/jolpica_2026_australia_results.json', import.meta.url))).MRData.RaceTable.Races[0];
  const results = raw.Results.map(row => ({
    driver_id: row.Driver.driverId, driver_number: row.number, position: row.position,
    fastest_lap_time: row.FastestLap?.Time?.time, fastest_lap_number: row.FastestLap?.lap, fastest_lap_rank: row.FastestLap?.rank,
  }));
  const read = query => ({ status: 'ready', data: { payload: query.type.endsWith('/catalog')
    ? { year: 2026, meetings: [{ round: 1, sessions: [{ session_key: 'race', kind: 'race', date: raw.date }] }] }
    : { results } } });
  const config = module({ year: 2026, round: '1', session_key: 'race', profile: 'custom' }, { fields: ['result_position', 'driver', 'best_lap'] });
  const model = archiveModel(config, 'one', read);
  assert.equal(model.rows.length, 22);
  assert.deepEqual(model.rows.map(row => row.stableId), results.map(row => row.driver_id));
  assert.equal(model.rows.filter(row => row.best_lap != null).length, 20);
  const fastest = model.rows.find(row => row.fastest_lap_rank === 1);
  assert.equal(fastest.stableId, 'max_verstappen');
  assert.ok(Math.abs(fastest.best_lap - 82.091) < 0.000001);
  assert.equal(fastest.best_lap_number, 43);
  assert.equal(fieldDefinition(config, 'best_lap').path, 'results[].fastest_lap_time');
  assert.equal(fieldDefinition(config, 'best_lap').source, 'history/results');
  assert.equal(model.requests.length, 2);
  assert.ok(model.requests.every(query => !query.type.endsWith('/laps')));
  results[0].fastest_lap_time = '1:00.000';
  results[0].fastest_lap_rank = undefined;
  assert.equal(archiveModel(config, 'one', read).rows[0].fastest_lap_rank, null);
  results.forEach(row => { delete row.fastest_lap_time; delete row.fastest_lap_number; delete row.fastest_lap_rank; });
  const oldBackend = archiveModel(config, 'one', read);
  assert.equal(oldBackend.rows.length, 22);
  assert.ok(oldBackend.rows.every(row => row.best_lap === null));
});

test('shared-car classifications preserve each car while driver selection and lap joins use the driver identity', () => {
  const raw = JSON.parse(readFileSync(new URL('../../custom_components/f1_sensor/tests/fixtures/jolpica_1955_argentina_results.json', import.meta.url))).MRData.RaceTable.Races[0];
  const results = raw.Results.map(row => ({ driver_id: row.Driver.driverId, driver_number: Number(row.number), driver_name: row.Driver.givenName + ' ' + row.Driver.familyName, position: Number(row.position) }));
  const read = query => ({ status: 'ready', data: { payload: query.type.endsWith('/catalog')
    ? { year: 1955, meetings: [{ round: 1, sessions: [{ session_key: 'race', kind: 'race', date: raw.date }] }] }
    : { results } } });
  const model = archiveModel(module({ year: 1955, round: '1', session_key: 'race', rows: 100 }), 'one', read);
  assert.equal(model.rows.length, 35);
  assert.equal(new Set(model.rows.map(row => row.id)).size, 35);
  assert.ok(model.rows.filter(row => row.stableId === 'farina').every(row => row.sharedCar));
  assert.deepEqual(model.rows.filter(row => row.stableId === 'farina').map(row => [row.result_position, row.number]), [[2, '12'], [3, '10']]);
  const filtered = archiveModel(module({ year: 1955, round: '1', session_key: 'race', selected: ['farina'] }), 'one', read);
  assert.equal(filtered.rows.length, 2);
  assert.equal(model.allSeries.filter(row => row.id === 'farina').length, 1);
});

test('archive selection uses past supported sessions and never substitutes an explicitly missing selection', () => {
  const plan = archivePlan(module(), 'one', read, Date.parse('2024-02-13T14:00:00Z'));
  assert.equal(plan.meeting.round, 2); assert.equal(plan.session.kind, 'qualifying');
  assert.equal(plan.requests.length, 2); assert.ok(plan.requests.every(query => query.entry_id === 'one'));
  assert.equal(archivePlan(module({ round: '99' }), 'one', read).session, null);
  assert.equal(archivePlan(module({ round: '1', session_key: 'demo:2024:2:race' }), 'one', read).requests.length, 1);
  assert.equal(archivePlan(module({ round: '1', session_key: 'demo:2024:1:practice' }), 'one', read).unsupported, true);
  const chart = archivePlan(module({ content: 'lap_position' }), 'one', read, Date.parse('2024-02-13T14:00:00Z'));
  assert.equal(chart.meeting.round, 1); assert.equal(chart.session.kind, 'race'); assert.equal(chart.requests.length, 3);
  assert.equal(archivePlan(module(), 'one', read, Date.parse('2023-12-31T23:00:00Z')).requests.length, 1);
});

test('pinned archive identity resolves through catalogue keys without parsing display names', () => {
  const selection = { mode: 'pinned', source: 'archive', season: 2024, meeting_key: 'jolpica:2024:1', session_key: 'demo:2024:1:race' };
  const plan = archivePlan(module({}, { selection }), 'one', read);
  assert.equal(plan.year, 2024);
  assert.equal(plan.meeting.round, 1);
  assert.equal(plan.session.kind, 'race');
  assert.equal(plan.requests.length, 2);
  const missing = archivePlan(module({}, { selection: { ...selection, meeting_key: 'other' } }), 'one', read);
  assert.equal(missing.meeting, null);
  assert.equal(missing.session, null);
  assert.equal(missing.requests.length, 1);
});

test('Alpha practice and sprint qualifying require an explicit supported selection and exact response identity', () => {
  const practice = { session_key: 'fp2', kind: 'practice', coverage: { results: 'on_demand' } };
  const sprintQualifying = { session_key: 'sq', kind: 'sprint_qualifying', coverage: { results: 'on_demand' } };
  const race = { session_key: 'race', kind: 'race', start: '2024-02-14T09:00:00Z' };
  const meeting = { meeting_key: 'grand-prix', round: 1, sessions: [practice, sprintQualifying, race] };
  const readAlpha = (query, override = {}) => ({ status: 'ready', data: { payload: query.type.endsWith('/catalog')
    ? { year: 2024, meetings: [meeting] }
    : { year: 2024, round: 1, session_key: query.session_key, session_type: query.session_type,
      fetched_at: '2024-02-13T10:01:00Z', retry_at: '2024-02-14T10:01:00Z',
      coverage: { source: 'jolpica_alpha', results: 'available', stale: true },
      results: [
        { driver_id: 'jolpica_alpha:one', position: 1, fastest_lap_time: '1:20.567', q1: '1:21.234', laps: 12 },
        { driver_id: 'jolpica_alpha:two', position_text: 'NC', is_classified: false, q2: null, laps: 0 },
      ], ...override } } });
  assert.equal(archivePlan(module(), 'one', readAlpha, Date.parse('2024-02-15T10:00:00Z')).session.session_key, 'race');

  const pinned = { mode: 'pinned', source: 'archive', season: 2024, meeting_key: 'grand-prix', session_key: 'fp2' };
  const fp = archiveModel(module({}, { selection: pinned }), 'one', readAlpha);
  assert.equal(fp.resultQuery.session_key, 'fp2');
  assert.deepEqual(fp.fields, ['result_position', 'driver', 'best_lap', 'team', 'laps']);
  assert.equal(fp.resultCoverage.stale, true);
  assert.equal(fp.alphaFetchedAt, '2024-02-13T10:01:00Z');
  assert.equal(Math.round(fp.rows[0].best_lap * 1000), 80567);
  assert.deepEqual({ laps: fp.rows[1].laps, position: fp.rows[1].result_position, positionText: fp.rows[1].position_text, classified: fp.rows[1].is_classified }, { laps: 0, position: null, positionText: 'NC', classified: false });

  const selection = module({ round: '1', session_key: 'sq' });
  const sq = archiveModel(selection, 'one', readAlpha);
  assert.deepEqual(sq.fields, ['result_position', 'driver', 'q1_time', 'q2_time', 'q3_time', 'team']);
  const customFields = ['team', 'q2_time', 'driver'];
  const custom = module({ round: '1', session_key: 'sq' }, { fields: customFields });
  assert.deepEqual(archiveModel(custom, 'one', readAlpha).fields, customFields);
  assert.equal(Math.round(sq.rows[0].q1_time * 1000), 81234);
  assert.equal(sq.rows[0].q3_time, null);
  for (const override of [{ year: 2025 }, { round: 2 }, { session_key: 'fp2' }, { session_type: 'qualifying' }, { coverage: { provider: 'jolpica' } }]) {
    const wrong = archiveModel(selection, 'one', query => readAlpha(query, override));
    assert.equal(wrong.alphaIdentityConflict, true);
    assert.deepEqual(wrong.rows, []);
  }
  assert.equal(archivePlan(module({ round: '1', session_key: 'sq', content: 'lap_time' }), 'one', readAlpha).resultQuery, null);
  assert.equal(archivePlan(module({ round: '1', session_key: 'sq' }, { enabled: false }), 'one', readAlpha).resultQuery, null);
  sprintQualifying.coverage = {};
  assert.equal(archivePlan(selection, 'one', readAlpha).resultQuery, null);
});

test('Alpha history recheck is manual, shared and respects the backend retry timestamp', async () => {
  let attempts = 0, retryAt = '2099-12-11T00:00:00Z';
  const query = { type: 'f1_sensor/history/results', entry_id: 'one', year: 2024, round: 1, session_type: 'practice', session_key: 'fp2' };
  const hass = { connection: new EventTarget(), async callWS(request) {
    attempts++;
    assert.deepEqual(request, query);
    return { retry_at: retryAt, coverage: { source: 'jolpica_alpha', results: 'no_data' } };
  } };
  const stores = [new HistoryResources(() => {}), new HistoryResources(() => {})];
  stores.forEach(store => store.sync(hass, [query]));
  await turn();
  stores.forEach(store => store.retry([query], { recheck: true }));
  await turn();
  assert.equal(attempts, 1);
  retryAt = '2024-12-11T00:00:00Z';
  hass.connection.dispatchEvent(new Event('ready'));
  await turn();
  assert.equal(attempts, 2);
  stores.forEach(store => store.retry([query]));
  await turn();
  assert.equal(attempts, 2);
  stores.forEach(store => store.retry([query], { recheck: true }));
  await turn();
  assert.equal(attempts, 3);
  stores.forEach(store => store.close());
});

test('archive date-only selection waits for the circuit day and preserves manual choices', () => {
  const meeting = { meeting_key: 'dates', round: 1, circuit_timezone: 'America/Los_Angeles', sessions: [
    { session_key: 'qualifying', kind: 'qualifying', date: '2024-03-08', start: '2024-03-08T15:00:00Z' },
    { session_key: 'race', kind: 'race', date: '2024-03-09', start: null, start_precision: 'date' },
  ] };
  const read = query => ({ status: 'ready', data: { payload: query.type.endsWith('/catalog') ? { year: 2024, meetings: [meeting] } : {} } });
  const plan = (now, options = {}) => archivePlan(module(options), 'one', read, Date.parse(now));
  assert.equal(plan('2024-03-09T03:00:00Z').session.session_key, 'qualifying');
  assert.equal(plan('2024-03-10T07:59:59Z').session.session_key, 'qualifying');
  assert.equal(plan('2024-03-10T08:00:00Z').session.session_key, 'race');
  assert.equal(plan('2024-03-09T03:00:00Z', { round: '1', session_key: 'race' }).session.session_key, 'race');
  meeting.circuit_timezone = null;
  assert.equal(plan('2024-03-10T11:59:59Z').session.session_key, 'qualifying');
  assert.equal(plan('2024-03-10T12:00:00Z').session.session_key, 'race');
  meeting.sessions[1].cancelled = true;
  assert.equal(plan('2024-03-11T12:00:00Z').session.session_key, 'qualifying');
  assert.equal(plan('2024-03-11T12:00:00Z', { round: '1', session_key: 'race' }).session.session_key, 'race');
});

test('ambiguous same-day archive order requires selection, while corrected times resolve it', () => {
  const sessions = [
    { session_key: 'sprint', kind: 'sprint', date: '2024-03-09', start: null, start_precision: 'date' },
    { session_key: 'qualifying', kind: 'qualifying', date: '2024-03-09', start: '2024-03-09T15:00:00Z' },
  ];
  const read = () => ({ status: 'ready', data: { payload: { year: 2024, meetings: [{ round: 1, sessions }] } } });
  const now = Date.parse('2024-03-11T00:00:00Z');
  assert.equal(archivePlan(module(), 'one', read, now).session, null);
  assert.equal(archivePlan(module({ round: '1', session_key: 'sprint' }), 'one', read, now).session.session_key, 'sprint');
  sessions[0] = { ...sessions[0], start: '2024-03-09T17:00:00Z', start_precision: 'datetime' };
  assert.equal(archivePlan(module(), 'one', read, now).session.session_key, 'sprint');
});

test('archive field contracts and classifications preserve published IDs, zero values and qualifying gaps', () => {
  const config = module(), model = archiveModel(config, 'one', read);
  assert.equal(model.rows[0].id, 'demo-driver-16'); assert.equal(model.rows.at(-1).points, 0);
  assert.equal(model.rows.at(-1).grid_position, 0); assert.equal(model.rows.at(-1).position_change, null);
  assert.equal(model.rows[0].q1_time, 82.123); assert.equal(model.rows.at(-1).q2_time, null);
  assert.deepEqual(module({ content: 'lap_time' }).fields, ['lap_series']);
  assert.deepEqual(archiveModel(module({ round: '1', session_key: 'demo:2024:1:qualifying' }), 'one', read).fields, ['result_position', 'driver', 'team', 'q1_time', 'q2_time', 'q3_time']);
  assert.deepEqual(archiveModel(module({}, { fields: ['driver', 'points'] }), 'one', read).fields, ['driver', 'points']);
  assert.equal(fieldDefinition(config, 'driver').source, 'history/results');
  assert.deepEqual(fieldDefinition(config, 'driver').modes, ['history']);
  assert.ok(!moduleFields(module({ content: 'lap_time' })).includes('q1_time'));
  const filtered = archiveModel(module({ selected: ['driver-from-another-year'] }), 'one', read);
  assert.equal(filtered.rows.length, 0); assert.equal(filtered.filtered, true);
});

test('archive lap charts retain lap numbers and gaps, reject wrong-session responses and do not join reused driver numbers', () => {
  const config = module({ content: 'lap_time', start_lap: 4, end_lap: 8, selected: ['demo-driver-16'] });
  const model = archiveModel(config, 'one', read);
  assert.deepEqual(model.rounds.map(item => item.id), ['4', '5', '6', '7', '8']);
  assert.equal(model.series.length, 1); assert.equal(model.series[0].values[2].value, null);
  const modified = query => {
    const state = read(query);
    if (query.type.endsWith('/results')) state.data.payload.results = [{ driver_name: 'Different historic driver', driver_number: '16', position: 1, constructor_name: 'Historic Team' }];
    return state;
  };
  const oldBackend = archiveModel(config, 'one', modified);
  assert.equal(oldBackend.series[0].name, 'demo-driver-16'); assert.notEqual(oldBackend.series[0].name, oldBackend.allRows[0].name);
  const wrong = query => { const state = read(query); if (query.type.endsWith('/laps')) state.data.payload.round = 99; return state; };
  const rejected = archiveModel(config, 'one', wrong);
  assert.equal(rejected.invalidIdentity, true); assert.ok(rejected.series.every(item => item.values.every(point => point.value === null)));
  assert.equal(archiveModel(module({ content: 'lap_time', start_lap: 9, end_lap: 2 }), 'one', read).invalidRange, true);
});

test('ten history consumers share requests, recover only on explicit retry or reconnect, and clean up', async () => {
  const listeners = new Map(); let requests = 0, fail = true;
  const connection = { addEventListener(type, cb) { if (!listeners.has(type)) listeners.set(type, new Set()); listeners.get(type).add(cb); }, removeEventListener(type, cb) { listeners.get(type)?.delete(cb); } };
  const hass = { connection, async callWS() { requests++; if (fail) throw new Error('offline'); return { year: 2024 }; }, callService() { assert.fail('History must never control replay'); } };
  const query = { type: 'f1_sensor/history/catalog', entry_id: 'one', year: 2024 };
  const stores = Array.from({ length: 10 }, () => new HistoryResources(() => {}));
  stores.forEach(store => store.sync(hass, [query])); await turn();
  assert.equal(requests, 1); assert.equal(stores[0].read(query).data.failed, true);
  await new Promise(resolve => setTimeout(resolve, 1100)); assert.equal(requests, 1);
  fail = false; stores[0].retry([query]); stores[1].retry([query]); await turn();
  assert.equal(requests, 2); assert.equal(stores[9].read(query).data.payload.year, 2024);
  for (const cb of listeners.get('disconnected')) cb();
  assert.equal(stores[0].read(query).status, 'disconnected');
  for (const cb of listeners.get('ready')) cb(); await turn(); assert.equal(requests, 3);
  stores.forEach(store => store.close());
  assert.deepEqual(connectionDiagnostics(connection), { resources: 0, consumers: 0, groups: 0 });
  assert.ok([...listeners.values()].every(set => set.size === 0));
});

test('history detaches obsolete session queries before their responses arrive', async () => {
  const pending = deferred(), store = new HistoryResources(() => {});
  const a = { type: 'f1_sensor/history/results', entry_id: 'one', year: 2024, round: 1, session_type: 'race', session_key: 'one' }, b = { ...a, round: 2, session_key: 'two' };
  const hass = { connection: {}, callWS: query => query.round === 1 ? pending.promise : Promise.resolve({ results: [{ driver_id: 'correct-driver' }] }) };
  store.sync(hass, [a]); await turn(); store.sync(hass, [b]); await turn();
  pending.resolve({ results: [{ driver_id: 'obsolete-driver' }] }); await turn();
  assert.equal(store.read(a).data, null); assert.equal(store.read(b).data.payload.results[0].driver_id, 'correct-driver');
  store.close();
});
