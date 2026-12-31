const { test, expect } = require('@playwright/test');

test.beforeEach(async ({ page }) => {
  await page.goto('/frontend-tests/modular.html');
  await page.waitForFunction(() => window.modularReady);
});

test('card sizing waits for layout instead of forcing geometry during its DOM update', async ({ page }) => {
  await page.evaluate(() => {
    const prototype = customElements.get('f1-sensor-card').prototype;
    const updated = prototype.updated, bounds = Element.prototype.getBoundingClientRect;
    window.geometryDuringUpdate = [];
    let updating = false;
    prototype.updated = function(...args) {
      updating = true;
      try { return updated.apply(this, args); } finally { updating = false; }
    };
    Element.prototype.getBoundingClientRect = function(...args) {
      if (updating) window.geometryDuringUpdate.push(this.localName);
      return bounds.apply(this, args);
    };
    window.mountModular({ config: { modules: [{ type: 'overview' }, { type: 'weather' }] } });
  });
  await expect(page.locator('f1-module-view').first()).toBeVisible();
  await expect.poll(() => page.evaluate(() => window.fixtureCard.measuredHeight)).toBeGreaterThan(0);
  expect(await page.evaluate(() => window.geometryDuringUpdate)).toEqual([]);
});

test('the first reported card size includes the rendered modules', async ({ page }) => {
  const result = await page.evaluate(async () => {
    window.mountModular({ preset: 'session' });
    const card = window.fixtureCard;
    const first = await card.getCardSize();
    const renderedAtReturn = [...card.moduleNodes.values()].every(node => node.hasUpdated);
    await Promise.all([...card.moduleNodes.values()].map(node => node.updateComplete));
    const actual = Math.max(1, Math.ceil(card.shadowRoot.querySelector('ha-card').getBoundingClientRect().height / 50));
    return { first, actual, renderedAtReturn };
  });
  expect(result.renderedAtReturn).toBe(true);
  expect(result.first).toBe(result.actual);
});

test('first module render yields a task while later protection updates stay immediate', async ({ page }) => {
  const result = await page.evaluate(async () => {
    const module = document.createElement('f1-module-view');
    module.module = { type: 'weather', options: {}, fields: [] };
    module.settings = { language: 'en', appearance: {} };
    module.model = { blocked: 'Initial content' };
    let firstTask = false;
    setTimeout(() => { firstTask = true; }, 0);
    document.querySelector('#root').append(module);
    await module.updateComplete;
    const firstYielded = firstTask;
    let nextTask = false;
    setTimeout(() => { nextTask = true; }, 0);
    module.model = { blocked: 'Protected content' };
    await module.updateComplete;
    const result = { firstYielded, updateYielded: nextTask, text: module.shadowRoot.textContent };
    module.remove();
    return result;
  });
  expect(result.firstYielded).toBe(true);
  expect(result.updateYielded).toBe(false);
  expect(result.text).toContain('Protected content');
  expect(result.text).not.toContain('Initial content');
});
