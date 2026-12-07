const { test, expect } = require('@playwright/test');
const AxeBuilder = require('@axe-core/playwright').default;
const { expectedMessage } = require('./localization-fixture.cjs');

for (const editor of [false, true]) {
  test(`modular ${editor ? 'editor' : 'card'} remains accessible in forced colors at 200 percent zoom`, async ({ page }) => {
    await page.setViewportSize({ width: 900, height: 900 });
    await page.emulateMedia({ reducedMotion: 'reduce', forcedColors: 'active' });
    await page.goto('/frontend-tests/modular.html');
    await page.waitForFunction(() => window.modularReady);
    await page.evaluate(editor => {
      document.body.style.zoom = '2';
      window.mountModular({ editor, nativePreview: false, config: { modules: [{ type: 'overview' }] } });
    }, editor);
    await expect(page.locator(editor ? 'f1-sensor-card-editor' : 'f1-module-view')).toBeVisible();
    const { violations } = await new AxeBuilder({ page }).include('#root').analyze();
    expect(violations.filter(({ impact }) => ['serious', 'critical'].includes(impact))).toEqual([]);
  });
}

test('the modular card picker uses the browser language and registers once', async ({ page }) => {
  await page.addInitScript(() => Object.defineProperty(navigator, 'language', { configurable: true, value: 'sv-SE' }));
  await page.goto('/frontend-tests/modular.html');
  await page.waitForFunction(() => window.modularReady);
  const metadata = await page.evaluate(async () => {
    const url = '/custom_components/f1_sensor/www/f1-sensor-live-data-card/register.js';
    await import(url);
    await import(url + '?v=updated');
    return window.customCards;
  });
  expect(metadata).toEqual([expect.objectContaining({
    type: 'f1-sensor-card', name: expectedMessage('sv', 'card.modular.name'),
    description: expectedMessage('sv', 'card.modular.description'),
  })]);
});

for (const width of [390, 1050]) {
  test(`review the modular session card at ${width}px @visual`, async ({ page }, testInfo) => {
    await page.setViewportSize({ width, height: 900 });
    await page.goto('/frontend-tests/modular.html');
    await page.waitForFunction(() => window.modularReady);
    await page.evaluate(() => window.mountModular({ scene: 'race', config: {
      title: 'Race session', appearance: { logos: false, flags: false },
      modules: [{ type: 'overview' }, { type: 'timing', fields: ['position', 'driver', 'last_lap'] }],
    } }));
    const card = page.locator('f1-sensor-card');
    await expect(card.locator('f1-module-view')).toHaveCount(2);
    await expect(card.getByRole('table').first()).toBeVisible();
    const path = testInfo.outputPath(`modular-session-${width}px.png`);
    await card.screenshot({ path, animations: 'disabled' });
    await testInfo.attach('Modular session card', { path, contentType: 'image/png' });
  });
}
