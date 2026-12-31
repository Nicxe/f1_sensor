---
id: session-status
title: "Session Status"
description: "Trigger an automation when a session starts, pauses or ends."
keywords: ["sensor.f1_session_status", "lights out session started"]
---

import {EntityMeta, RelatedReferences, FlowSteps} from '@site/src/components/Docs';

Trigger an automation when a session starts, pauses or ends.

<EntityMeta id="session-status" />

<span id="state-and-attributes"></span>

The `pre` phase usually begins 15–60 minutes before the session. For races, `live` starts at lights out, after the formation lap.

## State

The possible values are `pre`, `live`, `suspended`, `break`, `finished`, `finalised`, `ended`.

**Example**
```text
live
```

### Typical session flow

This is an overview, not an exhaustive state machine. Qualifying and Sprint Qualifying can also use `break` between segments.

<FlowSteps label="Typical session phases" steps={[
  {title: 'Before the session', description: 'The pre phase precedes the official start.'},
  {title: 'Running and interruptions', description: 'Live running can be suspended and resumed, or break between qualifying segments.'},
  {title: 'After the finish', description: 'Finished, finalised and ended describe the closing phases.'},
]} />

**Typical transitions**
`pre → live → suspended ↔ live → finished → finalised → ended`
After finalised or ended, logic resets and next session begins at **pre**.

## Attributes

| Attribute | Type | Description |
| --- | --- | --- |
| `meeting_name` | string | Meeting name (e.g., "Monaco Grand Prix") |
| `meeting_location` | string | Meeting location (e.g., "Monte Carlo") |
| `meeting_country` | string | Meeting country (e.g., "Monaco") |
| `circuit_short_name` | string | Circuit short name (e.g., "Monaco") |
| `gmt_offset` | string | Event GMT offset |
| `start` | string | Session start ISO‑8601 |
| `end` | string | Session end ISO‑8601 |
| `track_grip` | string or null | The most recent official grip declaration for this session, `low` or `normal`. The attribute has no value until Race Control declares a condition. |

## Related references

<span id="next-steps"></span>

<RelatedReferences id="session-status" />
