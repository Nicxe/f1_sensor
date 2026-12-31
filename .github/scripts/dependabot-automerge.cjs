'use strict';

// Executed only from the trusted default-branch checkout. PR files are data.
const {isDeepStrictEqual: equal} = require('node:util');
const fs = require('node:fs');
const path = require('node:path');
const SHA = /^[a-f0-9]{40}$/;
const ALLOWED = new Set([
  '@docusaurus/core', '@docusaurus/plugin-content-docs', '@docusaurus/preset-classic',
  '@docusaurus/faster', '@docusaurus/module-type-aliases', '@docusaurus/types',
  '@easyops-cn/docusaurus-search-local', '@fontsource/barlow-condensed',
  '@fontsource/source-sans-3', '@mdx-js/react', 'clsx', 'prism-react-renderer',
  'react', 'react-dom', '@axe-core/playwright', '@playwright/test',
]);
const object = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const without = (value, keys) => Object.fromEntries(Object.entries(value).filter(([key]) => !keys.includes(key)));
const packageName = location => location.split('node_modules/').at(-1);
const releaseTool = name => name === 'semantic-release' || name.startsWith('@semantic-release/') ||
  name === '@nicxe/semantic-release-config' || name === 'conventional-changelog-conventionalcommits' || name === 'patch-package';

function compatible(before, after) {
  const parse = value => /^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/.test(value || '') ? value.split('.').map(Number) : null;
  const a = parse(before), b = parse(after);
  return Boolean(a && b && a.every(Number.isSafeInteger) && b.every(Number.isSafeInteger) &&
    a[0] === b[0] && (a[0] !== 0 || a[1] === b[1]) &&
    (b[1] > a[1] || (b[1] === a[1] && b[2] >= a[2])));
}

function patchedPackages(directory = path.join(__dirname, '../../patches')) {
  return patchNames(fs.readdirSync(directory));
}

function patchNames(names) {
  return names.filter(name => name.endsWith('.patch')).map(name => {
    const match = /^(.*?)\+\d+\.\d+\.\d+(?:[^/]*)\.patch$/.exec(name);
    if (!match) throw new Error('Unrecognized patch filename; manual review required.');
    return match[1].replaceAll('+', '/');
  });
}

function protectedPaths(packages, patched) {
  const protectedSet = new Set(Object.keys(packages).filter(location =>
    patched.includes(packageName(location)) || releaseTool(packageName(location))));
  function resolve(owner, name) {
    for (let directory = owner;;) {
      const candidate = `${directory ? directory + '/' : ''}node_modules/${name}`;
      if (packages[candidate]) return candidate;
      if (!directory) return null;
      const separator = directory.lastIndexOf('/node_modules/');
      directory = separator < 0 ? '' : directory.slice(0, separator);
    }
  }
  // Include shared/transitive dependencies of patched packages and release tools.
  for (const owner of protectedSet) {
    const entry = packages[owner];
    for (const name of Object.keys({...entry.dependencies, ...entry.optionalDependencies, ...entry.peerDependencies})) {
      const dependency = resolve(owner, name);
      if (dependency) protectedSet.add(dependency);
    }
  }
  return protectedSet;
}

function dependencyDecision(before, after, patched) {
  const fields = ['dependencies', 'devDependencies'];
  for (const snapshot of [before, after]) {
    if (!object(snapshot.package) || !object(snapshot.lock) || snapshot.lock.lockfileVersion !== 3 ||
        !object(snapshot.lock.packages) || !object(snapshot.lock.packages['']) ||
        Object.values(snapshot.lock.packages).some(entry => !object(entry)) ||
        fields.some(field => snapshot.package[field] !== undefined && !object(snapshot.package[field]))) return 'Incomplete npm evidence';
  }
  if (!equal(without(before.package, fields), without(after.package, fields)) ||
      !equal(without(before.lock, ['packages']), without(after.lock, ['packages'])) ||
      !equal(without(before.lock.packages[''], fields), without(after.lock.packages[''], fields))) return 'Package settings changed';
  const changedRoots = new Set();
  for (const field of fields) {
    const old = before.package[field] || {}, next = after.package[field] || {};
    if (!equal(Object.keys(old).sort(), Object.keys(next).sort())) return 'Dependencies added or removed';
    if (!equal(old, before.lock.packages[''][field] || {}) || !equal(next, after.lock.packages[''][field] || {})) return 'Manifest and lock disagree';
    for (const name of Object.keys(old)) {
      const a = before.lock.packages[`node_modules/${name}`], b = after.lock.packages[`node_modules/${name}`];
      if (old[name] === next[name] && equal(a, b)) continue;
      if (!ALLOWED.has(name) || !a || !b || !compatible(a.version, b.version)) return 'Unapproved or major direct update';
      const specA = /^([~^]?)(\d+\.\d+\.\d+)$/.exec(old[name]);
      const specB = /^([~^]?)(\d+\.\d+\.\d+)$/.exec(next[name]);
      if (!specA || !specB || specA[1] !== specB[1] || !compatible(specA[2], specB[2])) return 'Unapproved version range';
      changedRoots.add(name);
    }
  }
  if (!changedRoots.size) return 'No approved direct update';
  const old = before.lock.packages, next = after.lock.packages;
  const protectedSet = new Set([...protectedPaths(old, patched), ...protectedPaths(next, patched)]);
  for (const location of new Set([...Object.keys(old), ...Object.keys(next)])) {
    if (location === '' || equal(old[location], next[location])) continue;
    if (protectedSet.has(location)) return 'Patched package or release dependency changed';
    if (!location.startsWith('node_modules/')) return 'Workspace changed';
    for (const entry of [old[location], next[location]].filter(Boolean)) {
      if (entry.link || !/^https:\/\/registry\.npmjs\.org\//.test(entry.resolved || '') ||
          typeof entry.integrity !== 'string' || !entry.integrity) return 'Non-registry dependency';
    }
    if (old[location] && next[location] &&
        (!compatible(old[location].version, next[location].version) || old[location].version === next[location].version)) return 'Ambiguous, major or same-version lock change';
  }
  return null;
}

function eligibleRun(run, repository) {
  return run.event === 'pull_request' && run.path === '.github/workflows/ci.yml' &&
    run.status === 'completed' && run.conclusion === 'success' && SHA.test(run.head_sha || '') &&
    run.repository?.full_name === repository && run.head_repository?.full_name === repository &&
    run.head_branch?.startsWith('dependabot/') && Number.isSafeInteger(run.run_attempt) && run.run_attempt > 0;
}

async function runAutomerge({github, context, core, patched = patchedPackages()}) {
  const repository = `${context.repo.owner}/${context.repo.repo}`;
  const id = context.payload.workflow_run?.id;
  if (!Number.isSafeInteger(id) || id < 1) throw new Error('Invalid workflow run');
  const getRun = async () => (await github.rest.actions.getWorkflowRun({...context.repo, run_id: id})).data;
  const run = await getRun();
  const skip = reason => {core.info(`Manual/no merge: ${reason}`); return 'skipped';};
  if (run.id !== id || !eligibleRun(run, repository)) return skip('unapproved CI source');
  // GitHub can omit pull_requests in workflow_run, so resolve by exact branch/head.
  const pulls = await github.paginate(github.rest.pulls.list, {...context.repo, state:'open', base:'dev', head:`${context.repo.owner}:${run.head_branch}`, per_page:100});
  const candidates = pulls.filter(pr => pr.head.sha === run.head_sha);
  if (candidates.length !== 1) return skip('no unique current PR');
  const getPR = async () => (await github.rest.pulls.get({...context.repo, pull_number:candidates[0].number})).data;
  const pr = await getPR();
  const eligiblePR = current => current.state === 'open' && !current.draft && current.user?.login === 'dependabot[bot]' &&
    current.head.repo?.full_name === repository && current.base.repo?.full_name === repository &&
    current.base.ref === 'dev' && current.head.ref === run.head_branch && current.head.sha === run.head_sha &&
    current.mergeable_state === 'clean' && SHA.test(current.base.sha || '');
  if (!eligiblePR(pr)) return skip('PR is not a ready own-repository Dependabot update to dev');
  const files = await github.paginate(github.rest.pulls.listFiles, {...context.repo, pull_number:pr.number, per_page:100});
  if (!files.length || files.some(file => !['package.json','package-lock.json'].includes(file.filename) || file.status !== 'modified')) return skip('non-dependency files');
  const commits = await github.paginate(github.rest.pulls.listCommits, {...context.repo, pull_number:pr.number, per_page:100});
  if (!commits.length || commits.some(commit => commit.author?.login !== 'dependabot[bot]' || !commit.commit.verification?.verified)) return skip('unsigned or manual commits');
  async function snapshot(ref) {
    const result = {};
    for (const [key, file] of [['package','package.json'],['lock','package-lock.json']]) {
      const {data} = await github.rest.repos.getContent({...context.repo, path:file, ref});
      if (data.type !== 'file' || data.encoding !== 'base64' || typeof data.content !== 'string') throw new Error('Incomplete dependency file');
      result[key] = JSON.parse(Buffer.from(data.content, 'base64').toString('utf8'));
    }
    return result;
  }
  // dev can contain reviewed patches that have not yet reached the default branch.
  const patchFiles = (await github.rest.repos.getContent({...context.repo, path:'patches', ref:pr.base.sha})).data;
  if (!Array.isArray(patchFiles) || patchFiles.some(file => file.type !== 'file' || typeof file.name !== 'string')) return skip('incomplete target patch inventory');
  const targetPatches = [...new Set([...patched, ...patchNames(patchFiles.map(file => file.name))])];
  const reason = dependencyDecision(await snapshot(pr.base.sha), await snapshot(pr.head.sha), targetPatches);
  if (reason) return skip(reason);
  const jobs = await github.paginate(github.rest.actions.listJobsForWorkflowRun, {...context.repo, run_id:id, filter:'latest', per_page:100});
  const required = jobs.filter(job => job.name === 'CI required');
  if (required.length !== 1 || required[0].status !== 'completed' || required[0].conclusion !== 'success' || required[0].head_sha !== run.head_sha) return skip('missing successful CI required');
  const rules = await github.paginate('GET /repos/{owner}/{repo}/rules/branches/{branch}', {...context.repo, branch:'dev'});
  if (!rules.some(rule => rule.type === 'pull_request') || !rules.some(rule => rule.type === 'required_status_checks' &&
      rule.parameters?.strict_required_status_checks_policy && rule.parameters.required_status_checks?.some(check =>
        check.context === 'CI required' && check.integration_id === 15368))) return skip('missing strict GitHub Actions-bound protection');
  const current = await getPR(), latest = await getRun();
  if (!eligiblePR(current) || current.base.sha !== pr.base.sha || !eligibleRun(latest, repository) ||
      latest.id !== run.id || latest.head_sha !== run.head_sha || latest.head_branch !== run.head_branch || latest.run_attempt !== run.run_attempt) return skip('PR or CI changed during verification');
  let data;
  try {
    ({data} = await github.rest.pulls.merge({...context.repo, pull_number:pr.number, sha:pr.head.sha, merge_method:'merge'}));
  } catch (error) {
    if ([405,409].includes(error.status)) return skip('GitHub requires fresh checks or a refreshed branch');
    throw error;
  }
  if (!data.merged) throw new Error('GitHub refused the merge');
  // GITHUB_TOKEN merges do not trigger push workflows. Dispatch explicitly.
  try {
    await github.rest.actions.createWorkflowDispatch({...context.repo, workflow_id:'development.yml', ref:'dev'});
  } catch (error) {
    throw new Error(`PR #${pr.number} merged, but verification dispatch failed. Run Development checks on dev manually.`, {cause:error});
  }
  core.info(`Merged Dependabot PR #${pr.number}; dispatched development verification.`);
  return 'merged';
}

module.exports = {compatible, patchedPackages, dependencyDecision, runAutomerge};
