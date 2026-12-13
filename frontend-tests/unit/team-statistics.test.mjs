import assert from 'node:assert/strict';
import test from 'node:test';
import { normalizeConfig } from '../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/config.js';
import { MODULES, teamStatisticsSources } from '../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/catalog.js';
import { teamStatisticsModel } from '../../custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/team-statistics.js';

const gp = 'team_gp_stats', sprint = 'team_sprint_stats', qualifying = 'team_qualifying', standings = 'constructor_standings';
const full = MODULES.team_statistics.fields;
const car = (id, position, points, extra = {}) => ({ id, code: id.toUpperCase(), position, classified: position !== null,
  status: 'finished', points, grid: position, fastest: false, laps: 60, ...extra });
const team = (id, ...cars) => ({ id, name: id.toUpperCase(), cars });
const round = (round, ...teams) => ({ round, race_name: 'Race ' + round, winner_laps: 60, sprint_scheduled: false, teams });
const standing = (id, position, points) => ({ Constructor: { constructorId: id, name: id.toUpperCase() }, position: String(position), points: String(points) });
const published = attributes => ({ status: 'ready', data: { status: 'ready', source: 'published', payload: { state: 1, attributes } } });

function setup(fields = full, options = {}) {
  const module = normalizeConfig({ modules: [{ type: 'team_statistics', fields, options }] }).modules[0];
  const races = [
    { ...round(1, team('a', car('alice', 1, 25, { fastest: true }), car('bob', 2, 18)), team('b', car('dan', 3, 15), car('eve', 4, 12))), sprint_scheduled: true },
    round(2, team('a', car('alice', 3, 15), car('chris', null, 0, { status: 'dnf', laps: 30, fastest: null })), team('b', car('dan', 1, 25), car('bob', 2, 18))),
    round(3, team('a', car('alice', null, 0, { status: 'dns', laps: 0 }), car('chris', null, 0, { status: 'unknown_status', laps: 0 })), team('b', car('dan', 1, 25), car('bob', 2, 18))),
  ];
  const sprints = [round(1, team('a', car('bob', 1, 8), car('alice', 2, 7)), team('b', car('dan', 3, 6), car('eve', 4, 5)))];
  const sessions = [round(1, team('a',
    { id: 'alice', position: 1, q2: true, q3: true, gap_ms: 0 },
    { id: 'bob', position: 4, q2: true, q3: true, gap_ms: 250 }))];
  const table = { season: '2026', round: '3', constructor_standings: [standing('b', 1, 124), standing('a', 2, 70)] };
  const entry = { entry_id: 'main', entities: {}, data_api: { enabled: [gp, standings, sprint, qualifying] }, card_data: {
    session_context: published({ no_spoiler: false }), [gp]: published({ season: 2026, rounds: races }), [standings]: published(table),
    [sprint]: published({ season: 2026, rounds: sprints }), [qualifying]: published({ season: 2026, rounds: sessions }),
  } };
  const model = selection => teamStatisticsModel({}, entry, module, selection);
  return { module, entry, model, table, races, sprints, sessions };
}

test('sources follow selected fields and period without loading sprint or qualifying from a hidden sort', () => {
  const module = normalizeConfig({ modules: [{ type: 'team_statistics' }] }).modules[0];
  assert.deepEqual(teamStatisticsSources(module), [gp, standings]);
  for (const [fields, options, extra] of [
    [['team_position'], { sort: 'team_sprint_points' }, []],
    [['team_points'], { period: 'last_3' }, [sprint]],
    [['team_gp_points'], { period: 'last_3' }, []],
    [['team_q2', 'team_avg_qualifying', 'team_sprint_dnf'], {}, [qualifying, sprint]],
    [['team_best_weekend'], {}, [sprint]],
    [['team_dnf'], { show_drivers: true }, [sprint]],
    [['team_wins'], { show_rounds: true }, [sprint]],
  ]) assert.deepEqual(teamStatisticsSources({ fields, options }), [gp, standings, ...extra]);
  assert.equal(setup(['team_position'], { sort: 'team_qualifying_gain' }).model().sort, 'team_position');
});

test('one team keeps every driver change, GP, sprint, qualifying and official points separate', () => {
  const { model } = setup(full, { selected: ['a'], show_drivers: true });
  const result = model();
  assert.equal(result.presentation, 'profile');
  assert.deepEqual(result.incompleteGroups, [qualifying]);
  const [row] = result.rows;
  assert.equal(row.id, 'a');
  assert.deepEqual(row.stats, {
    team_position: 2, team_points: 70, team_gp_points: 58, team_sprint_points: 15,
    team_wins: 1, team_podiums: 3, team_fastest_laps: 1, team_best_finish: 1, team_avg_finish: 2,
    team_avg_points: 24.33, team_one_two: 1, team_double_podium: 1, team_both_points: 1, team_one_points: 1, team_no_points: 1,
    team_scoreless_weekends: 1, team_both_classified: 1, team_dnf: 1, team_dns: 1, team_dsq: 0, team_unknown: 1,
    team_unclassified: 3, team_double_dnf: 0, team_finish_rate: 75, team_laps: 210, team_distance_pct: 87.5,
    team_finish_streak: 1, team_qualifying_first: 1, team_avg_qualifying: 2.5, team_q2: 2, team_q3: 2,
    team_both_q3: 1, team_front_row: 1, team_qualifying_gain: 1, team_qualifying_gap: 0.125,
    team_sprint_wins: 1, team_sprint_podiums: 2, team_sprint_one_two: 1, team_sprint_both_points: 1,
    team_sprint_dnf: 0, team_sprint_unknown: 0, team_sprint_share: 21.4, team_best_weekend: 58,
    team_worst_weekend: 0, team_points_streak: 2, team_scoreless_streak: 1,
  });
  assert.equal(row.best_weekend.round, 1);
  assert.equal(row.worst_weekend.round, 3);
  assert.equal(row.samples.team_fastest_laps, 5);
  assert.equal(row.samples.team_finish_rate, 4);
  assert.equal(row.samples.team_qualifying_gap, 2);
  assert.deepEqual(row.drivers.map(({ id, rounds, points, share }) => [id, rounds, points, share]),
    [['alice', 3, 47, 64.4], ['bob', 1, 26, 35.6], ['chris', 2, 0, 0]]);
  assert.deepEqual(row.rounds.map(item => item.points), [58, 15, 0]);
  assert.equal(model({ selected: ['b'] }).rows[0].drivers.find(car => car.id === 'bob').points, 36);
  assert.equal(model({ period: 'last_3' }).rows[0].stats.team_sprint_share, 20.5);
});

test('temporary choices preserve saved order in comparisons and never replace a missing team', () => {
  const { model, table, module } = setup(full, { selected: ['a', 'b'] });
  assert.equal(model().presentation, 'comparison');
  assert.deepEqual(model().rows.map(row => row.id), ['a', 'b']);
  const all = model({ selected: [] });
  assert.equal(all.presentation, 'table');
  assert.deepEqual(all.rows.map(row => row.id), ['b', 'a']);
  assert.deepEqual(model({ presentation: 'table', direction: 'asc' }).rows.map(row => row.id), ['a', 'b']);
  assert.deepEqual(model({ selected: ['gone'] }).rows, []);
  assert.deepEqual(model({ selected: ['b', 'gone'] }).missingTeams, ['gone']);
  assert.deepEqual(module.options.selected, ['a', 'b']);
  for (const id of ['c', 'd', 'e', 'f']) table.constructor_standings.push(standing(id, table.constructor_standings.length + 1, 0));
  assert.equal(model({ selected: [] }).rows.length, 6);
  assert.equal(model({ selected: ['b', 'a', 'c'] }).presentation, 'comparison');
  assert.equal(model({ selected: ['b', 'a', 'c', 'd'], presentation: 'comparison' }).presentation, 'table');
  for (const direction of ['asc', 'desc']) {
    assert.deepEqual(model({ selected: [], sort: 'team_dnf', direction }).rows.slice(-4).map(row => row.id), ['c', 'd', 'e', 'f']);
  }
});

test('GP windows sort by round, include only matching weekends and never use the championship table for a filtered period', () => {
  const { model, races, sprints, table } = setup(full, { selected: ['a'] });
  for (let i = 4; i <= 12; i++) races.unshift(round(i, team('a', car('alice', 1, 25), car('bob', 2, 18))));
  table.round = '12';
  sprints.push(round(13, team('a', car('bob', 1, 8), car('alice', 2, 7))));
  for (const size of [3, 5, 10]) {
    const result = model({ period: 'last_' + size });
    assert.equal(result.rounds.length, size);
    assert.equal(result.rounds[0].round, 13 - size);
    assert.equal(result.rounds.at(-1).round, 12);
    assert.equal(result.rows[0].stats.team_position, null);
    assert.equal(result.rows[0].stats.team_points, 43 * Math.min(size, 9));
    assert.equal(result.rows[0].stats.team_sprint_points, null);
    assert.equal(result.sprintScheduled, false);
  }
  const custom = model({ period: 'custom', start_round: '1', end_round: '2' });
  assert.equal(custom.rows[0].stats.team_points, 73);
  for (const [start_round, end_round] of [['3', '2'], ['x', '2'], ['', '13']]) {
    const invalid = model({ period: 'custom', start_round, end_round });
    assert.equal(invalid.invalidRange, true);
    assert.deepEqual(invalid.rows, []);
  }
});

test('a missing opening GP makes season totals incomplete but leaves an explicit later range usable', () => {
  const { model, races, sprints } = setup(['team_points', 'team_gp_points'], { selected: ['a'], show_drivers: true });
  const firstGP = races.shift(), firstSprint = sprints.shift();
  const season = model();
  assert.deepEqual(season.incompleteGroups, [gp]);
  const { stats, drivers } = season.rows[0];
  assert.equal(stats.team_points, 70);
  assert.equal(stats.team_gp_points, null);
  assert.ok(drivers.length && drivers.every(driver => driver.points === null && driver.share === null));

  const later = model({ period: 'custom', start_round: '2', end_round: '3' });
  assert.deepEqual(later.incompleteGroups, []);
  assert.equal(later.rows[0].stats.team_gp_points, 15);
  assert.equal(later.rows[0].stats.team_points, 15);
  assert.deepEqual(later.rows[0].drivers.map(driver => driver.points), [15, 0]);

  races.unshift(firstGP);
  sprints.unshift(firstSprint);
  const recovered = model();
  assert.deepEqual(recovered.incompleteGroups, []);
  assert.equal(recovered.rows[0].stats.team_gp_points, 58);
  assert.deepEqual(recovered.rows[0].drivers.map(driver => driver.points), [47, 26, 0]);
});

test('unknowns cannot turn into zeroes, missing sprint coverage differs from a non-sprint weekend', () => {
  const { model, entry, races } = setup(full, { selected: ['a'], period: 'last_3' });
  entry.card_data[sprint].data.status = 'stale';
  let result = model();
  assert.deepEqual(result.missingSources, [sprint]);
  assert.equal(result.rows[0].stats.team_points, null);
  assert.equal(result.rows[0].stats.team_gp_points, 58);
  assert.equal(result.rows[0].stats.team_sprint_points, null);
  assert.equal(result.rows[0].stats.team_scoreless_weekends, null);
  assert.equal(result.rows[0].stats.team_avg_points, null);
  const drivers = model({ show_drivers: true }).rows[0].drivers;
  assert.ok(drivers.length && drivers.every(driver => driver.points === null && driver.share === null));
  result = model({ period: 'custom', start_round: '2' });
  assert.deepEqual(result.missingSources, []);
  assert.equal(result.rows[0].stats.team_points, 15);
  assert.equal(result.rows[0].stats.team_sprint_dnf, null);
  races[1].sprint_scheduled = null;
  assert.equal(model({ period: 'custom', start_round: '2' }).rows[0].stats.team_points, null);
  races[0].teams[0].cars[0].points = null;
  assert.equal(model().rows[0].stats.team_gp_points, null);
});

test('unclassified, unknown, disqualified and classified retirements are independent of reaching the flag', () => {
  const { model, races } = setup(full, { selected: ['a'] });
  races.splice(0, 3,
    round(1, team('a', car('alice', 14, 0, { status: 'dnf' }), car('bob', null, 0, { status: 'dnf' }))),
    round(2, team('a', car('chris', null, 0, { status: 'dsq' }))),
    round(3, team('a', car('alice', null, 0, { status: 'unknown_status', classified: null }))));
  const { stats, samples } = model().rows[0];
  assert.equal(stats.team_dnf, 2);
  assert.equal(stats.team_double_dnf, 1);
  assert.equal(stats.team_unclassified, 2);
  assert.equal(stats.team_avg_finish, 14);
  assert.equal(stats.team_finish_rate, 0);
  assert.equal(stats.team_dsq, 1);
  assert.equal(stats.team_unknown, 1);
  assert.equal(stats.team_no_points, 1);
  assert.equal(samples.team_no_points, 1);
  assert.ok(model().incompleteGroups.includes(gp));
  for (const field of ['team_laps', 'team_avg_points', 'team_gp_points', 'team_scoreless_weekends']) assert.equal(stats[field], null, field);
  const unknown = model({ period: 'custom', start_round: '3' }).rows[0].stats;
  for (const field of ['team_dnf', 'team_dsq', 'team_unclassified', 'team_finish_rate', 'team_double_dnf', 'team_both_points']) assert.equal(unknown[field], null, field);
});

test('published seasons, standings rounds and spoiler states cannot leak into one another', () => {
  const { model, entry, table } = setup(full, { selected: ['a'] });
  table.round = '2';
  assert.equal(model().rows[0].stats.team_points, null);
  assert.ok(model().incompleteGroups.includes(standings));
  entry.card_data[qualifying].data.payload.attributes.season = 2025;
  assert.equal(model().rows[0].stats.team_avg_qualifying, null);
  assert.ok(model().missingSources.includes(qualifying));
  table.season = '2027';
  assert.equal(model().season, 2027);
  assert.equal(model().rows[0].stats.team_dnf, null);
  assert.ok(model().missingSources.includes(gp));
  assert.deepEqual(model({ spoilers: 'hide' }).teams, []);
  for (const no_spoiler of [true, null]) {
    entry.card_data.session_context.data.payload.attributes.no_spoiler = no_spoiler;
    assert.deepEqual(model().rows, []);
    assert.deepEqual(model().teams, []);
    assert.deepEqual(model().rounds, []);
  }
});
