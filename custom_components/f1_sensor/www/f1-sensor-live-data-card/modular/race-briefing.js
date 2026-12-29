// The standard Overview and the schedule both keep their existing data contracts.
const suffix = new URL(import.meta.url).search;
const [{ circuitDay, positiveInteger, publishedDate }, { raceFacts, dailyFactIndex }] = await Promise.all([
  import(`./semantics.js${suffix}`), import(`./race-facts.js${suffix}`),
]);

const day = 86400000;

// Bounded offline companion to next_race.py's 2027 season bridge. Retire
// together. No archive requests or artificial session times on a user's HA.
// Results through 2025, checked 2026-12-29. The 2026 race was at Sepang.
// Adapted from https://api.jolpi.ca/ergast/f1/circuits/bahrain/results/1.json?limit=100
// and that provider's individual /{season}/{round}/results.json responses.
// Jolpica F1, CC BY-NC-SA 4.0: https://github.com/jolpica/jolpica-f1/blob/main/TERMS.md
// Weekend format and length: https://www.formula1.com/en/racing/2027/bahrain
const opener = {
  first_f1_race_here: { season: '2004' }, races_held_here: 22,
  top_5_driver_wins_here: [
    ['Lewis Hamilton', 5], ['Sebastian Vettel', 4], ['Fernando Alonso', 3],
    ['Max Verstappen', 2], ['Felipe Massa', 2],
  ].map(([driver_name, wins]) => ({ driver_name, wins })),
  top_5_constructor_wins_here: [
    ['Ferrari', 7], ['Mercedes', 6], ['Red Bull', 4], ['Renault', 2], ['Brawn', 1], ['McLaren', 1], ['Racing Point', 1],
  ].map(([constructor_name, wins]) => ({ constructor_name, wins })),
  races: [
    ['2025-04-13', 4, 'Oscar Piastri', 'McLaren', 1, 'George Russell', 15499, 'Oscar Piastri', 'McLaren', 36, '1:35.140'],
    ['2024-03-02', 1, 'Max Verstappen', 'Red Bull', 1, 'Sergio Pérez', 22457, 'Max Verstappen', 'Red Bull', 39, '1:32.608'],
    ['2023-03-05', 1, 'Max Verstappen', 'Red Bull', 1, 'Sergio Pérez', 11987, 'Guanyu Zhou', 'Alfa Romeo', 56, '1:33.996'],
    ['2022-03-20', 1, 'Charles Leclerc', 'Ferrari', 1, 'Carlos Sainz', 5598, 'Charles Leclerc', 'Ferrari', 51, '1:34.570'],
    ['2021-03-28', 1, 'Lewis Hamilton', 'Mercedes', 2, 'Max Verstappen', 745, 'Valtteri Bottas', 'Mercedes', 56, '1:32.090'],
  ].map(([date, round, driver_name, constructor_name, grid, second, gap_ms, fastest, team, lap, time]) => ({
    season: date.slice(0, 4), round, date, winner: { driver_name, constructor_name, grid },
    runner_up: { driver_name: second }, gap_ms, fastest_lap: { driver_name: fastest, constructor_name: team, lap, time },
  })),
};

// Formula 1 circuit pages checked 2026-12-29. GP distance includes the
// start/finish offset. Keep the published edition with each distance.
// https://www.formula1.com/en/racing/2027/bahrain and /2025/bahrain
// https://www.formula1.com/en/racing/2027/italy and /2026/italy
const editions = new Map([
  ['bahrain:2027:1:2027-03-14', { length: 5.412, distance: 308.238, year: 2025,
    record: { time: '1:31.447', driver: 'Pedro de la Rosa', year: 2005 } }],
  ['monza:2027:14:2027-09-05', { length: 5.793, distance: 306.720, year: 2026,
    record: { time: '1:20.901', driver: 'Lando Norris', year: 2025 } }],
]);

function circuitDetails(attrs, rows, winter, stale, hideResults) {
  if (stale || (!winter && attrs.schedule_source !== 'jolpica')) return {};
  const edition = editions.get([attrs.circuit_id, attrs.season, attrs.round, attrs.race_date].join(':'));
  const scheduled = new Set(rows.map(row => row.session));
  const sprint = scheduled.has('sprint') || scheduled.has('sprint_qualifying');
  const standard = ['practice_1', 'practice_2', 'practice_3', 'qualifying', 'race'].every(key => scheduled.has(key));
  const format = sprint && standard ? null : winter || sprint ? 'modular.briefing_sprint_weekend'
    : standard ? 'modular.briefing_standard_weekend' : null;
  return { format, laps: positiveInteger(attrs.scheduled_laps),
    sprintLaps: sprint && !standard ? positiveInteger(attrs.sprint_scheduled_laps) : null,
    length: edition?.length, distance: edition?.distance, year: edition?.year,
    record: hideResults ? null : edition?.record };
}

function circuitHistory(attrs, stale, winter) {
  if (stale) return {};
  if (winter) return opener;
  const history = attrs.race_briefing;
  // Do not infer identity from the meeting name, or reuse an earlier season's rows.
  if (!history || attrs.schedule_source !== 'jolpica' || !attrs.circuit_id || !publishedDate(attrs.race_date)
    || !positiveInteger(attrs.round) || !positiveInteger(attrs.season)
    || !['season', 'round', 'circuit_id', 'race_date'].every(key => String(history[key]) === String(attrs[key]))
    || !Array.isArray(history.races) || history.races.length > 5
    || history.races.some(item => !publishedDate(item?.date) || item.date >= attrs.race_date || !item.winner?.driver_name)) return {};
  return {
    first_f1_race_here: attrs.first_f1_race_here, races_held_here: attrs.races_held_here, races: history.races,
    ...(history.rankings_complete === true ? {
      top_5_driver_wins_here: attrs.top_5_driver_wins_here,
      top_5_constructor_wins_here: attrs.top_5_constructor_wins_here,
    } : {}),
  };
}

// A date-only entry must stay date-only. Include a later known GP start as a
// secondary time when an earlier session is still awaiting its published time.
export function raceBriefing({ attrs, rows, now, entryId, stale, hideResults }, { language, timezone }) {
  const race = rows.find(row => row.session === 'race');
  const winter = attrs.schedule_source === 'official_calendar_fallback'
    && attrs.circuit_id === 'bahrain' && String(attrs.season) === '2027'
    && String(attrs.round) === '1' && attrs.race_date === '2027-03-14'
    && race?.estimated && now < Date.parse('2027-03-14T18:00:00Z');
  const history = circuitHistory(attrs, stale || hideResults, winter);
  const races = history.races ?? [];
  const facts = raceFacts(races, language);
  const next = rows.find(row => row.next) ?? rows.find(row => !row.past && !row.start);
  const first = rows[0];
  const imminent = first?.past || (first?.start ? Date.parse(first.start) - now <= day
    : first?.date && first.date <= circuitDay(first.timezone ?? timezone, now + day));
  const target = !race || imminent || !race.start || race.past ? next ?? race : race;
  const secondary = target === race ? next !== race ? next : null : race;
  const remaining = target?.start ? Date.parse(target.start) - now : null;
  const today = circuitDay(target?.timezone ?? timezone, now) ?? circuitDay('UTC', now);
  const calendarDays = target?.estimated && target.date
    ? Math.round((Date.parse(target.date) - Date.parse(today)) / day) : null;
  const tabs = [];
  if (races.length) tabs.push('winners');
  if (races.some(row => row.fastest_lap?.time)) tabs.push('fastest');
  tabs.push('circuit', 'schedule');
  const preferSchedule = (imminent && next && !winter) || (!races.length && (rows.length > 1 || winter));
  const defaultTab = preferSchedule ? 'schedule' : tabs[0];
  const key = JSON.stringify([entryId, attrs.circuit_id, attrs.season, attrs.round, attrs.race_date, target?.session, Boolean(imminent), winter]);
  return { key, winter, circuit: circuitDetails(attrs, rows, winter, stale, hideResults), target, secondary, remaining, calendarDays, races, history, facts,
    daily: dailyFactIndex(facts.length, now, timezone), tabs, defaultTab };
}
