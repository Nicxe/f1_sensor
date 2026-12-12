const { test, expect } = require('@playwright/test');

test.beforeEach(async ({ page }) => {
  await page.goto('/frontend-tests/modular.html');
  await page.waitForFunction(() => window.modularReady);
  await page.evaluate(() => {
    window.originalRAF = window.requestAnimationFrame;
    window.originalCancelRAF = window.cancelAnimationFrame;
    window.queuedFrames = new Map(); let id = 0;
    window.requestAnimationFrame = callback => { window.queuedFrames.set(++id, callback); return id; };
    window.cancelAnimationFrame = id => window.queuedFrames.delete(id);
  });
});

test('removing a card before its first animation frame releases the queued render', async ({ page }) => {
  await page.evaluate(() => window.mountModular({ config: { modules: [{ type: 'timing' }] } }));
  await expect.poll(() => page.evaluate(() => window.queuedFrames.size)).toBe(1);
  const result = await page.evaluate(async () => {
    const card = window.fixtureCard, completion = card.updateComplete;
    card.remove();
    const completed = await Promise.race([completion.then(() => true), new Promise(resolve => setTimeout(() => resolve(false), 1000))]);
    const queued = window.queuedFrames.size;
    window.requestAnimationFrame = window.originalRAF;
    window.cancelAnimationFrame = window.originalCancelRAF;
    document.querySelector('#root').append(card);
    return { completed, queued };
  });
  expect(result).toEqual({ completed: true, queued: 0 });
  await expect(page.getByRole('columnheader', { name: 'Driver', exact: true })).toBeVisible();
});

test('initial renders advance one mounted card per frame in dashboard order', async ({ page }) => {
  await page.evaluate(() => {
    const config = { modules: [{ type: 'timing' }] };
    window.mountModular({ config });
    const first = window.fixtureCard;
    for (let index = 0; index < 3; index++) {
      const card = document.createElement('f1-sensor-card');
      card.hass = first.hass;
      card.previewData = first.previewData;
      card.setConfig(config);
      first.parentNode.append(card);
    }
  });
  const result = await page.evaluate(async () => {
    const cards = [...document.querySelectorAll('#root > f1-sensor-card')];
    cards[1].remove();
    const visiblePerFrame = [];
    for (const card of cards.filter(card => card.isConnected)) {
      const [next] = window.queuedFrames;
      if (!next) break;
      const [id, callback] = next;
      window.queuedFrames.delete(id);
      callback(performance.now());
      await card.updateComplete;
      visiblePerFrame.push(cards.map(card => Boolean(card.isConnected && card.shadowRoot?.querySelector('f1-module-view'))));
    }
    return { visiblePerFrame, remainingFrames: window.queuedFrames.size };
  });
  expect(result).toEqual({ visiblePerFrame: [
    [true, false, false, false],
    [true, false, true, false],
    [true, false, true, true],
  ], remainingFrames: 0 });
});

test('a new card waits until after its animation frame to mount the timing module', async ({ page }) => {
  await page.evaluate(() => window.mountModular({ config: { modules: [{ type: 'timing' }] } }));
  await expect.poll(() => page.evaluate(() => window.queuedFrames.size)).toBe(1);
  const result = await page.evaluate(async () => {
    const card = window.fixtureCard;
    const [frameId, startRender] = window.queuedFrames.entries().next().value;
    window.queuedFrames.delete(frameId);
    const hasModule = () => Boolean(card.shadowRoot?.querySelector('f1-module-view'));
    const inFrame = await new Promise(resolve => {
      window.originalRAF(startRender);
      window.originalRAF(() => resolve(hasModule()));
    });
    await card.updateComplete;
    return { inFrame, afterUpdate: hasModule() };
  });
  expect(result).toEqual({ inFrame: false, afterUpdate: true });
});
