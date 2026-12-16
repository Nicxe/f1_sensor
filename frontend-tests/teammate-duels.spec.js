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
  await expect(page.locator('select[data-focus="duel-pair"]')).toHaveValue('ferrari/leclerc/hamilton');
  await expect(page.locator('.duel-board')).toHaveCount(0);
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

test('comparison opens directly with one accessible pair picker and all selected sections on mobile', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 900 });
  await page.evaluate(() => window.mountModular({ config: { modules: [{
    type: 'teammate_duels', options: { presentation: 'comparison', pair: 'mclaren/norris/piastri' },
    fields: ['duel_score', 'duel_gp_stats', 'duel_qualifying', 'duel_sprint', 'duel_dnf', 'duel_rounds'],
  }] } }));
  const picker = page.locator('select[data-focus="duel-pair"]');
  const board = page.locator('.duel-board'), metrics = page.locator('.duel-metric[data-metric]:visible');
  await expect(page.getByRole('combobox')).toHaveCount(1);
  await expect(picker).toHaveAccessibleName('Driver pair');
  await expect(picker).toHaveValue('mclaren/norris/piastri');
  expect((await picker.boundingBox()).height).toBeGreaterThanOrEqual(44);
  await expect(board).toBeVisible();
  await expect(metrics).toHaveCount(7);
  await expect(page.locator('.duel-metric[data-metric="victories"]:visible')).toHaveAttribute('data-leader', 'none');
  await expect(page.locator('.duel-metric[data-metric="dnf"]:visible')).toHaveAttribute('data-leader', 'left');
  await expect(page.locator('[part="duel-qualifying"]')).toContainText(/NOR\s+0\.125\s*s\W+0\.150{0,2}\s*%/, { useInnerText: true });
  const excluded = page.locator('.duel-strip [data-round="2"]');
  await expect(excluded).toHaveText(/^\s*2\s*×\s*$/, { useInnerText: true });
  await expect(excluded).toHaveAttribute('aria-label', /Demo Chinese Grand Prix.*Unclassified result/);
  await expect(page.locator('.duel-round-list')).toBeHidden();
  await page.locator('[data-focus="duel-rounds"]').click();
  await expect(page.locator('.duel-round-list')).toContainText('Demo Chinese Grand Prix');
  await page.locator('.duel-more summary').click();
  await expect(metrics).toHaveCount(24);
  await expect(page.getByRole('table')).toHaveCount(0);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);

  await picker.focus();
  await picker.selectOption({ label: 'Ferrari · Charles Leclerc / Lewis Hamilton' });
  await expect(picker).toHaveValue('ferrari/leclerc/hamilton');
  await expect(picker).toBeFocused();
  await expect(board).toBeVisible();
  await expect(metrics).toHaveCount(7);
  await expect(page.locator('[data-focus="duel-rounds"]')).toHaveAttribute('aria-expanded', 'false');
  await expect(page.locator('.duel-round-list')).toBeHidden();
});

test('a full GP strip wraps with readable round numbers, both driver codes and a compact count', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 900 });
  await page.evaluate(() => {
    window.mountModular({ config: { modules: [{ type: 'teammate_duels', options: { presentation: 'comparison' } }] } });
    const { hass, preview } = window.fixtureDemo;
    const attrs = hass.states[preview.entries[0].entities.teammate_duels].attributes;
    attrs.round_count = 20;
    Object.assign(attrs.pairs[0], { wins: [8, 8], counted: 16, excluded: 4 });
    window.fixtureCard.previewData = { ...preview, history: query => {
      const state = preview.history(query);
      state.data.payload.results = Array.from({ length: 20 }, (_, i) => {
        const round = i + 1, excluded = round % 5 === 0;
        return { round, race_name: 'Grand Prix ' + round, positions: excluded ? ['1', null] : i % 2 ? ['2', '1'] : ['1', '2'],
          winner: excluded ? null : query.driver_ids[i % 2], reason: excluded ? 'unclassified' : null };
      });
      return state;
    } };
  });
  const strip = page.locator('.duel-strip'), rounds = strip.locator('[data-round]');
  await expect(page.locator('[part="duel-score"]')).toContainText(/8\s*[–-]\s*8/, { useInnerText: true });
  await expect(page.locator('.duel-comparison')).toContainText(/\b16\s*\/\s*20\b/, { useInnerText: true });
  await expect(rounds).toHaveCount(20);
  await expect(rounds.first()).toHaveText(/^\s*1\s*LEC\s*$/, { useInnerText: true });
  await expect(rounds.nth(17)).toHaveText(/^\s*18\s*HAM\s*$/, { useInnerText: true });
  await expect(rounds.nth(17)).toHaveAttribute('aria-label', /Grand Prix 18.*Lewis Hamilton/);
  await expect(rounds.last()).toHaveText(/^\s*20\s*×\s*$/, { useInnerText: true });
  expect((await rounds.last().boundingBox()).y).toBeGreaterThan((await rounds.first().boundingBox()).y);
  expect(await strip.evaluate(node => node.scrollWidth <= node.clientWidth)).toBe(true);
  expect(await rounds.evaluateAll(nodes => nodes.every(node => node.scrollWidth <= node.clientWidth))).toBe(true);
});

async function mountDirectDuels(page, options = {}, user = 'reader') {
  await page.evaluate(({ options, user }) => {
    const config = { context: { show_freeze_control: true }, modules: [{ type: 'teammate_duels', options }] };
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
    const hass = { ...demo.hass, user: { id: user }, connection, callWS: async msg => {
      if (msg.type === 'f1_sensor/entities') return [entry];
      if (msg.type !== 'f1_sensor/teammate_duels/details') throw new Error('Unexpected request');
      return new Promise(resolve => window.duelRequests.push({ msg, resolve }));
    } };
    const first = window.fixtureCard;
    first.previewData = null; first.hass = hass;
    const second = document.createElement('f1-sensor-card');
    second.setConfig(config); second.hass = hass; document.querySelector('#root').append(second);
    window.duelAttrs = attrs;
    window.resolveDuel = (i, label, round = 1) => {
      const { msg, resolve } = window.duelRequests[i];
      resolve({ ...msg, results: [{ round, race_name: label, positions: ['3', '1'], winner: msg.driver_ids[1], reason: null }] });
    };
    window.protectDuels = () => {
      hass.states[entry.global_entities.no_spoiler_mode] = { state: 'on', attributes: {} };
      for (const card of [first, second]) card.hass = { ...hass };
    };
  }, { options, user });
}

test('cards without a sensor share summary demand and lazy round reads, retiring old private data', async ({ page }) => {
  await mountDirectDuels(page);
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

test('comparison shares round data, skips missing rounds and retires results on pair change and spoiler protection', async ({ page }) => {
  await mountDirectDuels(page, { presentation: 'comparison' });
  const cards = page.locator('f1-sensor-card'), first = cards.first();
  const requestedTeams = () => page.evaluate(() => window.duelRequests.map(request => request.msg.constructor_id));
  await expect.poll(requestedTeams).toEqual(['ferrari']);
  await page.evaluate(() => window.resolveDuel(0, 'Late season GP', 18));
  await expect(cards.locator('.duel-strip [data-round="18"]')).toHaveCount(2);
  await expect(first.locator('.duel-strip [data-round]')).toHaveCount(1);
  await first.locator('[data-focus="duel-rounds"]').click();
  await expect(first.locator('.duel-round-list')).toContainText('Late season GP');
  await page.evaluate(() => window.publishDuels());
  await expect(first.locator('.duel-round-list')).toContainText('Late season GP');
  expect(await requestedTeams()).toEqual(['ferrari']);

  await first.getByLabel('Driver pair').selectOption('mclaren/norris/piastri');
  await expect.poll(requestedTeams).toEqual(['ferrari', 'mclaren']);
  await expect(first.locator('.duel-strip [data-round], .duel-round-list')).toHaveCount(0);
  await expect(cards.last().locator('.duel-strip [data-round="18"]')).toBeVisible();
  await page.evaluate(() => window.protectDuels());
  await expect(cards.locator('.duel-board')).toHaveCount(0);
  await page.evaluate(() => window.resolveDuel(1, 'Late private GP'));
  await expect(cards.locator('.duel-strip, .duel-round-list')).toHaveCount(0);
});

for (const presentation of ['table', 'comparison']) {
  test(`only last-selected mode restores the current reader’s choice in ${presentation}`, async ({ page }) => {
    const options = { presentation, start_pair: 'last', preference_id: 'duel-main' };
    // The second card can finish loading first. Address the card before looking for its selector.
    const cards = page.locator('f1-sensor-card');
    const picker = cards.first().getByRole('combobox', { name: 'Driver pair' });
    const other = cards.last().getByRole('combobox', { name: 'Driver pair' });
    await mountDirectDuels(page, options);
    await expect(picker).toHaveValue('ferrari/leclerc/hamilton');
    await picker.selectOption('mclaren/norris/piastri');
    await page.evaluate(() => window.publishDuels());
    await expect(picker).toHaveValue('mclaren/norris/piastri');
    await expect(other).toHaveValue('ferrari/leclerc/hamilton');
    expect(await page.evaluate(() => window.savedConfig)).toBeUndefined();
    await page.reload();
    await page.waitForFunction(() => window.modularReady);
    await mountDirectDuels(page, options);
    await expect(picker).toHaveValue('mclaren/norris/piastri');
    await expect(other).toHaveValue('ferrari/leclerc/hamilton');
    await mountDirectDuels(page, options, 'another-reader');
    await expect(picker).toHaveValue('ferrari/leclerc/hamilton');
    await mountDirectDuels(page, { ...options, preference_id: 'duel-other' });
    await expect(picker).toHaveValue('ferrari/leclerc/hamilton');
    const preset = { ...options, start_pair: 'preset', pair: 'ferrari/leclerc/hamilton' };
    await mountDirectDuels(page, preset);
    await expect(picker).toHaveValue(preset.pair);
    await picker.selectOption('mclaren/norris/piastri');
    await expect(picker).toHaveValue('mclaren/norris/piastri');
    await mountDirectDuels(page, preset);
    await expect(picker).toHaveValue(preset.pair);
  });
}

test('blocked browser storage leaves the selector usable and an update keeps the temporary pair', async ({ page }) => {
  await page.evaluate(() => {
    Object.defineProperty(window, 'localStorage', {
      get() { throw new DOMException('Storage disabled', 'SecurityError'); },
    });
  });
  await mountDirectDuels(page, { presentation: 'comparison', start_pair: 'last' });
  const first = page.locator('f1-sensor-card').first();
  const picker = first.getByRole('combobox', { name: 'Driver pair' });
  await picker.selectOption('mclaren/norris/piastri');
  await page.evaluate(() => window.publishDuels());
  await expect(first.locator('.duel-board')).toContainText('Lando Norris');
  await expect(picker).toHaveValue('mclaren/norris/piastri');
  await expect(page.locator('f1-sensor-card').last().locator('.duel-board')).toContainText('Charles Leclerc');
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
  const view = page.getByLabel('View', { exact: true }), start = page.getByLabel('Open with', { exact: true });
  await expect(view).toHaveValue('table');
  await expect(start).toHaveValue('preset');
  await view.selectOption('comparison');
  await start.selectOption('last');
  await expect(page.getByLabel('Driver pair', { exact: true })).toHaveCount(0);
  const last = await page.evaluate(() => window.savedConfig.modules[0].options);
  expect(last).toMatchObject({ presentation: 'comparison', start_pair: 'last', preference_id: expect.any(String) });
  await start.selectOption('preset');
  await page.getByLabel('Driver pair', { exact: true }).selectOption({ label: 'McLaren · Lando Norris / Oscar Piastri' });
  await page.getByLabel('Show driver pair selector').uncheck();
  await expect(start).toHaveCount(0);
  const options = await page.evaluate(() => window.savedConfig.modules[0].options);
  expect(options.pair).toBe('mclaren/norris/piastri');
  expect(options.show_selector).toBe(false);
  expect(options.presentation).toBe('comparison');
  await page.evaluate(() => window.protectEditor());
  await expect(page.getByLabel('Driver pair', { exact: true }).locator('option', { hasText: 'McLaren' })).toHaveCount(0);
});

test('editor previews optional sections and the saved field selection survives a narrow dashboard reload', async ({ page }) => {
  await page.evaluate(() => window.mountModular({ editor: true, config: { modules: [{ type: 'teammate_duels' }] } }));
  const editor = page.locator('f1-sensor-card-editor'), preview = page.locator('#native-preview');
  const check = name => editor.getByRole('checkbox', { name, exact: true });
  for (const name of ['Head-to-head score', 'Round details']) await expect(check(name)).toBeChecked();
  for (const name of ['GP statistics', 'Qualifying', 'Sprint', 'DNF and race status']) {
    await expect(check(name)).not.toBeChecked();
    await check(name).check();
    await expect(preview.getByRole('table', { name, exact: true })).toBeVisible();
  }
  for (const name of ['Head-to-head score', 'Round details', 'GP statistics']) await check(name).uncheck();
  const saved = await page.evaluate(() => window.savedConfig);
  expect(saved.modules[0].fields).toEqual(['duel_qualifying', 'duel_sprint', 'duel_dnf']);
  await page.reload();
  await page.waitForFunction(() => window.modularReady);
  await page.setViewportSize({ width: 360, height: 900 });
  await page.evaluate(config => window.mountModular({ config }), saved);
  for (const name of ['Qualifying', 'Sprint', 'DNF and race status']) {
    await expect(page.getByRole('table', { name, exact: true })).toBeVisible();
  }
  await expect(page.locator('[part="duel-score"], [part="duel-gp-stats"]')).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Show round details' })).toHaveCount(0);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});

async function mountSectionDuels(page, options = {}) {
  await page.evaluate(options => {
    const config = fields => ({ modules: [{ type: 'teammate_duels', fields, options }] });
    window.mountModular({ config: config(['duel_qualifying']) });
    const demo = window.fixtureDemo, entry = demo.preview.entries[0], card = window.fixtureCard;
    entry.data_api = { enabled: ['teammate_duels', 'teammate_gp_stats', 'teammate_qualifying', 'teammate_sprint'] };
    const results = {};
    for (const key of entry.data_api.enabled) {
      results[key] = structuredClone(demo.hass.states[entry.entities[key]].attributes);
      delete entry.entities[key];
    }
    const [legacy, split] = results.teammate_qualifying.pairs;
    legacy.wins = [2, 0];
    legacy.stats = { ...legacy.stats, gap_seconds: -0.125 };
    delete legacy.stats.gap_percent;
    split.wins = [0, 2];
    split.stats = { ...split.stats, gap_seconds: 0.146, gap_percent: -0.15 };
    results.teammate_sprint.pairs = [results.teammate_sprint.pairs[0]];
    const mclaren = results.teammate_gp_stats.pairs[1];
    mclaren.stats = { ...mclaren.stats, points: [18, 43], avg_grid: [null, 2], dnf: [1, 0], unclassified: [1, 0] };
    window.duelSubscriptions = [];
    window.duelReleased = [];
    const connection = { connected: true, subscribeEvents: async () => () => {}, subscribeMessage: async (cb, msg) => {
      if (msg.type !== 'f1_sensor/data/subscribe') return () => {};
      for (const dataset of msg.data_keys) {
        window.duelSubscriptions.push(dataset);
        cb({ protocol_version: 1, entry_id: entry.entry_id, dataset, generation: 'season', revision: 1,
          status: 'ready', source: 'published', payload: { state: 2, attributes: results[dataset] } });
      }
      return () => window.duelReleased.push(...msg.data_keys);
    } };
    window.roundRequests = [];
    const hass = { ...demo.hass, connection, callWS: async msg => {
      if (msg.type === 'f1_sensor/teammate_duels/details') window.roundRequests.push(msg);
      return [entry];
    } };
    card.previewData = null;
    card.hass = hass;
    window.showSections = fields => card.setConfig(config(fields));
    window.protectSections = () => {
      hass.states[entry.global_entities.no_spoiler_mode] = { state: 'on', attributes: {} };
      card.hass = { ...hass };
    };
  }, options);
}

test('qualifying alone keeps seconds for older results and labels each median when the faster driver differs', async ({ page }) => {
  await mountSectionDuels(page, { presentation: 'comparison' });
  const summary = page.locator('[part="duel-qualifying"]'), more = page.locator('.duel-more');
  await expect(summary).toContainText(/LEC\s+0\.125\s*s/, { useInnerText: true });
  await expect(summary).not.toContainText('%');
  await more.locator('summary').click();
  await expect(more).toContainText(/LEC\D+0\.125\s*s/, { useInnerText: true });
  await expect(more).not.toContainText('%');

  await page.getByLabel('Driver pair').selectOption('mclaren/norris/piastri');
  await expect(more).not.toHaveAttribute('open');
  await expect(summary).toContainText(/PIA\s+0\.146\s*s/, { useInnerText: true });
  await expect(summary).toContainText(/NOR\s+0\.150{0,2}\s*%/, { useInnerText: true });
  await more.locator('summary').click();
  await expect(more).toContainText(/PIA\D+0\.146\s*s/, { useInnerText: true });
  await expect(more).toContainText(/NOR\D+0\.150{0,2}\s*%/, { useInnerText: true });
  await expect(page.locator('.duel-strip, [data-focus="duel-rounds"]')).toHaveCount(0);
  expect(await page.evaluate(() => window.duelSubscriptions)).toEqual(['teammate_qualifying']);
  expect(await page.evaluate(() => window.roundRequests)).toEqual([]);
});

test('GP lineup gaps stay distinct from qualifying and unnamed drivers keep a legend label', async ({ page }) => {
  await page.evaluate(() => {
    window.mountModular({ config: { modules: [{
      type: 'teammate_duels', options: { presentation: 'comparison' }, fields: ['duel_score', 'duel_rounds', 'duel_qualifying'],
    }] } });
    const { hass, preview } = window.fixtureDemo;
    const gp = hass.states[preview.entries[0].entities.teammate_duels].attributes;
    gp.unpaired = [{ round: 3, constructor_id: gp.pairs[0].constructor_id, reason: 'incomplete_lineup' }];
    gp.round_count = 3;
    gp.pairs[0].drivers[0] = { id: 'leclerc' };
    window.fixtureCard.hass = { ...hass };
  });
  await expect(page.locator('.duel-legend')).toContainText('leclerc');
  await expect(page.locator('.duel-strip [data-round="1"]')).toHaveAttribute('aria-label', /leclerc/);
  await page.locator('.duel-more summary').click();
  await expect(page.locator('.duel-more')).toContainText(/Grand Prix · Team rounds without a pair: 1/);
});

test('comparison keeps data warnings visible and moves qualifying and sprint counts to More statistics', async ({ page }) => {
  await page.evaluate(() => {
    window.mountModular({ config: { modules: [{
      type: 'teammate_duels', options: { presentation: 'comparison' }, fields: ['duel_qualifying', 'duel_sprint'],
    }] } });
    const { hass, preview } = window.fixtureDemo;
    const attributes = key => hass.states[preview.entries[0].entities[key]].attributes;
    const qualifying = attributes('teammate_qualifying'), sprint = attributes('teammate_sprint');
    qualifying.round_count = 3;
    sprint.round_count = 3;
    qualifying.pairs[0].excluded = 1;
    sprint.pairs[0].excluded = 2;
    sprint.pairs[0].stats = { ...sprint.pairs[0].stats, unknown_status: [0, 1] };
    window.fixtureCard.hass = { ...hass };
  });
  const sprint = page.locator('[part="duel-sprint"]'), qualifying = page.locator('[part="duel-qualifying"]');
  await expect(sprint).toContainText(/Unknown status.*HAM\s+1/, { useInnerText: true });
  await expect(qualifying).toBeVisible();
  for (const section of [qualifying, sprint]) {
    await expect(section).not.toContainText(/Counted:|Excluded:/, { useInnerText: true });
  }
  await page.locator('.duel-more summary').click();
  const details = name => page.locator('.duel-more section').filter({ has: page.getByRole('heading', { name, exact: true }) });
  await expect(details('Qualifying')).toContainText(/Counted:\s*2.*Excluded:\s*1/, { useInnerText: true });
  await expect(details('Sprint')).toContainText(/Counted:\s*1.*Excluded:\s*2/, { useInnerText: true });
  await expect(page.locator('[data-focus="duel-rounds"]')).toHaveCount(0);
});

test('comparison requests only enabled sections and never borrows a missing result from another pair', async ({ page }) => {
  await mountSectionDuels(page, { presentation: 'comparison' });
  const metric = key => page.locator('.duel-metric[data-metric="' + key + '"]:visible');
  await expect(metric('wins')).toHaveAttribute('data-leader', 'left');
  expect(await page.evaluate(() => window.duelSubscriptions)).toEqual(['teammate_qualifying']);
  await page.evaluate(() => window.showSections(['duel_qualifying', 'duel_sprint', 'duel_gp_stats', 'duel_dnf']));
  await expect(metric('wins')).toHaveCount(2);
  await page.getByLabel('Driver pair').selectOption('mclaren/norris/piastri');
  await expect(page.getByText('No results for this pair.', { exact: true })).toBeVisible();
  await expect(metric('wins')).toHaveAttribute('data-leader', 'right');
  await expect(metric('points')).toHaveAttribute('data-leader', 'right');
  await expect(metric('dnf')).toHaveAttribute('data-leader', 'right');
  await page.locator('.duel-more summary').click();
  await expect(metric('avg_grid')).toContainText('—');
  await expect(metric('avg_grid')).toHaveAttribute('data-leader', 'none');
  await expect(page.locator('.duel-strip, [data-focus="duel-rounds"]')).toHaveCount(0);
  expect(await page.evaluate(() => window.roundRequests)).toEqual([]);
});

test('qualifying works alone, GP and DNF share data, and missing sprint results stay with the selected pair', async ({ page }) => {
  await mountSectionDuels(page);
  const cells = (part, name) => page.locator('[part="' + part + '"]').getByRole('row')
    .filter({ has: page.getByText(name, { exact: true }) }).locator('td');
  const qualifying = cells('duel-qualifying', 'Head-to-head score');
  await expect(qualifying).toHaveText(['2', '0']);
  expect(await page.evaluate(() => window.duelSubscriptions)).toEqual(['teammate_qualifying']);
  await page.evaluate(() => window.showSections(['duel_gp_stats', 'duel_dnf', 'duel_qualifying', 'duel_sprint']));
  const sprint = cells('duel-sprint', 'Head-to-head score');
  await expect(sprint).toHaveText(['0', '1']);
  expect(await page.evaluate(() => window.duelSubscriptions.slice().sort())).toEqual(['teammate_gp_stats', 'teammate_qualifying', 'teammate_sprint']);
  await page.getByLabel('Driver pair').selectOption({ label: 'McLaren · Lando Norris / Oscar Piastri' });
  await expect(qualifying).toHaveText(['0', '2']);
  const gap = page.locator('[part="duel-qualifying"]');
  await expect(gap).toContainText(/PIA\D+0\.146\s*s/, { useInnerText: true });
  await expect(gap).toContainText(/NOR\D+0\.150{0,2}\s*%/, { useInnerText: true });
  await expect(cells('duel-gp-stats', 'Points')).toHaveText(['18', '43']);
  await expect(cells('duel-gp-stats', 'Average grid position')).toHaveText(['—', '2']);
  await expect(cells('duel-dnf', 'Did not finish (DNF)')).toHaveText(['1', '0']);
  await expect(sprint).toHaveCount(0);
  await expect(page.getByText('No results for this pair.', { exact: true })).toBeVisible();
  await page.evaluate(() => window.showSections(['duel_dnf']));
  await expect(page.getByRole('table', { name: 'DNF and race status' })).toBeVisible();
  await expect(page.getByRole('table')).toHaveCount(1);
  expect(await page.evaluate(() => window.duelReleased.slice().sort())).toEqual(['teammate_qualifying', 'teammate_sprint']);
  await page.evaluate(() => window.protectSections());
  await expect(page.getByLabel('Driver pair')).toHaveCount(0);
  await expect(page.getByRole('table')).toHaveCount(0);
  expect(await page.evaluate(() => window.duelReleased.slice().sort())).toEqual(['teammate_gp_stats', 'teammate_qualifying', 'teammate_sprint']);
});
