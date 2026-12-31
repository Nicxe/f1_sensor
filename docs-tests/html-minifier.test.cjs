const assert = require('node:assert/strict');
const test = require('node:test');

const {getHtmlMinifier} = require('@docusaurus/bundler/lib/minifyHtml.js');
const HtmlWebpackPlugin = require('html-webpack-plugin');

const html = '<!doctype html><html><head><style type="text/css">p { color: red }</style></head>'
  + '<body><p class="z a"> hello </p><script type="text/javascript">window.answer = 42;</script></body></html>';

test('Docusaurus can minify HTML with the replacement package', async () => {
  const minifier = await getHtmlMinifier({type: 'terser'});
  const {code, warnings} = await minifier.minify(html);

  assert.deepEqual(warnings, []);
  assert.match(code, /class="z a"/);
  assert.match(code, /<script>window\.answer=42<\/script>/);
  assert.doesNotMatch(code, /type="text\/(?:css|javascript)"/);
});

test('HTML webpack plugin returns minified HTML and preserves parse errors', async () => {
  const plugin = new HtmlWebpackPlugin();
  const compiler = {options: {mode: 'production'}};
  const tags = {headTags: [], bodyTags: []};

  const result = await plugin.postProcessHtml(compiler, html, {}, tags);
  assert.equal(typeof result, 'string');
  assert.match(result, /class="z a"/);
  assert.doesNotMatch(result, /type="text\/(?:css|javascript)"/);

  await assert.rejects(
    plugin.postProcessHtml(compiler, '<div title="unterminated></div>', {}, tags),
    /html-webpack-plugin could not minify the generated output/,
  );
});
