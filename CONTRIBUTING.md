# Contributing

Thank you for your interest in contributing to f1_sensor!

## Branch model

This project uses two contribution paths depending on what you are changing.

### Code changes

For changes to the integration itself — sensors, binary sensors, configuration flow, coordinator logic, bundled Live Data Card code, fixes, features, tests — use the code path:

- `dev` — the active development branch. All code contributions must target this branch.
- `beta` — pre-release testing. Promoted from `dev` by the maintainer.
- `main` — stable production releases. Promoted from `beta` by the maintainer.

Promotions to `beta` and `main` must use a merge commit. Squash or rebase
merges remove the individual conventional commits that semantic-release uses
to determine the version and generate complete release notes.

The `beta` and `main` branches are managed by the maintainer. Contributors should target `dev` or `content`; a routing comment explains how to change the base branch when necessary, and the same PR can be kept. The repository owner may target a different branch for focused maintenance work. Branch protection and release checks remain configured separately.

## Commit messages and release notes

F1 Sensor uses Conventional Commits and semantic-release. Use plain English
commit summaries without Markdown, issue numbers, pull request numbers, or
implementation details. Use `feat:` for a new user-facing capability and
`fix:` for a correction. Add a scope where it clarifies the affected area, for
example `feat(card): Add selectable timing fields` or
`fix(integration): Restore delayed race timing`.

Write a single sentence that stands on its own in the release notes. Explain
what users can do or what works better. The generator adds verified author and
pull request links. Keep a short body for essential context or user action.
When a commit fully resolves an issue, end its body with `Fixes #123` before any
breaking-change footer. Repeat the keyword for each resolved issue. Put partial
references in the PR description. Publication notifications use the generated
list of resolved issues. Preserve that list when editing a release draft.

The exclusive `compactSince` boundary in `release.config.cjs` stays fixed
across beta, release candidate and stable releases. Older entries retain their
descriptions. Under **Translations**, new languages appear by component and
routine updates are expandable.

Use `chore(translations):`, `chore(i18n):`, `chore(accessibility):`,
`chore(a11y):`, or `chore(compatibility):` for user-visible improvements that
do not trigger a version on their own. Those entries appear under
**Translations** or **Improvements** when another change releases. Internal
chores, refactors, tests, CI, builds, branch synchronization, release tooling,
and formatting-only work are omitted from user-facing release notes.

Use `feat(blueprint):` for a new or materially expanded blueprint. For a
breaking change, use `feat(scope)!:` or `fix(scope)!:` and include a final
`BREAKING CHANGE:` footer explaining what stops working and how users adapt.

### Documentation and blueprint changes

For changes to documentation (`docs/`) or blueprints (`blueprints/`) that are independent of any code change, use the content path:

- `content` — the dedicated branch for documentation and blueprint contributions. PRs targeting this branch are merged directly to `main` by the maintainer, without going through beta.

Use `docs:` or `chore:` commits for standalone content so semantic-release does not create a version solely for that change.

### Which branch should I target?

| What I am changing | Target branch |
|---|---|
| Integration code, sensors, fixes, features | `dev` |
| Bundled Live Data Card code in `custom_components/f1_sensor/www/**` | `dev` |
| Docusaurus components, CSS, configuration, build scripts, or documentation tests | `dev` |
| Tests only | `dev` |
| Documentation for an upcoming code change | `dev` (keep docs with the code) |
| Standalone documentation fix or update | `content` |
| New or updated blueprint (standalone) | `content` |

If your PR mixes code changes with documentation changes, target `dev`. A site redesign that changes Docusaurus components, styles, configuration, or build behavior also follows the `dev` path. Keep documentation for unreleased integration features with the corresponding code; do not publish it as stable before that release ships.

## Documentation workflow

Read [the documentation style guide](doc-style-guide.md) before adding or restructuring a page. Public text stays in English. Use stable IDs, a descriptive title and description, exact entity names, and examples checked against the release you are documenting.

1. Start from `content` for an independent documentation correction, or `dev` for a site/code change or documentation of an upcoming feature.
2. Make the focused change and update the sidebar and relevant overview if you add a page.
3. Preserve existing public routes and important heading anchors when splitting content. The old page can link readers to the new focused reference.
4. Run the documentation checks from the repository root:

```bash
npm ci
npm run test:docs
```

For a development preview, run `npm start`. The production documentation check is still required because search indexing and generated routes can behave differently from the development server.

Capture updated modular card screenshots in Home Assistant and review the resulting images before committing them. Use meaningful alt text and captions, identify demonstration or replay data, and keep the image source/provenance alongside the capture workflow. Do not include credentials or private Home Assistant details.

Check a representative guide, reference table, and card page at mobile and desktop widths, in light and dark modes. Verify search, keyboard navigation, and the old links affected by the change. The Token Helper pairing page and privacy policy have stable public URLs; preserve query and fragment behavior during site changes.

Include the changed user journey, validation performed, and any limitations in the pull request. Integration or card behavior changes also require their normal Python, frontend, and Home Assistant checks; documentation checks do not replace them.

## Translation workflow

The English files at `custom_components/f1_sensor/translations/en.json` and
`custom_components/f1_sensor/www/f1-sensor-live-data-card/localization/locales/en.json`
are the sources for integration and Live Data Card translations. Other locale
files are managed through Weblate and may omit untranslated keys. Home
Assistant and the card then use the English source text. Do not copy English
text or add a local translation to another locale merely to make its key set
complete.

Changes to English source text and translation keys follow the code path and
target `dev`. Weblate translation pull requests also target `dev`, use `chore:`
commit messages, and must pass the applicable translation checks. Merge Weblate
commits without squashing so its repository stays synchronized with upstream.

Before submitting source-string or translation changes, run:

```bash
python3 scripts/check_localization.py
npm run test:translations
```

The shared validator accepts missing target-language values. Obsolete unused
keys awaiting Weblate cleanup produce warnings. Duplicate keys, invalid value
types, blank active values and changed active placeholder names still fail.
Both integration and card catalogs are checked. Tests verify actual
catalog delivery, language selection, regional fallback, English fallback, and
actions without freezing translated wording or the number of languages.

## How to submit a pull request

1. Fork the repository.
2. Identify the correct target branch using the table above.
3. Create a feature branch based on that target branch in your fork.
4. Make your changes and commit them with clear messages.
5. Open a pull request against the correct branch of this repository.

## Proposing changes

Share open-ended feature ideas in [Ideas](https://github.com/Nicxe/f1_sensor/discussions/categories/ideas). Describe what you want to do in Home Assistant and which part of the current workflow gets in the way.
Use the [issue forms](https://github.com/Nicxe/f1_sensor/issues/new/choose) for reproducible bugs or work with a clear scope.

F1 Sensor prioritizes correct data, reliable operation and manageable resource
use in Home Assistant. For a proposal that uses external data, explain what the
source measures and what the feature would show when data is missing. Proposals
that improve existing behavior or reuse data already fetched for that use case
are easier to maintain. Check with the maintainer about scope before starting a
substantial implementation.

## Repository contents

Keep shared source, tests, build inputs, quality policies and technical decisions
in Git. Personal agent instructions, session journals, release drafts, browser
captures and generated test reports stay local. The repository's `.gitignore`
lists the current local paths. Retain dated measurements when they explain a
shared technical decision, and distinguish historical evidence from verification
of the current revision.

## Automated checks

`CI required` summarizes all applicable checks. Code PRs run on the proposed merge result with read-only permissions and without secrets, including PRs from forks. Metadata workflows read trusted default-branch scripts and use the GitHub API; they never install or execute contributor code. A first-time contributor may still need the maintainer to start GitHub's restricted workflow run.

Standalone content runs documentation checks and, for blueprints, HA blueprint tests. Target-language-only changes run focused catalog, loader and browser checks. English source, localization implementation and other integration changes retain broader Python, frontend, lint, HACS/hassfest and package checks. Promotions use the same impact routing: an issue-automation edit runs automation contracts, while shared environment or check-policy changes select the full safety profile. Missing or invalid change information selects the full checks rather than silently passing.

Ordinary dependency changes and promotions compare current advisories against both exact lockfiles and block newly introduced high/critical exposure. Security-policy changes, release security readiness and daily health checks inspect all current high/critical findings, including development dependencies. Lower-severity findings remain visible warnings. Registry failures have a separate diagnostic, not fabricated vulnerabilities. Exceptions remain narrow and expiring; an active expired exception still blocks full release security readiness. Removing a repaired dependency or retired exception is valid and must not break security regressions.

The maintainer can push directly to `dev`. Promotions use `dev → beta → main` and merge commits. No additional reviewer is required. Release drafts are created only after checks pass on the same final commit. Publishing a draft remains a manual maintainer action. A published stable release may synchronize its exact history to `content`; beta releases are not synchronized back to `dev` automatically because beta is promoted from `dev`. Normal pushes, PR verification runs and schedules do not start branch synchronization.

For a release retry, run **Actions → Release verification → Run workflow**, choose `beta` or `main`, enable the release option. CI verifies that branch head again. An existing published tag is left untouched; an interrupted draft can be recovered without changing its version. Bot-created synchronization PRs use the PR-number input to explicitly check the proposed merge when `GITHUB_TOKEN` does not trigger PR workflows.

To start final release-candidate testing, run **Actions → Release verification → Run workflow**, choose the `beta` branch, keep release draft creation enabled, and enable **Skapa RC**. The workflow verifies the current branch head and creates an `rc.1` draft, including when that commit already has a published beta. RC creation on other branches is rejected. Review the draft, its complete release notes and verified assets before publishing it manually.

The `beta` branch stays in RC mode for the current release cycle. Further release-relevant corrections produce `rc.2`, `rc.3`, and later candidates without enabling **Skapa RC** again. Every RC regenerates its complete user-facing change list from the previous stable version. Keep new features on `dev` during this phase. Promote the validated candidate through the usual `beta → main` merge and publish the stable release manually.

After publishing stable, merge `main` back into `dev` with a merge commit that preserves its history. The next normal `dev → beta` promotion then includes the stable tag and starts a new numbered-beta cycle. Complete this synchronization before starting the next cycle; a completed RC series stays blocked until the stable release is part of the branch history. No additional release branch or automatic branch synchronization is introduced.

From the checkout root, use the isolated local preflight. It installs the repository-pinned Python environment, Node, npm, Chromium and workflow validator without changing global Node or npm:

```bash
npm run setup:ci
npm run verify:changed
npm run verify:dev
npm run verify:release -- --target beta
```

`verify:changed` includes committed, staged, unstaged and untracked source changes relative to `origin/dev` by default; use `--base <ref>` and `--target <branch>` for another comparison. An invalid base or an empty comparison is not a passing test run. Full development and release profiles run all locally reproducible checks, including full security health. Preflight finishes all selected checks, reports every failed group and stores named command outcomes in `test-results/verification.json`. Stale dependencies trigger a clean setup. Source/tool/dependency drift invalidates the receipt. HACS/hassfest and GitHub's proposed merge result still require remote confirmation after pushing.

The Node unit suite loads complete delivered card modules and simulates the browser/Lit boundary. Playwright renders the real components in Chromium. Both are included when dashboard behavior changes; passing unit tests alone does not verify layout or accessibility. The current full HA profile uses Python 3.14; the supported minimum profile uses Python 3.12 with `requirements/ha-minimum.txt` in GitHub.

Python line coverage must remain strictly above 95 percent globally. Per-module and branch percentages are review signals, not independent gates. Tests protect user behavior, lifecycle and external boundaries, not specific source spelling. Browser assertions run with zero test retries; rendering auto-wait is still expected. Functional layout, accessibility and shared-resource cleanup remain blocking. To capture modular card screenshots for visual review, run `F1_VISUAL_REVIEW=1 npm run test:frontend -- --grep @visual`. Timing benchmarks use `F1_MAINTENANCE=1 npm run test:frontend` and scheduled maintenance.

Weekly maintenance checks the reviewed HA profile in `requirements/ha-current.txt` on `dev`, WebKit smoke flows, timing budgets and review dates. It uses the same Python pin and HA/plugin/Bluetooth combination as required CI; it does not install a floating latest HA environment. Upgrade the current profile explicitly as a compatible set and verify it before merging. Daily security health assesses `dev`, `beta` and `main` with trusted tools without installing or running the scanned branch. Its launcher must exist on `main`; a schedule added only to dev/beta is not active. Review-date checks document overdue manual review, not a remote service's actual security.

## Frontend assets

Frontend modules use native ES modules and a single bundled Lit runtime. Relative
module imports must preserve the resource's `v` query parameter. Register delivered
assets in `LIVE_DATA_CARD_ASSET_FILENAMES` in `frontend.py`, and test the bundled
module graph. Do not add a CDN runtime or a second Lit copy.

The dependencies and build tool for the bundled Lit asset are pinned in
`quality/lit-vendor/package-lock.json`. From the repository root, verify the asset
without rewriting it:

```bash
npm ci --prefix quality/lit-vendor
node quality/lit-vendor/build.mjs --check "$PWD/custom_components/f1_sensor/www/f1-sensor-live-data-card/f1-lit-3.3.2.js"
```

Use `--write` only when intentionally regenerating the asset, then deliver and
verify the same bytes with the remaining frontend assets.

## Avoiding duplicate verification

Development pushes to `dev` and `content` always run their own applicable checks; a queued PR does not count as verified push evidence. PR verification provides the sole required `CI required` result. Metadata-only edits do not restart code tests; changing the target branch explicitly starts fresh verification.

PRs can select successful development-push evidence at most two hours old only when the complete Git tree is identical, including source, profiles, workflows and locks. The source must be a successful same-repository `dev`/`content` push with every reused profile passed. Final verification checks the immutable run, attempt, tree and results again, without a second age limit expiring while other jobs run. The summary links the evidence. HACS/hassfest can reuse this remote proof; local checks never replace it. Registry audits always run when applicable. Beta/main release product checks run fresh. GitHub may display earlier push checks attached to the PR head.

Release verification exposes separate product, documentation and full security-readiness results. A release draft requires successful product and security verification. A documentation presentation failure does not redefine product correctness, while documentation changes still require their own PR checks. Publishing release drafts remains manual.

Documentation publication starts directly on beta/main pushes and requires successful product and documentation jobs from the exact trusted commit/run/attempt for both channels. An unrelated security-readiness or draft failure does not prevent verified documentation delivery; missing or failed product/documentation evidence never authorizes publication. Beta documentation works on its first promotion without waiting for the new publisher on main. After repairing failed proof or a waiting timeout, rerun **Documentation publication**; no extra code promotion or release publication is needed.

The repository allows Actions to create synchronization PRs. This GitHub setting also technically permits review approval; these workflows never submit approval reviews, and branch rules require zero approvals. Automatic synchronization is limited to published stable releases into `content`.

## Security updates and branch synchronization

Dependabot version updates target `dev` weekly. Documentation, browser tests, release tooling and remaining npm dependencies have separate groups. Release tooling includes major updates so `semantic-release`, its plugins and the shared configuration can be reviewed together; grouping does not guarantee peer compatibility. Other major updates stay separate. Patched dependencies need their patch compatibility reviewed. The reviewed security workflow remains excluded because its workflow reference and `tools_ref` must be updated together.

Dependabot security updates target the default branch, `main`; the `target-branch: dev` version-update rules do not configure that security-update flow. Both routes require applicable `CI required` checks. The separate Dependabot automatic merge workflow only merges approved stable npm patch/minor updates into `dev`, after the exact PR head passes `CI required` and GitHub reports it ready under strict, Actions-bound branch protection. Its explicit package allowlist lives in `.github/scripts/dependabot-automerge.cjs`; GitHub Actions updates, majors, prereleases, new/removed direct dependencies, release tooling and patched packages (including their resolved dependencies) require manual review. A minor update within version zero also requires manual review. The workflow never queues future, unreviewed PR revisions for merge.

The privileged workflow executes only default-branch policy and reads PR manifests as data, without installing PR packages or running PR code. Every commit must be verified and authored by Dependabot. Changes to package settings or other files remain manual. After merging with `GITHUB_TOKEN`, it explicitly dispatches Development checks on `dev`, because that merge does not trigger a normal push workflow. If dispatch fails after merge, run Development checks manually; the failed automation reports that distinction.

Activation order: first deliver this change and the dispatch-capable development workflow to `dev`, then deliver the trusted automatic-merge workflow and script to `main`. The `workflow_run` trigger requires the workflow on the default branch. Existing PRs need a fresh successful PR verification run after activation. Behind branches wait for Dependabot to refresh them and CI to run again. Security PRs to `main`, promotions, and release publication remain manual.

Previously verified dependency fixes on `main` can accompany the next `beta → main` promotion without a separate release. The promotion check inspects each earlier release-relevant commit: only changes to existing build and test dependency inputs qualify, and npm package settings outside dependency declarations must stay unchanged. Product changes, mixed dependency and product changes, and declared breaking changes still require release-history review. Reverting a product change does not hide its earlier commit from this check. Normal CI and dependency security checks remain required.

Branch synchronization is deliberately narrow. Published stable releases may create a `main → content` synchronization PR. Published beta releases do not create a `beta → dev` PR automatically because beta is promoted from dev and active development should not be interrupted by history-only synchronization PRs. If a beta-only hotfix ever needs to be brought back to `dev`, the supported `beta → dev` manual synchronization remains available; conflicts require normal manual resolution. Release publication remains manual.
