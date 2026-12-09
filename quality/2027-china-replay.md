# Chinese GP weekend on the 2027 offseason candidate

On 9 December 2026 the development instance replayed all five sessions from China 2026 on [dev commit a68f641](https://github.com/Nicxe/f1_sensor/commit/a68f641e0a9bdaf6df1bd5a24e49fb57382711a2). Each reached `Finalised` with 22 timing rows. This run repeated the 7 December checkpoints for [issue 1061](https://github.com/Nicxe/f1_sensor/issues/1061).

## Setup and controls

All 414 tracked component files matched the commit. The 59 browser assets also matched the served development copies. Home Assistant Core 2026.12.0 restarted and the integration transitioned from unloaded to loaded before the measurements. Five local translation files were temporarily replaced with the candidate versions for this run. After the run the original files were restored and all 415 component files matched the development checkout again. After restart the integration loaded with Replay idle, the original year and start reference restored.

Each session was selected, loaded and played through the normal Replay controls. The modular dashboard, integration analysis and Recorder history were sampled during play and near the end. Seek times below are relative to the selected playback start. The check used seeks between checkpoints.

| Session | Archive session key | Mid-session observation | Final checkpoint | Timeline events at final checkpoint |
|---|---:|---|---:|---:|
| Practice 1 | 11235 | 22 timing rows and a deleted lap for Leclerc at turn 14 | 4,528 s | 72 |
| Sprint qualifying | 11236 | 22 rows and 57 events at 1,200 s, reproduced after an integration reload and reselecting the session | 2,988 s | 61 |
| Sprint | 11240 | 22 rows and 67 events around 1,200 s | 2,732 s | 85 |
| Qualifying | 11241 | 22 rows and 34 events around 1,200 s. Q2 was still running at exactly 2,400 s. | 4,126 s | 66 |
| Grand Prix | 11245 | A fresh dashboard connection showed the safety car, lap 12/56 and 17 map positions. Race Control reported a recovery vehicle at turn 2. | 5,820 s | 129 |

At the race finish, Antonelli led Russell by 5.515 s and Hamilton by 25.267 s. The dashboard’s historical results module showed the same podium and gaps across 22 entries including four DNS. The session identity and timing rows followed each change of session. Reloading the integration stopped Sprint Qualifying playback. Selecting, loading and playing the same session again restored its timing rows and map.

Two apparent differences from 7 December matched subsecond boundaries in the archive.

- Qualifying's Q2 finish arrives at playback **2,400.001 s**. At a paused seek to 2,400 s the current state is `Started` with 46 timeline events. At a paused seek to 2,401 s the candidate showed `Finished` with 48 events.
- Bottas completed lap 11 at **1,200.250 s** in the GP. Two paused seeks each to 600 s and 1,200 s returned 53 and 83 events respectively. Pausing during the displayed second 1,200 could include Bottas's lap and show 84. A paused seek to 1,201 s returned 84, and a fresh seek to 1,200 s returned 83. The session and its 22 timing rows held throughout.

The tyre entity had 22 drivers during both the sprint and GP. Recorder returned six full-field samples in the sprint check window and 52 in the GP window. None of the returned rows included the large `drivers` attribute.
The last five GP samples showed lap 12/56. The system log buffer contained two entries, with zero F1 Sensor matches. A search of the available 2,000-line log window found zero Recorder size warnings mentioning 16384. Overlapping subscriptions to the ordinary event bus observed zero `f1_sensor_race_summary` events from before practice through the final qualifying recheck. One GP load logged HTTP 403 for the optional Team Radio stream. The timing, results, Race Control and track-map checkpoints completed.

## Archive and automation

On the restarted development instance the modular editor showed all 22 GP result rows for Australia 2026. Twenty had a published best lap. Verstappen's P6 row showed 1:22.091, the race-fastest label and lap 43. Argentina 1955 showed 35 entries, each with a blank best lap. Farina's P2 in car 12 and P3 in car 10 remained separate. The editor preview was cancelled.

In an isolated Home Assistant Core 2026.9.0 process, 41 config-entry and archive tests passed on the candidate. A newly published Australian podium produced one `f1_sensor_race_summary` for Russell, Antonelli and Leclerc. Another update and an integration reload left the count at one. The first actual 2027 publication needs a separate live observation.

## Upgrade from v6.3.2

Two Home Assistant Core 2026.9.0 processes used the same configuration directory with controlled upstream results. The first installed the [published v6.3.2 archive](https://github.com/Nicxe/f1_sensor/releases/tag/v6.3.2), SHA-256 `3cbd13793f154e2caeb4a318d7a7d872cea2ad519589a54e79a5792a6cec2b8a`. The second loaded the candidate after a clean stop. All 414 tracked component files matched the candidate.

- The entry migrated from 4.4 to 4.5. Its ID, data and six entity identifiers survived. The obsolete standalone-card installation setting was removed. All other options survived.
- The saved dashboard remained byte-identical. The managed card resource kept its ID and acquired the candidate asset version. A separate resource and a user-modified file survived. Seven unmodified, retired card files were removed.
- The stable version made one results request. The candidate used the existing cache through a reload, with zero new requests for that result and zero podium events. The entry reloaded and unloaded successfully.

This exercise covered Core setup, storage and migration. HACS installation and the first real 2027 season rollover require separate checks.

## Source and build reviews

The six entries in [the source register](data-sources.json) were checked against provider terms and their uses on the candidate. Jolpica supplies attributed race results under its non-commercial share-alike licence. Open-Meteo supplies circuit forecasts with attribution on the weather entity. Flagpedia documents the flag CDN and requests a backlink. The FIA listing leads to original documents. The updated register links the terms from the FIA site's footer. Formula 1 restricts the use of timing data and imagery. Further reuse is subject to the rights holder’s terms. [Jolpica terms](https://github.com/jolpica/jolpica-f1/blob/main/TERMS.md) · [Open-Meteo terms](https://open-meteo.com/en/terms) · [Flagpedia API](https://flagpedia.net/download/api) · [FIA terms](https://www.fia.com/file/83930/download) · [Formula 1 legal notices](https://www.formula1.com/en/information/legal-notices.7egvZU48hzrypubGBNcQKt) · [F1 TV subscription terms](https://www.formula1.com/en/information/f1-tv-subscription-terms.384sQqjslhQ2Rhm1LdKgfD)

The [Token Helper source](https://github.com/Nicxe/f1tv-token-helper/tree/db8c29d7d78af5bfbceecda70a8ecf0c3b871cbc) retained the previously reviewed extension code. The comparison covered 11 intervening commits. Changes were confined to build dependencies and their maintenance configuration. The manifest, local scripts, session-storage use and user-triggered callback were reviewed. Fourteen tests passed and the production dependency audit returned zero findings. Two clean builds produced identical files, with the canonical archive digest recorded in [the helper review](token-helper-review.json). This verifies source builds, independently of the browser store package.

## Candidate checks

The full local beta profile on the unchanged candidate passed lint, backend, frontend, translations, documentation, package and automation checks. The backend ran 3,093 tests with 96.694% runtime line coverage. The frontend passed 468 unit and 485 browser tests. The release dependency gate failed on two existing high advisories affecting the build dependency `websocket-driver` 0.8.2. Both advisories identify 0.8.3 as the patched version. [First advisory](https://github.com/advisories/GHSA-mxfr-rg9v-vp3c) · [Second advisory](https://github.com/advisories/GHSA-pgmr-8h6h-x8vv)

The [7 December weekly run](https://github.com/Nicxe/f1_sensor/actions/runs/47874703361) observed a 100 ms long task for ten cards sharing a source against a strict limit of 50 ms. On the candidate, the same Chromium maintenance test passed on its first attempt on macOS arm64 with 32 drivers. Ten shared cards rendered in 183 ms and ten with retained data in 149 ms. Neither scenario recorded a long task. Both used two requests and four shared subscriptions and released all resources on removal. The [GitHub-hosted rerun on 936883f](https://github.com/Nicxe/f1_sensor/actions/runs/48264085273/job/148164964367) measured 92 ms for ten shared cards and 84 ms for ten with retained data. Each scenario made two requests, shared four subscriptions and released its resources. WebKit, both Home Assistant compatibility profiles and the external-source reviews passed in the same weekly run.

### Candidate fixes

The build now resolves `websocket-driver` 0.8.3. The full dependency gate reproduced both advisories on `936883f` and passed with the updated lockfile.

The modular card now mounts one waiting card per animation frame in dashboard order. In a controlled comparison under CPU throttling, the long tasks occurred while Chromium first laid out ten cards. Both runs with one new card per frame recorded zero long tasks in the two ten-card scenarios. A regression test steps through successive frames, removes a waiting card and checks the order in which the remaining cards appear. The weekly test still exercises ten cards and 32 drivers against the original 50 ms limit.

On [the first repair on dev](https://github.com/Nicxe/f1_sensor/actions/runs/48276792287/job/148208555244), Chromium observed no long task with ten cards sharing data and a 52 ms task with ten cards retaining data. Each scenario used two requests and four shared subscriptions. The report contained the maximum for the whole scenario. In local reproductions the longest task during mounting included Lit rendering, style, layout and painting.

The card now waits for its turn in the frame queue and starts Lit rendering in a separate browser task. Three local runs at 3× CPU throttling observed no tasks of 50 ms or more in either ten-card scenario. At 4×, some samples still exceeded the threshold. A regression test checks that the timing module first appears after its allotted animation frame, when the card finishes updating. The weekly report now records each long task's start offset and duration alongside the initial render time.

After the entry reloaded on HAdev, all 59 served browser assets matched their packaged copies. All 21 cards mounted in the saved Sections dashboard. Changing the viewport from 1,280 to 390 pixels wide changed the height of seven cards. All 21 returned to their original height at desktop width, with no overlapping or clipped cards at either size. The saved dashboard configuration stayed identical.

## Checks reserved for live data

- Check the current starting grid before a GP, including a late dashboard connection. Historical Replay keeps the current or upcoming grid. [Issue 1079](https://github.com/Nicxe/f1_sensor/issues/1079)
- Compare a scheduled live pause with an unexpected feed interruption. For automations driven by session completion, use the appropriate Session Status transition to `finished`, `finalised` or `ended`. An observation becoming `unavailable` signals a loss of source availability. [Session Status](../docs/entities/session-status.md) · [Issue 1070](https://github.com/Nicxe/f1_sensor/issues/1070)
- Repeat startup and cache rollover with actual 2027 schedules for a standard and sprint weekend when the upstream data is published. [Issue 1060](https://github.com/Nicxe/f1_sensor/issues/1060)
