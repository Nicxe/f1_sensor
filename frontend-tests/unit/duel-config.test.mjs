import assert from 'node:assert/strict';
import test from 'node:test';

import {
  duplicateModule, exportConfig, importConfig, makeModule, normalizeConfig,
} from '../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/config.js';

const type = 'teammate_duels';
const duel = options => normalizeConfig({ modules: [{ type, options }] }).modules[0];

test('existing duels retain the table, saved pair, selector and original sections', () => {
  const module = duel({ pair: 'mclaren/norris/piastri' });
  assert.equal(module.options.presentation, 'table');
  assert.equal(module.options.start_pair, 'preset');
  assert.equal(module.options.pair, 'mclaren/norris/piastri');
  assert.equal(module.options.show_selector, true);
  assert.equal(module.options.preference_id, undefined);
  assert.deepEqual(module.fields, ['duel_score', 'duel_rounds']);
});

test('the editor creates independent comparison modules without changing saved preferences on load', () => {
  const first = makeModule(type), second = makeModule(type);
  assert.equal(first.id, second.id);
  assert.equal(first.options.presentation, 'comparison');
  assert.equal(first.options.start_pair, 'last');
  assert.equal(first.options.show_selector, true);
  assert.ok(first.options.preference_id);
  assert.notEqual(first.options.preference_id, second.options.preference_id);
  const config = normalizeConfig({ modules: [first] });
  assert.deepEqual(importConfig(exportConfig(config)), config);
  const [original, copy] = duplicateModule(config, first.id).modules;
  assert.deepEqual(original, first);
  assert.ok(copy.options.preference_id);
  assert.notEqual(copy.options.preference_id, original.options.preference_id);
  assert.deepEqual(copy.fields, first.fields);
  assert.equal(copy.options.start_pair, 'last');
});

test('either view supports both opening choices and a fixed duel always uses its preset', () => {
  for (const presentation of ['table', 'comparison']) {
    for (const start_pair of ['preset', 'last']) {
      const options = { presentation, start_pair, pair: 'saved' };
      const configurable = duel(options);
      assert.equal(configurable.options.presentation, presentation);
      assert.equal(configurable.options.start_pair, start_pair);
      assert.equal(configurable.options.preference_id, undefined);
      const fixed = duel({ ...options, show_selector: false });
      assert.equal(fixed.options.start_pair, 'preset');
      assert.equal(fixed.options.show_selector, false);
      assert.equal(fixed.options.pair, 'saved');
    }
  }
});

test('invalid duel options point to the affected setting', () => {
  for (const [key, value] of [['presentation', 'both'], ['start_pair', 'newest'], ['preference_id', 42]]) {
    assert.throws(() => duel({ [key]: value }), error => error.path.endsWith(`.options.${key}`));
  }
});
