const { test, expect } = require('@playwright/test');

test.beforeEach(async ({ page }) => {
  page.on('pageerror', error => { throw error; });
  await page.goto('/frontend-tests/modular.html');
  await page.waitForFunction(() => window.modularReady);
});

// Published GP results still arrive through the normal direct subscriptions.
// Only the history call supplies stationary times, independently of GP wins.
async function mountComparisons(page, config, scenario = 'ready') {
  await page.evaluate(({ config, scenario }) => {
    window.mountModular({ config });
    const demo = window.fixtureDemo, card = window.fixtureCard, entry = demo.preview.entries[0];
    const products = {};
    entry.data_api = { enabled: ['team_gp_stats', 'constructor_standings', 'teammate_duels', 'teammate_gp_stats'] };
    for (const key of entry.data_api.enabled) {
      products[key] = demo.hass.states[entry.entities[key]];
      delete entry.entities[key];
    }
    const stop = (time_ms, lap, points = 0) => ({ time_ms, lap, points });
    const rounds = [
      { round: 13, state: 'ready', teams: {
        mclaren: { norris: [stop(2170, 10), stop(5410, 30)], piastri: [stop(2090, 15, 25)] },
        ferrari: { leclerc: [stop(2100, 16)], hamilton: [stop(2320, 18)] },
      } },
      { round: 14, state: 'ready', teams: {
        mclaren: { norris: [stop(2240, 12)], piastri: [stop(2010, 25, 25)] },
        ferrari: { leclerc: [stop(2370, 18)], hamilton: [stop(2510, 20)] },
      } },
    ];
    window.pitRequests = [];
    const publish = {};
    window.replaceDriver = () => {
      const gp = structuredClone(products.team_gp_stats);
      gp.attributes.rounds[1].teams.find(team => team.id === 'mclaren').cars[1].id = 'reserve';
      rounds[1] = { round: 14, state: 'unmatched', teams: { mclaren: { norris: [], reserve: [] } } };
      publish.team_gp_stats(gp, 2);
    };
    window.nextRace = () => {
      const gp = structuredClone(products.team_gp_stats);
      gp.attributes.rounds.push({ ...gp.attributes.rounds[1], round: 15 });
      const duels = structuredClone(products.teammate_duels);
      duels.attributes.round_count++;
      for (const pair of duels.attributes.pairs) {
        pair.counted++;
        pair.revision = 'new-round';
        pair.wins[0]++;
      }
      rounds.push({ round: 15, state: 'ready', teams: {
        mclaren: { norris: [stop(1950, 20, 25)], piastri: [stop(2700, 24)] },
        ferrari: { leclerc: [stop(2300, 20)], hamilton: [stop(2400, 18)] },
      } });
      publish.team_gp_stats(gp, 2);
      publish.teammate_duels(duels, 2);
    };
    const connection = { connected: true, subscribeEvents: async () => () => {},
      subscribeMessage: async (cb, msg) => {
        if (msg.type === 'f1_sensor/data/subscribe') {
          for (const dataset of msg.data_keys) {
            publish[dataset] = (payload, revision) => cb({ protocol_version: 1, entry_id: entry.entry_id,
              dataset, generation: 'season', revision, status: 'ready', source: 'published', payload });
            publish[dataset](products[dataset], 1);
          }
        }
        return () => {};
      } };
    card.previewData = null;
    card.hass = { ...demo.hass, connection, callWS: async query => {
      if (query.type === 'f1_sensor/entities') return [entry];
      if (query.type !== 'f1_sensor/history/pit_stops') throw new Error('Unexpected request');
      window.pitRequests.push(query);
      if (scenario === 'fail-first' && window.pitRequests.length === 1) throw new Error('History unavailable');
      const payload = { provider: 'dhl', year: 2026, status: 'ready', attribution: 'DHL InMotion',
        published_races: rounds.length, completed_races: rounds.length, stale_races: 0, pending_races: 0, failed_races: 0, unmatched_races: 0, rounds };
      if (scenario === 'partial') return { ...payload, status: 'partial', published_races: 1, stale_races: 1,
        unmatched_races: 1, rounds: [{ round: 13, state: 'unmatched', teams: {} }, { ...rounds[1], state: 'stale' }] };
      return structuredClone(payload);
    } };
    window.protect = () => {
      card.hass = { ...card.hass, states: { ...card.hass.states,
        [entry.global_entities.no_spoiler_mode]: { state: 'on', attributes: {} } } };
    };
  }, { config, scenario });
}

const pitRequests = page => page.evaluate(() => window.pitRequests);

test('team and teammate comparisons share one season while the period, pair and GP score stay independent', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 900 });
  await mountComparisons(page, { modules: [
    { type: 'team_statistics', fields: ['team_pit_median', 'team_pit_under_three_pct'],
      options: { selected: ['mclaren', 'ferrari'], show_form: false } },
    { type: 'teammate_duels', fields: ['duel_score', 'duel_pit_wins', 'duel_pit_stops'],
      options: { pair: 'mclaren/norris/piastri' } },
  ] });
  const team = page.locator('[part=team-comparison] td[data-team=mclaren]');
  const duel = page.locator('[data-metric=duel_pit_wins] td');
  const score = page.locator('[part=duel-score]');
  await expect(team.and(page.locator('[data-metric=team_pit_median]'))).toContainText(/2\.170? s/);
  await expect(team.and(page.locator('[data-metric=team_pit_under_three_pct]'))).toContainText('80%');
  await expect(duel).toHaveText(['0', '2']);
  await expect(page.locator('[data-metric=duel_pit_stops] td')).toHaveText(['3', '2']);
  await expect(score).toContainText('1 – 0');
  await expect(page.locator('[data-metric=duel_pit_median], [data-metric=team_pit_points]')).toHaveCount(0);
  await page.locator('[data-focus=team-period]').selectOption('custom');
  await page.locator('[data-focus=team-start]').selectOption('14');
  await expect(team.and(page.locator('[data-metric=team_pit_median]'))).toContainText('2.125 s');
  await expect(duel).toHaveText(['0', '2']);
  await page.locator('[data-focus=duel-pair]').selectOption('ferrari/leclerc/hamilton');
  await expect(duel).toHaveText(['2', '0']);
  expect(await pitRequests(page)).toEqual([expect.objectContaining({ comparison: true, year: 2026 })]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});

test('default team fields and a hidden pit duel do not read DHL, and spoilers retire displayed times', async ({ page }) => {
  await mountComparisons(page, { layout: 'tabs', modules: [
    { type: 'team_statistics' },
    { type: 'teammate_duels', fields: ['duel_pit_median'], options: { presentation: 'comparison', pair: 'mclaren/norris/piastri' } },
  ] });
  await expect(page.locator('[part=team-table] tr[data-team=mclaren]')).toBeVisible();
  expect(await pitRequests(page)).toEqual([]);
  await page.getByRole('button', { name: 'Teammate duels', exact: true }).click();
  const median = page.locator('[data-metric=duel_pit_median]');
  await expect(median).toContainText(/2\.240? s/);
  await expect(median).toContainText(/2\.050? s/);
  await expect(page.locator('[part=duel-score]')).toHaveCount(0);
  await page.evaluate(() => window.protect());
  await expect(median).toHaveCount(0);
  await expect(page.locator('[data-focus=pit-retry]')).toHaveCount(0);
  expect(await pitRequests(page)).toHaveLength(1);
});

test('the team table marks saved and unmatched results and sorts missing times last', async ({ page }) => {
  await mountComparisons(page, { modules: [
    { type: 'team_statistics', fields: ['team_pit_median'], options: { sort: 'team_pit_median', direction: 'asc' } },
  ] }, 'partial');
  const table = page.locator('[part=team-table]');
  const rows = table.locator('tbody tr');
  await expect(page.getByText(/GPs excluded because/)).toBeVisible();
  await expect(page.getByText(/using saved times/)).toBeVisible();
  await expect(rows.first()).toHaveAttribute('data-team', 'mclaren');
  await expect(rows.first()).toContainText('2.125 s');
  await expect(rows.last().locator('[data-metric=team_pit_median]')).toContainText('—');
  await table.locator('[data-sort=team_pit_median]').click();
  await expect(rows.first()).toHaveAttribute('data-team', 'ferrari');
  await expect(rows.last().locator('[data-metric=team_pit_median]')).toContainText('—');
  expect(await pitRequests(page)).toHaveLength(1);
});

test('a failed pit read leaves GP results intact and recovers on explicit retry', async ({ page }) => {
  await mountComparisons(page, { modules: [
    { type: 'team_statistics', fields: ['team_points', 'team_pit_fastest'], options: { selected: ['mclaren'] } },
  ] }, 'fail-first');
  const retry = page.locator('[data-focus=pit-retry]');
  const fastest = page.locator('[data-metric=team_pit_fastest]');
  await expect(retry).toBeEnabled();
  await expect(fastest).toContainText('—');
  await expect(page.locator('[data-metric=team_points]')).toHaveText('379');
  expect(await pitRequests(page)).toHaveLength(1);
  await retry.click();
  await expect(fastest).toContainText(/2\.010? s/);
  expect(await pitRequests(page)).toHaveLength(2);
});

test('the editor saves individual pit measures independently in each module', async ({ page }) => {
  const editor = page.locator('f1-sensor-card-editor');
  const median = editor.getByRole('checkbox', { name: 'Median pit stop', exact: true });
  const savedFields = () => page.evaluate(() => window.savedConfig.modules[0].fields);
  await page.evaluate(() => window.mountModular({ editor: true, nativePreview: false, config: { modules: [{ type: 'team_statistics' }] } }));
  await editor.getByLabel('Choose statistics', { exact: true }).selectOption('team_pits');
  await editor.getByText('Content and columns', { exact: true }).click();
  await expect(median).toBeChecked();
  const preset = await savedFields();
  expect(preset).toContain('team_pit_fastest');
  await median.uncheck();
  expect(await savedFields()).toEqual(preset.filter(id => id !== 'team_pit_median'));

  await page.evaluate(() => window.mountModular({ editor: true, nativePreview: false, config: { modules: [{ type: 'teammate_duels' }] } }));
  await median.check();
  await editor.getByRole('checkbox', { name: 'Timed pit stops', exact: true }).check();
  await median.uncheck();
  expect(await savedFields()).toEqual(['duel_score', 'duel_rounds', 'duel_pit_stops']);
});

test('a new GP on an open dashboard refreshes both comparisons together', async ({ page }) => {
  await mountComparisons(page, { modules: [
    { type: 'team_statistics', fields: ['team_pit_races'], options: { selected: ['mclaren'] } },
    { type: 'teammate_duels', fields: ['duel_pit_wins'], options: { pair: 'mclaren/norris/piastri' } },
  ] });
  const wins = page.locator('[data-metric=duel_pit_wins] td');
  const races = page.locator('[data-metric=team_pit_races]');
  await expect(wins).toHaveText(['0', '2']);
  await expect(races).toHaveText('2');
  await page.evaluate(() => window.nextRace());
  await expect(wins).toHaveText(['1', '2']);
  await expect(races).toHaveText('3');
  expect(await pitRequests(page)).toHaveLength(2);
});

test('a saved team missing from the season cannot silently shrink a three-way comparison', async ({ page }) => {
  await mountComparisons(page, { modules: [
    { type: 'team_statistics', fields: ['team_points', 'team_pit_median'],
      options: { selected: ['mclaren', 'ferrari', 'sauber'] } },
  ] });
  await expect(page.locator('[part=pit-coverage]')).toContainText('0/2 GPs');
  await expect(page.locator('[data-metric=team_pit_median][data-team=mclaren]')).toContainText('—');
  await expect(page.locator('[data-metric=team_points][data-team=mclaren]')).toContainText('379');
});

test('a corrected lineup retires old team times until the history response matches', async ({ page }) => {
  await mountComparisons(page, { modules: [
    { type: 'team_statistics', fields: ['team_pit_races'], options: { selected: ['mclaren'] } },
  ] });
  const races = page.locator('[data-metric=team_pit_races]');
  await expect(races).toHaveText('2');
  await page.evaluate(() => window.replaceDriver());
  await expect(races).toHaveText('—');
  await page.locator('[data-focus=pit-retry]').click();
  await expect(races).toHaveText('1');
  expect(await pitRequests(page)).toHaveLength(2);
});

test('sample preview supplies the same timed stops to teams and teammates', async ({ page }) => {
  await page.evaluate(() => window.mountModular({ config: { modules: [
    { type: 'team_statistics', fields: ['team_pit_stops', 'team_pit_points'], options: { selected: ['mclaren'] } },
    { type: 'teammate_duels', fields: ['duel_pit_wins', 'duel_pit_points'], options: { pair: 'mclaren/norris/piastri' } },
  ] } }));
  await expect(page.locator('[data-metric=team_pit_stops]')).toHaveText('4');
  await expect(page.locator('[data-metric=duel_pit_wins] td')).toHaveText(['1', '1']);
  await expect(page.locator('[data-metric=duel_pit_points] td')).toHaveText(['24', '24']);
  await expect(page.locator('[data-metric=team_pit_points]')).toHaveText('48');
  await expect(page.locator('[data-focus=pit-retry]')).toHaveCount(0);
});
