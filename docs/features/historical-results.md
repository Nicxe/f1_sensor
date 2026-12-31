---
id: historical-results
title: Browse historical results
sidebar_label: Historical archive
description: Use the Historical archive module to review past classifications and lap charts without starting Replay Mode.
---

import {Figure} from '@site/src/components/Docs';

Add the **Historical archive** module to the [F1 Sensor card](/cards/cards-overview) to browse published classifications, lap times and lap-position history from previous seasons. Archive requests are separate from Replay Mode.

## Before you start

Update F1 Sensor and reload the dashboard. You need a working F1 Sensor installation and access to the historical results provider. F1TV Auth and an active live session are not required.

## Add the archive module

1. Edit an **F1 Sensor** card or add a new one with **Build your own**.
2. Select **Add module > Historical archive**.
3. Under **Module options**, choose the year and archive view.
4. Save the card.
5. For classifications and lap charts, choose a Grand Prix and an available session. For pit stop statistics, choose a season.

<details>
<summary>Show the 2025 Australian Grand Prix results</summary>

<Figure src="/img/cards/examples/archive-classification.png" width={780} height={577} alt="Historical archive with 2025, Australian Grand Prix and Race selected above the first five classified drivers." caption="Use the three selectors to change the year, Grand Prix or session. Show all expands the classification without starting a replay." />

</details>

| Archive view | What it shows |
| --- | --- |
| **Classification** | Published race, sprint, qualifying, practice and sprint qualifying results |
| **Lap time** | Recorded lap-time history for selected drivers |
| **Lap position** | Recorded position by lap for selected drivers |
| **Pit stops by team** | Stationary times for each team across the selected season |

Race and Sprint classifications can include grid, laps, finish status and points. Qualifying can include position and Q1-Q3 times. Some sessions or older seasons have incomplete information; an empty field does not mean that the value was zero.

For a Grand Prix, add **Best lap** under the module's custom columns to show each driver's published personal best. **Race fastest lap** marks the entry Jolpica ranks first. Open the driver's row details to see the published best-lap number. Each field can be missing independently, including in older results.

Best-lap information comes from the same classification request. Adding the column uses the archive's existing cache and shared requests.

Archive data is requested on demand. Choosing an event does not load every season in the background or start a replay.

Automatic selection uses published start times. When a session has only a date, it becomes eligible after that day has passed in the circuit timezone, or in every timezone if the circuit timezone is unknown. If two sessions cannot be ordered reliably, choose one in the session selector. You can also select an untimed session manually; a passed date does not guarantee that its classification has been published.

If the session selector is hidden and automatic selection cannot determine the session, **Choose a recorded session** opens it temporarily. This does not change your saved card settings. Explicitly cancelled sessions are excluded from automatic selection, but you can still select them manually to inspect any available records.

Published classifications can be corrected later. Refreshing the archive can retrieve those corrections; an empty response is not proof of a final result.

### Pit stops by team

Select **Pit stops by team** under **Archive view** to compare how long cars stood still during service. Each team's median includes every published timed stop for that team, including stops worth zero award points. The fastest stop is the shortest individual time. Driving through the pit lane is excluded.

Check the stop count and number of Grands Prix represented beside each team. A missing time does not count as zero. Expand **Stops by duration** to compare the counts and percentages below three seconds and at least five seconds.

This view requests the selected season from [DHL InMotion](https://inmotion.dhl/en/formula-1/fastest-pit-stop-award/overview) on demand, starting with the 2018 archive. The first request can take a while because Home Assistant reads one table per race. Cards share the local cache across dashboard visits and restarts. The archive and both comparisons can show published times from the scheduled race day in UTC. They skip future dates.

Each season request has a one-minute limit, including time spent waiting for other seasons. If the limit is reached, the card shows the available results. Visible cards automatically resume from the shared cache. They check a newly empty race table again after 15 minutes during race week. A hidden tab resumes when you return. You can also use **Check for updated results** or **Retry archive**. Resume a frozen card before checking for updates.

The card counts races awaiting publication separately from failed requests, even when no times are available. The duration groups use the published times. A median can include half a millisecond when two middle times are averaged.

The card keeps the last verified results and marks them as saved if the table skips a position, omits a leaderboard time or gives conflicting times for the same driver on one lap. If an otherwise valid table has fewer stops, the integration waits for a matching response on a later check before accepting the change.

Archived races and races with published times stay in the comparison. If a past race without results disappears from the current calendar, a second matching check must confirm the change. Future races can be rescheduled or removed immediately.

After a rate limit, a network failure or three consecutive invalid race tables, Home Assistant pauses requests for at least 15 minutes. The count spans seasons and resets after a valid race table or a pause for three invalid tables. Repeated failures for the same race double its wait up to six hours so other races can refresh. If a race date differs from the start of the weekend, a change to another plausible stop date needs two matching responses. A longer wait requested by the provider also applies after a restart. Unloading the last F1 Sensor entry cancels active requests. Removing it also clears the shared pit stop cache.

```yaml
type: custom:f1-sensor-card
version: 3
modules:
  - type: archive
    options:
      content: pit_stop_statistics
      year: 2026
```

Stationary times come from DHL InMotion. Copyright © DHL International GmbH. All Rights Reserved. See [DHL's terms of use](https://inmotion.dhl/en/terms-of-use).

### Practice and sprint qualifying

In **Classification**, choose **Practice 1**, **Practice 2**, **Practice 3** or **Sprint qualifying**. You can also pin the module to one of these sessions. Practice shows the published position, driver, team, best lap and laps completed. Sprint qualifying shows position, driver, team and published SQ1–SQ3 times. A result row can have empty timing fields.

The archive needs a published start time and the circuit's timezone to check these sessions. It first checks a selected session from the day after its scheduled date at the circuit. Jolpica's publication timing and historical coverage vary. If a check fails after the archive previously retrieved a table, the card can show the saved results with their retrieval time. Use **Check for updated results** when the card shows that another check is available. See [Jolpica's experimental results API](https://github.com/jolpica/jolpica-f1/discussions/319) and the [Jolpica data terms](https://github.com/jolpica/jolpica-f1/blob/main/TERMS.md).

## Open the archive first

Use the visual editor for normal setup. This YAML creates a card containing only the Historical archive module and starts with 2024 selected:

```yaml
type: custom:f1-sensor-card
version: 3
title: Historical results
modules:
  - type: archive
    id: archive-1
    options:
      year: 2024
      content: classification
      show_session_selector: true
```

With several F1 Sensor installations, select the intended installation in the editor. An integration entry ID is different from a sensor entity ID.

## Archive or Replay?

| Choose | What happens |
| --- | --- |
| **Historical archive** | Retrieves a classification, lap series or season pit stop comparison. Other modules keep their configured source. |
| **Replay > Load** | Loads archived timing for playback through supported F1 entities, modules and automations. |
| **Replay telemetry** | Compares selected laps from the replay already loaded in the integration. |

To analyse the timing of an archived session, load that session in [Replay Mode](/features/replay-mode) and use the [analysis modules](/features/weekend-analysis). Merely selecting it in Historical archive does not start playback.

For a saved session identity, see [following or pinning a session](/cards/shared-options#follow-or-pin-a-session). A pin keeps context; it does not start playback.

## When data is missing

- **No events or sessions:** check the year and try another published session. Historical availability varies by season and session type.
- **An error with Try again:** retry after checking connectivity. Reinstalling the card cannot make an unavailable provider respond.
- **Classification without lap history:** classifications, lap progression and telemetry have separate coverage.
- **Hidden results:** check [No Spoiler Mode](/features/no-spoiler-mode) and reveal the data only when you are ready.
- **Module unavailable:** confirm that the correct F1 Sensor installation is selected and use the [card loading checks](/cards/installation#card-loading-checks).

If you still use a deprecated Results, Session Archive or Lap Position Progression card, follow [Move to the F1 Sensor card](/cards/modular-migration).
