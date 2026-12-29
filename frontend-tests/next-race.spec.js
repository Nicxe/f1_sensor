const { test, expect } = require('@playwright/test');
const AxeBuilder = require('@axe-core/playwright').default;

test.beforeEach(async ({ page }) => {
  await page.goto('/frontend-tests/modular.html');
  await page.waitForFunction(() => window.modularReady);
});

async function mount(page, options = {}) {
  await page.evaluate(options => window.mountModular({ scene: 'before', config: { modules: [
    { type: 'overview', fields: ['meeting', 'countdown'], options: { overview_mode: 'next_race', ...options } },
  ] } }), options);
  return page.locator('f1-race-briefing');
}

test('the existing Overview is unchanged until opt-in and the editor keeps the saved layout and fields', async ({ page }) => {
  await page.evaluate(() => {
    const config = { modules: [{ type: 'overview', fields: ['meeting', 'country'], options: { layout_mode: 'full' } }] };
    window.mountModular({ scene: 'before', config });
    window.overviewConfig = config;
  });
  await expect(page.locator('.overview .metric')).toHaveCount(2);
  await expect(page.locator('f1-race-briefing')).toHaveCount(0);
  await page.evaluate(() => window.mountModular({ editor: true, config: window.overviewConfig, nativePreview: false }));
  const editor = page.locator('f1-sensor-card-editor');
  await editor.getByText('Module options', { exact: true }).click();
  const select = editor.getByRole('combobox', { name: 'Overview mode', exact: true });
  await expect(select).toHaveValue('standard');
  for (const value of ['next_race', 'standard']) {
    await select.selectOption(value);
    const saved = await page.evaluate(() => window.savedConfig.modules[0]);
    expect(saved.options).toMatchObject({ overview_mode: value, layout_mode: 'full' });
    expect(saved.fields).toEqual(['meeting', 'country']);
  }
});

test('next race supports direct data, keyboard navigation, daily facts and session changes', async ({ page }) => {
  const brief = await mount(page);
  await page.evaluate(() => {
    const card = window.fixtureCard, id = card.entry.entities.next_race;
    const payload = structuredClone(card.hass.states[id]);
    const entry = card.previewData.entries[0];
    entry.data_api = { enabled: ['next_race'] };
    card.cardDataResources.set('next_race', { key: 'next_race', entryId: entry.entry_id,
      state: { status: 'ready', data: { status: 'ready', source: 'static', payload } } });
    card.hass = { ...card.hass, states: { ...card.hass.states, [id]: { state: 'unavailable', attributes: {} } } };
  });
  await expect(page.getByRole('region', { name: 'Next race', exact: true })).toBeVisible();
  await expect(brief.locator('.count')).toHaveText('6 days 23 hours');
  const fact = brief.locator('.fact');
  const first = await fact.innerText();
  await brief.getByRole('button', { name: 'Next circuit fact' }).press('Enter');
  await expect(fact).not.toHaveText(first);
  await brief.getByRole('button', { name: 'Fastest laps' }).press('Enter');
  await expect(brief.locator('.list')).toContainText('1:22.340');
  const clock = time => page.evaluate(time => {
    const card = window.fixtureCard;
    card.previewData = { ...card.previewData, now: Date.parse(time) };
  }, time);
  await clock('2026-09-13T13:31:00Z');
  await expect(brief.locator('.list')).toContainText('1:22.340');
  await clock('2026-09-19T13:59:22Z');
  await expect(brief.locator('.heading')).toHaveText('Qualifying');
  await expect(brief.locator('.count')).toHaveText('Less than a minute');
  await expect(brief.locator('.sub')).toContainText('Race start');
  await expect(brief.locator('.upcoming')).toContainText('Qualifying');
  expect((await new AxeBuilder({ page }).include('f1-sensor-card').analyze()).violations).toEqual([]);
});

test('live, red flags, a break in qualifying and replay keep the saved overview', async ({ page }) => {
  const brief = await mount(page);
  const state = (status, replay = 'idle') => page.evaluate(({ status, replay }) => {
    const card = window.fixtureCard, ids = card.entry.entities;
    card.hass = { ...card.hass, states: { ...card.hass.states,
      [ids.current_session]: { state: 'Qualifying', attributes: { active: status === 'live' } },
      [ids.session_status]: { state: status, attributes: {} },
      [ids.replay_status]: { state: replay, attributes: {} },
    } };
  }, { status, replay });
  await expect(brief).toBeVisible();
  for (const phase of ['live', 'suspended', 'break']) {
    await state(phase);
    await expect(page.locator('.overview .metric')).toHaveCount(2);
    await expect(brief).toHaveCount(0);
  }
  await state('finished');
  await expect(brief).toBeVisible();
  await state('finished', 'paused');
  await expect(brief).toHaveCount(0);
});

test('compact winter view hides the estimated hour and keeps dates and results accessible', async ({ page }) => {
  await page.setViewportSize({ width: 325, height: 980 });
  const brief = await mount(page, { layout_mode: 'compact' });
  await page.evaluate(() => {
    const card = window.fixtureCard, id = card.entry.entities.next_race;
    const attributes = { race_name: 'Bahrain Grand Prix', circuit_name: 'Bahrain International Circuit', circuit_locality: 'Sakhir',
      circuit_timezone: 'Asia/Bahrain', circuit_id: 'bahrain', season: '2027', round: '1', race_date: '2027-03-14',
      race_start_utc: '2027-03-14T15:00:00Z', race_start_estimated: true, schedule_source: 'official_calendar_fallback' };
    card.hass = { ...card.hass, states: { ...card.hass.states, [id]: { state: attributes.race_start_utc, attributes } } };
    card.previewData = { ...card.previewData, now: Date.parse('2026-12-29T11:00:00Z') };
  });
  await expect(brief.locator('.count')).toHaveText('75 days');
  await expect(brief.locator('.list')).not.toBeVisible();
  await brief.locator('summary').first().press('Enter');
  await expect(brief.locator('.list li')).toHaveCount(5);
  await brief.getByRole('button', { name: 'Circuit', exact: true }).click();
  await expect(brief.locator('.line').filter({ hasText: 'Race distance in 2025' })).toContainText('308.238 km');
  await expect(brief.locator('.line').filter({ hasText: 'Race lap record' })).toContainText('Pedro de la Rosa (2005)');
  await expect(brief.locator('.line').filter({ hasText: 'Winning margin' })).toContainText('15.499 s');
  expect(await brief.evaluate(node => node.scrollWidth <= node.clientWidth)).toBe(true);
  await brief.getByRole('button', { name: 'Schedule' }).click();
  await expect(brief.locator('.line')).toHaveCount(5);
  await expect(brief.locator('.line').nth(1)).toContainText('Sprint qualifying');
  await expect(brief.locator('.line').nth(2)).toContainText('Mar 13');
  await expect(brief.locator('.line').last()).toContainText(':00');
  await expect(brief.getByRole('link')).toHaveAttribute('href', 'https://www.formula1.com/en/racing/2027/bahrain');
  await page.evaluate(() => {
    const card = window.fixtureCard;
    card.previewData = { ...card.previewData, now: Date.parse('2027-03-14T16:10Z') };
  });
  await expect(brief.locator('.count')).toHaveText('Today at the circuit');
});
