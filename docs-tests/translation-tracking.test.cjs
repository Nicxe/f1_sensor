const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {spawnSync} = require('node:child_process');

test('translation tracking detects changed source and target, and exports update material', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'f1-translation-'));
  try {
    const entries = JSON.parse(fs.readFileSync('i18n/translation-manifest.json'));
    for (const file of new Set(['scripts/docs/translations.py', 'i18n/translation-manifest.json', 'i18n/TRANSLATING.md', ...entries.flatMap(e => [e.target, ...Object.keys(e.sources)])])) {
      fs.mkdirSync(path.dirname(path.join(root, file)), {recursive: true});
      fs.copyFileSync(file, path.join(root, file));
    }
    const run = command => spawnSync('python3', ['scripts/docs/translations.py', command], {cwd: root, encoding: 'utf8'});
    assert.equal(run('check').status, 0);
    fs.appendFileSync(path.join(root, 'docusaurus.config.js'), '\n// changed source\n');
    assert.equal(run('check').status, 1);
    const pending = JSON.parse(run('pending').stdout);
    assert.ok(pending.some(e => e.target.endsWith('navbar.json') && e.sources['docusaurus.config.js']));
    fs.appendFileSync(path.join(root, entries[0].target), '\nChanged translation\n');
    assert.ok(JSON.parse(run('check').stdout).some(e => e.changed.includes(entries[0].target)));
  } finally { fs.rmSync(root, {recursive: true, force: true}); }
});

test('new English pages require a translated and accepted Swedish counterpart', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'f1-new-translation-'));
  try {
    for (const dir of ['scripts/docs', 'i18n', 'docs']) fs.mkdirSync(path.join(root, dir), {recursive: true});
    fs.copyFileSync('scripts/docs/translations.py', path.join(root, 'scripts/docs/translations.py'));
    fs.writeFileSync(path.join(root, 'i18n/translation-manifest.json'), '[]');
    fs.writeFileSync(path.join(root, 'i18n/TRANSLATING.md'), 'Translate completely.');
    fs.writeFileSync(path.join(root, 'docs/new.md'), '# New document');
    const run = (...args) => spawnSync('python3', ['scripts/docs/translations.py', ...args], {cwd: root, encoding: 'utf8'});
    assert.equal(run('check').status, 1);
    const pending = JSON.parse(run('pending').stdout);
    assert.equal(pending[0].sources['docs/new.md'], '# New document');
    const target = pending[0].target;
    assert.notEqual(run('accept', '--target', target).status, 0);
    fs.mkdirSync(path.dirname(path.join(root, target)), {recursive: true});
    fs.writeFileSync(path.join(root, target), '# Nytt dokument');
    assert.equal(run('check').status, 1, 'a file alone is not a reviewed translation');
    assert.equal(run('accept', '--target', target).status, 0);
    assert.equal(run('check').status, 0);
    fs.rmSync(path.join(root, 'docs/new.md'));
    assert.equal(run('check').status, 1, 'removed sources require reconciliation');
  } finally { fs.rmSync(root, {recursive: true, force: true}); }
});
