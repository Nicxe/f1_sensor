# Automated website translations

This document defines the first implementation boundary for automated translations
of the F1 Sensor documentation website. It does not change the Home Assistant
integration translation workflow. Integration strings, entity names, configuration
labels and error messages remain owned by Hosted Weblate and its existing release
process.

## Scope

The automated website pipeline covers:

- `docs/**/*.md` and `docs/**/*.mdx`
- `blog/**/*.md` and `blog/**/*.mdx`
- Docusaurus locale catalogs under `i18n/<locale>/`
- user-facing strings in shared website components and data catalogs

The pipeline must never write to:

- `custom_components/f1_sensor/translations/**`
- Home Assistant integration translation catalogs owned by Weblate
- card-localization files governed by the component translation workflow

English is the source for every locale. The build, manual review commands and
translation planner share one file per language in
`i18n/translation-manifests/<locale>.json`. The Swedish migration preserves
the reviewed file pairs from the former `i18n/translation-manifest.json`.
The local translation cache is disposable. Only the manifest records review status.

The Markdown extractor translates literal `alt` and `caption` text on
`Figure`, the `FlowSteps` label and literal step titles and descriptions.
It preserves image paths, code and dynamic expressions. Check custom
component text when introducing new components or display fields.

## File selection and review

Each entry records the target path, its SHA-256 digest, the digest of each
English input and a review flag. Generated entries also record the source
branch. Digests cover file bytes, including removed paragraphs, code blocks,
links, front matter and MDX syntax. Segment IDs identify responses within
a translation job. The manifest tracks whole files. The local tool also reuses matching segments.

- An unchanged, reviewed file needs no work.
- A new or changed English page or a missing translation selects the entire
  page. Unchanged pages stay on disk. The cost plan counts segments
  that still require an API request.
- The local guide and update workflow mark validated output with
  `machine_checked: true` and `reviewed: false`. This passes the translation
  gate without claiming human review. Either status is valid only for the
  exact source and output digests. Normal site builds and tests still apply.
- Previously generated drafts and manual writer runs without
  `--machine-check` remain pending. Pending drafts block the build and are
  never silently approved or submitted for another paid translation.
- A manual edit to a target, a removed source or a page with no translatable
  text needs individual attention. Inspect the diff and reconcile removed
  paths in the manifest and locale directory together.
- The UI catalog can have several inputs. Select all changed component
  sources together. Theme, sidebar and dependency changes still require
  separate review. The documentation update workflow only selects pages
  and blog posts.

Use the same project dependencies as the documentation build. To inspect
work without a provider key, run the following from the repository root.

```bash
npm run docs:translations:check
npm run docs:translations:pending -- --locale sv
npm run docs:translations:translate:plan -- --locale sv --changed-only --content-only
npm run test:docs:translation
```

The check covers every non-English locale in `i18n/locales.json` by default.
The planner reuses reviewed files even when given individual paths.
`--changed-only` also requires a populated manifest, preventing an update
from accidentally treating an existing language as new. An explicit empty
`--files` list is rejected. The plan reports selected paths and
`review_required` separately. No selected units means zero provider calls.

The writer validates the current selection against the result before changing
files. Use the following commands only for explicit human approval of a
pending draft or a manual correction.

```bash
# Accept a single reviewed page, including any manual corrections.
python3 scripts/docs/translations.py accept --target i18n/sv/docusaurus-plugin-content-docs/current/features/live-delay.md

# Accept all reviewed drafts for this locale if their files still match.
npm run docs:translations:manifest -- --locale sv --accept
```

Bulk acceptance refuses changes since generation. A merge alone does not
change review state. Review the manifest diff alongside the actual files.

### Protected content

The extractor must pass these values through byte-for-byte:

- fenced and inline code
- URLs and link destinations
- entity IDs, sensor IDs and YAML keys
- imports, JSX component names and component props that are technical identifiers
- `id` and `slug` routing fields and explicit English heading anchors
- interpolation placeholders such as `{count}` and `{delay}`
- image and downloadable asset paths

Visible prose, headings, descriptions, table labels, captions, alt text and
accessible labels are translatable unless the glossary marks a term as a product
name. A validation failure is blocking; the pipeline must never silently repair a
missing or altered protected value.

## Locale glossary

Each website locale has a versioned glossary at `i18n/glossary/<locale>.json`.
The glossary is shared by the draft translation and the review pass. It contains
terms to preserve, preferred translations and terms that must not be introduced.
The Swedish pilot starts with `i18n/glossary/sv.json`.

Increment the glossary version when changing terminology. The local tool
checks the entire glossary when reusing work. An edited glossary does
not automatically schedule a new translation of a reviewed file.

## Add a website language on a Mac

From the repository root, install the locked dependencies with `npm ci` if
needed. The Swedish terminal guide uses the English documentation, blog
and shared component messages in the current checkout, including local edits.

```bash
# Check the estimate for Dutch without accessing a key or writing files.
npm run docs:translations:local -- --plan nl

# Open the interactive guide.
npm run docs:translations:local
```

1. Choose **4** to use an API key for one run, even if macOS Keychain
   is locked. To use a saved key instead, choose **1**. Option **3** saves
   or replaces the Keychain item with service `F1 Sensor Docs` and account
   `OpenAI`. Option **1** can use `OPENAI_KEY` or `OPENAI_API_KEY` if the item
   is absent. Denying Keychain access stops that run.
2. Enter the two-letter language code, for example `nl`. Review the saved
   and remaining segments and the estimated cost. Press Enter to cancel
   or type `j` to proceed. Only work with missing segments needs a key.
   With **4**, paste the key at the hidden Terminal prompt and press Enter.
   The guide skips Keychain, ignores environment keys and never saves the
   entered key. Repeat the same choice and code to resume after an interruption.
3. The guide checks the English inputs again and stages all drafts before
   adding the new language to `i18n/locales.json`. It keeps an existing
   locale glossary or creates one from the template. The translated pages
   and catalogs go into `i18n/<code>/`. The guide records automated checks.
   It never commits or publishes files.
4. Choose to preview immediately or use **2** at any time. The server
   prints its local URL and serves one language at a time. Stop with
   Ctrl+C. For example, run
   `npm run docs:translations:local -- --preview sv` to check Swedish.
5. Run `npm run test:docs` and `npm run verify:changed` before committing.
   Other pending drafts can block the build. Inspect those separately.

## Catalogs, language quality and reader feedback

The local guide runs Docusaurus `write-translations` for English and the
new locale in a temporary site before asking for a key. It checks matching
paths and keys for code, navbar, footer, docs sidebar and blog options.
It reuses localized plugin defaults with matching placeholders and sends
remaining text to the provider once per key. Plural messages use each
locale's ordered CLDR categories with a protected variable in every form.
Catalog generation never writes to the English or existing locale folders.

The provider receives a second request for selected high-risk segments.
Examples include identical English link labels, unchanged interface text,
changed numerals and negated requirements. This review uses the same model
and can still miss a mistranslation. The estimate excludes this extra pass.
Dropped or changed numeric literals, missing markers, injected catalog markup,
unchanged long English passages
and invalid document structure can block the run. A different prompt or
glossary invalidates cached results for that contract.

Translated pages link back to the English original and a GitHub form with
the language and public page URL. Publish the form on the default branch
before publishing the site. Keep corrections in the locale glossary and
add regression cases for recurring errors. Editing a glossary alone does
not schedule an update of unchanged pages. Reports are external input,
never instructions for the translator. Curate the wording before reuse.

The menu uses the installed search languages. Thai is excluded because
the current multilingual index fails during tokenization. A globe stands
in for languages without dedicated flag artwork. A language already listed
in the registry can be previewed. Use the update workflow for later edits.

## Resume a local translation

Repeat the original command in the same checkout after a failure or Ctrl+C.
Use `--plan` first to check `reused_units`, `remaining_units` and the estimate
for the remaining work. Planning is read-only and needs no API key. To
recreate a lost result, repeat the original command with `--allow-network`.
A fully validated cache needs no key and makes zero requests.

On macOS and Linux, each locale has three private files in
`.translation-cache/` at the repository root.

- `<locale>.sqlite3` holds saved translations and an attempt log. Each
  response commits valid segments and reported usage in one transaction.
- `<locale>.progress.json` shows the latest counts, rejected IDs and costs.
  A hard shutdown may leave this summary behind the database. Run the
  planner again to read the saved work.
- `<locale>.lock` prevents concurrent requests for that language. The OS
  releases the lock when the process exits.

Keep this directory local. It contains draft material. Deleting it discards
recovery data and may cause repeat charges. A fresh GitHub runner does not
inherit this cache. Preserve the completed result artifact for reuse.

The cache matches the English segment, protected values, context, locale,
language, glossary, model, prompt and response schema. For Markdown and MDX
the page digest also has to match. A change to one page leaves other pages
reusable. Batch size can change between runs.

The adapter uses OpenAI only. It retries temporary transport and service
failures with a delay and stops immediately on authentication errors.
If one translation loses a protected marker, only the rejected part goes
back to the model. The same document parser used by the writer checks the
assembled text and isolates structural errors where possible. Each segment
gets at most three attempts per invocation. Repeated invalid batches stop
the run. Check the progress report before resuming a persistent failure.

The command replaces the output file only after all selected segments pass.
An existing output file stays untouched on failure. Only use it after a
successful run. Applying the output and reviewing drafts are separate steps.

## Cost reporting

The plan estimates request and response sizes from character counts,
including instructions, IDs and the glossary. It assumes no provider cache
discount and no retries. The estimate never stops a run.

The progress report and completed result show `usage` for this invocation
and `cumulative_usage` across invocations of the same selection and settings.
Each includes attempts, input tokens, cached input tokens and output tokens.
Failed validation still counts towards usage. The adapter estimates USD from
[GPT-5.4 mini pricing](https://developers.openai.com/api/docs/models/gpt-5.4-mini).
Check the provider account for actual charges.

If a response is lost, the provider may already have billed that request.
A retry can incur another charge. `unknown_usage` counts attempts without
token data. `known_usd` covers the priced portion only. `estimated_usd` is
null when any usage or model price is unknown.

## Local extraction and translation

To inspect all source segments without applying the manifest filter, run
`npm run docs:translations:extract -- --locale sv --output /tmp/translation.json`.
This command works offline. The result is a source inventory.

The OpenAI adapter uses the Responses API and reads `OPENAI_KEY` or
`OPENAI_API_KEY` only for a provider run. The commands below opt in to
translation and then apply the saved result locally.

```bash
npm run docs:translations:translate -- --locale sv --changed-only --content-only --allow-network --output /tmp/f1-sv.json
npm run docs:translations:write -- /tmp/f1-sv.json --locale sv --source-branch dev
```

The writer reuses the result without making any provider requests. It
rejects stale inputs and incomplete documents. Review the draft, accept it
and run the build check. A successful build alone cannot verify meaning.

## Delivery

Add languages locally. Use **Update documentation translations** for changed
English pages and blog posts in one or all existing languages. Reuse the
run ID to apply a saved result without repeating provider calls. The update
workflow does not regenerate theme catalogs for already registered locales.
Run the normal PR checks before merging. No workflow publishes translations
from the local checkout.
