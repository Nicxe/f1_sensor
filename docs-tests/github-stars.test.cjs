const {test} = require('node:test');
const assert = require('node:assert/strict');
const plugin = require('../scripts/docs/github-stars.cjs');
const fallback = require('../src/data/github-stars.json');
test('build fetch supplies a real count and preserves the verified snapshot on failure', async () => {
  const original = global.fetch;
  try {
    global.fetch = async () => ({ok: true, json: async () => ({stargazers_count: 1234})});
    assert.equal((await plugin().loadContent()).count, 1234);
    global.fetch = async () => ({ok: false});
    assert.deepEqual(await plugin().loadContent(), fallback);
    global.fetch = async () => ({ok: true, json: async () => ({stargazers_count: -1})});
    assert.deepEqual(await plugin().loadContent(), fallback);
  } finally {global.fetch = original;}
});
