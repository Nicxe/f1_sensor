const version = new URL(import.meta.url).searchParams.get('v');
const load = path => import(`${path}${version ? `?v=${encodeURIComponent(version)}` : ''}`);
const [{ source, spoilerState }, { number, positiveInteger }, { progressionColor }, { teamStatisticsFields, teamStatisticsSources }] = await Promise.all([
  load('./data.js'), load('./semantics.js'), load('./season-data.js'), load('./catalog.js'),
]);

const { teamPitStats } = await load('./pit-comparisons.js');

const GP = 'team_gp_stats', SPRINT = 'team_sprint_stats', QUALIFYING = 'team_qualifying', STANDINGS = 'constructor_standings';
const list = value => Array.isArray(value) ? value : [];
const known = value => value !== null && value !== undefined;
const rounded = (value, precision = 2) => Number(value.toFixed(precision));
const sum = values => values.length && values.every(Number.isFinite) ? rounded(values.reduce((a, b) => a + b, 0), 6) : null;
const count = (items, matches) => items.length ? items.filter(matches).length : null;
const percentage = (part, total) => known(part) && total > 0 ? rounded(100 * part / total, 1) : null;
const classified = car => car.classified === true || positiveInteger(car.position) !== null;
const knownClassification = car => classified(car) || car.classified === false;
const podium = car => classified(car) && car.position <= 3;
const scores = car => car.points > 0;
const validStatus = car => ['finished', 'dnf', 'dns', 'dsq'].includes(car.status);
const started = car => ['finished', 'dnf'].includes(car.status);
const both = (cars, test) => cars.length === 2 && cars.every(test);
const oneTwo = cars => both(cars, classified) && cars.some(car => car.position === 1) && cars.some(car => car.position === 2);

function longestStreak(rounds, test) {
  let best = 0, current = 0, previous = null;
  for (const round of rounds) {
    if (round.round !== previous + 1) current = 0;
    current = test(round) ? current + 1 : 0;
    best = Math.max(best, current);
    previous = round.round;
  }
  return rounds.length ? best : null;
}

// A constructor may enter a substitute or swap drivers during the year. Attribute
// each car to the team that entered it in that session, including sprint-only starts.
function driverContributions(rounds, total) {
  const drivers = new Map();
  for (const weekend of rounds) {
    for (const session of ['gp', 'sprint']) {
      for (const car of weekend[session]) {
        if (!car.id) continue;
        if (!drivers.has(car.id)) drivers.set(car.id, { id: car.id, code: car.code || car.id, rounds: new Set(), gp: [], sprint: [] });
        const driver = drivers.get(car.id);
        driver.rounds.add(weekend.round);
        driver[session].push(car.points);
      }
    }
  }
  return [...drivers.values()].map(({ id, code, rounds: starts, gp, sprint }) => {
    const gp_points = gp.length ? sum(gp) : 0, sprint_points = sprint.length ? sum(sprint) : 0;
    const points = total === null ? null : sum([gp_points, sprint_points]);
    return { id, code, rounds: starts.size, gp_points, sprint_points, points, share: percentage(points, total) };
  }).sort((a, b) => (b.points ?? -1) - (a.points ?? -1) || a.id.localeCompare(b.id));
}

function teamRound(weekend, id) {
  const { round, race_name, winner_laps, sprint_scheduled } = weekend;
  const gp = weekend.gp.get(id) ?? [], sprint = weekend.sprint.get(id) ?? [], qualifying = weekend.qualifying.get(id) ?? [];
  // A lone result still counts for per-car measures. It cannot establish a
  // two-car score, a scoreless weekend, or the percentage earned by a driver.
  const gp_points = gp.length === 2 ? sum(gp.map(car => car.points)) : null;
  const sprint_points = sprint_scheduled === false ? 0 : sprint.length === 2 ? sum(sprint.map(car => car.points)) : null;
  return { round, race_name, winner_laps, sprint_scheduled, gp, qualifying, sprint, gp_points, sprint_points, points: sum([gp_points, sprint_points]) };
}

function statistics(team, weekends, standing, options, complete) {
  const rounds = weekends.map(weekend => teamRound(weekend, team.id));
  const gp = rounds.flatMap(row => row.gp), sprint = rounds.flatMap(row => row.sprint), qualifying = rounds.flatMap(row => row.qualifying);
  const completed = gp.filter(classified), positions = completed.map(car => car.position);
  const statuses = gp.filter(validStatus), starts = gp.filter(started), sprintStatuses = sprint.filter(validStatus);
  const timed = gp.filter(car => typeof car.fastest === 'boolean');
  const sprintRounds = rounds.filter(row => row.sprint_scheduled !== false);
  const total = complete ? sum(rounds.map(row => row.points)) : null;
  const points = options.period === 'season' ? number(standing?.points) : total;
  const sprintTotal = complete ? sum(sprintRounds.map(row => row.sprint_points)) : null;
  const ranked = total === null ? [] : [...rounds].sort((a, b) => a.points - b.points);
  const best = ranked.at(-1), worst = ranked[0];
  const samples = { team_fastest_laps: timed.length, team_finish_rate: starts.length };
  function average(metric, values, precision = 2) {
    const valid = values.filter(Number.isFinite);
    samples[metric] = valid.length;
    return valid.length ? rounded(sum(valid) / valid.length, precision) : null;
  }
  function pairs(metric, session, eligible, matches) {
    const pairs = rounds.map(row => row[session]).filter(cars => both(cars, eligible));
    samples[metric] = pairs.length;
    return count(pairs, matches);
  }
  const knownPoints = car => Number.isFinite(car.points);
  const bothScore = cars => cars.every(scores);
  const q3Known = car => typeof car.q3 === 'boolean';
  const gains = [], distances = [];
  for (const row of rounds) {
    for (const car of row.gp) {
      const q = row.qualifying.find(item => item.id && item.id === car.id);
      if (q?.position && classified(car)) gains.push(q.position - car.position);
      if (started(car) && Number.isFinite(car.laps) && row.winner_laps > 0) distances.push([car.laps, row.winner_laps]);
    }
  }
  samples.team_distance_pct = distances.length;
  const stats = {
    team_position: options.period === 'season' ? positiveInteger(standing?.position) : null,
    team_points: points,
    team_gp_points: complete ? sum(rounds.map(row => row.gp_points)) : null,
    team_sprint_points: sprintTotal,
    team_wins: count(gp.filter(knownClassification), car => car.position === 1),
    team_podiums: count(gp.filter(knownClassification), podium),
    team_fastest_laps: count(timed, car => car.fastest),
    team_best_finish: positions.length ? Math.min(...positions) : null,
    team_avg_finish: average('team_avg_finish', positions),
    team_avg_points: total === null ? null : average('team_avg_points', rounds.map(row => row.points)),
    team_one_two: pairs('team_one_two', 'gp', knownClassification, oneTwo),
    team_double_podium: pairs('team_double_podium', 'gp', knownClassification, cars => cars.every(podium)),
    team_both_points: pairs('team_both_points', 'gp', knownPoints, bothScore),
    team_one_points: pairs('team_one_points', 'gp', knownPoints, cars => cars.filter(scores).length === 1),
    team_no_points: pairs('team_no_points', 'gp', knownPoints, cars => !cars.some(scores)),
    team_scoreless_weekends: total === null ? null : count(rounds, row => row.points === 0),
    team_both_classified: pairs('team_both_classified', 'gp', knownClassification, cars => cars.every(classified)),
    team_dnf: count(statuses, car => car.status === 'dnf'),
    team_dns: count(statuses, car => car.status === 'dns'),
    team_dsq: count(statuses, car => car.status === 'dsq'),
    team_unknown: count(gp, car => !validStatus(car)),
    team_unclassified: count(gp.filter(knownClassification), car => car.classified === false),
    team_double_dnf: pairs('team_double_dnf', 'gp', validStatus, cars => cars.every(car => car.status === 'dnf')),
    team_finish_rate: percentage(count(starts, car => car.status === 'finished'), starts.length),
    team_laps: complete && rounds.every(row => row.gp.length === 2) ? sum(gp.map(car => car.laps)) : null,
    team_distance_pct: percentage(sum(distances.map(([laps]) => laps)), sum(distances.map(([, laps]) => laps))),
    team_finish_streak: rounds.some(row => both(row.gp, validStatus)) ? longestStreak(rounds, row => both(row.gp, car => car.status === 'finished')) : null,
    team_qualifying_first: count(qualifying.filter(car => car.position), car => car.position === 1),
    team_avg_qualifying: average('team_avg_qualifying', qualifying.map(car => car.position)),
    team_q2: count(qualifying.filter(car => typeof car.q2 === 'boolean'), car => car.q2),
    team_q3: count(qualifying.filter(q3Known), car => car.q3),
    team_both_q3: pairs('team_both_q3', 'qualifying', q3Known, cars => cars.every(car => car.q3)),
    team_front_row: pairs('team_front_row', 'gp', car => car.grid > 0, cars => cars.some(car => car.grid === 1) && cars.some(car => car.grid === 2)),
    team_qualifying_gain: average('team_qualifying_gain', gains),
    team_qualifying_gap: average('team_qualifying_gap', qualifying.map(car => Number.isFinite(car.gap_ms) ? car.gap_ms / 1000 : null), 3),
    team_sprint_wins: count(sprint.filter(knownClassification), car => car.position === 1),
    team_sprint_podiums: count(sprint.filter(knownClassification), podium),
    team_sprint_one_two: pairs('team_sprint_one_two', 'sprint', knownClassification, oneTwo),
    team_sprint_both_points: pairs('team_sprint_both_points', 'sprint', knownPoints, bothScore),
    team_sprint_dnf: count(sprintStatuses, car => car.status === 'dnf'),
    team_sprint_unknown: count(sprint, car => !validStatus(car)),
    team_sprint_share: percentage(sprintTotal, points),
    team_best_weekend: best?.points ?? null,
    team_worst_weekend: worst?.points ?? null,
    team_points_streak: total === null ? null : longestStreak(rounds, row => row.points > 0),
    team_scoreless_streak: total === null ? null : longestStreak(rounds, row => row.points === 0),
  };
  return { ...team, stats, samples, rounds, best_weekend: best, worst_weekend: worst, drivers: options.show_drivers ? driverContributions(rounds, total) : [] };
}

function indexRounds(product) {
  const index = new Map();
  for (const row of list(product?.attributes.rounds)) {
    const round = positiveInteger(row?.round);
    if (!round || index.has(round)) continue;
    const teams = new Map();
    for (const team of list(row.teams)) {
      if (team?.id) teams.set(team.id, list(team.cars).filter(car => car?.id));
    }
    index.set(round, { round, race_name: row.race_name, winner_laps: positiveInteger(row.winner_laps),
      sprint_scheduled: typeof row.sprint_scheduled === 'boolean' ? row.sprint_scheduled : null, teams });
  }
  return index;
}

function periodRounds(allRounds, { period, start_round, end_round }) {
  if (period === 'custom') {
    const first = positiveInteger(start_round), last = positiveInteger(end_round);
    if (start_round && !allRounds.some(item => item.round === first) || end_round && !allRounds.some(item => item.round === last)) return [];
    return allRounds.filter(item => (!first || item.round >= first) && (!last || item.round <= last));
  }
  const last = { last_3: 3, last_5: 5, last_10: 10 }[period];
  return last ? allRounds.slice(-last) : allRounds;
}

function orderRows(rows, sort, direction) {
  rows.sort((a, b) => {
    const x = a.stats[sort], y = b.stats[sort];
    if (known(x) !== known(y)) return known(x) ? -1 : 1;
    const standing = sort === 'team_points' && a.stats.team_position && b.stats.team_position
      ? a.stats.team_position - b.stats.team_position : 0;
    return (x - y) * (direction === 'asc' ? 1 : -1) || standing || a.id.localeCompare(b.id);
  });
}

function presentationFor(presentation, selected, size) {
  if (presentation === 'auto') {
    if (!selected.length) return 'table';
    if (selected.length === 1) return 'profile';
    return selected.length <= 3 ? 'comparison' : 'table';
  }
  return presentation === 'comparison' && size > 3 ? 'table' : presentation;
}

// Run only for a visible comparison with a verified response. Keep the
// normal results and their denominators independent of pit stop coverage.
export function addTeamPitStats(model, rounds) {
  const { rows, sort, direction, presentation } = model;
  // A corrected result can change the lineup without adding a round.
  const published = new Map(rounds.map(race => [race?.round, race]));
  for (const row of rows) {
    for (const { round, gp } of row.rounds) {
      const race = published.get(round);
      const cars = race?.teams?.[row.id];
      if (cars && ['ready', 'stale'].includes(race.state)
        && (Object.keys(cars).length !== gp.length || gp.some(car => !Object.hasOwn(cars, car.id)))) {
        model.pits.status = 'unavailable';
        return;
      }
    }
  }
  // Missing saved selections must still participate in the common GP window.
  const ids = model.selected.length ? model.selected : rows.map(row => row.id);
  const stats = teamPitStats(rounds, model.rounds.map(item => item.round), ids, [2, 3].includes(model.selected.length));
  for (const row of rows) {
    row.pits = stats[row.id];
    Object.assign(row.stats, row.pits.stats);
    row.samples.team_pit_both_fast = row.pits.bothSamples;
    row.samples.team_pit_gap = row.pits.gapSamples;
  }
  if (presentation === 'table' && sort?.startsWith('team_pit_')) orderRows(rows, sort, direction);
}

export function teamStatisticsModel(hass, entry, module, selection = {}) {
  const options = { ...module.options, ...selection };
  const { period, selected, direction } = options;
  const fields = teamStatisticsFields(module, period);
  const sort = fields.includes(options.sort) && options.sort !== 'team_pit_form' ? options.sort
    : fields.find(field => field !== 'team_pit_form');
  const wanted = teamStatisticsSources({ ...module, options });
  const clear = spoilerState(hass, entry, options.spoilers) === 'clear';
  const products = clear ? wanted.map(key => source(hass, entry, key)) : [];
  const years = products.filter(item => item.status === 'available').map(item => positiveInteger(item.attributes.season)).filter(year => year >= 1950);
  const season = years.length ? Math.max(...years) : null;
  const current = new Map(products.filter(item => item.status === 'available' && item.data_status !== 'stale'
    && season && positiveInteger(item.attributes.season) === season).map(item => [item.key, item]));
  const primary = current.get(GP) ?? current.get(STANDINGS) ?? current.values().next().value ?? products[0];
  const gp = indexRounds(current.get(GP)), sprints = indexRounds(current.get(SPRINT)), qualifying = indexRounds(current.get(QUALIFYING));
  // All constructors share the same completed GP window, even if a car or an
  // entire team is missing. A sprint before Sunday's race cannot shift it.
  const allRounds = [...gp.values()].map(({ round, race_name }) => ({ round, race_name })).sort((a, b) => a.round - b.round);
  const rounds = periodRounds(allRounds, options);
  const complete = rounds.every(({ round }, i) =>
    i === 0 ? period !== 'season' || round === 1 : round === rounds[i - 1].round + 1);
  const invalidRange = period === 'custom' && allRounds.length > 0 && !rounds.length;
  const weekends = rounds.map(({ round }) => {
    const { teams, ...info } = gp.get(round);
    return { ...info, gp: teams, qualifying: qualifying.get(round)?.teams ?? new Map(), sprint: sprints.get(round)?.teams ?? new Map(),
      sprint_scheduled: sprints.has(round) ? true : info.sprint_scheduled };
  });
  const sprintScheduled = weekends.some(item => item.sprint_scheduled) ? true
    : weekends.length && weekends.every(item => item.sprint_scheduled === false) ? false : null;

  const table = current.get(STANDINGS)?.attributes;
  const standingsRound = positiveInteger(table?.round);
  const latest = allRounds.at(-1)?.round;
  const aligned = standingsRound && (!latest || latest === standingsRound);
  const standings = new Map(), names = new Map();
  for (const row of list(table?.constructor_standings)) {
    const id = row?.Constructor?.constructorId;
    if (!id) continue;
    names.set(id, row.Constructor.name || id);
    if (aligned) standings.set(id, row);
  }
  for (const race of list(current.get(GP)?.attributes.rounds)) {
    for (const team of list(race?.teams)) {
      if (team?.id && !names.has(team.id)) names.set(team.id, team.name || team.id);
    }
  }
  const teams = [...names].map(([id, name], index) => ({ id, name, color: progressionColor(true, { id, name }, index) }));
  const shown = selected.length ? selected.map(id => teams.find(item => item.id === id)).filter(Boolean) : teams;
  const missingTeams = selected.filter(id => !names.has(id));
  const presentation = presentationFor(options.presentation, selected, shown.length);
  const rows = invalidRange ? [] : shown.map(team => statistics(team, weekends, standings.get(team.id), options, complete));
  if (presentation === 'table' && sort) orderRows(rows, sort, direction);

  const missingSources = wanted.filter(key => !current.has(key) && !(key === SPRINT && sprintScheduled === false));
  const incompleteGroups = [];
  if (table && (!aligned || shown.some(team => !standings.has(team.id)))) incompleteGroups.push(STANDINGS);
  if (current.has(GP) && (!complete
    || rows.some(row => row.rounds.some(item => item.gp.length !== 2 || item.gp.some(car => !knownClassification(car) || !known(car.points)))))) incompleteGroups.push(GP);
  if (current.has(SPRINT) && rows.some(row => row.rounds.some(item => item.sprint_scheduled !== false &&
      (item.sprint.length !== 2 || item.sprint.some(car => !knownClassification(car) || !known(car.points)))))) incompleteGroups.push(SPRINT);
  if (current.has(QUALIFYING) && rows.some(row => row.rounds.some(item => item.qualifying.length !== 2))) incompleteGroups.push(QUALIFYING);
  return { source: primary, context: { season, round: rounds.at(-1)?.round ?? standingsRound }, season, standingsRound, sprintScheduled,
    teams, rows, allRounds, rounds, invalidRange, selected, period, visibleFields: fields, sort, direction, presentation, selection: options, missingTeams, missingSources, incompleteGroups };
}
