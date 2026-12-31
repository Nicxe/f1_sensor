---
id: season-calendar
title: "Season Calendar"
description: "Show sessions with published start times in the Home Assistant calendar."
keywords: ["calendar.f1_season_calendar"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Show sessions with published start times in the Home Assistant calendar.

<EntityMeta id="season-calendar" />

<span id="state-and-attributes"></span>

The calendar appears in the Home Assistant calendar panel and shows each session as a separate event: Practice 1, Practice 2, Practice 3, Qualifying, Sprint Qualifying, Sprint, and Race. The sessions shown depend on the weekend format.

Sessions appear once their start time is published. If only a date is known, the integration creates neither a midnight event nor an all-day event in this calendar. You can still see the date in the card's schedule with **Start time not published**. This keeps calendar automations from starting at an invented time. An explicitly published midnight is supported.

When a time is published or rescheduled, the normal calendar refresh updates the event with the same session identity. The specific provisional 2027 opener shown by [Next Race](/entities/next-race) does not add a provisional event to this calendar.

## State

- `on` when a session is currently in progress; otherwise `off`.

## Attributes

Each calendar event provides these fields.

| Field | Description |
| --- | --- |
| summary | Session name, e.g. "Monaco Grand Prix - Qualifying" |
| description | Round context, e.g. "Round 7 of the 2025 Formula 1 Season" |
| location | Circuit name, city, and country |
| start | Session start time (UTC) |
| end | Estimated session end time (UTC) |

**Estimated session durations**

| Session | Duration |
| --- | --- |
| Practice 1 | 60 min |
| Practice 2 | 60 min |
| Practice 3 | 60 min |
| Qualifying | 60 min |
| Sprint Qualifying | 45 min |
| Sprint | 35 min |
| Race | 120 min |
:::info
Session end times are estimated based on standard session lengths. Actual sessions may run shorter or longer due to red flags or delays.
:::

**Automation example**

In the automation editor, switch to YAML and use this example to send a reminder 30 minutes before each session.

```yaml
alias: F1 - Session Starting Soon
description: "Show sessions with published start times in the Home Assistant calendar."
trigger:
  - platform: calendar
    event: start
    entity_id: calendar.f1_season_calendar
    offset: "-00:30:00"
action:
  - action: persistent_notification.create
    data:
      title: "F1 Session Starting Soon"
      message: "{{ trigger.calendar_event.summary }} starts in 30 minutes"
mode: single
```
:::tip
The calendar entity complements `sensor.f1_current_season`. Use the sensor when you need race data in templates and attributes. Use the calendar when you want a visual schedule or calendar-based automations.
:::

## Related references

<span id="next-steps"></span>

<RelatedReferences id="season-calendar" />
