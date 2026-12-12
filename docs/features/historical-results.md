---
id: historical-results
title: Browse historical results
description: Use the Historical archive module to review past classifications and lap charts without starting Replay Mode.
---

Add the **Historical archive** module to the [F1 Sensor card](/cards/cards-overview) to browse published classifications, lap times and lap-position history from previous seasons. Archive requests are separate from Replay Mode.

## Before you start

Update F1 Sensor and reload the dashboard. You need a working F1 Sensor installation and access to the historical results provider. F1TV Auth and an active live session are not required.

## Add the archive module

1. Edit an **F1 Sensor** card or add a new one with **Build your own**.
2. Select **Add module > Historical archive**.
3. Under **Module options**, choose the year and archive view.
4. Save the card.
5. In the saved card, choose a Grand Prix and an available session.

| Archive view | What it shows |
| --- | --- |
| **Classification** | Published race, sprint, qualifying, practice and sprint qualifying results |
| **Lap time** | Recorded lap-time history for selected drivers |
| **Lap position** | Recorded position by lap for selected drivers |

Race and Sprint classifications can include grid, laps, finish status and points. Qualifying can include position and Q1-Q3 times. Some sessions or older seasons have incomplete information; an empty field does not mean that the value was zero.

For a Grand Prix, add **Best lap** under the module's custom columns to show each driver's published personal best. **Race fastest lap** marks the entry Jolpica ranks first. Open the driver's row details to see the published best-lap number. Each field can be missing independently, including in older results.

Best-lap information comes from the same classification request. Adding the column uses the archive's existing cache and shared requests.

Archive data is requested on demand. Choosing an event does not load every season in the background or start a replay.

Automatic selection uses published start times. When a session has only a date, it becomes eligible after that day has passed in the circuit timezone, or in every timezone if the circuit timezone is unknown. If two sessions cannot be ordered reliably, choose one in the session selector. You can also select an untimed session manually; a passed date does not guarantee that its classification has been published.

If the session selector is hidden and automatic selection cannot determine the session, **Choose a recorded session** opens it temporarily. This does not change your saved card settings. Explicitly cancelled sessions are excluded from automatic selection, but you can still select them manually to inspect any available records.

Published classifications can be corrected later. Refreshing the archive can retrieve those corrections; an empty response is not proof of a final result.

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
| **Historical archive** | Retrieves a published classification or lap series. Other modules keep their configured source. |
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
