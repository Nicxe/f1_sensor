---
id: session-time-elapsed
title: "Session Time Elapsed"
description: "Show the time that has passed on the session clock."
keywords: ["sensor.f1_session_time_elapsed"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Show the time that has passed on the session clock.

<EntityMeta id="session-time-elapsed" />

<span id="state-and-attributes"></span>

:::warning[Session clock]
During red flags, suspensions and qualifying breaks, check the clock phase and running status before relying on the displayed time.
:::

How much of the scheduled session time has passed, based on the F1 ExtrapolatedClock feed. The value follows the available session clock and its running flag. A Safety Car alone does not imply that this clock pauses; check `clock_running` and `clock_phase`.

## State

- Elapsed time in `H:MM:SS` format (for example, `0:23:45`). A scheduled break shows `unknown`.

**Example**
```text
0:23:45
```

## Attributes

| Attribute | Type | Description |
| --- | --- | --- |
| `session_type` | string | Session type (e.g., "Practice", "Qualifying", "Race") |
| `session_name` | string | Session name (e.g., "Practice 1", "Race") |
| `session_part` | number | Session part, for example the qualifying segment (Q1/Q2/Q3) |
| `session_status` | string | Current session status from the feed |
| `clock_phase` | string | Clock state: `idle`, `running`, `paused`, `overtime`, or `finished` |
| `clock_running` | boolean | Whether the clock is actively counting |
| `source_quality` | string | Data source reliability (see below) |
| `session_start_utc` | string | ISO‑8601 timestamp of the session start |
| `reference_utc` | string | ISO‑8601 timestamp used as the clock reference point |
| `last_server_utc` | string | ISO‑8601 timestamp of the last server heartbeat |
| `value_seconds` | number | Elapsed time in whole seconds |
| `formatted_hms` | string | Elapsed time formatted as `H:MM:SS` |
| `clock_total_s` | number | Total scheduled session duration in seconds, when known |
| `clock_remaining_s` | number | Remaining time in seconds, when known |

### Source quality

| Value | Description |
| --- | --- |
| `official` | Clock data from ExtrapolatedClock with server heartbeat confirmation |
| `official_no_heartbeat` | Clock data from ExtrapolatedClock, but no heartbeat received yet |
| `sessiondata_fallback` | Elapsed time estimated from session schedule data, not from the live clock feed |
| `unavailable` | No usable timing data available |

## Related references

<span id="next-steps"></span>

<RelatedReferences id="session-time-elapsed" />
