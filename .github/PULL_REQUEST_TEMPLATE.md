<!--
Target standalone documentation or blueprint work to `content`; target code to
`dev`. Maintainers promote code with merge commits: `dev` → `beta` → `main`.
-->

## Summary

<!-- What changed, why, and how does it affect users? Keep this short. -->

## Release editorial (promotion PRs only)

<!-- Use only for `dev` → `beta` and `beta` → `main`. Leave blank if the generated changes are enough. -->
<!-- Write in English for F1 Sensor users. This text goes into the release draft after merge, above the generated change list. -->
<!-- release-editorial:start -->
<!-- If users need to act, start with "### Before you update" and explain who needs to do what. -->
<!-- In short paragraphs, name the new feature or improvement and show why it matters on a race weekend. Explain how to try it. -->
<!-- For beta, give testers a specific check and say what to report. For main, cover the highlights since the last stable release. -->
<!-- Speak directly to readers. Thank contributors or supporters when you have something specific to share. -->
<!-- release-editorial:end -->

## Testing

<!-- What did you verify? Add only the relevant checks. -->

## Checklist

- [ ] Correct target branch and Conventional Commit
- [ ] Relevant tests or Home Assistant checks pass
- [ ] English source text is updated; target-language translations are handled through Weblate when applicable
- [ ] Breaking changes are either absent, or marked with `!` and include the required user action
