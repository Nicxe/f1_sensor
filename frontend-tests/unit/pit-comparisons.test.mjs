import assert from 'node:assert/strict';
import test from 'node:test';
import { duelPitStats, teamPitStats } from '../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/pit-comparisons.js';

const stop = (time_ms, lap = 12, points = 0) => ({ time_ms, lap, points });
const race = (round, teams, state = 'ready') => ({ round, state, teams });
const pair = ['alice', 'bob'];
// Deliberately unequal strategies, out-of-order stops and an unselected GP winner.
const rounds = [
  race(1, { a: { alice: [stop(2140, 44), stop(1800, 27, 25)], bob: [stop(2000, 15, 18)] },
    b: { dan: [stop(2500)], eve: [] }, c: { fran: [stop(9000)] } }),
  race(2, { a: { alice: [stop(5000, null)], bob: [stop(3000, 7)] },
    b: { dan: [stop(2500)], eve: [] }, c: { fran: [stop(1900)] } }, 'stale'),
];

test('team statistics use every timed stop and compare GP medians with the entire field', () => {
  const snapshot = structuredClone(rounds);
  const { a, b } = teamPitStats(rounds, [1, 2], ['a', 'b']);
  assert.deepEqual(a, {
    total: 2, races: 2, stops: 5, stale: 1, bothSamples: 2, gapSamples: 2,
    stats: {
      team_pit_median: 2.14, team_pit_fastest: 1.8, team_pit_slowest: 5, team_pit_under_two: 1,
      team_pit_under_three_pct: 60, team_pit_five_plus_pct: 20, team_pit_wins: 1, team_pit_points: 43,
      team_pit_spread: 0.34, team_pit_both_fast: 1, team_pit_gap: 0.555, team_pit_stops: 5, team_pit_races: 2,
      team_pit_form: [2, 4],
    },
  });
  assert.equal(b.stats.team_pit_points, 0);
  assert.equal(b.stats.team_pit_both_fast, null);
  assert.equal(b.bothSamples, 0);
  assert.equal(b.stats.team_pit_gap, 0.055);
  assert.equal(b.stats.team_pit_wins, 0);
  assert.deepEqual(rounds, snapshot);
});

test('each GP contributes a single duel result, while durations are weighted per stop and follow driver order', () => {
  assert.deepEqual(duelPitStats(rounds, 'a', pair), {
    total: 2, races: 2, stale: 1, ties: 0, stops: [3, 2], firstLapSamples: [1, 2],
    stats: {
      duel_pit_median: [2.14, 2.5], duel_pit_fastest: [1.8, 2], duel_pit_slowest: [5, 3], duel_pit_wins: [1, 1],
      duel_pit_under_three: [2, 1], duel_pit_five_plus: [1, 0], duel_pit_stops: [3, 2], duel_pit_avg_stops: [1.5, 1],
      duel_pit_total: [8.94, 5], duel_pit_points: [25, 18], duel_pit_fastest_wins: [1, 0], duel_pit_first_lap: [27, 11],
    },
  });
  assert.deepEqual(duelPitStats(rounds, 'a', ['bob', 'alice']).stats.duel_pit_fastest, [2, 1.8]);
});

test('direct comparison uses shared GP only, while profiles and tables retain each team’s own samples', () => {
  const mixed = [...rounds,
    race(3, { a: { alice: [stop(1600)], bob: [] }, b: { dan: [] } }),
    race(4, { a: { alice: [stop(2800)], eve: [stop(2700)] }, b: { bob: [stop(1900)] } }),
  ];
  for (const teams of [['a', 'b'], ['a', 'b', 'c']]) {
    const { a } = teamPitStats(mixed, [2, 3, 4, 5], teams);
    assert.deepEqual(a.stats.team_pit_form, teams.length === 2 ? [4, null, 2.75, null] : [4, null, null, null]);
    assert.equal(a.total, 4);
  }
  for (const teams of [['a'], ['a', 'b', 'c', 'd']]) {
    const { a } = teamPitStats(mixed, [2, 3, 4], teams);
    assert.deepEqual(a.stats.team_pit_form, [4, 1.6, 2.75]);
    assert.equal(a.gapSamples, 2);
    assert.equal(a.bothSamples, 2);
    assert.equal(a.races, 3);
  }
  const duel = duelPitStats(mixed, 'a', pair);
  assert.equal(duel.total, 3);
  assert.equal(duel.races, 2);
  assert.deepEqual(duel.stats, duelPitStats(rounds, 'a', pair).stats);
});

test('stop ties across teams, within a team and equal per-GP medians have distinct outcomes', () => {
  const tied = [
    race(1, { a: { alice: [stop(2100)], bob: [stop(2100)] }, b: { dan: [stop(3000)] } }),
    race(2, { a: { alice: [stop(1999), stop(2200)], bob: [stop(2000)] }, b: { dan: [stop(1999)] } }),
  ];
  const duel = duelPitStats(tied, 'a', pair);
  assert.equal(duel.ties, 1);
  assert.deepEqual(duel.stats.duel_pit_wins, [0, 1]);
  assert.deepEqual(duel.stats.duel_pit_fastest_wins, [0, 0]);
  assert.deepEqual(duel.stats.duel_pit_median, [2.1, 2.05]);
  const { a, b } = teamPitStats(tied, [1, 2], ['a', 'b']);
  assert.equal(a.stats.team_pit_wins, 1);
  assert.equal(b.stats.team_pit_wins, 0);
  assert.equal(b.stats.team_pit_median, 2.4995);
});

test('missing points or lap never mean zero or invalidate other measures', () => {
  const input = [race(1, { a: { alice: [stop(2120, 30, null), stop(2100, null)], bob: [stop(3000)] }, b: { dan: [stop(2999)] } })];
  const { a, b } = teamPitStats(input, [1], ['a', 'b']);
  assert.equal(a.stats.team_pit_points, null);
  assert.equal(a.stats.team_pit_under_three_pct, 66.7);
  assert.equal(b.stats.team_pit_spread, null);
  const duel = duelPitStats(input, 'a', pair);
  assert.deepEqual(duel.stats.duel_pit_first_lap, [null, 12]);
  assert.deepEqual(duel.stats.duel_pit_points, [null, 0]);
  assert.deepEqual(duel.stats.duel_pit_wins, [1, 0]);
});

test('unpublished, failed, unmapped, invalid and conflicting rounds never become zero-second stops or wins', () => {
  for (const input of [
    ...['pending', 'failed', 'unmatched'].map(state => [{ ...rounds[0], state }]),
    [race(1, { a: { alice: [stop(0)], bob: [stop(1900)] } })],
    [rounds[0], rounds[0]],
    [],
  ]) {
    const { a } = teamPitStats(input, [1], ['a']);
    assert.equal(a.races, 0);
    assert.equal(a.stats.team_pit_median, null);
    assert.equal(a.stats.team_pit_wins, null);
    assert.deepEqual(a.stats.team_pit_form, [null]);
    const duel = duelPitStats(input, 'a', pair);
    assert.equal(duel.races, 0);
    assert.deepEqual(duel.stats.duel_pit_wins, [null, null]);
    assert.deepEqual(duel.stats.duel_pit_first_lap, [null, null]);
  }
});

test('both views can reuse a frozen response and independently recover on replacement', () => {
  function freeze(value) {
    if (value && typeof value === 'object') {
      Object.values(value).forEach(freeze);
      Object.freeze(value);
    }
    return value;
  }
  const first = freeze(structuredClone(rounds));
  const replacement = freeze([race(1, { a: { alice: [stop(1610)], bob: [stop(1950)] } })]);
  for (const [source, fastest] of [[first, 1.8], [replacement, 1.61], [first, 1.8]]) {
    const { a } = teamPitStats(source, [1], ['a']);
    assert.equal(a.stats.team_pit_fastest, fastest);
    assert.equal(duelPitStats(source, 'a', pair).stats.duel_pit_fastest[0], fastest);
  }
});

test('malformed team envelopes cannot distort field comparisons', () => {
  for (const teams of [null, [], { a: null }, { a: [] }, { a: { alice: null, bob: [] } }, { a: rounds[0].teams.a, b: null }]) {
    const broken = [race(1, teams), rounds[1]];
    assert.equal(teamPitStats(broken, [1, 2], ['a']).a.stats.team_pit_median, 4);
    assert.deepEqual(duelPitStats(broken, 'a', pair).stats.duel_pit_wins, [0, 1]);
  }
});
