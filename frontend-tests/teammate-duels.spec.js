const { test, expect } = require('@playwright/test');

test.beforeEach(async ({ page }) => {
  page.on('pageerror', error => { throw error; });
  await page.goto('/frontend-tests/modular.html');
  await page.waitForFunction(() => window.modularReady);
});

test('sample shows real controls, excluded rounds and a usable narrow layout', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 800 });
  await page.evaluate(() => window.mountModular({ config: { modules: [{ type: 'teammate_duels' }] } }));
  await expect(page.getByRole('heading', { name: 'Teammate duels' })).toBeVisible();
  await expect(page.getByText('Counted: 1 · Excluded: 1')).toBeVisible();
  await expect(page.getByRole('table')).toHaveCount(0);
  await page.getByRole('button', { name: 'Show round details' }).click();
  const table = page.getByRole('table', { name: 'Round details' });
  await expect(table.getByRole('row', { name: /Demo Chinese Grand Prix/ })).toContainText('Unclassified result');
  await page.getByLabel('Driver pair').selectOption({ label: 'McLaren · Lando Norris / Oscar Piastri' });
  await expect(table).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Show round details' })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
});

test('cards without a sensor share summary demand and lazy round reads, retiring old private data', async ({ page }) => {
  await page.evaluate(() => {
    const config = { context: { show_freeze_control: true }, modules: [{ type: 'teammate_duels' }] };
    window.mountModular({ config });
    const demo = window.fixtureDemo, entry = demo.preview.entries[0], attrs = demo.hass.states[entry.entities.teammate_duels].attributes;
    delete demo.hass.states[entry.entities.teammate_duels];
    delete entry.entities.teammate_duels;
    entry.data_api = { enabled: ['teammate_duels'] };
    window.directReads = []; window.duelRequests = [];
    let revision = 0;
    const connection = { connected: true, subscribeEvents: async () => () => {},
      subscribeMessage: async (cb, msg) => {
        if (msg.type === 'f1_sensor/data/subscribe') {
          window.directReads.push(...msg.data_keys);
          window.publishDuels = (status = 'ready') => cb({ protocol_version: 1, entry_id: entry.entry_id, dataset: 'teammate_duels', revision: ++revision,
            generation: 'season', status, source: 'published', payload: { state: 2, attributes: attrs } });
          window.publishDuels();
        }
        return () => {};
      } };
    const hass = { ...demo.hass, connection, callWS: async msg => {
      if (msg.type === 'f1_sensor/entities') return [entry];
      if (msg.type !== 'f1_sensor/teammate_duels/details') throw new Error('Unexpected request');
      return new Promise(resolve => window.duelRequests.push({ msg, resolve }));
    } };
    const first = window.fixtureCard;
    first.previewData = null; first.hass = hass;
    const second = document.createElement('f1-sensor-card');
    second.setConfig(config); second.hass = hass; document.querySelector('#root').append(second);
    window.duelAttrs = attrs;
    window.resolveDuel = (i, label) => {
      const { msg, resolve } = window.duelRequests[i];
      resolve({ ...msg, results: [{ round: 1, race_name: label, positions: ['3', '1'], winner: msg.driver_ids[1], reason: null }] });
    };
    window.protectDuels = () => {
      hass.states[entry.global_entities.no_spoiler_mode] = { state: 'on', attributes: {} };
      for (const card of [first, second]) card.hass = { ...hass };
    };
  });
  const cards = page.locator('f1-sensor-card');
  await expect(cards.nth(1).getByText('Counted: 1 · Excluded: 1')).toBeVisible();
  expect(await page.evaluate(() => window.directReads)).toEqual(['teammate_duels']);
  expect(await page.evaluate(() => window.duelRequests.length)).toBe(0);
  for (const card of [cards.nth(0), cards.nth(1)]) await card.getByRole('button', { name: 'Show round details' }).click();
  await expect.poll(() => page.evaluate(() => window.duelRequests.length)).toBe(1);
  await page.evaluate(() => window.resolveDuel(0, 'Initial GP'));
  await expect(cards.nth(1).getByText('1 · Initial GP')).toBeVisible();
  await cards.nth(0).getByRole('button', { name: 'Freeze view' }).click();
  await page.evaluate(() => { window.duelAttrs.pairs[0].revision = 'corrected'; window.publishDuels(); });
  await expect(page.getByText('1 · Initial GP')).toHaveCount(0);
  await expect(cards.nth(0).getByText(/The saved duel is no longer current/)).toBeVisible();
  await expect.poll(() => page.evaluate(() => window.duelRequests.length)).toBe(2);
  await page.evaluate(() => window.protectDuels());
  await expect(page.getByRole('combobox', { name: 'Driver pair' })).toHaveCount(0);
  await page.evaluate(() => window.resolveDuel(1, 'Late private GP'));
  await expect(page.getByText('1 · Late private GP')).toHaveCount(0);
  await expect(page.getByText('Counted: 1 · Excluded: 1')).toHaveCount(0);
});

test('missing classifications, an absent saved pairing and a season awaiting results remain distinguishable', async ({ page }) => {
  await page.evaluate(() => {
    window.mountModular({ config: { modules: [{ type: 'teammate_duels' }] } });
    const demo = window.fixtureDemo, entry = demo.preview.entries[0], attrs = demo.hass.states[entry.entities.teammate_duels].attributes;
    attrs.pairs[0].counted = 0; attrs.pairs[0].wins = [0, 0];
    attrs.unpaired = [{ round: 3, constructor_id: attrs.pairs[0].constructor_id, reason: 'incomplete_lineup' }];
    window.fixtureCard.hass = { ...demo.hass };
    window.emptyDuelSeason = () => {
      Object.assign(attrs, { season: 2027, round_count: 0, pairs: [], unpaired: [] });
      window.fixtureCard.hass = { ...demo.hass };
    };
  });
  await expect(page.getByText('No counted rounds')).toBeVisible();
  await expect(page.getByText('Team rounds without a pair: 1')).toBeVisible();
  await page.evaluate(() => window.fixtureCard.setConfig({ modules: [{ type: 'teammate_duels', options: { pair: 'former/a/b' } }] }));
  await expect(page.getByText('The saved driver pair has no results this season.')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Show round details' })).toHaveCount(0);
  await page.evaluate(() => window.emptyDuelSeason());
  await expect(page.getByText('Waiting for the first published Grand Prix classification.')).toBeVisible();
  await expect(page.getByText('2027', { exact: true })).toBeVisible();
});

test('visual editor saves a default pair and permits hiding the dashboard selector', async ({ page }) => {
  await page.evaluate(() => {
    window.mountModular({ config: { modules: [{ type: 'teammate_duels' }] }, editor: true, nativePreview: false });
    const editor = window.fixtureCard, demo = window.fixtureDemo, entry = demo.preview.entries[0];
    const attributes = demo.hass.states[entry.entities.teammate_duels].attributes;
    delete entry.entities.teammate_duels;
    delete entry.global_entities.no_spoiler_mode;
    entry.data_api = { enabled: ['session_context', 'teammate_duels'] };
    const connection = { connected: true, subscribeEvents: async () => () => {}, subscribeMessage: async (cb, msg) => {
      if (msg.type !== 'f1_sensor/data/subscribe') return () => {};
      const dataset = msg.data_keys[0];
      const emit = no_spoiler => cb({ protocol_version: 1, entry_id: entry.entry_id, dataset, generation: 'live', revision: no_spoiler ? 2 : 1,
        status: 'ready', payload: { attributes: dataset === 'session_context' ? { no_spoiler } : attributes } });
      if (dataset === 'session_context') window.protectEditor = () => emit(true);
      emit(false);
      return () => {};
    } };
    editor.hass = { ...demo.hass, connection, callWS: async () => [entry] };
  });
  await page.getByText('Module options', { exact: true }).click();
  await page.getByLabel('Driver pair', { exact: true }).selectOption({ label: 'McLaren · Lando Norris / Oscar Piastri' });
  await page.getByLabel('Show driver pair selector').uncheck();
  const options = await page.evaluate(() => window.savedConfig.modules[0].options);
  expect(options.pair).toBe('mclaren/norris/piastri');
  expect(options.show_selector).toBe(false);
  await page.evaluate(() => window.protectEditor());
  await expect(page.getByLabel('Driver pair', { exact: true }).locator('option', { hasText: 'McLaren' })).toHaveCount(0);
});
