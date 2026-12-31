const { circuitDay, positiveInteger, publishedDate, seconds } = await import(`./semantics.js${new URL(import.meta.url).search}`);
const driver = row => typeof row?.driver_name === 'string' ? row.driver_name.trim() : '';

// Keep the calendar day independent of the length of a local day at DST changes.
export function dailyFactIndex(count, nowMs, timezone = 'UTC') {
  if (!Number.isInteger(count) || count < 2 || !Number.isFinite(nowMs)) return 0;
  const localDate = circuitDay(timezone, nowMs);
  const day = Math.floor((localDate ? Date.parse(localDate) : nowMs) / 86400000);
  return ((day % count) + count) % count;
}

// The provider supplies the latest races, newest first. Only the complete sample
// can support streaks. Individual results are always identified by season.
export function raceFacts(races, language = 'en') {
  if (!Array.isArray(races) || !races.length || races.length > 5) return [];
  const seen = new Set();
  for (const [index, race] of races.entries()) {
    const round = positiveInteger(race?.round);
    if (!round || !publishedDate(race.date) || String(race.season) !== race.date.slice(0, 4)
      || (index && race.date >= races[index - 1].date)) return [];
    const key = `${race.season}:${round}`;
    if (seen.has(key)) return [];
    seen.add(key);
  }

  const facts = [];
  const grids = races.map(row => driver(row.winner) && positiveInteger(row.winner.grid));
  if (grids.length === 5 && grids.every(Boolean)) {
    if (grids.every(grid => grid > 1)) facts.push({ key: 'modular.briefing_no_front_wins', values: {} });
    else if (grids.every(grid => grid === 1)) facts.push({ key: 'modular.briefing_five_front_wins', values: {} });
    else if (grids.slice(0, 4).every(grid => grid === 1)) facts.push({ key: 'modular.briefing_four_front_wins', values: {} });
  }

  // A year alone cannot distinguish two visits to the same circuit in a season.
  const singles = races.filter(row => races.every(other => other === row || String(other.season) !== String(row.season)));
  const gridWin = singles.filter(row => driver(row.winner) && positiveInteger(row.winner.grid) > 1)
    .sort((a, b) => b.winner.grid - a.winner.grid)[0];
  if (gridWin) facts.push({ key: 'modular.briefing_grid_win', values: {
    year: gridWin.season, winner: driver(gridWin.winner), grid: Number(gridWin.winner.grid),
  } });

  const finish = singles.filter(row => driver(row.winner) && driver(row.runner_up) && driver(row.winner) !== driver(row.runner_up)
    && Number.isSafeInteger(row.gap_ms) && row.gap_ms > 0).sort((a, b) => a.gap_ms - b.gap_ms)[0];
  if (finish) {
    const gap = finish.gap_ms / 1000;
    let formatted;
    try {
      formatted = gap.toLocaleString(language, { minimumFractionDigits: 3, maximumFractionDigits: 3 });
    } catch { formatted = gap.toFixed(3); }
    facts.push({ key: 'modular.briefing_close_finish', values: {
      year: finish.season, winner: driver(finish.winner), runner_up: driver(finish.runner_up), seconds: formatted,
    } });
  }

  // Match a winner by both driver and constructor. Keep the lap number
  // separate from the scheduled race length, especially in shortened races.
  const laps = singles.filter(({ fastest_lap: lap, winner }) => driver(lap) && positiveInteger(lap.lap)
    && typeof lap.time === 'string' && seconds(lap.time)
    && (!positiveInteger(winner?.laps) || Number(lap.lap) <= Number(winner.laps)));
  const last = laps.find(({ fastest_lap: lap, winner }) => positiveInteger(winner?.laps) === Number(lap.lap));
  const double = laps.find(({ fastest_lap: lap, winner }) => driver(lap) === driver(winner)
    && typeof winner.constructor_name === 'string' && winner.constructor_name.trim() && lap.constructor_name === winner.constructor_name);
  if (last) facts.push({ key: 'modular.briefing_final_lap', values: {
    year: last.season, driver: driver(last.fastest_lap), time: last.fastest_lap.time,
  } });
  if (double && double !== last) facts.push({ key: 'modular.briefing_winner_fastest', values: {
    year: double.season, driver: driver(double.winner), time: double.fastest_lap.time,
  } });
  const fastest = laps.find(row => row !== last && row !== double);
  if (fastest) {
    const lap = fastest.fastest_lap;
    facts.push({ key: 'modular.briefing_race_fastest', values: {
      year: fastest.season, driver: driver(lap), lap: Number(lap.lap), time: lap.time,
    } });
  }
  return facts;
}
