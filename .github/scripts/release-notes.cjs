'use strict';

const {execFileSync} = require('node:child_process');
const {latestStableTag, mergedReleaseTags, parseReleaseTag} = require('./release-stage.cjs');
const {releaseIssues} = require('./issue-fields.cjs');

function commitsBetween(from, to, context) {
  const run = args => execFileSync('git', args, {
    cwd: context.cwd, env: context.env, encoding: 'utf8'
  }).trim();
  return run(['rev-list', from ? `${from}..${to}` : to])
    .split('\n').filter(Boolean).map(hash => ({
      hash,
      message: run(['show', '-s', '--format=%B', hash]),
      committerDate: run(['show', '-s', '--format=%cI', hash])
    }));
}

function prepareNotes(config, context) {
  const shared = require('@nicxe/semantic-release-config');
  const compact = shared.prepareCompactNotes({
    since: config.compactSince,
    previous: context.lastRelease.gitHead || context.lastRelease.gitTag,
    head: context.nextRelease.gitHead || 'HEAD',
    cwd: context.cwd,
    locales: config.locales
  });
  const commits = context.commits.filter(commit => compact.hashes.has(commit.hash)
    && /^(?:feat|fix|perf|docs|blue|chore\((?:translations|accessibility|a11y|compatibility|i18n)\))(?=[(:!])/.test(commit.message));
  if (commits.length && (config.request || context.env?.GITHUB_REPOSITORY === config.repo)) {
    compact.credits = shared.collectCredits({
      repo: config.repo, commits,
      request: config.request || (endpoint => JSON.parse(execFileSync('gh', ['api', endpoint], {
        cwd: context.cwd, env: context.env, encoding: 'utf8', timeout: 10000,
        stdio: ['ignore', 'pipe', 'ignore']
      })))
    });
  }
  return compact;
}

function resolvedIssues(message) {
  const body = message.split(/\r?\n/).slice(1).join('\n')
    .split(/\n\s*BREAKING(?: |-)CHANGE:/, 1)[0].trim();
  const suffix = body.match(/(?:^|\s)((?:Fixes (?:Nicxe\/f1_sensor)?#\d+\.?\s*)+)$/i);
  return suffix ? [...suffix[1].matchAll(/#(\d+)/g)].map(match => Number(match[1])) : [];
}

async function generateNotes(pluginConfig, context) {
  const tag = context.nextRelease.gitTag;
  const release = parseReleaseTag(tag);
  let notesContext = context;
  if (release?.stage === 'rc') {
    const head = context.nextRelease.gitHead || 'HEAD';
    const previous = latestStableTag(mergedReleaseTags(head, context));
    notesContext = {
      ...context,
      commits: commitsBetween(previous, head, context),
      lastRelease: previous ? {gitTag: previous, gitHead: previous, version: previous.slice(1)} : {}
    };
  }
  const {generateNotes: render} = await import('@semantic-release/release-notes-generator');
  // Each render gets fresh filtering/deduplication state from the shared config.
  const compactNotes = pluginConfig.compactSince ? prepareNotes(pluginConfig, notesContext) : undefined;
  const options = pluginConfig.createOptions(compactNotes);
  const messages = new Map(notesContext.commits.map(commit => [commit.hash, commit.message]));
  const resolved = new Set();
  const finalizeContext = options.writerOpts.finalizeContext;
  options.writerOpts.finalizeContext = (...args) => {
    const finalized = finalizeContext(...args);
    finalized.releaseCandidate = release?.stage === 'rc';
    if (compactNotes) {
      for (const group of finalized.commitGroups) {
        for (const commit of group.commits) {
          for (const issue of resolvedIssues(messages.get(commit.hash))) resolved.add(issue);
        }
      }
    }
    return finalized;
  };
  const notes = await render(options, notesContext);
  if (!compactNotes) return notes;
  const visible = new Set(releaseIssues(notes, pluginConfig.repo));
  if ([...resolved].some(number => !visible.has(number))) {
    throw new Error('A resolved issue is missing from the generated change list.');
  }
  const marker = '<!-- f1-resolved-issues:v1:' + [...resolved].sort((a, b) => a - b).join(',') + ' -->';
  return notes.trimEnd() + '\n\n' + marker + '\n';
}

module.exports = {commitsBetween, generateNotes};
