const { test, expect } = require('@playwright/test');
const { circuits } = require('./fixtures/map-catalog-2026.json');
const directMaps = {
  '63': require('./fixtures/marshal-sakhir-2025.json'),
  '152': require('./fixtures/marshal-las-vegas-2026.json'),
};

test.beforeEach(async ({ page }) => {
  page.on('pageerror', error => { throw error; });
  await page.goto('/frontend-tests/modular.html');
  await page.waitForFunction(() => window.modularReady);
});

test('marshal replay is off by default and the editor preserves an explicit choice', async ({ page }) => {
  await page.evaluate(() => window.mountModular({ editor: true, config: { modules: [{ type: 'map', fields: ['track_map'] }] } }));
  const editor = page.locator('f1-sensor-card-editor');
  await editor.getByText('Module options', { exact: true }).click();
  const checkbox = editor.getByRole('checkbox', { name: /Show marshal flags/ });
  await expect(checkbox).not.toBeChecked();
  await checkbox.check();
  await expect(page.locator('#native-preview .marshal-key')).toContainText('Singapore');
  await expect(page.locator('#native-preview .marshal-key')).toContainText('Sakhir');
  await expect(page.locator('#native-preview .marshal-key')).toContainText('Baku');
  await expect(page.locator('#native-preview .marshal-key')).toContainText('Spa-Francorchamps');
  await expect(page.locator('#native-preview .marshal-key')).toContainText('Austin');
  await expect(page.locator('#native-preview .marshal-key')).toContainText('Las Vegas');
  await expect(page.locator('#native-preview .marshal-key')).toContainText('Lusail');
  expect(await page.evaluate(() => window.savedConfig.modules[0].options.show_marshal_flags)).toBe(true);
  await checkbox.uncheck();
  await expect(page.locator('#native-preview .marshal-key')).toHaveCount(0);
});

for (const [circuit, wrap, start, end, next, nextEnd] of [
  ['61', 9, 9839, 246, 10, 700],
  ['14', 6, 9832, 770, 7, 1122],
  ['63', 18, 9628, 184, 1, 1328],
  ['10', 8, 9917, 225, 9, 841],
  ['2', 16, 9628, 164, 17, 544],
  ['65', 1, 9503, 773, 2, 1886],
  ['39', 3, 9633, 112, 4, 575],
  ['23', 1, 9530, 390, 2, 862],
  ['19', 8, 9890, 525, 9, 1110],
  ['144', 1, 9775, 89, 2, 663],
  ['7', 21, 9971, 200, 1, 582],
  ['9', 1, 9935, 535, 2, 915],
  ['152', 3, 9606, 76, 4, 699],
  ['150', 19, 9401, 177, 20, 347],
]) {
  test('marshal overlays on ' + circuit + ' follow the path across its seam, retire independently and hide on seek', async ({ page }) => {
    const snapshot = directMaps[circuit] ?? circuits.find(record => record.circuit_key === circuit).snapshot;
    await page.evaluate(async ({ snapshot, wrap, start, end, next, nextEnd }) => {
      const base = '/custom_components/f1_sensor/www/f1-sensor-live-data-card/modular/';
      const { mapModel } = await import(base + 'map-data.js');
      await import(base + 'map-view.js');
      const view = document.createElement('f1-track-map-view');
      view.style.cssText = 'display:block;width:316px;--f1-panel:#17191e;--f1-text:#f2f3f7;--f1-muted:#a7adb8;--f1-border:#454b56';
      view.settings = { language: 'en', accessibility: { motion: 'reduced' }, appearance: {} };
      view.module = { fields: ['track_map'], options: { show_marshal_flags: true, labels: 'off', orientation: 'raw', vertical: 'normal', show_driver_list: false } };
      document.querySelector('#root').replaceChildren(view);
      window.plotMarshal = (sectors, extra = {}) => {
        const report = { session_key: snapshot.session.session_key, session_generation: 1, status: sectors.length ? 'active' : 'clear', sectors };
        if (snapshot.session.marshal_generation) {
          Object.assign(report, { circuit_key: snapshot.session.circuit_key, season: Number(snapshot.session.path.slice(0, 4)), geometry_fingerprint: snapshot.track.geometry_fingerprint });
        }
        view.model = mapModel({ ...snapshot, marshal_flags: report, ...extra }, view.module);
        return view.updateComplete;
      };
      await window.plotMarshal([[wrap, 'DOUBLE YELLOW', start, end], [next, 'YELLOW', end, nextEnd]]);
    }, { snapshot, wrap, start, end, next, nextEnd });
    const map = page.locator('f1-track-map-view');
    await expect(map.locator('.marshal')).toHaveCount(2);
    await expect(map.locator('.marshal-key')).toContainText('Sector ' + wrap + ' · Double yellow');
    await expect(map.locator('.marshal-divider')).toHaveCount(1);
    expect(await map.locator('.marshal-double').evaluate(path => {
      const track = path.getRootNode().querySelector('.track');
      return [path.getAttribute('d') === track.getAttribute('d'), ...[.001, .5, .999].map(t => path.isPointInStroke(track.getPointAtLength(track.getTotalLength() * t)))];
    })).toEqual([true, true, false, true]);
    await page.evaluate(({ next, end, nextEnd }) => window.plotMarshal([[next, 'YELLOW', end, nextEnd]]), { next, end, nextEnd });
    await expect(map.locator('.marshal')).toHaveCount(1);
    await expect(map.locator('.marshal-key')).toContainText('Sector ' + next + ' · Yellow');
    await expect(map.locator('.marshal-divider')).toHaveCount(0);
    await page.evaluate(() => window.plotMarshal([]));
    await expect(map.locator('.marshal')).toHaveCount(0);
    await expect(map.locator('.marshal-key')).toContainText('No local yellow flags');
    await page.evaluate(() => window.plotMarshal([[3, 'YELLOW', 100, 510]], { replay_state: 'seeking' }));
    await expect(map.locator('.marshal-key')).toContainText('unavailable');
    await expect(map.locator('.marshal')).toHaveCount(0);
    await expect(map.locator('.track')).toBeVisible();
    await expect(map.locator('.track')).not.toHaveCSS('stroke', 'none');
  });
}

test('only visible track maps request marshal flags while switching tabs and editing the layer', async ({ page }) => {
  await page.evaluate(() => {
    window.mountModular({ config: { layout: 'tabs', modules: [
      { id: 'plain', title: 'Overview', type: 'map' },
      { id: 'flags', title: 'Flags', type: 'map', unavailable: 'hide', options: { show_marshal_flags: true } },
    ] } });
    const card = window.fixtureCard, demo = window.fixtureDemo;
    card.entries = demo.preview.entries; card.previewData = null;
    window.mapLayers = []; window.closedMaps = 0;
    card.hass = { ...demo.hass, connection: Object.assign(new EventTarget(), { subscribeEvents: async () => () => {}, subscribeMessage: async (callback, message) => {
      if (message.type !== 'f1_sensor/track_map/subscribe') return () => {};
      window.mapLayers.push(message.marshal_flags ?? false);
      callback({ protocol_version: 2, type: 'snapshot', entry_id: 'demo', sequence: 1, geometry_revision: 1, snapshot: demo.preview.map });
      return () => window.closedMaps++;
    } }), callWS: async () => demo.preview.entries };
  });
  const tab = name => page.locator('f1-sensor-card nav').getByRole('button', { name, exact: true });
  await expect(tab('Flags')).toBeVisible();
  await expect.poll(() => page.evaluate(() => window.mapLayers)).toEqual([false]);
  await tab('Flags').click();
  await expect(page.locator('.marshal-key:visible')).toHaveCount(1);
  await expect.poll(() => page.evaluate(() => window.mapLayers)).toEqual([false, true]);
  await page.evaluate(() => {
    const card = window.fixtureCard;
    card.setConfig({ ...card.config, modules: card.config.modules.map(module => ({ ...module, options: { ...module.options, show_marshal_flags: false } })) });
  });
  await expect(page.locator('.marshal-key')).toHaveCount(0);
  await expect.poll(() => page.evaluate(() => window.mapLayers)).toEqual([false, true, false]);
  await tab('Overview').click();
  await page.evaluate(async () => {
    const card = window.fixtureCard;
    card.hass.connection.dispatchEvent(new Event('disconnected'));
    card.setConfig({ ...card.config, modules: card.config.modules.map(module => ({ ...module, options: { ...module.options, show_marshal_flags: true } })) });
    await card.updateComplete;
    await new Promise(resolve => requestAnimationFrame(resolve));
  });
  expect(await page.evaluate(() => window.mapLayers)).toEqual([false, true, false]);
  await page.evaluate(() => window.fixtureCard.hass.connection.dispatchEvent(new Event('ready')));
  await expect.poll(() => page.evaluate(() => window.mapLayers)).toEqual([false, true, false, true]);
  await page.evaluate(() => window.fixtureCard.remove());
  await expect.poll(() => page.evaluate(() => window.closedMaps)).toBe(4);
});
