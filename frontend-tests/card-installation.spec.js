const { test, expect } = require('@playwright/test');
const { assertManagedResources } = require('./managed-resources.cjs');

const base = '/custom_components/f1_sensor/www/f1-sensor-live-data-card/';

test('new card starts with Build your own and offers templates immediately', async ({ page }) => {
  await page.goto('/frontend-tests/modular.html');
  await page.waitForFunction(() => window.modularReady);

  const stub = await page.evaluate(() => customElements.get('f1-sensor-card').getStubConfig());
  expect(stub.modules).toEqual([]);
  await page.evaluate(config => window.mountModular({ editor: true, config }), stub);
  await expect(page.locator('.module-list li')).toHaveCount(0);
  await expect(page.getByText('Add your first module in the editor.', { exact: true })).toBeVisible();
  await expect(page.getByRole('button', { name: /Build your own/ })).toBeVisible();
  await page.getByRole('button', { name: /^Race weekend/ }).click();
  await expect(page.locator('.module-list li')).toHaveCount(4);
  await expect(page.getByRole('region', { name: 'Replace content', exact: true })).toHaveCount(0);
  const saved = await page.evaluate(() => window.savedConfig);
  expect(saved.modules.map(module => module.type)).toEqual(['overview', 'calendar', 'weather', 'weather']);
  await page.reload();
  await page.waitForFunction(() => window.modularReady);
  await page.evaluate(config => window.mountModular({ editor: true, config }), saved);
  await expect(page.locator('.module-list li')).toHaveCount(4);
  await expect(page.locator('details.starter')).not.toHaveAttribute('open', '');
});

// Start with an empty dashboard so an earlier unversioned import cannot
// pre-register a card and mask a missing resource or stale nested import.
async function openEmptyDashboard(page) {
  await page.route('**/empty-dashboard', route => route.fulfill({
    contentType: 'text/html', body: '<!doctype html><main></main>',
  }));
  await page.goto('/empty-dashboard');
}

for (const query of ['', '&legacy=0', '&legacy=1']) {
  test(`managed resource registers only the modular card with query "${query}"`, async ({ page }) => {
    await openEmptyDashboard(page);
    const registered = await page.evaluate(async url => {
      await import(url);
      const card = customElements.get('f1-sensor-card');
      return {
        picker: window.customCards.map(item => item.type),
        editor: (await card.getConfigElement()).localName,
        archiveAlias: Boolean(customElements.get('f1-session-archive-card')),
        oldCard: Boolean(customElements.get('f1-next-race-card')),
      };
    }, `${base}register.js?v=registration-test${query}`);
    expect(registered).toEqual({ picker: ['f1-sensor-card'], editor: 'f1-sensor-card-editor', archiveAlias: false, oldCard: false });
  });
}

test('managed registration loads catalog, card, editor and tyre images from the same version', async ({ page }) => {
  await openEmptyDashboard(page);
  const version = 'release version+1';
  const requests = [];
  page.on('request', request => {
    const url = new URL(request.url());
    if (url.pathname.startsWith(base)) requests.push(url);
  });
  await page.evaluate(async ({ base, version }) => {
    const query = `?v=${encodeURIComponent(version)}`;
    await import(`${base}register.js${query}`);
    const { makeDemo } = await import(`${base}modular/demo.js${query}`);
    const { hass, preview } = makeDemo('race');
    const entry = preview.entries[0];
    const state = hass.states[entry.entities.tyre_statistics];
    for (const compound of ['INTERMEDIATE', 'WET']) state.attributes.compounds[compound] = structuredClone(state.attributes.compounds.SOFT);
    const card = document.createElement('f1-sensor-card');
    card.hass = hass;
    card.previewData = preview;
    card.setConfig({ appearance: { tyre_style: 'both' }, modules: [{ type: 'tyres', options: { content: 'statistics' }, fields: ['tyre'] }] });
    document.querySelector('main').append(card);
  }, { base, version });
  await expect(page.getByRole('img', { name: 'Tyre · Wet', exact: true }).first()).toBeVisible();
  assertManagedResources(requests, base, version);
  const paths = requests.map(url => url.pathname);
  const catalog = paths.indexOf(`${base}modular/catalog.js`);
  expect(paths.indexOf(`${base}modular/card.js`)).toBeGreaterThan(catalog);
  expect(paths.indexOf(`${base}modular/editor.js`)).toBeGreaterThan(catalog);
});
