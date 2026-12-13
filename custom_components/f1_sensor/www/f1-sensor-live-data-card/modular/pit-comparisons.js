// Calculate in milliseconds, preserving half milliseconds and exact ties.
function median(values) {
  if (!values.length) return null;
  const sorted = [...values].sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  return sorted.length % 2 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2;
}

const seconds = ms => ms === null ? null : ms / 1000;
const times = stops => stops.map(stop => stop.time_ms);
const sum = values => values.reduce((total, value) => total + value, 0);
const average = values => values.length ? Number((sum(values) / values.length).toFixed(2)) : null;
const count = (values, test) => values.length ? values.filter(test).length : null;
const share = (values, test) => values.length ? Number((100 * count(values, test) / values.length).toFixed(1)) : null;
const points = stops => stops.length && stops.every(stop => Number.isInteger(stop.points) && stop.points >= 0)
  ? sum(stops.map(stop => stop.points)) : null;

// All modules receive the same immutable season response. A retry or a new
// season supplies a new array. Old indexes expire with their responses.
const raceIndexes = new WeakMap();
const record = value => Boolean(value && typeof value === 'object' && !Array.isArray(value));

// Keep entrants on missing race tables so they still contribute to coverage.
// Derive the fastest stop and reference median before selecting teams or drivers.
function indexRaces(rounds) {
  if (!Array.isArray(rounds)) return new Map();
  if (raceIndexes.has(rounds)) return raceIndexes.get(rounds);
  const index = new Map();
  for (const race of rounds) {
    if (!Number.isInteger(race?.round) || race.round <= 0) continue;
    if (index.has(race.round)) {
      index.set(race.round, null);
      continue;
    }
    const { state, teams } = race;
    index.set(race.round, null);
    if (!record(teams) || !Object.values(teams).every(record)) continue;
    const cars = Object.values(teams).flatMap(team => Object.values(team));
    if (!cars.every(Array.isArray)) continue;
    index.set(race.round, { teams });
    if (state !== 'ready' && state !== 'stale') continue;
    const field = cars.flat();
    if (!field.length || field.some(stop => !Number.isInteger(stop?.time_ms) || stop.time_ms <= 0)) continue;
    const durations = times(field);
    const fastest = Math.min(...durations);
    const fastestCount = count(durations, time => time === fastest);
    index.set(race.round, {
      teams, state, fieldSize: field.length, fieldMedian: median(durations),
      // A tie between teammates still identifies one winning team.
      won: stops => count(stops, stop => stop.time_ms === fastest) === fastestCount,
    });
  }
  raceIndexes.set(rounds, index);
  return index;
}

function teamSample(race, id) {
  if (!race?.state || !Object.hasOwn(race.teams, id)) return null;
  const cars = Object.values(race.teams[id]);
  const stops = cars.flat();
  if (!stops.length) return null;
  const middle = median(times(stops));
  return {
    stops, middle, won: race.won(stops), stale: race.state === 'stale',
    gap: race.fieldSize > stops.length ? middle - race.fieldMedian : null,
    bothFast: cars.length === 2 && cars.every(car => car.length)
      ? cars.every(car => car.some(stop => stop.time_ms < 3000)) : null,
  };
}

function teamSummary(samples) {
  const races = samples.filter(Boolean);
  const stops = races.flatMap(race => race.stops);
  const durations = times(stops);
  const middle = median(durations);
  const gaps = races.map(race => race.gap).filter(Number.isFinite);
  const both = races.filter(race => race.bothFast !== null);
  const stats = {
    team_pit_median: seconds(middle),
    team_pit_fastest: stops.length ? seconds(Math.min(...durations)) : null,
    team_pit_slowest: stops.length ? seconds(Math.max(...durations)) : null,
    team_pit_under_two: count(durations, ms => ms < 2000),
    team_pit_under_three_pct: share(durations, ms => ms < 3000),
    team_pit_five_plus_pct: share(durations, ms => ms >= 5000),
    team_pit_wins: count(races, race => race.won),
    team_pit_points: points(stops),
    team_pit_spread: stops.length > 1 ? seconds(median(durations.map(ms => Math.abs(ms - middle)))) : null,
    team_pit_both_fast: count(both, race => race.bothFast),
    team_pit_gap: seconds(median(gaps)),
    team_pit_stops: stops.length || null,
    team_pit_races: races.length || null,
    team_pit_form: samples.map(sample => sample ? seconds(sample.middle) : null),
  };
  return { stats, total: samples.length, races: races.length, stops: stops.length, stale: races.filter(race => race.stale).length,
    bothSamples: both.length, gapSamples: gaps.length };
}

export function teamPitStats(rounds, selectedRoundNumbers, teamIds, compare = [2, 3].includes(teamIds.length)) {
  const index = indexRaces(rounds);
  const weekends = selectedRoundNumbers.map(number => {
    const samples = teamIds.map(id => teamSample(index.get(number), id));
    return compare && !samples.every(Boolean) ? null : samples;
  });
  return Object.fromEntries(teamIds.map((id, i) => [id, teamSummary(weekends.map(samples => samples?.[i]))]));
}

export function duelPitStats(rounds, constructorId, driverIds) {
  const paired = [...indexRaces(rounds).values()].filter(race => {
    const team = race?.teams?.[constructorId];
    return team && driverIds.length === 2 && driverIds[0] !== driverIds[1]
      && driverIds.every(id => Object.hasOwn(team, id));
  });
  const races = [];
  for (const race of paired) {
    if (!race.state) continue;
    const cars = driverIds.map(id => race.teams[constructorId][id]);
    if (cars.every(car => car.length)) races.push({ ...race, cars, medians: cars.map(car => median(times(car))) });
  }
  const drivers = [0, 1].map(i => {
    const stops = races.flatMap(race => race.cars[i]);
    const durations = times(stops);
    // An undated stop could precede every known lap for the same car.
    const laps = races.map(race => race.cars[i].map(stop => stop.lap))
      .filter(values => values.every(lap => Number.isInteger(lap) && lap > 0))
      .map(values => Math.min(...values));
    return { stops, durations, laps };
  });
  const stats = {
    duel_pit_median: drivers.map(car => seconds(median(car.durations))),
    duel_pit_fastest: drivers.map(car => races.length ? seconds(Math.min(...car.durations)) : null),
    duel_pit_slowest: drivers.map(car => races.length ? seconds(Math.max(...car.durations)) : null),
    duel_pit_wins: drivers.map((_, i) => count(races, race => race.medians[i] < race.medians[1 - i])),
    duel_pit_under_three: drivers.map(car => count(car.durations, ms => ms < 3000)),
    duel_pit_five_plus: drivers.map(car => count(car.durations, ms => ms >= 5000)),
    duel_pit_stops: drivers.map(car => car.stops.length || null),
    duel_pit_avg_stops: drivers.map((_, i) => average(races.map(race => race.cars[i].length))),
    duel_pit_total: drivers.map(car => races.length ? seconds(sum(car.durations)) : null),
    duel_pit_points: drivers.map(car => points(car.stops)),
    duel_pit_fastest_wins: drivers.map((_, i) => count(races, race => race.won(race.cars[i]))),
    duel_pit_first_lap: drivers.map(car => average(car.laps)),
  };
  return { stats, total: paired.length, races: races.length, stops: drivers.map(car => car.stops.length),
    stale: races.filter(race => race.state === 'stale').length, ties: races.filter(race => race.medians[0] === race.medians[1]).length,
    firstLapSamples: drivers.map(car => car.laps.length) };
}
