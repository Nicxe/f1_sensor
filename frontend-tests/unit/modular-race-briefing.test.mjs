import assert from 'node:assert/strict';
import test from 'node:test';
import { makeDemo } from '../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/demo.js';
import { raceBriefing } from '../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/race-briefing.js';
import { briefingFrontRow, RetainedSources, scheduleRows, SESSION_FIELDS } from '../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/data.js';
import { normalizeConfig } from '../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/config.js';

const settings = { language: 'en', timezone: 'Europe/Stockholm' };
function sample() {
  const { hass, preview } = makeDemo('before');
  const entry = preview.entries[0], race = hass.states[entry.entities.next_race];
  const read = (time, extra = {}) => {
    const now = Date.parse(time);
    const { rows } = scheduleRows(hass, entry, { options: { range: 'weekend', sessions: SESSION_FIELDS.map(([key]) => key) } }, now);
    return raceBriefing({ attrs: race.attributes, rows, entryId: entry.entry_id, now, ...extra }, settings);
  };
  return { hass, entry, read, race };
}

test('shift to the session at 24 hours, keep the GP visible and follow published sprint times', () => {
  const { read, race } = sample();
  const early = read('2026-09-17T10:29:59Z');
  assert.equal(early.target.session, 'race');
  assert.equal(early.secondary.session, 'practice_1');
  const near = read('2026-09-17T10:30:00Z');
  assert.equal(near.target.session, 'practice_1');
  assert.equal(near.defaultTab, 'schedule');
  assert.equal(near.secondary.session, 'race');
  const between = read('2026-09-19T13:59:31Z');
  assert.equal(between.target.session, 'qualifying');
  assert.equal(between.remaining, 29000);
  assert.notEqual(near.key, between.key);
  assert.equal(read('2026-09-20T13:20:00Z').remaining, -1200000);
  Object.assign(race.attributes, { second_practice_start_utc: null, third_practice_start_utc: null,
    sprint_qualifying_start_utc: '2026-09-18T14:00:00Z', sprint_start_utc: '2026-09-19T10:00:00Z' });
  assert.equal(read('2026-09-18T11:55Z').target.session, 'sprint_qualifying');
  assert.equal(read('2026-09-19T09:00Z').target.session, 'sprint');
  Object.assign(race.attributes, { sprint_start_utc: null, sprint_date: '2026-09-19' });
  const uncertain = read('2026-09-19T09:00Z');
  assert.equal(uncertain.target.session, 'sprint');
  assert.equal(uncertain.remaining, null);
  assert.equal(uncertain.secondary.session, 'race');
});

function gridFixture(kind = 'race') {
  const { entry, race, hass } = sample();
  const now = Date.parse('2026-09-19T17:00:00Z');
  const start = race.attributes.race_start_utc;
  const rows = [{ session: kind, next: true, start }];
  const context = { session_id: null, delay_seconds: 30, replay_generation: 0, qualifying_part: null };
  const make = (state, attributes, source = 'live') => ({
    status: 'ready', data: { status: 'ready', source, entry_id: entry.entry_id, generation: 'first',
      context: { ...context }, payload: { state, attributes } },
  });
  const attrs = { weekend_key: 'meeting:123', grid_context: kind,
    briefing_target: { circuit_id: race.attributes.circuit_id, start_utc: start },
    grid: [2, 1].map(n => ({ grid_position: n, racing_number: String(20 + n), grid_context: kind,
      driver_name: 'Driver ' + n, qualifying_position: 3 - n, team_name: 'Team ' + n })),
  };
  entry.card_data = {
    next_race: make(start, race.attributes, 'static'),
    session_context: make('live', { no_spoiler: false, replay_state: 'idle' }),
    starting_grid: make('confirmed', attrs),
  };
  entry.data_api = { enabled: Object.keys(entry.card_data) };
  return { entry, hass, attrs, rows, now, resources: entry.card_data, read: () => briefingFrontRow(hass, entry, rows, now) };
}

test('show two unique front row drivers only for the next sprint or GP and keep provisional positions distinct', () => {
  for (const kind of ['race', 'sprint']) {
    const { read, attrs, resources } = gridFixture(kind);
    assert.deepEqual(read(), { status: 'confirmed', sprint: kind === 'sprint', drivers: [
      { position: 1, name: 'Driver 1', team: 'Team 1', qualifying: 2 },
      { position: 2, name: 'Driver 2', team: 'Team 2', qualifying: 1 },
    ] });
    resources.starting_grid.data.payload.state = 'provisional';
    assert.deepEqual(read().drivers.map(d => d.qualifying), [null, null]);
    attrs.grid[0].racing_number = '21';
    assert.equal(read(), null);
  }
});

test('reject incomplete grids, rescheduled sessions, stale subscriptions, replay and delay transitions', () => {
  for (const change of [
    f => { f.attrs.grid.length = 1; },
    f => { f.attrs.grid.push({ ...f.attrs.grid[0] }); },
    f => { f.attrs.grid[0].grid_context = 'sprint'; },
    f => { f.attrs.briefing_target = null; },
    f => { f.attrs.briefing_target.circuit_id = 'other'; },
    f => { f.attrs.briefing_target.start_utc = '2026-09-20T13:03:00Z'; },
    f => { f.rows[0].session = 'sprint'; },
    f => { f.rows[0].estimated = true; },
    f => { f.rows[0].next = false; },
    f => { f.rows[0].start = f.attrs.briefing_target.start_utc = '2026-09-19T16:00:00Z'; },
    f => { f.rows[0].start = f.attrs.briefing_target.start_utc = '2026-09-22T13:00:00Z'; },
    f => { f.resources.starting_grid.data.source = 'replay'; },
    f => { f.resources.starting_grid.data.generation = 'old'; },
    f => { f.resources.starting_grid.data.entry_id = 'other'; },
    f => { f.resources.starting_grid.data.context.delay_seconds = 0; },
    f => { f.resources.starting_grid.data.context.replay_generation = 1; },
    f => { f.resources.starting_grid.data.context.session_id = 'old'; },
    f => { f.resources.starting_grid.data.status = 'blocked'; },
    f => { f.resources.starting_grid.status = 'disconnected'; },
    f => { f.resources.session_context.data.payload.attributes.no_spoiler = true; },
    f => { f.resources.session_context.data.payload.attributes.replay_state = 'selected'; },
    f => { f.resources.next_race.data.status = 'stale'; },
    f => { f.hass.connection = { connected: false }; },
    f => { f.entry.data_api.enabled = ['next_race', 'session_context']; },
  ]) {
    const fixture = gridFixture();
    change(fixture);
    assert.equal(fixture.read(), null, String(change));
  }
});

test('circuit facts require a verified edition, never a matching race name alone', () => {
  const { read, race } = sample();
  const time = '2026-09-11T00:00Z';
  const details = extra => read(time, extra).circuit;
  assert.equal(details().format, 'modular.briefing_standard_weekend');
  Object.assign(race.attributes, { schedule_source: 'jolpica', race_name: 'Bahrain Grand Prix',
    circuit_id: 'sepang', scheduled_laps: 56, sprint_scheduled_laps: 19 });
  assert.equal(details().laps, 56);
  assert.equal(details().sprintLaps, null);
  assert.equal(details().record, undefined);
  race.attributes = { schedule_source: 'jolpica', circuit_id: 'monza', season: '2027', round: '14',
    race_date: '2027-09-05', race_start_utc: '2027-09-05T13:00Z' };
  assert.equal(details().format, null);
  assert.equal(details().year, 2026);
  assert.equal(details().distance, 306.72);
  assert.equal(details().length, 5.793);
  assert.equal(details().record.time, '1:20.901');
  assert.equal(details({ hideResults: true }).record, null);
  assert.deepEqual(details({ stale: true }), {});
  Object.assign(race.attributes, { sprint_date: '2027-09-04', sprint_scheduled_laps: 18 });
  assert.equal(details().format, 'modular.briefing_sprint_weekend');
  assert.equal(details().sprintLaps, 18);
  race.attributes.round = 15;
  assert.equal(details().distance, undefined);
  assert.equal(details().length, undefined);
});

test('winter data is scoped to the exact provisional opener, using calendar days at the circuit', () => {
  const { read, race } = sample();
  const winter = { race_start_utc: '2027-03-14T15:00:00Z', race_date: '2027-03-14',
    schedule_source: 'official_calendar_fallback', race_start_estimated: true,
    season: '2027', round: '1', circuit_id: 'bahrain', circuit_timezone: 'Asia/Bahrain' };
  const time = '2026-12-29T15:00:00Z';
  race.attributes = winter;
  const opener = read(time);
  assert.equal(opener.calendarDays, 75);
  assert.equal(opener.winter, true);
  assert.equal(opener.circuit.year, 2025);
  assert.equal(opener.circuit.distance, 308.238);
  assert.equal(opener.circuit.record.time, '1:31.447');
  assert.equal(opener.circuit.format, 'modular.briefing_sprint_weekend');
  assert.equal(opener.races.length, 5);
  assert.equal(opener.races[0].winner.driver_name, 'Oscar Piastri');
  assert.equal(opener.races.at(-1).gap_ms, 745);
  assert.equal(read('2027-03-13T21:15:00Z').calendarDays, 0);
  assert.equal(read('2027-03-14T16:30:00Z').calendarDays, 0);
  assert.equal(read('2027-03-14T18:00:00Z').winter, false);
  for (const change of [{ season: 2028 }, { circuit_id: 'monza' }, { race_date: '2027-03-15' },
    { round: '2' }, { schedule_source: 'jolpica' }, { race_start_estimated: false }]) {
    race.attributes = { ...winter, ...change };
    assert.equal(read(time).winter, false);
    assert.deepEqual(read(time).races, []);
  }
});

test('show only matched history with current sources, valid coverage and no spoiler guard', () => {
  const { read, race } = sample();
  const time = '2026-09-12T10:00Z';
  assert.ok(read(time).facts.length);
  assert.ok(read(time).history.top_5_driver_wins_here.length);
  race.attributes.race_briefing.rankings_complete = false;
  assert.equal(read(time).history.top_5_driver_wins_here, undefined);
  assert.ok(read(time).races.length);
  assert.deepEqual(read(time, { stale: true }).races, []);
  assert.deepEqual(read(time, { hideResults: true }).facts, []);
  const original = race.attributes;
  for (const change of [{ season: 2027 }, { round: 17 }, { race_date: '2026-09-21' }, { circuit_id: 'other' },
    { race_briefing: null }, { race_briefing: { ...original.race_briefing, races: [null] } }]) {
    race.attributes = { ...original, ...change };
    const info = read(time);
    assert.deepEqual(info.tabs, ['circuit', 'schedule']);
    assert.deepEqual(info.history, {});
    assert.deepEqual(info.facts, []);
  }
});

test('only an active briefing can reuse its retained calendar and switching view drops the saved state', () => {
  const { hass, entry } = sample();
  const store = new RetainedSources();
  const config = normalizeConfig({ modules: [{ type: 'overview', unavailable: 'retain', options: { overview_mode: 'next_race' } }] });
  const get = briefing => {
    store.update(hass, entry, config);
    return store.select(hass, entry, { ...config.modules[0], briefing });
  };
  const id = entry.entities.next_race;
  assert.equal(get(true).retained, false);
  hass.states[id] = { state: 'unavailable', attributes: {} };
  assert.equal(get(true).hass.states[id].attributes.race_date, '2026-09-20');
  assert.equal(get(false).retained, false);
  assert.equal(get(true).retained, false);
});
