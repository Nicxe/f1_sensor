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

English remains the canonical website source. A target page is generated from the
current English page and the reviewed translation memory; it is not an independent
source document. Direct edits to generated target pages are treated as temporary
changes and will be replaced by the next generation run. Structural improvements
belong in the English source, the locale glossary, or the translation instructions.

## Translation unit contract

The first prototype will extract stable translation units with these fields:

```json
{
  "id": "docs/features/live-delay.md#paragraph-4",
  "kind": "paragraph",
  "source": "English source text",
  "context": "Live Delay feature guide",
  "placeholders": [],
  "protected": [],
  "target": "Swedish translation"
}
```

Stable IDs are based on the source path, structural location and source hash. A
changed unit receives a new hash and is translated again. Unchanged units are
reused from the translation memory. The target writer reconstructs the original
Markdown/MDX structure instead of asking the model to reproduce the whole file.

### Protected content

The extractor must pass these values through byte-for-byte:

- fenced and inline code
- URLs and link destinations
- entity IDs, sensor IDs and YAML keys
- imports, JSX component names and component props that are technical identifiers
- `id`, `slug`, `sidebar_label` routing fields and explicit English heading anchors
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

Changing a glossary entry increments its glossary version. That version is stored
with each translation-memory entry so a deliberate terminology change can be
reprocessed without pretending that old segments are still current.

## Provider policy

The implementation uses a provider interface rather than embedding a vendor call
in the extractor or target writer:

```text
TranslationProvider
  ├── OpenAIProvider       (primary)
  └── AnthropicProvider    (fallback)
```

OpenAI is the default provider for the pilot. The fallback is used only for a
retryable OpenAI failure or an explicit quality escalation; it must not mix
providers inside one page unless the run records that fact. Model IDs are pinned
in configuration and are never silently changed by a provider alias.

The provider receives only the units required for the current run, the relevant
glossary subset and the structural contract. It does not receive API keys, GitHub
credentials, Home Assistant secrets or unrelated repository files.

## Cost and safety limits

Every run records:

- locale and source revision
- model and provider
- input and output tokens
- cache hits and reused units
- estimated USD cost
- number of units and files
- validation and review status

The initial cost is a **soft estimate**, not a hard budget and not a default
stop condition. The run reports estimated and provider-reported usage and can
continue when the estimate is higher than expected. A future workflow may add
an explicit `--max-cost-usd` guardrail, but it is not enabled by default. The
current planning rates for `gpt-5.4-mini` are kept in the provider adapter and
must be treated as estimates until the provider usage is recorded.

The initial workflow creates a pull request and never merges or publishes by
itself. API failures, malformed structured output, protected-content changes,
placeholder mismatches, broken links and stale source hashes all leave the PR
failed for review. A cost limit can be enabled explicitly as a separate
workflow input; it is not a default failure condition.

## Baseline inventory

The current local website inventory contains 141 Markdown/MDX and shared website
JavaScript/TypeScript files, 105,108 whitespace-delimited words and 798,510
characters. About 71,275 characters are inside fenced code blocks. A simple
1.3-tokens-per-word planning conversion gives roughly 136,640 tokens before
prompt, glossary, output and validation overhead. This is a planning baseline,
not an invoice: the Phase 2 extractor must measure the actual token count with
the pinned provider tokenizer and report translatable versus protected tokens
separately.

The inventory includes the website source needed to reconstruct the Swedish
site. It does not include Home Assistant integration catalogs, which remain in
Weblate and are intentionally excluded from this budget.

## Update flow

1. A scan compares English sources with the translation manifest.
2. The extractor creates units only for new or changed source content.
3. Translation memory supplies unchanged, previously reviewed units.
4. OpenAI translates the remaining units using the locale glossary.
5. A structural validator checks protected content, placeholders, links and IDs.
6. A separate review pass checks terminology, omissions, requirements and
   limitations against the English unit.
7. The writer produces target files and a machine-readable run report.
8. Docusaurus build and documentation tests run for English and the target locale.
9. GitHub Actions opens or updates a PR containing the generated files and report.
10. A human reviewer approves the PR before it can enter the documentation branch.

The first prototype implements steps 1–7 locally. The Phase 3 provider adapter
is local and opt-in; the target writer, GitHub Actions execution and automatic
PR creation remain the next delivery step after a small Swedish API sample has
been reviewed.

## Phase 2 dry-run result

The local extractor now lives under `scripts/docs/translation_pipeline/` and is
available as:

```bash
npm run docs:translations:extract -- --locale sv --output /tmp/translation.json
npm run test:docs:translation-extractor
```

The current dry-run found 5,505 units in 141 files. It estimates 126,057 input
tokens and 122,210 output tokens for the extracted material, with 444,398
translatable characters and 59,829 protected characters. The report records
zero network calls. These token values are still estimates based on characters;
provider-tokenizer accounting is deliberately deferred until the provider is
implemented.

The extractor has tests for Markdown fences, MDX components, heading anchors,
placeholders, entity IDs, link destinations and Docusaurus `translate` messages.
It outputs masked units and never modifies a source or target file. The JSON
report in `/tmp` is a dry-run artifact and is not part of the repository.

## Phase 3 provider adapter

The OpenAI adapter is now implemented locally in
`scripts/docs/translation_pipeline/provider.py` and uses the Responses API with
strict JSON-schema output. It accepts both `OPENAI_KEY` (the current GitHub
Actions secret) and the canonical `OPENAI_API_KEY` name. The key is only read at
execution time and is never written to reports, logs or generated documentation.

Create a no-network estimate with:

```bash
npm run docs:translations:translate:plan -- --files docs/features/live-delay.md
```

An actual provider run must opt in explicitly with `--allow-network` and writes
only a machine-readable translation result when `--output` is supplied:

```bash
OPENAI_KEY=... npm run docs:translations:translate -- \
  --allow-network --output /tmp/f1-sv-translations.json
```

The target writer is now implemented in
`scripts/docs/translation_pipeline/write.py`. It maps `docs/` and `blog/` units
to the existing `i18n/sv/docusaurus-plugin-content-*` directories, restores
protected values, and refuses unsupported component units by default. Example:

```bash
npm run docs:translations:write -- /tmp/f1-sv-translations.json \
  --locale sv --report /tmp/f1-sv-write-report.json
```

Claude remains disabled until a separate fallback decision is made. The GitHub
Actions workflow will be manual and sample-scoped until the generated Swedish
pages have passed human review.

The manual workflows are split to keep the form unambiguous:

- `.github/workflows/docs-translation.yml` — **Update documentation
  translations**. Choose `all_existing` to update every configured
  non-English locale, or `one_locale` and enter a code such as `sv` or `nl`.
  `all_changed_docs` scans every Markdown/MDX file and the manifest limits the
  provider request to new or changed units.
- `.github/workflows/docs-translation-new-locale.yml` — **Add a new
  documentation language**. Enter the new locale code, language name and menu
  label. It always starts from the complete English documentation; there is no
  irrelevant file or update-locale field in this form.

Both workflows use `translate_only` for the first run. It calls OpenAI once per
locale, uploads the structured result as an artifact and does not modify any
locale. For the second run, choose `write_pr` and copy the first run's ID into
`translation_run_id`; the artifact is reused and the same content is not sent
to OpenAI again. Without a run ID, `write_pr` performs a new provider run. The
workflows do not run on pushes and do not merge or publish a PR.

### Branch and locale operations

The workflow always checks out an explicit `source_branch` and opens its PR
back to that same branch. This supports both documentation paths:

- `dev` for documentation coupled to unreleased code
- `content` for standalone documentation and blueprint changes

The workflow keeps its scripts from the default-branch workflow revision in a
separate tooling checkout and processes the selected source branch in a second
checkout. Therefore `content` does not need to contain the newest translation
scripts before it can be selected as the source branch.

`update_locale` uses the per-locale translation manifest to request only units
whose English source hash is new or changed. `new_locale` registers the locale,
creates its glossary, and translates the complete Markdown/MDX docs, blog
content and website UI messages from scratch. Docusaurus theme messages that
are not part of website source components continue to use Docusaurus fallback
text until the locale's generated theme catalog is reviewed.

Manifests are stored under `i18n/translation-manifests/<locale>.json` and keep
source hashes, target hashes, source branch and review state. A generated PR is
not considered reviewed until its manifest entries are accepted in a later
review step.

## Phase 1 acceptance criteria

Before implementing the provider, the following decisions and measurements are
fixed:

- website and Weblate ownership boundaries are explicit
- protected Markdown/MDX content is enumerated
- segment schema and stable-ID rules are documented
- Swedish glossary format and initial terms exist
- provider fallback and model-pinning policy is documented
- token and cost accounting fields are defined
- soft cost estimates, optional limits, failure and PR-only rules are defined
- the current English website token volume is measured by the prototype, not
  estimated from word counts alone

Phase 1 is complete when these rules can be implemented without deciding policy
inside the translation script. Phase 2 is complete when the local extractor and
dry-run report pass their tests and the protected-content report is reviewed.
The next step is provider integration; it must remain disabled until the
masked-unit contract is approved.
