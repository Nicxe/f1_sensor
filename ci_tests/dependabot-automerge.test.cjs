const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const yaml = require('js-yaml');
const {compatible, patchedPackages, dependencyDecision, runAutomerge} = require('../.github/scripts/dependabot-automerge.cjs');
const base = 'a'.repeat(40), head = 'b'.repeat(40);
const clone = value => structuredClone(value);
const entry = (version, dependencies = {}) => ({version, dependencies, resolved:`https://registry.npmjs.org/pkg/-/pkg-${version}.tgz`, integrity:'sha512-test'});
function snapshot(name = '@fontsource/source-sans-3', version = '6.0.0') {
  const pkg = {name:'fixture', scripts:{test:'node --test'}, dependencies:{[name]:`^${version}`}};
  return {package:pkg, lock:{name:'fixture', lockfileVersion:3, packages:{'':clone(pkg), [`node_modules/${name}`]:entry(version)}}};
}
const before = snapshot(), after = snapshot(undefined, '6.1.0');

test('approved stable patch/minor updates and grouped updates pass; major/downgrade/prerelease do not', () => {
  assert.equal(dependencyDecision(before, after, []), null);
  for (const [a,b] of [['1.2.3','1.2.4'],['1.2.3','1.3.0'],['0.2.1','0.2.2']]) assert.equal(compatible(a,b),true);
  for (const [a,b] of [['1.2.3','2.0.0'],['1.2.3','1.2.2'],['1.2.3','1.3.0-beta.1'],['0.2.1','0.3.0'],['1.2','1.3.0']]) assert.equal(compatible(a,b),false);
  const old = clone(before), next = clone(after);
  for (const [data, version] of [[old,'1.2.0'],[next,'1.3.0']]) {
    data.package.devDependencies = {'@playwright/test':`^${version}`};
    data.lock.packages[''].devDependencies = clone(data.package.devDependencies);
    data.lock.packages['node_modules/@playwright/test'] = entry(version);
  }
  assert.equal(dependencyDecision(old,next,[]),null);
  next.lock.packages['node_modules/@playwright/test'].version='2.0.0';
  assert.match(dependencyDecision(old,next,[]),/major/);
});

test('release tools, patch machinery and unapproved direct dependencies require manual review', () => {
  for (const name of ['semantic-release','@semantic-release/github','@nicxe/semantic-release-config','patch-package','unapproved']) {
    assert.match(dependencyDecision(snapshot(name,'1.0.0'),snapshot(name,'1.1.0'),[]),/Unapproved/);
  }
});

test('patches and their hoisted/transitive dependencies cannot change indirectly', () => {
  assert.ok(patchedPackages().includes('@docusaurus/bundler'));
  for (const name of ['domutils','semantic-release']) {
    const old = clone(before), next = clone(after);
    old.lock.packages[`node_modules/${name}`] = entry('1.0.0',{shared:'^2.0.0'});
    next.lock.packages[`node_modules/${name}`] = clone(old.lock.packages[`node_modules/${name}`]);
    old.lock.packages['node_modules/shared'] = entry('2.0.0');
    next.lock.packages['node_modules/shared'] = entry('2.0.1');
    assert.match(dependencyDecision(old,next,['domutils']),/Patched package or release/);
  }
  assert.match(dependencyDecision(before,after,['@fontsource/source-sans-3']),/Patched package/);
});

test('mixed settings, removed packages, workspace changes, invalid lock and ambiguous sources fail closed', () => {
  const changes = [
    data => data.package.scripts.test = 'changed',
    data => data.package.overrides = {tool:'2.0.0'},
    data => delete data.package.dependencies['@fontsource/source-sans-3'],
    data => data.lock.packages.workspace = entry('1.0.0'),
    data => data.lock.lockfileVersion = 2,
    data => data.lock.packages['node_modules/@fontsource/source-sans-3'].resolved = 'git+https://example.invalid/repo',
    data => data.lock.packages['node_modules/@fontsource/source-sans-3'].link = true,
    data => data.lock.packages['node_modules/@fontsource/source-sans-3'].version = '7.0.0',
    data => data.lock.packages['node_modules/@fontsource/source-sans-3'].version = '6.0.0',
    data => data.package.dependencies['@fontsource/source-sans-3'] = '*',
    data => data.lock.packages[''] = null,
  ];
  for (const change of changes) {const next=clone(after); change(next); assert.notEqual(dependencyDecision(before,next,[]),null);}
  assert.notEqual(dependencyDecision(before,before,[]),null);
});

function environment() {
  const run = {id:42,run_attempt:1,event:'pull_request',status:'completed',conclusion:'success',path:'.github/workflows/ci.yml',
    head_sha:head,head_branch:'dependabot/npm_and_yarn/dev/fonts',repository:{full_name:'owner/repo'},head_repository:{full_name:'owner/repo'},pull_requests:[]};
  const pr={number:1,state:'open',draft:false,user:{login:'dependabot[bot]'},mergeable_state:'clean',
    head:{sha:head,ref:run.head_branch,repo:{full_name:'owner/repo'}},base:{ref:'dev',sha:base,repo:{full_name:'owner/repo'}}};
  const state={run,pr,before:clone(before),after:clone(after),files:[{filename:'package.json',status:'modified'},{filename:'package-lock.json',status:'modified'}],
    commits:[{author:{login:'dependabot[bot]'},commit:{verification:{verified:true}}}],
    jobs:[{name:'CI required',status:'completed',conclusion:'success',head_sha:head}],
    patchFiles:[],rules:[{type:'pull_request'},{type:'required_status_checks',parameters:{strict_required_status_checks_policy:true,
      required_status_checks:[{context:'CI required',integration_id:15368}]}}],merges:[],dispatches:[],reads:0,runReads:0};
  const routes={list:'pulls',files:'files',commits:'commits',jobs:'jobs'};
  const env={state,patched:[],context:{repo:{owner:'owner',repo:'repo'},payload:{workflow_run:{id:42}}},core:{info(){}},github:{
    paginate:async(route,args)=>{
      if(route===routes.list) {assert.equal(args.base,'dev');return [state.pr];}
      if(route===routes.files)return state.files;
      if(route===routes.commits)return state.commits;
      if(route===routes.jobs){assert.equal(args.filter,'latest');return state.jobs;}
      assert.match(route,/rules\/branches/);return state.rules;
    },rest:{
      actions:{getWorkflowRun:async()=>{state.runReads++;return {data:clone(state.run)};},listJobsForWorkflowRun:routes.jobs,
        createWorkflowDispatch:async args=>{state.dispatches.push(args);}},
      pulls:{list:routes.list,listFiles:routes.files,listCommits:routes.commits,
        get:async()=>{state.reads++;return {data:clone(state.pr)};},
        merge:async args=>{state.merges.push(args);return {data:{merged:true,sha:'c'.repeat(40)}};}},
      repos:{getContent:async({ref,path})=>path==='patches'?{data:state.patchFiles}:({data:{type:'file',encoding:'base64',content:Buffer.from(JSON.stringify(
        state[ref===base?'before':'after'][path==='package.json'?'package':'lock'])).toString('base64')}})},
    }}};
  return env;
}

test('green authenticated npm PR merges its exact head into dev and explicitly dispatches post-merge checks', async () => {
  const env=environment();assert.equal(await runAutomerge(env),'merged');
  assert.deepEqual(env.state.merges,[{owner:'owner',repo:'repo',pull_number:1,sha:head,merge_method:'merge'}]);
  assert.deepEqual(env.state.dispatches,[{owner:'owner',repo:'repo',workflow_id:'development.yml',ref:'dev'}]);
});

test('main, beta, fork, unsigned commit, stale or failed CI and missing branch protection never merge', async () => {
  const cases=[
    s=>s.pr.base.ref='main',s=>s.pr.base.ref='beta',s=>s.pr.user.login='contributor',s=>s.pr.draft=true,
    s=>s.pr.head.repo.full_name='fork/repo',s=>s.pr.head.sha='c'.repeat(40),s=>s.pr.mergeable_state='behind',
    s=>s.run.head_repository.full_name='fork/repo',s=>s.run.path='.github/workflows/other.yml',
    s=>s.run.event='workflow_dispatch',s=>s.run.conclusion='failure',s=>s.run.status='in_progress',
    s=>s.commits.push({author:{login:'maintainer'},commit:{verification:{verified:true}}}),
    s=>s.commits[0].commit.verification.verified=false,s=>s.commits=[],
    s=>s.files.push({filename:'patches/example.patch',status:'modified'}),s=>s.files[0].status='renamed',
    s=>s.jobs=[],s=>s.jobs[0].conclusion='failure',s=>s.jobs[0].head_sha='c'.repeat(40),
    s=>s.jobs.push(clone(s.jobs[0])),s=>s.rules=[],
    s=>s.rules[1].parameters.strict_required_status_checks_policy=false,
    s=>s.rules[1].parameters.required_status_checks[0].integration_id=1,
    s=>s.after.package.scripts.test='changed',
    s=>s.patchFiles=[{type:'file',name:'@fontsource+source-sans-3+6.0.0.patch'}],
    s=>s.patchFiles={message:'incomplete'},
  ];
  for(const mutate of cases){const env=environment();mutate(env.state);assert.equal(await runAutomerge(env),'skipped');assert.equal(env.state.merges.length,0);assert.equal(env.state.dispatches.length,0);}
});

test('head, base and workflow attempt races or unavailable evidence never merge', async () => {
  for (const kind of ['head','base','attempt','api']) {
    const env=environment(), get=env.github.rest.pulls.get;
    env.github.rest.pulls.get=async()=>{
      if(env.state.reads===1){
        if(kind==='api')throw Error('API unavailable');
        if(kind==='head')env.state.pr.head.sha='c'.repeat(40);
        if(kind==='base')env.state.pr.base.sha='c'.repeat(40);
        if(kind==='attempt')env.state.run.run_attempt++;
      }
      return get();
    };
    if(kind==='api')await assert.rejects(runAutomerge(env),/API unavailable/);
    else assert.equal(await runAutomerge(env),'skipped');
    assert.equal(env.state.merges.length,0);
  }
});

test('refused merge cannot trigger post-merge checks; dispatch failures remain visible', async () => {
  const env=environment();env.github.rest.pulls.merge=async()=>({data:{merged:false}});
  await assert.rejects(runAutomerge(env),/refused/);assert.equal(env.state.dispatches.length,0);
  const failed=environment();failed.github.rest.actions.createWorkflowDispatch=async()=>{throw Error('dispatch unavailable');};
  await assert.rejects(runAutomerge(failed),/merged, but verification dispatch failed/);assert.equal(failed.state.merges.length,1);
  const changed=environment();changed.github.rest.pulls.merge=async()=>{throw Object.assign(Error('head changed'),{status:409});};
  assert.equal(await runAutomerge(changed),'skipped');assert.equal(changed.state.dispatches.length,0);
});

test('privileged workflow executes only default-branch policy and never installs or executes PR content', () => {
  const source=fs.readFileSync(path.join(__dirname,'../.github/workflows/dependabot-automerge.yml'),'utf8');
  const workflow=yaml.load(source), steps=workflow.jobs.merge.steps;
  assert.deepEqual(workflow.on.workflow_run,{workflows:['PR verification'],types:['completed']});
  assert.equal(steps[0].with.ref,'${{ github.sha }}');
  assert.equal(steps[0].with['persist-credentials'],false);
  assert.equal(steps.length,2);
  assert.doesNotMatch(source,/npm (ci|install)|download-artifact|pull_request_target/);
  assert.match(steps[1].with.script,/dependabot-automerge\.cjs/);
  const development=yaml.load(fs.readFileSync(path.join(__dirname,'../.github/workflows/development.yml'),'utf8'));
  assert.ok(Object.hasOwn(development.on,'workflow_dispatch'));
});
