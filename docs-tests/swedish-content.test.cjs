const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const yaml = require('js-yaml');
const matter = text => ({data: yaml.load(text.match(/^---\n([\s\S]*?)\n---/)?.[1] || '') || {}});
const cheerio = require('cheerio');
const root = path.resolve(__dirname, '..');
const build = path.join(root, process.env.F1_DOCS_TEST_BUILD_DIR || 'build');

// A complete translation must keep executable examples, media, routes and deep
// links intact. Compare against current English sources, not fixed text snapshots.
test('all English documents have complete Swedish structure and unchanged code examples', () => {
  for (const relative of fs.readdirSync(path.join(root, 'docs'), {recursive: true}).filter(name => /\.mdx?$/.test(name))) {
    const source = fs.readFileSync(path.join(root, 'docs', relative), 'utf8');
    const targetPath = path.join(root, 'i18n/sv/docusaurus-plugin-content-docs/current', relative);
    assert.ok(fs.existsSync(targetPath), `Missing Swedish document: ${relative}`);
    const translated = fs.readFileSync(targetPath, 'utf8');
    const code = text => text.match(/^```[^\n]*\n[\s\S]*?^```/gm) || [];
    assert.deepEqual(code(translated), code(source), `Executable examples changed: ${relative}`);
    const english = matter(source);
    const swedish = matter(translated);
    for (const key of ['id', 'slug', 'hide_title', 'hide_table_of_contents', 'displayed_sidebar']) {
      assert.deepEqual(swedish.data[key], english.data[key], `${relative}: ${key}`);
    }
    const headings = text => text.replace(/^```[^\n]*\n[\s\S]*?^```/gm, '').match(/^#{1,6}\s/gm) || [];
    assert.deepEqual(headings(translated), headings(source), `Missing or reordered sections: ${relative}`);
    const route = english.data.slug ?? path.posix.join(path.dirname(relative), english.data.id ?? path.basename(relative).replace(/\.mdx?$/, ''));
    const filename = route === '/' ? 'index.html' : `${route.replace(/^\//, '')}.html`;
    const englishHtml = cheerio.load(fs.readFileSync(path.join(build, filename), 'utf8'));
    const swedishHtml = cheerio.load(fs.readFileSync(path.join(build, 'sv', filename), 'utf8'));
    const ids = $ => $('main h1[id], main h2[id], main h3[id], main h4[id], main h5[id], main h6[id]').map((_, el) => $(el).attr('id')).get();
    assert.deepEqual(ids(swedishHtml), ids(englishHtml), `Heading links changed: ${relative}`);
    const images = $ => $('main img').map((_, el) => $(el).attr('src').replace('/sv/', '/')).get();
    assert.deepEqual(images(swedishHtml), images(englishHtml), `Images changed: ${relative}`);
  }
});

test('localized footer retains the English build year', () => {
  const english = cheerio.load(fs.readFileSync(path.join(build, 'index.html'), 'utf8'))('.footer__copyright').text();
  const swedish = cheerio.load(fs.readFileSync(path.join(build, 'sv/index.html'), 'utf8'))('.footer__copyright').text();
  const year = english.match(/© \d{4}/)?.[0];
  assert.ok(year, 'English footer is missing its build year');
  assert.ok(swedish.includes(year), 'Swedish footer must use the same build year');
  assert.ok(!swedish.includes('{year}'), 'Year placeholder was not rendered');
});
