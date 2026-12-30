import assert from 'node:assert/strict';
import test from 'node:test';
import { hasTimeVisibility, visibilityMediaQueries, visibilityMet } from '../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/visibility.js';
import { exportConfig, importConfig, normalizeConfig } from '../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/config.js';

const hass = {
  config: { time_zone: 'UTC' },
  locale: { time_zone: 'server' },
  user: { id: 'user-1' },
  states: {
    'input_boolean.f1': { state: 'on', attributes: {} },
    'sensor.temperature': { state: '22', attributes: { apparent: 24 } },
    'sensor.lower_limit': { state: '20', attributes: {} },
    'person.viewer': { state: 'home', attributes: { user_id: 'user-1' } },
  },
};
const environment = { now: new Date('2026-09-18T12:30:00Z'), matchMedia: query => ({ matches: query === '(min-width: 768px)' }) };

test('Home Assistant-style module conditions use AND at the top level', () => {
  const conditions = [
    { condition: 'state', entity: 'input_boolean.f1', state: 'on' },
    { condition: 'numeric_state', entity: 'sensor.temperature', above: 'sensor.lower_limit', below: 30 },
    { condition: 'numeric_state', entity: 'sensor.temperature', attribute: 'apparent', above: 23 },
    { condition: 'screen', media_query: '(min-width: 768px)' },
    { condition: 'user', users: ['user-1'] },
    { condition: 'location', locations: ['home'] },
    { condition: 'time', after: '12:00', before: '13:00', weekdays: ['fri'] },
  ];
  assert.equal(visibilityMet(conditions, hass, environment), true);
  assert.equal(visibilityMet([...conditions, { condition: 'state', entity: 'input_boolean.f1', state: 'off' }], hass, environment), false);
});

test('nested AND, OR and NOT conditions fail closed for missing state', () => {
  assert.equal(visibilityMet([{ condition: 'or', conditions: [
    { condition: 'state', entity: 'sensor.missing', state: 'ready' },
    { condition: 'and', conditions: [
      { condition: 'state', entity: 'input_boolean.f1', state_not: 'off' },
      { condition: 'not', conditions: [{ condition: 'location', locations: ['away'] }] },
    ] },
  ] }], hass, environment), true);
  assert.equal(visibilityMet([{ condition: 'state', entity: 'sensor.missing', state: 'ready' }], hass, environment), false);
});

test('NOT rejects any matching child while saved version 3 groups keep their original result', () => {
  for (const [first, second, current, legacy] of [
    ['off', 'off', true, true], ['on', 'off', false, true],
    ['off', 'on', false, true], ['on', 'on', false, false],
  ]) {
    const conditions = [first, second].map(state => ({ condition: 'state', entity: 'input_boolean.f1', state }));
    const group = { condition: 'not', conditions };
    const saved = { version: 3, modules: [{ type: 'overview', visibility: [{ condition: 'and', conditions: [group] }] }] };
    const result = config => visibilityMet(importConfig(exportConfig(normalizeConfig(config))).modules[0].visibility, hass);
    assert.equal(result(saved), legacy);
    assert.equal(visibilityMet([group], hass), current);
    assert.equal(visibilityMet([{ ...group, conditions: [{ condition: 'and', conditions }] }], hass), legacy);
    assert.equal(visibilityMet([{ ...group, conditions: [conditions[0]] }], hass), first !== 'on');
    assert.equal(group.match, undefined);
    assert.equal(result({ modules: [{ type: 'overview', visibility: [{ ...group, match: 'any' }] }] }), current);
  }
});

test('numeric visibility never treats missing or blank readings as zero and recovers', () => {
  const condition = { condition: 'numeric_state', entity: 'sensor.temperature', above: -1, below: 18 };
  for (const [value, expected] of [[0, true], [null, false], ['', false], ['  ', false], [undefined, false],
    ['unknown', false], ['unavailable', false], ['0', true], [18, false], [17, true]]) {
    const input = { states: { 'sensor.temperature': { state: value, attributes: { apparent: value } } } };
    for (const check of [condition, { ...condition, attribute: 'apparent' }]) {
      assert.equal(visibilityMet([check], input), expected, JSON.stringify(value));
      assert.equal(visibilityMet([{ condition: 'not', conditions: [check] }], input), !expected);
    }
  }
});

test('blank thresholds cannot become zero, including thresholds read from another entity', () => {
  for (const [direction, state] of [['above', '10'], ['below', '-10']]) {
    const condition = { condition: 'numeric_state', entity: 'sensor.reading' };
    const input = { states: { 'sensor.reading': { state }, 'sensor.limit': {} } };
    for (const limit of ['', '   ', null, 'unavailable', '0', 0]) {
      input.states['sensor.limit'].state = limit;
      const expected = limit === 0 || limit === '0';
      assert.equal(visibilityMet([{ ...condition, [direction]: 'sensor.limit' }], input), expected);
      if (limit !== null) assert.equal(visibilityMet([{ ...condition, [direction]: limit }], input), expected);
    }
  }
});

test('time ranges can cross midnight and visibility listeners are discoverable recursively', () => {
  assert.equal(visibilityMet([{ condition: 'time', after: '22:00', before: '06:00' }], hass, { ...environment, now: new Date('2026-09-18T23:00:00Z') }), true);
  const conditions = [{ condition: 'or', conditions: [
    { condition: 'screen', media_query: '(max-width: 767px)' },
    { condition: 'screen', media_query: '(max-width: 767px)' },
    { condition: 'time', after: '08:00' },
  ] }];
  assert.deepEqual(visibilityMediaQueries(conditions), ['(max-width: 767px)']);
  assert.equal(hasTimeVisibility(conditions), true);
});
