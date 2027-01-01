const {test, expect} = require('@playwright/test');

test('Swedish documentation, blog and GitHub remain reachable', async ({page}) => {
  await page.goto('sv/');
  await expect(page.getByRole('heading', {name: /Formel 1\.\s*Hemma hos dig\./})).toBeVisible();
  await page.getByRole('main').getByRole('link', {name: /1\. Installera/}).click();
  await expect(page).toHaveURL(/\/sv\/getting-started\/installation$/);
  await expect(page.locator('h1')).toHaveText('Installera F1 Sensor');
  await page.goto('sv/features/live-delay');
  await expect(page.locator('main h1')).toContainText('Live Delay');
  await expect(page.locator('nav.navbar a[href="https://github.com/Nicxe/f1_sensor"]')).toBeVisible();
  await page.goto('blog');
  await expect(page.getByRole('link', {name: 'Find your way around F1 Sensor', exact: true}).first()).toBeVisible();
});

test('stars are rendered even when the browser cannot reach GitHub', async ({page}) => {
  await page.route('https://api.github.com/**', route => route.abort());
  await page.goto('');
  await expect(page.locator('nav .f1-github-stars')).toContainText(/★[0-9]/);
  await expect(page.locator('nav .f1-github-stars')).toHaveAttribute('href', 'https://github.com/Nicxe/f1_sensor');
});

test('language menu, installation and modal search preserve navigation and focus', async ({page}) => {
  await page.goto('getting-started/installation?from=language#done');
  await page.getByRole('button', {name: 'Language / Språk'}).click();
  const swedish = page.getByRole('link', {name: 'Svenska', exact: true});
  await expect(swedish.locator('svg')).toHaveCount(1);
  await swedish.click();
  await expect(page).toHaveURL(/sv\/getting-started\/installation\?from=language#done$/);
  await expect(page.locator('nav .f1-install')).toHaveText('Installera');
  const trigger = page.getByRole('button', {name: 'Öppna sökning'});
  await trigger.click();
  await expect(page.getByRole('dialog')).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(page.getByRole('dialog')).not.toBeVisible();
  await expect(trigger).toBeFocused();
});

test('search closes when a shortcut leads to the current page', async ({page}) => {
  await page.goto('getting-started/installation');
  const trigger = page.getByRole('button', {name: 'Open search'});
  await trigger.click();
  await page.getByRole('dialog').getByRole('link', {name: '↓ Install F1 Sensor'}).click();
  await expect(page.getByRole('dialog')).not.toBeVisible();
  await expect(trigger).toBeFocused();
});

test('Swedish home retains English layout, media and interactive controls', async ({page}) => {
  await page.goto('');
  const media = await page.locator('main img, main video source').evaluateAll(nodes => nodes.map(node => node.getAttribute('src')));
  const sections = await page.locator('main section').count();
  await page.goto('sv/');
  expect(await page.locator('main section').count()).toBe(sections);
  const swedishMedia = await page.locator('main img, main video source').evaluateAll(nodes => nodes.map(node => node.getAttribute('src')));
  expect(swedishMedia.map(src => src.replace('/sv/', '/'))).toEqual(media);
  await expect(page.getByRole('heading', {name: /Gul flagga/})).toBeVisible();
  const video = page.locator('main video');
  await expect(video).toHaveJSProperty('paused', true);
  await page.getByRole('button', {name: 'Spela demonstrationen', exact: true}).click();
  await expect(page.getByRole('button', {name: 'Pausa demonstrationen', exact: true})).toBeVisible();
  await page.getByRole('button', {name: 'Pausa demonstrationen', exact: true}).click();
  await expect(video).toHaveJSProperty('paused', true);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});

test('Swedish module and entity catalogs filter translated content', async ({page}) => {
  await page.goto('sv/cards/cards-overview');
  await page.getByRole('searchbox', {name: 'Hitta en modul'}).fill('Bankarta');
  await expect(page.getByRole('heading', {name: 'Bankarta', exact: true})).toBeVisible();
  await page.goto('sv/entities/live-data');
  await page.getByRole('searchbox').fill('säkerhetsbil');
  await expect(page.getByRole('heading', {name: 'Säkerhetsbil', exact: true})).toBeVisible();
});

test('Swedish full text search returns translated pages', async ({page}) => {
  await page.goto('sv/');
  await page.getByRole('button', {name: 'Öppna sökning'}).click();
  await page.getByRole('dialog').getByRole('combobox').fill('säkerhetsbil');
  await expect(page.getByRole('dialog').getByRole('option').first()).toContainText(/säkerhetsbil/i);
});

test('Swedish mobile header keeps search separate from the star count', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  await page.goto('sv/');
  const stars = await page.locator('nav.navbar .navbar__items--right .f1-github-stars').boundingBox();
  const search = await page.getByRole('button', {name: 'Öppna sökning'}).boundingBox();
  expect(stars.x + stars.width).toBeLessThanOrEqual(search.x);
  await page.getByRole('button', {name: 'Öppna sökning'}).click();
  await expect(page.getByRole('dialog')).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});

test('Dutch search and navigation stay on the localized site', async ({page}) => {
  await page.goto('nl/');
  await expect(page.locator('html')).toHaveAttribute('lang', 'nl');
  await expect(page.locator('nav .f1-install')).toHaveText('Installeren');
  await expect(page.getByRole('contentinfo')).toContainText('Problemen oplossen');
  await page.getByRole('button', {name: 'Zoeken openen'}).click();
  const dialog = page.getByRole('dialog');
  await expect(dialog).toContainText('Snelkoppelingen');
  const input = dialog.getByRole('combobox', {name: 'Zoeken', exact: true});
  await expect(input).toHaveAttribute('aria-autocomplete', 'list', {timeout: 15000});
  await input.fill('live vertraging');
  await dialog.locator('[class*="suggestion_"]').filter({hasText: /Live Delay/i}).first().click();
  await expect(page).toHaveURL(/\/nl\/features\/live-delay/);
  await page.goto('nl/search?q=vertraging');
  await expect(page.getByRole('searchbox', {name: 'Zoeken', exact: true})).toBeVisible();
  await page.goto('nl/features/weekend-analysis');
  await expect(page.getByRole('main')).toContainText('Volg een live sessie of laad een replay uit het archief.');
  await expect(page.getByRole('main')).toContainText('Met de nieuwste gebeurtenis bovenaan');
});

test('translation notices link the same English page and report only public details', async ({page}) => {
  const notice = page.locator('[data-translation-notice]');
  for (const locale of ['sv', 'nl']) {
    await page.goto(`${locale}/features/live-delay?private=do-not-share#demo`);
    await expect(notice).toBeVisible();
    await expect(notice).toContainText(locale === 'nl' ? 'Meld een vertaalfout' : 'Rapportera översättningsfel');
    for (const width of [997, 1280, 390]) {
      await page.setViewportSize({width, height: 820});
      const unobscured = await notice.evaluate(node => [...node.children].every(child => {
        const rect = child.getBoundingClientRect();
        return child.contains(document.elementFromPoint(rect.left + 2, rect.top + rect.height / 2));
      }));
      expect(unobscured, `translation notice at ${width}px`).toBe(true);
    }
    const links = notice.getByRole('link');
    const report = new URL(await links.last().getAttribute('href'));
    expect(report.pathname).toBe('/Nicxe/f1_sensor/issues/new');
    expect(report.searchParams.get('template')).toBe('translation.yml');
    expect(report.searchParams.get('language')).toBe(locale);
    expect(report.searchParams.get('page')).toMatch(new RegExp(`/${locale}/features/live-delay$`));
    expect(report.href).not.toContain('do-not-share');
    await links.first().click();
    await expect(page.locator('html')).toHaveAttribute('lang', 'en');
    await expect(page).toHaveURL(/\/f1_sensor\/features\/live-delay$/);
    await expect(notice).toHaveCount(0);
  }
});
