const { test, expect } = require('@playwright/test');

test.beforeEach(async ({ page }) => {
  page.on('pageerror', error => { throw error; });
  await page.goto('/frontend-tests/modular.html');
  await page.waitForFunction(() => window.modularReady);
});

test('one card switches from all teams to a driver breakdown and a three-team comparison on a phone', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 900 });
  await page.evaluate(() => window.mountModular({ config: { modules: [{
    type: 'team_statistics', options: { show_rounds: true, show_drivers: true },
  }] } }));
  const table = page.locator('[part=team-table]');
  await expect(page.getByRole('heading', { name: 'Team statistics' })).toBeVisible();
  await expect(table.locator('tbody tr')).toHaveCount(5);
  await expect(table.locator('tbody tr').first()).toHaveAttribute('data-team', 'ferrari');
  await table.locator('[data-sort=team_points]').click();
  await expect(table.locator('tbody tr').first()).toHaveAttribute('data-team', 'aston martin');
  await page.locator('[data-selection=single]').click();
  await page.locator('[data-focus=team-single]').selectOption('mclaren');
  const profile = page.locator('[part=team-profile][data-team=mclaren]');
  await expect(profile.locator('[data-metric=team_points]')).toHaveText('379');
  await expect(profile.locator('[data-metric=team_dnf]')).toHaveText('1');
  await expect(page.locator('[part=team-drivers]')).toContainText('PIA');
  await page.locator('[data-focus=team-rounds]').click();
  await page.locator('[data-focus=team-round]').selectOption('13');
  await expect(page.locator('[part=team-results] .details')).toContainText('DNF');
  await page.locator('[data-focus=team-period]').selectOption('custom');
  await page.locator('[data-focus=team-end]').selectOption('13');
  await expect(profile.locator('[data-metric=team_position]')).toHaveCount(0);
  await expect(profile.locator('[data-metric=team_points]')).toHaveText('35');
  await page.locator('[data-focus=team-start]').selectOption('14');
  await expect(page.getByText('Choose a valid range of completed Grand Prix rounds.')).toBeVisible();
  await page.locator('[data-focus=team-end]').selectOption('14');
  await expect(profile.locator('[data-metric=team_points]')).toHaveText('24');
  await page.locator('[data-selection=compare]').click();
  const comparison = page.locator('[part=team-comparison]');
  await expect(comparison.locator('thead [data-team]')).toHaveCount(2);
  await page.locator('[part=team-picker] > summary').click();
  await page.locator('[data-team-toggle=mercedes]').check();
  await expect(comparison.locator('thead [data-team]')).toHaveCount(3);
  await expect(comparison.locator('td[data-team=mclaren][data-metric=team_points]')).toHaveText('24');
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await page.locator('[data-selection=all]').click();
  await expect(table.locator('tbody tr')).toHaveCount(5);
});

test('editor saves a team, period, preset and a reordered list of individual metrics', async ({ page }) => {
  await page.evaluate(() => {
    window.mountModular({ editor: true, config: { modules: [{ type: 'team_statistics' }] } });
    const demo = window.fixtureDemo;
    const connection = { connected: true, subscribeEvents: async () => () => {}, subscribeMessage: async () => () => {} };
    window.fixtureCard.hass = { ...demo.hass, connection, callWS: async () => demo.preview.entries };
  });
  const editor = page.locator('f1-sensor-card-editor');
  await editor.getByLabel('Choose statistics', { exact: true }).selectOption('team_qualifying');
  await editor.getByText('Module options', { exact: true }).click();
  await editor.getByRole('checkbox', { name: 'McLaren', exact: true }).check();
  await editor.getByLabel('Period', { exact: true }).selectOption('last_5');
  await editor.getByLabel('Show team selector').uncheck();
  await editor.getByText('Content and columns', { exact: true }).click();
  await editor.getByRole('checkbox', { name: 'GP wins', exact: true }).check();
  await editor.getByRole('button', { name: 'Move up GP wins', exact: true }).click();
  const saved = await page.evaluate(() => window.savedConfig);
  expect(saved.modules[0].fields.slice(-2)).toEqual(['team_wins', 'team_qualifying_gap']);
  expect(saved.modules[0].options).toMatchObject({ selected: ['mclaren'], period: 'last_5', show_selector: false });
  await page.reload();
  await page.waitForFunction(() => window.modularReady);
  await page.evaluate(config => window.mountModular({ config }), saved);
  const profile = page.locator('[part=team-profile][data-team=mclaren]');
  await expect(profile.locator('[data-metric=team_wins]')).toHaveText('1');
  await expect(profile.locator('[data-metric=team_qualifying_first]')).toHaveText('1');
  await expect(page.locator('[data-selection]')).toHaveCount(0);
  await expect(page.locator('[data-focus=team-period]')).toHaveValue('last_5');
});

test('subscriptions are shared, optional sessions follow the active fields and spoilers clear the card', async ({ page }) => {
  await page.evaluate(() => {
    const settings = fields => ({ modules: [{ type: 'team_statistics', fields }] });
    const fields = ['team_points', 'team_dnf'];
    window.mountModular({ config: settings(fields) });
    const demo = window.fixtureDemo, entry = demo.preview.entries[0], first = window.fixtureCard;
    entry.data_api = { enabled: ['team_gp_stats', 'constructor_standings', 'team_sprint_stats', 'team_qualifying'] };
    const products = {};
    for (const key of entry.data_api.enabled) {
      products[key] = demo.hass.states[entry.entities[key]];
      delete entry.entities[key];
    }
    window.reads = [];
    window.stops = [];
    const connection = { connected: true, subscribeEvents: async () => () => {},
      subscribeMessage: async (cb, msg) => {
        if (msg.type !== 'f1_sensor/data/subscribe') return () => {};
        for (const dataset of msg.data_keys) {
          window.reads.push(dataset);
          cb({ protocol_version: 1, entry_id: entry.entry_id, dataset, generation: 'season', revision: 1,
            status: 'ready', source: 'published', payload: products[dataset] });
        }
        return () => window.stops.push(...msg.data_keys);
      } };
    const hass = { ...demo.hass, connection, callWS: async () => [entry] };
    first.previewData = null;
    first.hass = hass;
    const second = document.createElement('f1-sensor-card');
    second.setConfig(settings(fields));
    second.hass = hass;
    document.querySelector('#root').append(second);
    window.changeFields = fields => second.setConfig(settings(fields));
    window.protect = () => {
      hass.states[entry.global_entities.no_spoiler_mode] = { state: 'on', attributes: {} };
      for (const card of [first, second]) card.hass = { ...hass };
    };
  });
  const cards = page.locator('f1-sensor-card');
  await expect(page.locator('[part=team-table]')).toHaveCount(2);
  expect(await page.evaluate(() => window.reads.sort())).toEqual(['constructor_standings', 'team_gp_stats']);
  await cards.first().locator('[data-focus=team-period]').selectOption('last_3');
  await expect(cards.first().locator('tr[data-team=mclaren] [data-metric=team_points]')).toHaveText('59');
  await expect(cards.last().locator('tr[data-team=mclaren] [data-metric=team_points]')).toHaveText('379');
  await page.evaluate(() => window.changeFields(['team_q3']));
  await expect(cards.last().locator('tr[data-team=mclaren] [data-metric=team_q3]')).toHaveText('4');
  expect(await page.evaluate(() => window.reads.sort())).toEqual(['constructor_standings', 'team_gp_stats', 'team_qualifying', 'team_sprint_stats']);
  await page.evaluate(() => window.protect());
  await expect(page.locator('[part=team-table], [part=team-controls]')).toHaveCount(0);
  await expect.poll(() => page.evaluate(() => window.stops.sort())).toEqual(['constructor_standings', 'team_gp_stats', 'team_qualifying', 'team_sprint_stats']);
});

test('unknown fields and a filtered championship position keep the controls usable', async ({ page }) => {
  await page.evaluate(() => window.mountModular({ config: { modules: [{
    type: 'team_statistics', fields: ['future_stat', 'team_position'], options: { period: 'last_3' },
  }] } }));
  await expect(page.getByText('Choose the full season to see championship positions.')).toBeVisible();
  await page.locator('[data-focus=team-period]').selectOption('season');
  await expect(page.locator('[part=team-table] [data-sort]')).toHaveCount(1);
  await expect(page.locator('[part=team-table] tr[data-team=ferrari] [data-metric=team_position]')).toContainText('1');
});
