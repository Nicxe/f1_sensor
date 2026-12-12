const { test, expect } = require('@playwright/test');

test.beforeEach(async ({ page }) => {
  page.on('pageerror', error => { throw error; });
  await page.goto('/frontend-tests/modular.html');
  await page.waitForFunction(() => window.modularReady);
});

for (const language of ['en', 'fr']) {
test(`telemetry complete-recording explanation is visible by default and can be hidden in ${language}`, async ({ page }) => {
  await page.evaluate(language => window.mountModular({ language, scene: 'replay', config: {
    modules: [{ type: 'telemetry' }],
  } }), language);
  const telemetry = page.locator('f1-telemetry-view');
  await expect(telemetry.locator('svg.plot').first()).toBeVisible();
  const selected = await telemetry.evaluate(node => node.model.selected);
  expect(selected.length).toBeGreaterThan(0);
  await expect(page.getByText(/Analysis of the complete recording\./)).toBeVisible();
  await expect(page.getByText(/including laps beyond the current playback position/)).toBeVisible();
  await expect(page.getByText(/Lap windows use observed timing updates/)).toBeVisible();
  await page.evaluate(() => {
    const card = window.fixtureCard;
    const states = structuredClone(card.hass.states);
    for (const [key, value] of Object.entries(states)) {
      if (key.startsWith('media_player.') && key.includes('replay')) value.attributes.media_position = 0;
    }
    card.hass = { ...card.hass, states };
  });
  await expect(page.getByText(/including laps beyond the current playback position/)).toBeVisible();
  await page.evaluate(() => {
    const card = window.fixtureCard;
    card.setConfig({ ...card.config, modules: card.config.modules.map(module => ({ ...module, options: { ...module.options, show_explanation: false } })) });
  });
  await expect(page.getByText(/Analysis of the complete recording\./)).toHaveCount(0);
  await expect(page.getByText(/including laps beyond the current playback position/)).toHaveCount(0);
  await expect(page.getByText(/Lap windows use observed timing updates/)).toHaveCount(0);
  await expect(telemetry.locator('svg.plot').first()).toBeVisible();
  expect(await telemetry.evaluate(node => node.model.selected)).toEqual(selected);
});
}

test('No Spoiler removes retrospective telemetry and its sample details', async ({ page }) => {
  await page.evaluate(() => window.mountModular({ scene: 'replay', config: {
    modules: [{ type: 'telemetry' }],
  } }));
  await page.getByRole('button', { name: 'Show data table', exact: true }).click();
  await expect(page.locator('f1-telemetry-view table')).toBeVisible();
  await page.evaluate(() => {
    const card = window.fixtureCard;
    card.hass = { ...card.hass, states: { ...card.hass.states,
      'switch.f1_demo_spoilers': { state: 'on', attributes: {} },
    } };
  });
  await expect(page.getByText('Spoiler protection is active.')).toBeVisible();
  await expect(page.locator('f1-telemetry-view')).toHaveCount(0);
  expect(await page.evaluate(() => window.fixtureCard.telemetry.resources.size)).toBe(0);
});
