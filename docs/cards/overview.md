---
id: cards-overview
title: F1 Sensor dashboard card
description: Build one Formula 1 dashboard card from presets and configurable modules.
---

import {CardGallery, Figure, NativeDetails} from '@site/src/components/Docs';
import {cardsCatalog} from '@site/src/data/cardsCatalog';

F1 Sensor includes one dashboard card: **F1 Sensor**. Start with a ready-made preset, then add, remove and arrange modules in the visual editor. The same card can cover a race weekend, a live session, results, championship progress, replay and detailed analysis.

<Figure src="/img/cards/f1-sensor-race-weekend.png" alt="F1 Sensor Race weekend card showing the Azerbaijan Grand Prix, circuit, countdown and schedule" caption="The Race weekend preset running in Home Assistant." />

<span id="adding-cards" />
<span id="bundled-installation" />
<span id="installation" />

## Add your first card

1. [Install or update F1 Sensor](/getting-started/installation) and restart Home Assistant.
2. Open a dashboard and select **Edit dashboard > Add card**.
3. Search for **F1 Sensor** and select the card.
4. Choose the F1 Sensor installation if Home Assistant shows more than one.
5. The editor starts empty with **Build your own**. Add a module or select a preset, review the preview and save.

The minimal YAML configuration is:

```yaml
type: custom:f1-sensor-card
```

With one F1 Sensor installation, the card discovers it and requests data for its modules automatically. Matching sensor entities are optional; keep them for automations, templates, standard cards and older F1 cards. Use the visual editor for normal configuration; YAML is available for copying or reviewing advanced setups.

## Find a module

Search by name or choose a topic. Open a result for configuration and source requirements.

<CardGallery cards={cardsCatalog} compact itemLabel="module" regionLabel="Dashboard module catalogue" searchLabel="Find a module" />

Module guides explain required sources and normal waiting states. Adding a module does not unlock live feeds or create missing data.

<span id="available-cards" />
<span id="card-reference" />

<span id="choose-which-cards-to-install" />

## Dashboard card installation

**Install the F1 Sensor dashboard card** in the integration settings controls registration of the modular card. Turn this off if you only use the entities and automations. For dashboards with an older card type, see [Move to the F1 Sensor card](/cards/modular-migration).

## Choose a starting preset

| Preset | Best for | Initial modules |
| --- | --- | --- |
| **Race weekend** | The next event and its conditions | Overview, schedule and two weather views |
| **Weather comparison** | Current conditions and the race-start forecast | Two weather views |
| **Follow the session** | Practice, qualifying, sprint or race | Overview, timing and Race Control |
| **My driver** | A focused driver view | Overview, driver timing with recent laps and Race Control |
| **Results and championship** | Completed events and season progress | Results, championship and points progression |
| **Build your own** | A completely custom view | No modules |

Presets are starting points, not separate card types. You can change every module after choosing a preset.

## Combine the available modules

The card combines the following modules in one visual editor. [Choose a focused module guide](/cards/modular#choose-the-information-you-want) for setup and interpretation.

| Purpose | Modules |
| --- | --- |
| Plan a weekend | Overview, Schedule, Weather, Precipitation radar (beta) |
| Follow a session | [Timing](/cards/timing), [Minisectors](/cards/minisectors), Race Control, [Team Radio (experimental)](/cards/team-radio), Tyres, [Pit stops](/cards/pit-stops), Incidents |
| Review results | Results, Teammate duels, Team statistics, Championship, Historical archive, Season progression |
| Analyse a session | Lap history chart, Session timeline, Strategy analysis, Battles and position changes, Track map |
| Watch later | Replay, Replay telemetry |
| Read official material | FIA documents |

Modules can be reordered, duplicated, temporarily disabled or shown only during selected session phases. Each module has its own fields, filters, data-availability behavior and optional driver or team focus.

Minisectors provide source status blocks for S1, S2 and S3. You can also add the
same optional blocks below the existing sector times in Timing. The source does not
provide a time for each minisector. See [Show minisectors](/cards/modular#show-minisectors).

<Figure src="/img/cards/f1-sensor-replay-session.png" alt="F1 Sensor session card during an Abu Dhabi Practice 1 replay with overview, timing and Race Control modules" caption="The same card following a recorded session in Replay Mode." />

## Configure the card visually

The editor groups the main choices so you can work from content to presentation:

1. Choose a preset or add modules.
2. Select the fields, filters and presentation for each module.
3. Choose a [stacked, tabbed or column layout](/cards/layout) and set the shared driver, team and session focus.
4. Adjust the style, density, typography and timing signals.
5. Preview the result before saving.

You can export the complete card configuration or a named reusable template as JSON. Import shows a review before replacing the current editor draft.

## Module options and data notes

The focused guides in the finder cover Timing, Minisectors, Team Radio, Pit stops, archive, replay and analysis. Open these notes for the remaining modules.

### Teammate duels module {/* #teammate-duels-module */}

Select the team name on the dashboard to switch pairs without editing the card. Each option shows the team and both drivers. If a team changes its lineup, each pairing has its own results.

In the visual editor, select **Teammate duels** and open **Module options**.

1. Set **View** to **Comparison** for side-by-side bars and values, or **Table** for rows and columns. The card opens directly in that view.
2. Under **Open with**, choose **Last selected pair** to resume on this device. Choose **Preset driver pair** and set **Driver pair** to start with the same pair every time.
3. Leave **Show driver pair selector** on to switch pairs on the dashboard. Turning it off hides **Open with** and uses the preset.

New modules in the visual editor start with **Comparison** and **Last selected pair**. Existing modules keep **Table** and their saved pair. With no previous choice or an unavailable last pair, the first available pair appears. A missing preset shows a message instead.

Your browser remembers the last pair separately for each Home Assistant user, F1 Sensor installation, dashboard view, module and season. The editor preview leaves it unchanged. If browser storage is blocked, you can still switch pairs while the card is open.

Under **Content and columns**, choose and reorder the fields. The default fields are **Head-to-head score** and **Round details**. You can select **Qualifying** alone before the first Grand Prix results arrive.

| Field | What you can compare |
| --- | --- |
| Head-to-head score | How often each teammate finished ahead when both had a classified GP result. |
| Round details | The two GP classifications and the reason a round was excluded. |
| GP statistics | Points, wins, podiums, points finishes, average grid and finish positions, net position changes and fastest laps. |
| Qualifying | Qualifying results, average position, first places, recorded Q2 and Q3 times and the median gap in seconds and percent. |
| Sprint | Sprint race results, points, podiums and retirements. Sprint qualifying is separate. |
| DNF and race status | GP retirements, non-starts, disqualifications, unclassified results and uncertain statuses. |
| [Pit service](#pit-service) | Choose individual measures for the service each car received, including a separate pit stop duel. |

In **Comparison**, the count below the score shows how many shared Grands Prix counted towards the duel. Open **More statistics** for the other measures and the number of sessions included or excluded. Bold values show the better result, including fewer retirements. A dash means a value is unavailable.

With **Round details** enabled, **GP by GP** shows each shared Grand Prix by round number and the code of the driver who finished ahead. A dashed box with **×** marks an excluded race. Select **Show round details** in either view to see why a round was excluded.

Qualifying uses published positions before grid penalties. A missing Q1 time or a conflicting position can exclude a comparison. The Q2 and Q3 counts require a recorded time. A driver can reach Q3 without setting a time there.

For each counted qualifying session, the card compares the last segment in which both drivers set a time. The percentage uses the quicker of those two times as its reference. The card shows the median of each measure separately. If the two medians favour different drivers, each value has its own driver code.

A driver who retires late can still be classified. That GP can count towards both the head-to-head score and the driver's DNF total. An ambiguous retirement with zero completed laps goes under unknown status because the result alone cannot confirm a start.

The card requests results for the selected fields only. Other cards share those results, even with the [optional GP sensor](/entities/teammate-duels) switched off. Qualifying and sprint scores stay separate from the GP score.

<details>
  <summary>YAML example with the six results sections in Comparison</summary>

Give each module its own `preference_id` when you copy this example. The visual editor creates one automatically.

```yaml
type: custom:f1-sensor-card
modules:
  - type: teammate_duels
    options:
      presentation: comparison
      start_pair: last
      preference_id: weekend-duels
    fields:
      - duel_score
      - duel_gp_stats
      - duel_qualifying
      - duel_sprint
      - duel_dnf
      - duel_rounds
```

</details>

### Team statistics module {/* #team-statistics-module */}

Add **Team statistics** to follow a constructor throughout the current season. Each result counts towards the team the driver represented that weekend. A driver change keeps the team's record intact.

1. Under **Choose statistics**, start with **Season overview**, **Race status** or another preset. Open **Content and columns** to select and reorder individual measures.
2. Under **Module options**, leave **Team layout** on **Automatic**. Select one team for a profile, two or three for a side-by-side comparison, or four or more for a sortable table. Leave all teams unchecked to show the full table.
3. Choose **Full season**, the last 3, 5 or 10 weekends, or a range of rounds. You can also show driver contributions and open round details to check both cars' results.

Choose **Pit stop performance** for the [pit service measures](#pit-service), or select any of them individually.

The module uses published Jolpica results. Each period covers the same completed Grands Prix for every team. Qualifying and sprint results join a weekend once its GP results arrive. The form table shows GP points only.

| Measure | How to read it |
| --- | --- |
| Points | **Full season** uses the [constructor standings](/entities/constructor-standings) for position and points. A shorter period adds GP and sprint points from the selected weekends. |
| Podiums | Each car in the top three counts once. A one-two finish gives the team two podiums and one double podium. |
| Retirements | A classified car can still have a DNF. Non-starts, disqualifications and uncertain starts have separate counts. |
| Finish rate | The percentage of cars that finished among those recorded as finishing or retiring. |
| Qualifying | Q2 and Q3 counts require a recorded time. The average gap uses each car's last timed segment in common with the fastest qualifier. |

A dash means the value is unavailable. For example, if a scheduled sprint result is missing, you can still see the GP points. The combined weekend total shows a dash.

<details>
  <summary>Compare McLaren and Ferrari over the last five weekends</summary>

```yaml
type: custom:f1-sensor-card
modules:
  - type: team_statistics
    fields:
      - team_points
      - team_wins
      - team_podiums
      - team_both_points
      - team_dnf
      - team_finish_rate
    options:
      selected: [mclaren, ferrari]
      period: last_5
      show_rounds: true
```

</details>

### Pit service {/* #pit-service */}

Open **Content and columns** in **Teammate duels** or **Team statistics**. Select just the measures you want and move them into your preferred order. Existing cards keep their settings. Only a visible module with a selected pit stop measure requests times. The two modules share the [historical archive](/features/historical-results) cache across visits and restarts.

[DHL InMotion](https://inmotion.dhl/en/formula-1/fastest-pit-stop-award) measures how long the car stands still. A long stop can include other work or a penalty. A car that spends longer in the box has received longer service, which says little about its driver's performance. DHL points are separate from championship points.

- **Teammates** share a sample of races where both cars had timed stops for that team. The lower median stop time wins the pit stop duel for each GP. Equal medians give neither car a win. The GP score stays unchanged. Choose the fastest, median, slowest or total stationary time, timed stops, stops per GP, counts below 3 s or at least 5 s, DHL points, fastest stops in the field and average first stop lap. A car with an unknown stop lap skips that race for the first lap average.
- **Teams** use the selected period. Selecting two or three teams limits the sample to races with stops for every selected team. Other selections use each team's available races. Compare fastest, median and slowest times, timed stops, GPs covered, stops under 2 s, shares under 3 s and at least 5 s, fastest stops in the field and DHL points. **Both cars under 3 s** counts races where each car received at least one such stop, among races with times for both.
- **Consistency and form** show how times vary. **Pit stop variation** is the median absolute deviation from the team's median, using at least two stops. **Gap to field median** takes the median of the per-race differences between team and field medians. Negative is faster. **Median stop by round** shows each GP in the chosen period, including gaps.

Each timed stop counts equally in the period median, including stops worth zero points. A fastest-stop win requires one clear winner across the field. Two teammates sharing the fastest time earn one team win and no individual win. Missing points leave the points total blank. Check the sample size before comparing totals.

The first read can take up to a minute. The card can show published times on race day. While visible, it automatically checks for updates when the shared cache expires and retries after a temporary error. You can also choose **Check for updated results**. The card distinguishes unpublished, unavailable and unmatched races from saved results. A dash means no usable measurement.

```yaml
type: custom:f1-sensor-card
modules:
  - type: team_statistics
    fields: [team_pit_median, team_pit_under_three_pct, team_pit_gap, team_pit_form]
    options:
      selected: [mclaren, ferrari]
      period: last_5
      show_form: false
  - type: teammate_duels
    fields: [duel_score, duel_pit_wins, duel_pit_median, duel_pit_five_plus]
    options:
      pair: mclaren/norris/piastri
      presentation: comparison
```

<NativeDetails summary="Read options for planning, results and other modules">

### Overview module {/* #overview-module */}

Add **Overview** and start with the meeting, circuit and countdown fields. Optional session status, track status, lap progress and session clocks use the data available for the card's selected installation and session.

Select **Session rain risk** to show the percentage published by Race Control with its session label, for example **30 % · Practice 3**. The field hides when no valid assessment is available; an explicit **0 %** remains visible. Open the value to read the original message and its timestamp. It does not require a Race Control module or an enabled sensor entity. See [Session Rain Risk](/entities/session-rain-risk).

Use [Next Race](/entities/next-race) for schedule fields, [Current Session](/entities/current-session) for the session label and the [clock comparison](/reference/overview#which-session-clock) to choose the appropriate timer.

#### Next race between sessions

Open **Overview > Module options > Overview mode** and choose **Next race**. **Standard** remains the default. Your saved fields and layout stay in place for live sessions, red flags, qualifying breaks and replays. Choose **Standard** to use those fields all the time.

```yaml
type: custom:f1-sensor-card
modules:
  - type: overview
    options:
      overview_mode: next_race
```

Between weekends the main countdown points to the Grand Prix. From 24 hours before the first session, it follows the next published start and keeps the race time visible. Dates without a confirmed time stay dates. A passed start time alone cannot confirm that a session is live.

- **Winners** shows up to five recent visits, including the winner’s starting position when available. One fact is selected each day. Use **Next circuit fact** to read another one. A statement about all five starts requires five valid grid positions. The starting grid can differ from the qualifying result.
- **Fastest laps** lists the fastest race lap at each visit with a verified time, driver and lap number. These are individual race results, not a circuit record.
- **Circuit** includes the first championship race, number of visits, scheduled laps, winning margin and the leading drivers and constructors by wins when available. A margin requires two finishers on the same lap and a published time gap. The weekend schedule identifies standard and sprint weekends. Sprint laps appear separately when available.
- For the 2027 races at [Sakhir](https://www.formula1.com/en/racing/2027/bahrain) and [Monza](https://www.formula1.com/en/racing/2027/italy), **Circuit** also shows circuit length and the race lap record. The distance is labelled with its reference race, [Bahrain 2025](https://www.formula1.com/en/racing/2025/bahrain) or [Italy 2026](https://www.formula1.com/en/racing/2026/italy).
- **Schedule** follows the weekend format and shows published times in the card’s time zone. **Compact** keeps the countdown and daily fact visible. Expand **Details** for the other information.

When the next session is a sprint or Grand Prix, **Next race** can show the first two starting positions up to 48 hours before the start. The heading identifies a provisional or confirmed grid. A confirmed grid can also show where each driver qualified. Sign in to Formula 1 in the integration so the card can verify the circuit, session and scheduled start against the Live Timing schedule. If the live source is unavailable, delayed or hidden by spoiler protection, you can still use the schedule.

The card reuses the race results already fetched for circuit history. The integration sends the extra details directly to the card and keeps the Next Race sensor attributes unchanged. Incomplete results limit the available facts. If spoiler protection is active or historical data cannot be trusted, the card keeps the calendar visible and omits the results.

During the 2026–27 winter break, the provisional [Bahrain opener](https://www.formula1.com/en/racing/2027/bahrain) shows calendar days at the circuit. **Schedule** shows the five start times from Formula 1 in the card’s time zone. The regular calendar replaces these times as soon as it takes over. The card includes a small set of [Sakhir results through 2025](https://api.jolpi.ca/ergast/f1/circuits/bahrain/results/1.json?limit=100), adapted from [Jolpica F1](https://github.com/jolpica/jolpica-f1/blob/main/TERMS.md). This fallback applies only to the scheduled opener in Sakhir on 14 March 2027. The published calendar takes precedence.

### Schedule module {/* #calendar-module */}

Add **Schedule**. Under **Module options**, choose the weekend or whole season, included session types and Home Assistant, circuit or UTC time. You can dim or hide past starts, mark the next session and show circuit time.

The dashboard module uses [next-race](/entities/next-race) and [season schedule](/entities/current-season) data. The native [Season Calendar entity](/entities/season-calendar) is a separate way to display sessions and build calendar automations.

### Weather module {/* #weather-module */}

Add **Weather** and choose its content under **Module options**: current conditions, race-start forecast, track conditions or an overview/automatic view. Choose metrics or a compact list, then select the fields you want.

Forecasts and session measurements have different sources and availability. See the [weather comparison](/reference/overview#which-weather-entity) and [Track Weather](/entities/track-weather) before interpreting a missing value as current conditions.

The optional **Session rain risk** field uses [Race Control's assessment](/entities/session-rain-risk) for the identified session. It stays separate from **Rain probability** in the weather provider's forecast and **Rain detected** in track observations. When the field is selected, missing data hides it while a published **0 %** is shown.

### Precipitation radar module (beta) {/* #radar-module */}

Add **Precipitation radar (beta)** to see nearby precipitation in relation to the circuit's geographical outline. The map initially follows the next race from the selected F1 Sensor installation. When the next circuit changes, the map follows it. If the next circuit is unknown, no circuit is selected automatically.

This beta uses a community weather service. It does not guarantee ground-radar coverage at every circuit or predict the exact minute rain reaches the track. Check the image time and data-quality notice when interpreting the map.

Under **Module options**, set **Default map zoom** from 5 to 14; the default is 13. You can also hide the circuit selector with **Show circuit selector**, which is enabled by default. When the selector is visible, you can temporarily view another circuit from the season calendar. Hiding it returns the map to the next race. The zoom buttons adjust the current view, and the scale bar helps you judge the distance between the track and approaching rain.

Turn off **Show explanations** for a more compact map. This hides the general text below the map and the timeline explanation. Image times, playback controls, the colour scale, data-quality information, source credits and any current status or circuit-layout warning remain visible.

The timeline focuses on the 30 minutes before and after the latest available precipitation image. Use **Play**, **Pause** or the timeline to compare those images, and **Latest** to return to the newest recent image. Each image shows its time and whether it is recent data or a forecast; the map also shows the latest image's age and the available time step. LibreWXR currently supplies ten-minute steps. The card does not invent intermediate images or calculate a precise rain arrival time.

Use the colour scale to compare precipitation intensity. Its labelled swatches are reference colours; their dBZ values describe the provider's image intensity, not measured rainfall in mm/h. The same scale applies to all precipitation, including snow. Map smoothing and transparency can soften the colours you see. Expand **Image intensity · dBZ** for the explanation.

Circuit outlines come from [F1 Circuits](https://github.com/bacinger/f1-circuits/tree/8094e957b8d6aa8b9f4510c93968556cccd30e02), a community dataset. These geographical lines help locate the track but are not surveyed boundaries or a guarantee of the layout used for a particular race weekend. Madrid's mapped outline is shown dashed because it may differ from the current race layout. If no outline is available, the map keeps the calendar location marker and explains the missing outline.

LibreWXR combines ground radar, satellite precipitation estimates and weather models over an OpenStreetMap base map. Zooming closer enlarges the available weather data; it does not improve its resolution. Satellite estimates can cover several kilometres per data cell. See [LibreWXR's coverage documentation](https://github.com/JoshuaKimsey/LibreWXR/blob/c917725f5cabf62aaeb8e87978498f8be9719761/docs/coverage.md) for the source differences.

The data-quality information stays visible in compact mode. **Local coverage unverified** means the service does not identify the actual source and original observation time at the circuit. This applies even when the images load successfully, including at Baku, Shanghai, Melbourne, Lusail and Yas Marina. The displayed age is the image's age; it does not verify the age of local observations. A clear map does not confirm dry weather. Expand the quality notice for more detail.

**Current weather only:** The module shows the provider's current weather timeline. It does not reproduce the weather from a recorded F1 session or follow Live Delay. During replay or delayed viewing, select **Show current weather** to view it. This does not override Global No Spoiler or a frozen view. Changing the replay or delay context can require confirmation again.

Requests and playback stop when the module is hidden, leaves the visible area, is removed, or is blocked by the card's viewing controls. Returning to the module loads the map without automatically restarting the animation; select **Play** to resume. Pausing the animation keeps the visible map's periodic updates active.

If a map request fails or exceeds its 15-second timeout, the card clears the image and offers **Try again**. Use it after the connection is available again, then select **Play** if needed. The module does not repeatedly retry a failed request in the background. The public weather service is provided on a best-effort basis; precipitation accuracy and race-weekend reliability have not been validated.

Your browser fetches weather images directly from LibreWXR and base-map tiles from OpenStreetMap. No weather API key is required. The requests use the circuit area, not your device's location, and do not include your Home Assistant login or F1 TV credentials. The services receive your network address; OpenStreetMap also receives your Home Assistant site's origin as the browser referrer. Keep the visible source credits. See [LibreWXR's terms](https://librewxr.net/terms.html) and [OpenStreetMap's privacy policy](https://osmfoundation.org/wiki/Privacy_Policy) for the providers' policies.

For a compact map that always follows the next race:

```yaml
type: custom:f1-sensor-card
modules:
  - type: radar
    options:
      zoom: 13
      show_circuit_selector: false
      show_explanation: false
```

### Race Control module {/* #race-control-module */}

Add **Race Control** and choose a list or the latest message. **Module options** control text search, message categories, ordering and the number of messages. With driver focus, you can include or hide session-wide messages.

Use the [Race Control reference](/entities/race-control) to understand message fields. The card's automatic data channel and the [public automation event](/entities/events#race-control) have separate demand rules; displaying the module does not enable additional public automation events.

### Results module {/* #results-module */}

Add **Results**. Choose the latest race, race results, sprint results or starting grid as the content. Select a round where supported, choose the fields and sorting, and use a table or grid presentation.

[Race classification](/entities/last-race-results), [sprint classification](/entities/sprint-results) and the [current Starting Grid](/entities/starting-grid) are different sources. A provisional starting grid is not a final race result, and the grid's waiting or completed states do not mean the results archive is empty.

### Championship module {/* #standings-module */}

Add **Championship** and choose drivers or teams. Select position, points and wins, then adjust sorting, row count and driver/team focus.

Published [driver standings](/entities/driver-standings) and [constructor standings](/entities/constructor-standings) differ from optional prediction fields. [Championship prediction](/entities/championship-prediction-drivers) has its own source and live/replay requirements; a standings table does not guarantee that predicted positions or points are available.

### Lap history chart module {/* #lap-chart-module */}

Add **Lap history chart**. Choose lap time, change between laps or **Race Trace**, select drivers and a lap range, and use a chart, table or both. Existing lap-time and lap-change configurations keep their behavior.

The module uses the session's [observed driver timing](/entities/driver-positions). Use [Historical archive](/features/historical-results) for another year's published results or available historical lap data. Classification and lap coverage are separate.

**Race Trace** compares accumulated recorded lap times in an identified **Race** or **Sprint**, live or in replay. It requires no additional F1 TV access beyond the timing data already available to the card.

1. Select **Race Trace** as the measure.
2. Choose a fixed **Reference driver** and up to three comparison drivers. The reference counts toward the four-driver limit. Leaving the comparison selection empty shows only the reference.
3. Leave **Reset after lap** at `0` to use the earliest common completed lap with confirmed timing association, or choose an explicit lap. The card shows the actual anchor, including when recording starts late.
4. Choose **Chart**, **Table** or **Both**. Adjust **First lap** and **Last lap** to change the displayed interval.

Each comparison starts at zero **after** the anchor lap. The anchor's lap time is not included in the sum:

```text
Delta at lap n = sum of (driver lap time − reference lap time)
                for laps after the anchor through lap n
```

Positive values mean the driver has accumulated more recorded lap time than the reference since the anchor; negative values mean less. For example, with an anchor after lap 1:

| Lap | Reference | Comparison driver | Accumulated delta |
| --- | --- | --- | --- |
| 1 | 90.0 s | 91.0 s | 0.0 s |
| 2 | 90.0 s | 89.5 s | −0.5 s |
| 3 | 91.0 s | 92.0 s | +0.5 s |
| 4 | 90.0 s | 110.0 s | +20.5 s |

The automatic anchor stays fixed for the same session context, reference and driver selection. Receiving an older lap later does not move it. Changing the displayed interval does not reset the sum; use **Reset after lap** for that. Changing the reference or comparison drivers establishes a new comparison. Shared driver focus does not replace the reference.

A missing, invalid or uncertain lap breaks that driver's line and all following cumulative values. A missing reference lap affects every comparison. Filling the gap or receiving an accepted correction recalculates the following values. If the locked anchor becomes unavailable, the view waits for that anchor to return or for you to choose another one. It never silently restarts at zero.

Race Trace compares the same lap numbers, with a maximum of 500 laps. It does **not** measure the simultaneous gap between cars, distance to the leader or wall-clock race time. Crossings are not evidence of an overtake, and fewer recorded laps do not prove a retirement or lapping. Recorded pit and neutralised laps remain included; no red-flag pause is added or subtracted. An official lap-time deletion alone does not remove an otherwise available recorded duration.

[Live Delay and No Spoiler](/cards/shared-options) apply to the graph, table and event details. Older backends without the required [lap-history contract](/reference/card-data-api#lap-history-for-race-trace) show Race Trace as unsupported while existing lap-time charts remain available. A supported backend waits when session identity or confirmed lap data is still missing.

**Event markers** are optional and start disabled. Select **Pit stop**, **Safety Car**, **Virtual Safety Car** or **Red flag** to add observed events. In YAML, the `event_markers` option defaults to `[]` and accepts `pit`, `sc`, `vsc` and `red_flag`.

Pit markers use an explicit driver and lap. Global flag markers use the reference driver's last confirmed completed lap at the event observation, labelled **after observed reference lap**. This does not locate the event at an exact instant or mean that it affected the whole lap. Events without a safe anchor remain in the timeline rather than being assigned a guessed lap.

Start, ending announcement and observed end are separate points. **Ending announced** does not mean the track is clear. Missing starts or ends are not filled in, and no shaded interval or invented endpoint is drawn. Markers appear in a separate event strip, including when that lap's cumulative delta is missing. Use **Inspect lap** with the keyboard to read details; the table includes the same events. Markers do not change delta values or seek the replay.

Marker history is limited by the shared timeline's 500 retained events, including completed laps for every driver. Earlier pit stops and flags can therefore be missing by the end of a race even when Race Trace still has the full recorded lap history. The markers are not a complete race-event archive.

The base graph remains available when marker data is unsupported or waiting. In particular, events wait if analysis has advanced beyond the timing observation used by the graph. During an interruption, or after the final timing update, they may keep waiting until another timing observation arrives. Older backends with the lap-history contract can therefore show the graph even when they cannot supply markers.

Enabling markers uses the card's shared analysis subscription and the existing F1 connection. Pit markers depend on the available pit-stop feed, which retains its existing live authentication requirement; selecting the option does not unlock that feed.

### Session timeline event focus

In **Session timeline**, enable **Enable event focus** to inspect an event. When the event has a verified timestamp and session context, **Inspect event** shows its available details. If a Race Trace chart in the same card contains the event's confirmed lap, the chart also inspects that lap; its reference driver and anchor do not change.

To share a selection between cards, put them in the same card control group and enable **Share event focus**. Other groups, dashboards, views and connections remain independent. The selection does not change integration sensors or start replay navigation.

Event focus waits when the source, session, delay or No Spoiler state cannot be verified. A Race Control or pit message without a verified event time is not selectable. An observed track-status marker can instead use its verified source frame without inventing an event timestamp. In replay, event focus is available only for a verified track-status frame; batched messages and replay navigation remain unavailable until an individual message can be mapped to a verified position in the loaded recording. The timeline itself remains available under its existing visibility rules.

### Season progression module {/* #progression-module */}

Add **Season progression** and choose drivers or teams. Compare cumulative points, points per round or wins; narrow the round range and selected competitors, then choose a chart, table or both.

Use the [driver](/entities/driver-points-progression) and [constructor progression](/entities/constructor-points-progression) references for the underlying series. [Legend selection](/cards/shared-options#module-specific-presentation) can temporarily hide or restore a series without changing the saved card configuration.

### FIA documents module {/* #documents-module */}

Add **FIA documents** and choose a list or the latest document. Search titles, select ordering and row count, and choose whether document links open in a new tab. Optional document type, count and race-context fields help identify what is being shown.

The [FIA Documents reference](/entities/fia-decision-documents) explains the rolling document list, current-weekend context and source limitations. Open the published document for its official contents.

### Tyres module {/* #tyres-module */}

Add **Tyres** and choose current tyres or compound statistics. The current view follows drivers and their compounds or stint age; statistics compare recorded best runs, usage and sets. Compound filters, sorting and row limits control what you see.

[Current Tyres](/entities/current-tyres) and [Tyre Statistics](/entities/tyre-statistics) describe these different datasets. For pace estimates and clean-lap comparisons, use [Strategy analysis](/features/weekend-analysis#understand-strategy-estimates).

### Incidents module {/* #incidents-module */}

Add **Incidents** and choose investigations, track-limit events or a track-limit summary. Filter statuses or text and choose list or table presentation; driver/team focus can narrow the records.

This module uses [steward investigations and penalties](/entities/investigations) and [track-limit violations](/entities/track-limits). The separate [Incident Detection feature](/features/incident-detection) exposes likely stopped-car and on-track incident candidates through its own entities and events; the module name does not make these the same dataset.

</NativeDetails>

## Continue from here

<span id="shared-options" />
<span id="migrating-from-the-old-standalone-card" />
<span id="related" />
<span id="f1-weekend-hub-card" />
<span id="f1-live-session-card" />
<span id="f1-next-race-card" />
<span id="f1-race-weather-card" />
<span id="f1-season-calendar-card" />
<span id="f1-race-control-card" />
<span id="f1-fia-documents-card" />
<span id="f1-qualifying-timing-card" />
<span id="f1-practice-timing-card" />
<span id="f1-race-lap-card" />
<span id="f1-starting-grid-card" />
<span id="f1-results-card" />
<span id="f1-lap-position-progression-card" />
<span id="f1-tyre-statistics-card" />
<span id="f1-pit-stop-overview-card" />
<span id="f1-driver-lap-times-card" />
<span id="f1-investigations-card" />
<span id="f1-track-limits-card" />
<span id="f1-championship-prediction-drivers-card" />
<span id="f1-championship-prediction-teams-card" />
<span id="f1-season-progression-card" />
<span id="f1-replay-control-card" />
<span id="f1-track-map-card" />

- [Build and configure the card](/cards/modular)
- [Understand shared configuration](/cards/shared-options)
- [Move from a deprecated card](/cards/modular-migration)
- [Improve readability and keyboard access](/cards/modular-accessibility)
- [Fix card loading problems](/cards/installation#card-loading-checks)
