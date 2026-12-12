# Recorded session audit for 2027 readiness

[Season check #1106](https://github.com/Nicxe/f1_sensor/issues/1106) · [Finding review #1107](https://github.com/Nicxe/f1_sensor/issues/1107)

## Repeat the check

Run from the checkout being evaluated. Use a local archive with one directory per weekend and session, for example `Streams/2026-10-09_Singapore_Grand_Prix/2026-10-11_Race/TimingData.txt`. A text stream has an optional URL header and timestamped JSON records. Use only recordings you are entitled to use. The checks run offline after setup.

```sh
npm run setup:ci
npm run verify:season -- --year 2026 --root "/path/to/2026/import_requests/Streams" --add-race 2026-07-05_Race
```

Alternatively set `F1_ARCHIVE_ROOT` to the parent of the year directories. The replay sample defaults to Singapore and Abu Dhabi, filling missing slots from the latest available races. Repeat `--add-race` to extend it. Preseason testing is excluded. Compare the inventory with the intended calendar because an absent weekend cannot be inferred from local files alone.

Read `test-results/season-audit-2026.json` before the next run replaces it. Check the revision, component tree, dirty flag, coverage, errors, per-session counts and first examples. Keep recordings and reports local. Exit 2 indicates incomplete checks or input errors. Missing team radio is reported separately. A completed scan exits 0 by default, including when it says `REVIEW`. Use `--fail-on-findings` to exit 1 for any reported difference. The replay pytest cases collect observations. Their success only establishes that the probes ran.

For a change, isolate the first wrong output, check the same input on a second weekend and put a small regression test in the normal suite. Before beta and stable, repeat the archive check on the candidate and compare with the last published version. After a race weekend, inventory the new recordings and add its race. Keep the full archive out of PR jobs. Record confirmed causes, dismissed signals, run time and defects reported after publication.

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

The following evidence describes the **original** run, before these additional checks or subsequent fixes. Do not compare raw difference totals across runner versions.

## Evidence on 12 December 2026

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
