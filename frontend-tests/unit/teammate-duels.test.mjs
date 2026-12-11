import assert from 'node:assert/strict';
import test from 'node:test';
import { normalizeConfig } from '../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/config.js';
import { MODULES } from '../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/catalog.js';
import { teammateDuelModel, teammateDuelRounds } from '../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/season-data.js';

function setup() {
  const module = normalizeConfig({ modules: [{ type: 'teammate_duels' }] }).modules[0];
  const drivers = [{ id: 'a', name: 'A' }, { id: 'b', name: 'B' }];
  const summary = { season: 2026, round_count: 2, pairs: [
    { constructor_id: 'team', constructor_name: 'Team', drivers, counted: 1, excluded: 1, wins: [0, 1], revision: 'r1' },
  ], unpaired: [] };
  const entry = { entry_id: 'first', entities: {}, data_api: { enabled: ['teammate_duels'] }, card_data: { teammate_duels: {
    status: 'ready', data: { status: 'ready', source: 'published', payload: { state: 1, attributes: summary } },
  } } };
  const hass = { states: {}, connection: { connected: true } };
  const view = {};
  const model = options => teammateDuelModel(hass, entry, module, { ...view, ...options });
  return { module, entry, hass, summary, model, view };
}

test('round demand is scoped to the expanded pair, entry and published season', () => {
  const { module, entry, hass, summary, model, view } = setup();
  assert.deepEqual(MODULES.teammate_duels.sources, ['teammate_duels']);
  // A pasted option cannot open the detail endpoint on dashboard load.
  module.options.expanded_pair = model().selection;
  assert.equal(model().query, null);
  view.expandedPair = model().selection;
  const query = model().query;
  assert.deepEqual(query, { type: 'f1_sensor/teammate_duels/details', entry_id: 'first', season: 2026, constructor_id: 'team', driver_ids: ['a', 'b'], revision: 'r1' });
  assert.equal(model({ retained: true }).query, null);
  hass.connection.connected = false;
  assert.equal(model().query, null);
  hass.connection.connected = true;
  entry.card_data.teammate_duels.data.status = 'stale';
  assert.equal(model().query, null);
  entry.card_data.teammate_duels.data.status = 'ready';
  summary.pairs[0].revision = 'r2';
  assert.equal(model().query.revision, 'r2');
  summary.season = 2027;
  assert.equal(model().query, null);
  summary.season = 2026;
  entry.entry_id = 'second';
  assert.equal(model().query, null);
  entry.entry_id = 'first';
  module.fields = ['duel_score'];
  assert.equal(model().query, null);
  module.options.pair = 'team/old-driver/b';
  assert.equal(model().pair, undefined);
});

test('round response must identify the exact pair and revision before display', () => {
  const { model, view } = setup();
  view.expandedPair = model().selection;
  const query = model().query;
  const results = [{ round: 1, race_name: 'GP', winner: 'b', reason: null, positions: ['3', '2'] }];
  const data = { ...query, results };
  const read = (payload, status = 'ready') => teammateDuelRounds(query, { status, data: { payload } });
  assert.deepEqual(read(data), { status: 'ready', results });
  for (const change of [{ revision: 'r2' }, { season: 2025 }, { driver_ids: ['b', 'a'] }, { constructor_id: 'other' }, { results: null }]) {
    assert.deepEqual(read({ ...data, ...change }), { status: 'unavailable' });
  }
  assert.deepEqual(read(data, 'refreshing'), { status: 'loading' });
  assert.deepEqual(read(data, 'disconnected'), { status: 'unavailable' });
  assert.deepEqual(read(null), { status: 'unavailable' });
});
