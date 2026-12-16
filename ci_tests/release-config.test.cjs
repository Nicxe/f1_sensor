'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const {createRequire} = require('node:module');
const path = require('node:path');
const config = require('../release.config.cjs');

test('loads the complete release pipeline with GitHub drafts for manual publication', async () => {
  const {resolveConfig} = await import('@semantic-release/core');
  const {options} = await resolveConfig({
    cwd: path.resolve(__dirname, '..'),
    env: {PATH: process.env.PATH, GIT_ALLOW_PROTOCOL: 'file'},
    logger: {log() {}, success() {}}
  }, {dryRun: true}, {buildPlugins: true});
  const github = options.plugins.find(plugin => Array.isArray(plugin)
    && plugin[0] === '@semantic-release/github');
  assert.equal(github[1].draftRelease, true);
});

test('disables the unused npm publishing plugin', () => {
  const configuredPlugins = config.plugins.map(plugin => Array.isArray(plugin) ? plugin[0] : plugin);
  assert.ok(!configuredPlugins.includes('@semantic-release/npm'));

  const requireFromSemanticRelease = createRequire(require.resolve('semantic-release'));
  assert.equal(requireFromSemanticRelease.resolve('@semantic-release/npm'),
    require.resolve('../.github/npm-publish-disabled'));
  assert.throws(
    () => requireFromSemanticRelease('@semantic-release/npm'),
    /npm package publishing is disabled for F1 Sensor releases/
  );
});

test('does not release the known internal-only fixes again', () => {
  const analyzer = config.plugins.find(plugin => Array.isArray(plugin)
    && plugin[0] === '@semantic-release/commit-analyzer');
  const rules = analyzer?.[1]?.releaseRules || [];
  assert.deepEqual(rules.filter(rule => rule.release === false), [
    {
      type: 'fix',
      scope: 'compatibility',
      subject: 'Verify release tags from GitHub directly',
      release: false
    },
    {
      type: 'fix',
      scope: 'compatibility',
      subject: 'tolerate delayed release assets',
      release: false
    },
    {
      type: 'fix',
      scope: 'ci',
      subject: 'wait for promotion verification registration',
      release: false
    }
  ]);
});

test('misclassified release-workflow history produces no semantic release', async () => {
  const analyzer = config.plugins.find(plugin => Array.isArray(plugin)
    && plugin[0] === '@semantic-release/commit-analyzer');
  const {analyzeCommits} = await import('@semantic-release/commit-analyzer');
  const releaseType = await analyzeCommits(analyzer[1], {
    commits: [
      {message: 'fix(compatibility): Verify release tags from GitHub directly'},
      {message: 'fix(compatibility): tolerate delayed release assets'},
      {message: 'fix(ci): wait for promotion verification registration'}
    ],
    logger: {log() {}}
  });
  assert.equal(releaseType, null);
});
