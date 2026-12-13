# Recorded session audit for 2027 readiness

[Season check #1106](https://github.com/Nicxe/f1_sensor/issues/1106) · [Finding review #1107](https://github.com/Nicxe/f1_sensor/issues/1107)

## Repeat the check

Use `verify:season` for a single checkout and a replay sample. Use [the full comparison](#compare-a-candidate-with-the-published-version) after changing shared replay or timing logic and before selecting a release. It includes every race, restore checks, repeated timing probes and one quality report. Both commands run locally.

Run from the checkout being evaluated. Use a local archive with one directory per weekend and session, for example `Streams/2026-10-09_Singapore_Grand_Prix/2026-10-11_Race/TimingData.txt`. A text stream has an optional URL header and timestamped JSON records. Use only recordings you are entitled to use. The checks run offline after setup.

```sh
npm run setup:ci
npm run verify:season -- --year 2026 --root "/path/to/2026/import_requests/Streams" --add-race 2026-07-05_Race
```

Alternatively set `F1_ARCHIVE_ROOT` to the parent of the year directories. The replay sample defaults to Singapore and Abu Dhabi, filling missing slots from the latest available races. Repeat `--add-race` to extend it. Preseason testing is excluded. Compare the inventory with the intended calendar because an absent weekend cannot be inferred from local files alone.

Read `test-results/season-audit-2026.json` before the next run replaces it. Check the revision, component tree, dirty flag, coverage, errors, per-session counts and first examples. Keep recordings and reports local. Exit 2 indicates incomplete checks or input errors. Missing team radio is reported separately. A completed scan exits 0 by default, including when it says `REVIEW`. Use `--fail-on-findings` to exit 1 for any reported difference. The replay pytest cases collect observations. Their success only establishes that the probes ran.

For a change, isolate the first wrong output, check the same input on a second weekend and put a small regression test in the normal suite. Before beta and stable, repeat the archive check on the candidate and compare with the last published version. After a race weekend, inventory the new recordings and add its race. Keep the full archive out of PR jobs. Record confirmed causes, dismissed signals, run time and defects reported after publication.

## Assess the candidate

Read `assessment.status` together with the original findings and the measured scope. The raw comparison still reports release differences, including improvements. The existing strict exit flags still flag those differences. A clean sample only applies to the inputs and fields it covered.

| Assessment | Meaning | Next action |
|---|---|---|
| `pass` | All measured checks passed in scope | Retain the report with the tested revision |
| `pass_with_known_limits` | Only previously reviewed limitations match | State which inputs could not be verified |
| `review` | Evidence changed or a signal lacks a conclusion | Inspect the first changed row and compare another session |
| `fail` | A checked contract failed or the measurement was incomplete | Hold delivery, inspect the evidence and repeat the affected controls after correction |

Both commands check sector laps and radio across the entire selected archive. In a release comparison these additional checks run on the candidate. The single-checkout command still samples fixed race replays. The full comparison includes every recorded race plus the restore and timing checks below.

The comparison uses the current runner's root `conftest.py` and `pyproject.toml` in both temporary clones. This lets older releases use the same Home Assistant test plugin. The report records the profile fingerprint. A different profile requires a fresh review. Each integration tree stays at its pinned revision.

- **Sector laps** follow timing deltas in source order. The probe checks completed laps, time and lap labels against the live and replay reducers, the sensor and the nested fields used by the modular card. It checks delayed finishes, pit exit clears, changes at the same timestamp and selected restored checkpoints. When a split cannot be assigned reliably, it is excluded from the match count. A discrepancy between playback paths does not by itself establish the correct lap.
- **Team radio** reads the original captures independently of the replay index. It checks identity, time, order, the clip link and history through the HA sensor and card subscription, including rewinds and late subscriptions. The index retains repeated captures. The visible history exposes each clip once in its latest twenty deliveries. A mocked media request checks the session path and filename without storing signed links. With a positive control the probe also changes the active session, stops and starts replay, restores the old state and tests access to the prior clip. An all-empty sample cannot establish carryover behaviour. Include another session with clips. Audio quality, a live connection and browser rendering require separate checks.

### Review a source limitation

Keep the year-specific record under `quality/season-reviews/`. It includes reviewed relative session names, per-session recording hashes, hashes of the measured coverage and sector evidence, explicitly missing radio feeds and the exact reviewed sector rows. For 2026 the recorded absence of radio was cross-checked against the saved provider session indexes. Source gaps never count as successful clip or replay comparisons. The 188 ambiguous split labels remain outside the checked total.

1. Keep the original report. Check the calendar and source index, the original timestamped rows and a healthy control before accepting a new limitation. A full year with missing reviewed sessions fails. Additional sessions or changed recordings reopen review.
2. Compare `inputs.json`, `candidate.json` and `probes.json`. Check the expected and actual contents, including missing and repeated values. For a merged source change, inspect the changed evidence even if the totals match. Use `session_sha256` from the measured inputs and `evidence_digest(label, candidate["checks"] | probes)` from `scripts.season_quality.assessment` only after review.
3. Keep changes to the record explicit and independently reviewed. Only `sector_source_gap`, `ideal_slower_than_segment_best` and verified missing TeamRadio can be listed as source exceptions. The evidence digest also binds the unassigned splits to their source coordinates. It excludes product failures. Never regenerate the record just to clear a failing run.

### Test the detector

Run the portable controls with `.venv-ci/bin/python -B -m unittest discover -s ci_tests -p 'test_season*.py'`. They include equal-count substitutions, changed coverage, reordered history, delayed sector updates, session transitions and faulty restored state. Tests requiring HA run in the project environment. Keep the full recordings private.

To repeat the historical controls, use the same local archive and runner in isolated exports of the revisions. Run `scripts.season_quality.assessment.run_deep(root, labels)` with the relative session labels from the reviewed inputs. Compare raw rows and fingerprints before counting changes. On the 2026 recordings, `c77fb3e` loses 28 radio captures in Mexico City and mislabels 692 sector updates in the replay reducer. `a881d1a` corrected those cases. Separate pit exit and restored checkpoint findings must remain visible until verified fixes clear them.

## Cross-checks after the first audit

Use the same runner files on both revisions. The recorded revision and dirty flag refer to the checkout being evaluated. When testing an earlier component, export it intact with its test setup and add only the audit scripts. Record the runner revision or patch separately. Run the small controls without an archive with `python3 -m unittest discover -s ci_tests -p 'test_season*.py'`.

For the 2026 follow-up include Britain, Japan and the Netherlands alongside the default Singapore and Abu Dhabi races. The first is a control with a recorded pit stop. Japan exercises a clock correction and the Dutch race includes a red flag.

```sh
npm run verify:season -- --year 2026 --root "/path/to/2026/import_requests/Streams" \
  --add-race 2026-07-05_Race --add-race 2026-03-29_Race --add-race 2026-08-23_Race
```

- **Grids.** Reconstruct the expected slots from the archive before comparing the driver sensor, confirmed grid and modular reference. A unique pre-start line can resolve a duplicated positive slot. An occupied or contested line leaves a conflict open. Multiple pit lane starts can share zero. The Singapore sprint must give Norris P5 and Verstappen P1. A running position after the start cannot resolve an ambiguous grid.
- **Sectors.** Replay Race Control between TimingData and TimingAppData on tied timestamps. Outside qualifying, inspect `checks.tyres.sector_evidence` for the driver, sector, source row and disposition. Require a unique matching split. Match a deletion to the driver’s own lap and exact sum of three splits, a unique lap duration, or an explicitly numbered lap with pit entry evidence. Respect reinstatements. Keep missing evidence, unsupported replacements and faster complete alternatives visible. Check for retained deleted sectors even when TimingStats agrees. In qualifying, compare the ideal time with a completed lap in the same part separately.
- **Replay.** Each race uses three isolated Home Assistant entries. The continuous run delivers recorded frames in order with wall-clock waits skipped. It samples at 60, 120 and 748 seconds after the start. When several starts are present, match the first dated race start to the scheduled local day and verify the production index uses the same point. Use the latest recorded heartbeat without adding host processing time. Retain the precise heartbeat and start anchor alongside the displayed clock values. The other two runs seek to 120, then 748, then back to 60 seconds. One client stays subscribed and the other joins after each seek. Compare the same timestamps across runs, including availability, weather attributes, grid slots, best sectors and the three-hour clock anchors. See `checks.replay.sessions` for the actual sensor and card values. An unavailable sensor and a zero count are distinct.

## Check the recorded values independently

Use the season check after changing a data stream, replay or card delivery. Run the full comparison below on the actual candidate before each beta. For a live-only change, also plan a check during the next relevant session.

- At 60, 120 and 748 seconds after the first start, compare the HA sensor and the card subscription separately with the recorded fields. All 22 products have a reference. Check `source_counts` and `source_gaps` for actual coverage. A missing feed never earns a match. The separate live starting grid should remain empty during these replays. Historical grid slots belong to driver positions.
- Read `source_mismatch.*` by recording, mode, time, channel and field. These include weather and session status, clocks, lap count, Straight Mode, driver identities and positions, compounds, the three fastest drivers on each compound, Race Control, steward cases, violations, radio metadata, pit stops and championship predictions. The checks use selected fields. They do not prove every attribute, audio playback or browser rendering.
- Each race and sprint also contributes event probes even when omitted from `--add-race`. For Track Limits, inspect the instant before, at and after each violation in the first 748 seconds. For tyres, follow pit entry and exit, an unknown set, the first named compound, a delayed confirmation and subsequent lap data. Verify starting laps against pit exit and tyre age, including used sets. Check both channels and the individual driver's stint history after rewinding. The 2026 archive has 13 such changes, including Australia car 30, China car 31 and the Canadian sprint. Other revisions of an already named set are covered by the separate timing model checks.
- Review `boundary_counts`, the ordered `boundaries` rows and the per-channel findings. An earlier mismatch remains visible when a later reading is correct. The comparison rejects missing observations or a different probe plan. A repeated point after a seek is intentional. Continuous playback samples each driver at each distinct event instant.
- The full-session checks also follow the history of investigations and Track Limits decisions. A separate deletion of the following lap does not create another offence. Pit entry and a different location on the same lap can be two offences. Check the pit stop and prediction coordinators on each recorded update, including changes below first place.

Run `python3 -m unittest discover -s ci_tests -p 'test_season*.py'` without an archive to exercise the references and negative controls. One control puts the same wrong first lap on both channels while both show 22 drivers. Another removes a repeated probe. Both must be detected. For a timing-sensitive issue, vary connection, pause, rewind or restart and retain the first failure. Repeating an unchanged deterministic check adds no coverage.

The default uses one isolated replay process at a time. With sufficient memory, set `F1_AUDIT_WORKERS=2` or `3` for parallel recordings. Keep the setting and machine load comparable for cost measurements.

## Compare a candidate with the published version

Before a beta, confirm the latest published stable tag and the exact candidate SHA. Fetch both before going offline. Use only trusted revisions from this repository. For example, after CI setup run

```sh
npm run compare:season -- --year 2026 --root "/path/to/2026/import_requests/Streams" \
  --baseline v6.3.2 --candidate origin/dev --fail-on-review
```

Replace the example refs for each release. The command resolves both local Git refs once. It ignores uncommitted product changes. It runs the current working copy of the audit tools against each pinned integration in a separate temporary clone using the same Python environment. No existing checkout is switched. The baseline can predate the audit and its card subscription helper. Both probes subscribe directly through the same protocol. The driver list timer left behind after unload on older releases counts as a finding only when all three replay probes produced results and that specific teardown error was the only failure. Other failed probes make the comparison incomplete. The ordinary single-version check keeps its strict teardown behavior.

The command copies the selected text recordings into a temporary directory, scans every available race in all three modes and verifies the recording and runner fingerprints. Allow space for a copy of the selected streams and a checkout. Confirm the session inventory against the expected calendar. Files absent from both runs cannot establish coverage.

### Restore and timing probes

The full comparison runs these additional checks in the isolated candidate checkout. They do not require a live Home Assistant instance.

- For each recorded change to investigations, penalties or track limits, serialise the saved state, restore it into a fresh sensor and compare it with the uninterrupted sensor. Check again after redelivery of the same message. A message must not silently repair a failed restore. Repeat the restore with a different session key to catch state leaking between sessions. This simulates the sensor restore path. It does not reboot Home Assistant.
- Continuous replay in Monaco and Hungary previously exposed different investigation decisions at 748 seconds. Compare the original observation with three additional runs per race in fresh processes. At 60, 120 and 748 seconds compare each dataset with the recorded input as well. A consistently wrong reading and an intermittent change are separate findings. Keep a failure even if the last run is correct. The processes use distinct Python hash seeds. Variability alone does not establish a cause.
- Set `--timing-repeats 2` to change the number of additional runs. Repeat `--timing-race YYYY-MM-DD_Race` to replace the two default races. A missing default is a gap. A missing or ambiguous explicitly requested race makes the run incomplete.

### Compare with a previous reviewed candidate

For the first run, omit `--previous`. Review the results and keep the complete local output directory if it is suitable as a reference. To use it on the next run, pass its path explicitly. The tool never selects a reference by date or approves a report automatically.

```sh
npm run compare:season -- --year 2026 --root "/path/to/2026/import_requests/Streams" \
  --baseline v6.3.2 --candidate origin/dev \
  --previous "/path/to/reviewed/season-compare-2026-..." --fail-on-review
```

The two comparisons answer different questions. The published baseline measures the release delta. The previous candidate shows what changed since a specific review. An unchanged sector observation can still be new against the published baseline. Counts describe observations, not confirmed bugs.

- **New** means a trigger appeared since the previous candidate. **Returned** means it also occurred in the stable scan of that earlier comparison and was absent from its candidate. The same kind of observation at another line or for a different driver has a separate identity. Repeated occurrences are counted individually.
- **Changed** means the trigger is the same and its evidence differs. **Unchanged** means the evidence also matches. **Cleared** means the observation no longer appears. Investigate the cause before calling it fixed.
- If the recordings, check plan, core runner, Python, platform, Home Assistant or coverage differ, read the reasons in the report. For example, adding a new weekend requires a fresh review before using the expanded season as the next reference. A changed probe plan limits the additional comparison to the shared checks. Older complete comparison directories without the additional probes can still serve as a reference for the original checks.

### Read the results

Open the printed `quality.md` under `test-results/season-compare-*`. Each run uses a separate directory. Keep it private and retain all files together.

- `quality.md` summarises candidate observations, missing inputs, intermittent readings and the two comparisons. `quality.json` includes changed checkpoints, ordered event samples, observation changes and checksums for the supporting JSON. `probes.json` contains per-session restore counts, timing attempts and individual failures.
- `comparison.md` and `comparison.json` retain the detailed comparison with the published baseline.

- `inputs.json` identifies the two commits, recorded sessions, missing feeds, Python environment and SHA-256 fingerprints. `baseline.json` and `candidate.json` contain the complete audit results.
- `comparison.json` pairs observations by session, check, source event or checkpoint and retains repeated occurrences. Review new and changed cases first. A cleared observation can reflect a change in coverage. Check the source before concluding a fix or regression.
- Check every lost sensor or card value, including zero becoming unavailable. Changed sensor readings and attributes are also counted when card availability changed at the same time. Values absent from both versions are separate from matching readings. Use the paired rows to find the race, second, playback mode and dataset to reproduce.
- Compare track limits separately against Race Control. At each checkpoint the command counts distinct violations and warned cars. It excludes individual events dated before the scheduled one-hour connection window, including repeated messages in later batches. Penalties do not increase the count. Missing dates and unsupported wording require review. The report separates shared errors from correct readings that became wrong. Check the original messages before treating a difference as a product defect.
- Elapsed time, CPU seconds and peak process memory describe the entire offline audit including pytest. CPU and memory are available on macOS and Linux. Repeat on an idle host before investigating a cost increase. Live Home Assistant load needs separate evidence.

Exit 2 means the comparison is incomplete. Inspect `incomplete.json` and the command output. A missing or inconsistent reference cannot clear a concern. Exit 1 with `--fail-on-review` means observations, missing evidence, coverage, a different comparison plan or replay results need review. Improvements can also trigger review. Otherwise a completed run exits 0. Read the quality report before approving a reference. The archive comparison does not run in public CI.

## Evidence on 12 December 2026

The following evidence describes the **original** run, before these additional checks or subsequent fixes. Do not compare raw difference totals across runner versions.

The primary run on `6c3d10a` used Home Assistant Core 2026.9.0. It took about 72 seconds locally. It covered 23 GP weekends, 57 practices, 23 qualifying sessions, 6 sprint qualifying sessions, 6 sprints and 23 races. The runner reads relevant deltas across all 115 sessions. It uses isolated models, coordinators and state writes. Only the replay sample sets up full configuration entries. Additional focused probes below used selected streams, isolated HA entities or the modular card model.

We repeated the core comparisons on `e53a91b` (same tree as `v7.0.0-beta.1`) and `v6.3.2` (`a9abd98`). The stable replay comparison reused the subscription helper from the newer tests. Source rows below are one-based and include headers. Counts describe observations that can share a root cause.

### Fix first

1. **Deleted qualifying laps still rank.** In 22 qualifying sessions, all 43 explicit clears of both the active part and current best retained the prior part time. Race Control corroborated 38. Forty were replaced later. Three remained at the end on all three revisions. Miami SQ1, TimingData row 1550, left STR at 2:09.082. Singapore SQ3 rows 8566 and 8747 left GAS at 1:33.319 and HAD at 1:32.048. RaceControlMessages rows 65 and 66 confirm deletion. A config entry and a new WebSocket client on `6c3d10a` showed the stale values in the driver rows even with a null best lap. Removing those times in a control moved LAW from ninth to eighth among timed drivers. Test clearing an active part, later replacement and the counterexample where starting Q2 must preserve valid Q1 results.
2. **Published championship data changes in place.** Current points and positions matched 53,959 driver and 21,703 team row comparisons. Prior state attributes changed in all 2,320 driver and 1,942 team updates with changed values. In isolated HA entities on stable and the beta tree, replaying Australian ChampionshipPrediction rows 10–11 (car 6, P3 to P5) and 51–52 (Red Bull, P4 to P5) within one second produced no state change event. A two-second gap restored the event but the previous values still changed. Copying the published data in a control preserved history and both notifications. Test both gaps with unchanged leaders. The number of missed live events is unknown.
3. **Late card subscribers wait despite current sensors.** For each race, start separate entries with all 22 live products. Pause, seek to 120 seconds, advance to 748 and rewind to 60. Compare a continuous subscription with a new one after each seek. On `6c3d10a` all 154 comparable sensor values matched the continuous subscription. Late subscribers missed weather, rain risk and three clocks at all nine checkpoints, plus the drivers' championship projection at five. The same pattern occurred on both earlier revisions in the two standard races. British GP reproduced it independently. Check delivery in the current replay generation, including no data before a first observation, rewind and spoiler protection. Avoid exposing stale cached values.

   In the development HA instance (Core 2026.12.2, separate working tree), the Abu Dhabi weather panel waited while the sensor showed 26.3 °C at lap 2 under VSC. Singapore displayed 30.3 °C and 5% rain risk at 120 seconds. That run also returned a waiting championship subscription while the sensor showed SAI. Existing listeners may affect reproduction. These screens do not establish which exact commit was running.

### Race Control cases to cover next

The scan admitted 10,211 of 10,233 raw messages. The following model observations repeated on stable and both development revisions. Focused HA checks on the beta tree reproduced the affected sensor attributes and card payloads.

- **Deferred investigations.** Of 203 notices, 16 using “after the sprint” and three concerning track limits failed to promote the incident. Seventeen stayed noted and two were absent. Exercise China sprint rows 4 and 6 and Miami sprint qualifying rows 33 and 34. Changing only sprint to race, or track limits to impeding, restored promotion in controls.
- **Expired decisions.** Of 100 decisions with a continuous five-minute follow-up, 71 remained listed. In Australia LEC was still present after 15 min 36 s at row 61 and disappeared with the next noted incident at row 62. Check expiry on ordinary flag messages, even when the active count is already zero.
- **Served penalties.** Five service notices appended penalty detail rows. Britain had four penalties at row 220 and seven detail rows after three receipts at row 244. Abu Dhabi went from one to two. The total attribute counts penalised drivers, which explains the British total of two. Test history, unique drivers and service matching separately, including ambiguous receipts.
- **Time zones.** In a separate card model probe on the beta tree, the same Australian decision at 04:17:20 UTC became 03:17:20Z on a Stockholm client and 08:17:20Z in New York. The source string lacked a zone. An explicit UTC suffix restored agreement. Test zone-less UTC input and already qualified timestamps. Verify the rendered time before changing the display.

### Source conflicts and controls

- **Grid.** One of 638 entries disagreed. In Singapore sprint the driver sensor retained NOR P1 while Starting Grid confirmed P5. TimingAppData later sent Line 5 without a new GridPos for car 1 and gave car 3 GridPos 1. Both HA entities reproduced this on the beta tree. The GP control agreed at P5. Decide how to reconcile the sources and retest a late join. All 13,300 running position updates matched.
- **Sectors.** In 60 of 1,358 qualifying comparisons the ideal sector sum exceeded a completed best lap. In China Q2, car 1 recorded a personal best of 24.209 under yellow at TimingData row 7904. Filtering retained 24.308. Review flag and validity policy before accepting a fix. Separately, 103 of 5,555 sector comparisons differed from TimingStats. The 57,966 explicit lap and time pairs and 1,221 split flag checks under green showed no discrepancies.
- **Stops and tyres.** Counts and detail lists differed in 196 of 524 comparisons. The published maximum of the two sources matched in all cases. Two duplicate records were deduplicated. All 637 final tyre projections agreed. [The known late confirmation case](https://github.com/Nicxe/f1_sensor/issues/1096) failed in 13 of 15 cases on stable and none on either newer revision. Three inverted ranges were also confined to stable.
- **Deletion notices.** Canada sprint row 69 at pit entry was skipped, but row 70 subsequently registered the same time. The 92 next-lap notices can describe consequences of existing infringements. Neither count establishes missing unique infringements.
- **Session transitions.** No new discrepancy in 863 status rows, 35 restarts through Intermediate, 633 synthetic duplicates and 114 synthetic handovers. [Late lap and flag delivery](https://github.com/Nicxe/f1_sensor/issues/1097) failed at all six standard checkpoints on stable and matched on both newer revisions.
- **Other feeds and lifecycle.** Samples matched 82,938 driver positions and 73,713 minisector statuses. Team radio metadata covered 1,445 clips in 92 sessions, with 23 recordings missing that feed. Audio playback was outside the check. Three stores completed 100 subscribe/cancel cycles each with no retained listeners. All 115 session resets cleared sampled state.

## Live follow-up

Use the next suitable live session for transport interruptions, late connection, restart, recovery, actual clock alignment and resource use over a long run. A recorded session cannot establish provider availability, live event rates, sustained memory use or race-day latency. Resolve the high-impact cases or document a release decision before promoting a candidate.
