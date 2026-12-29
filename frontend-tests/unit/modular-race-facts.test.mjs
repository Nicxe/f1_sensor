import assert from 'node:assert/strict';
import test from 'node:test';
import { dailyFactIndex, raceFacts } from '../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/race-facts.js';
import { translate } from '../../custom_components/f1_sensor/www/f1-sensor-live-data-card/localization/index.js';

const sample = grids => grids.map((grid, index) => ({
  season: String(2024 - index), round: '16', date: `${2024 - index}-09-01`,
  winner: { driver_name: `Driver ${index}`, grid },
}));
const streak = races => raceFacts(races).find(fact => fact.key.endsWith('_front_wins'))?.key;

test('grid facts require a complete ordered sample of distinct winners by race, not driver', () => {
  const races = sample(['4', '2', '7', '2', '10']);
  races[2].winner.driver_name = races[1].winner.driver_name;
  assert.deepEqual(raceFacts(races), [
    { key: 'modular.briefing_no_front_wins', values: {} },
    { key: 'modular.briefing_grid_win', values: { year: '2020', winner: 'Driver 4', grid: 10 } },
  ]);
  assert.equal(streak(sample([1, 1, 1, 1, 1])), 'modular.briefing_five_front_wins');
  assert.equal(streak(sample([1, 1, 1, 1, 2])), 'modular.briefing_four_front_wins');
  assert.equal(streak(sample([2, 1, 1, 1, 1])), undefined);
  assert.equal(streak(races.slice(0, 4)), undefined);
  for (const value of [0, '0', null, undefined, true, '', -1, 2.5]) {
    assert.equal(streak(sample([5, 6, 7, 8, value])), undefined);
  }
  races[0].winner = null;
  assert.equal(streak(races), undefined);
});

test('one close finish and the latest ranked lap retain independent drivers and locale-aware gaps', () => {
  const races = sample([4, 2, 7, 2, 10]);
  Object.assign(races[0], {
    winner: { driver_name: 'Charles Leclerc', grid: 4 },
    runner_up: { driver_name: 'Oscar Piastri' }, gap_ms: 2664,
    fastest_lap: { driver_name: 'Lando Norris', lap: '53', time: '1:21.432' },
  });
  Object.assign(races[4], {
    winner: { driver_name: 'Pierre Gasly', grid: 10 },
    runner_up: { driver_name: 'Carlos Sainz' }, gap_ms: 415,
    fastest_lap: { driver_name: 'Lewis Hamilton', lap: '34', time: '1:22.746' },
  });
  const before = structuredClone(races);
  const facts = raceFacts(races, 'sv-SE');
  assert.deepEqual(facts.slice(-2), [
    { key: 'modular.briefing_close_finish', values: { year: '2020', winner: 'Pierre Gasly', runner_up: 'Carlos Sainz', seconds: '0,415' } },
    { key: 'modular.briefing_race_fastest', values: { year: '2024', driver: 'Lando Norris', lap: 53, time: '1:21.432' } },
  ]);
  assert.deepEqual(races, before);
  for (const { key, values } of facts) {
    const text = translate('zz', key, values);
    assert.notEqual(text, key);
    assert.doesNotMatch(text, /[{}]/);
    for (const value of Object.values(values)) assert.ok(text.includes(String(value)));
  }
  races[4].gap_ms = 0;
  assert.equal(raceFacts(races).find(fact => fact.key.endsWith('close_finish')).values.seconds, '2.664');
});

test('omit invalid timing, ambiguous years, reversed or duplicate races and malformed data', () => {
  const [race] = sample([1]);
  const timed = { ...race, runner_up: { driver_name: 'Other' }, gap_ms: 2000 };
  const also = { ...timed, round: 15, date: '2024-08-25' };
  assert.equal(raceFacts([timed])[0].values.seconds, '2.000');
  for (const input of [null, [], [null], [timed, also], [also, timed], [timed, timed],
    [timed, { ...also, round: 16 }], [{ ...timed, date: '2023-09-01' }], [{ ...timed, date: '2024-02-31' }],
    [{ ...timed, runner_up: timed.winner }], [{ ...timed, gap_ms: -10 }], [{ ...timed, gap_ms: 0.2 }],
    [{ ...race, fastest_lap: { driver_name: 'Other', lap: 5, time: '1:60.000' } }],
    [{ ...race, fastest_lap: { driver_name: 'Other', lap: 0, time: '1:20.123' } }]]) {
    assert.deepEqual(raceFacts(input), []);
  }
});

test('a final lap requires the actual race length and a winning fastest lap needs a matching team', () => {
  const [race] = sample([1]);
  const facts = () => raceFacts([race]).map(({ key, values }) => translate('en', key, values));
  Object.assign(race.winner, { constructor_name: 'Team A', laps: 42 });
  race.fastest_lap = { driver_name: 'Other', constructor_name: 'Team B', lap: '42', time: '1:21.432' };
  assert.deepEqual(facts(), ['In 2024, Other set the fastest time of 1:21.432 on the final lap of the race.']);
  race.fastest_lap.lap = 43;
  assert.deepEqual(facts(), []);
  race.fastest_lap.lap = 41;
  race.fastest_lap.driver_name = race.winner.driver_name;
  assert.doesNotMatch(facts()[0], /won the race/);
  race.fastest_lap.constructor_name = 'Team A';
  assert.deepEqual(facts(), ['In 2024, Driver 0 won the race and set the fastest lap of 1:21.432.']);
  race.winner.laps = null;
  assert.doesNotMatch(facts()[0], /final lap/);
});

test('daily selection advances at midnight in the selected zone even on a short day', () => {
  const index = time => dailyFactIndex(5, Date.parse(time), 'Europe/Stockholm');
  const start = index('2025-03-29T23:00:00Z');
  assert.equal(index('2025-03-30T21:59:59Z'), start);
  assert.equal(index('2025-03-30T22:00:00Z'), (start + 1) % 5);
  assert.equal(dailyFactIndex(5, Date.parse('2025-03-30T22:00:00Z'), 'Unknown/Zone'), start);
  assert.equal(dailyFactIndex(0, 0), 0);
  assert.equal(dailyFactIndex(3, NaN), 0);
});
