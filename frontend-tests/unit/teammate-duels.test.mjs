import assert from 'node:assert/strict';
import test from 'node:test';
import { normalizeConfig } from '../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/config.js';
import { teammateDuelSources } from '../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/catalog.js';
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

test('existing dashboards keep GP scores and details, each additional section requests only its own data', () => {
  const { module } = setup();
  assert.deepEqual(module.fields, ['duel_score', 'duel_rounds']);
  assert.deepEqual(teammateDuelSources(module), ['teammate_duels']);
  for (const [fields, sources] of [
    [[], []],
    [['duel_score'], ['teammate_duels']],
    [['duel_rounds'], ['teammate_duels']],
    [['duel_gp_stats'], ['teammate_gp_stats']],
    [['duel_dnf'], ['teammate_gp_stats']],
    [['duel_dnf', 'duel_gp_stats'], ['teammate_gp_stats']],
    [['duel_qualifying'], ['teammate_qualifying']],
    [['duel_sprint'], ['teammate_sprint']],
    [['duel_sprint', 'duel_qualifying', 'duel_rounds'], ['teammate_duels', 'teammate_qualifying', 'teammate_sprint']],
  ]) {
    const saved = normalizeConfig({ modules: [{ type: 'teammate_duels', fields }] }).modules[0];
    assert.deepEqual(saved.fields, fields);
    assert.deepEqual(teammateDuelSources(saved), sources, fields.join(', '));
  }
});

test('additional results match the exact line-up and never supply a GP round revision', () => {
  const { module, entry, summary, model, view } = setup();
  module.fields.push('duel_qualifying');
  const qualifying = structuredClone(summary);
  summary.pairs.push({ ...summary.pairs[0], constructor_id: 'other', drivers: [{ id: 'd' }, { id: 'e' }] });
  const partner = { id: 'c', name: 'C' };
  qualifying.pairs[0].revision = 'qualifying';
  qualifying.pairs[0].stats = { avg_position: [4, 2], first_places: [0, 0], q2_times: [1, 1], q3_times: [1, 1], gap_seconds: 0.125, gap_samples: 1 };
  qualifying.pairs.unshift({ ...qualifying.pairs[0], drivers: [qualifying.pairs[0].drivers[0], partner], revision: 'replacement' });
  entry.data_api.enabled.push('teammate_qualifying');
  entry.card_data.teammate_qualifying = {
    status: 'ready', data: { status: 'ready', source: 'published', payload: { state: 2, attributes: qualifying } },
  };
  module.options.pair = 'team/a/b';
  view.expandedPair = model().selection;
  assert.deepEqual(model().pairs.map(pair => pair.id), ['team/a/b', 'team/a/c', 'other/d/e']);
  assert.equal(model().sections.teammate_qualifying.pair.revision, 'qualifying');
  assert.equal(model().query.revision, 'r1');
  const before = model().snapshot;
  qualifying.pairs[1].revision = 'qualifying-correction';
  assert.notEqual(model().snapshot, before);
  assert.equal(model().query.revision, 'r1');
  module.options.pair = 'team/a/c';
  view.expandedPair = model().selection;
  assert.equal(model().pair.id, 'team/a/c');
  assert.equal(model().query, null);
  module.options.pair = 'team/a/b';
  qualifying.season = 2025;
  assert.deepEqual(model().pairs.map(pair => pair.id), ['team/a/b', 'other/d/e']);
  assert.equal(model().sections.teammate_qualifying.pair, null);
  qualifying.season = 2026;
  for (const status of ['stale', 'unavailable']) {
    entry.card_data.teammate_qualifying.data.status = status;
    assert.equal(model().sections.teammate_qualifying.pair, null);
    assert.equal(model().pair.id, 'team/a/b');
  }
});

test('active choices take precedence, last choices follow the published season and missing presets stay explicit', () => {
  const { module, summary, model, view } = setup();
  summary.pairs.push({ ...summary.pairs[0], constructor_id: 'mclaren', constructor_name: 'McLaren',
    drivers: [{ id: 'norris' }, { id: 'piastri' }], revision: 'mc1' });
  const first = 'team/a/b', second = 'mclaren/norris/piastri';
  module.options.pair = second;
  assert.equal(model().teamColor, '#f47600');
  assert.equal(model({ choiceForSeason: () => ({ pair: first }) }).pair.id, first);
  assert.equal(model().pair.id, second);
  module.options.pair = 'team/a/missing';
  assert.equal(model().missingPair, module.options.pair);
  assert.equal(model().pair, undefined);
  module.options.start_pair = 'last';
  assert.equal(model().pair.id, first);
  assert.equal(model().teamColor, null);
  assert.equal(model().lastPairMissing, false);
  view.choiceForSeason = year => ({ lastPair: year === 2026 ? second : null });
  assert.equal(model().pair.id, second);
  assert.equal(model({ choiceForSeason: () => ({ lastPair: second, pair: first }) }).pair.id, first);
  summary.season = 2027;
  assert.equal(model().pair.id, first);
  summary.season = 2026;
  const mclaren = summary.pairs.pop();
  assert.equal(model().pair.id, first);
  assert.equal(model().lastPairMissing, true);
  summary.pairs.push(mclaren);
  assert.equal(model().pair.id, second);
  assert.equal(model().lastPairMissing, false);
  module.options.show_selector = false;
  assert.equal(model().pair, undefined);
  assert.equal(model().missingPair, 'team/a/missing');
});

test('comparison requests only visible round data without opening the result list', () => {
  const { module, entry, hass, summary, model, view } = setup();
  module.options.presentation = 'comparison';
  const { query, selection } = model();
  assert.deepEqual(query.driver_ids, ['a', 'b']);
  assert.equal(model().expanded, false);
  module.fields = ['duel_rounds'];
  assert.deepEqual(model().query, query);
  view.choiceForSeason = () => ({ expanded_pair: selection });
  assert.equal(model().expanded, true);
  assert.deepEqual(model().query, query);
  summary.pairs.push({ ...summary.pairs[0], drivers: [{ id: 'a' }, { id: 'c' }], revision: 'r2' });
  view.choiceForSeason = () => ({ pair: 'team/a/c', expanded_pair: selection });
  assert.equal(model().expanded, false);
  assert.deepEqual(model().query, { ...query, driver_ids: ['a', 'c'], revision: 'r2' });
  assert.equal(model({ retained: true }).query, null);
  hass.connection.connected = false;
  assert.equal(model().query, null);
  hass.connection.connected = true;
  entry.card_data.teammate_duels.data.status = 'stale';
  assert.equal(model().query, null);
  entry.card_data.teammate_duels.data.status = 'ready';
  for (const fields of [['duel_score'], ['duel_qualifying'], []]) {
    module.fields = fields;
    assert.equal(model().query, null);
  }
});

test('round demand is scoped to the expanded pair, entry and published season', () => {
  const { module, entry, hass, summary, model, view } = setup();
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
