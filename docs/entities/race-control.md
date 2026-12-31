---
id: race-control
title: "Race Control"
description: "Read the latest official message about flags, incidents or session changes."
keywords: ["sensor.f1_race_control", "flag messages"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Read the latest official message about flags, incidents or session changes.

<EntityMeta id="race-control" />

<span id="state-and-attributes"></span>

For every published message, including repeated text, use the [Race Control event](/entities/events#race-control). To discard saved messages, use [Clear the Race Control log](/reference/actions#clear-the-race-control-log).

[Session Rain Risk](/entities/session-rain-risk) extracts the percentage from session-specific rain-risk messages. Use that value when you want the assessment to remain available after the next unrelated Race Control message arrives.

## State

- The latest Race Control message text (max 255 characters), or `unknown` when none are available.

**Example**
```text
YELLOW FLAG IN TURN 4
```

## Attributes

| Attribute | Type | Description |
| --- | --- | --- |
| `utc` | string | ISO‑8601 timestamp when the message was issued |
| `received_at` | string | ISO‑8601 timestamp when Home Assistant received it |
| `category` | string | Type of message (e.g., "Flag", "SafetyCar", "Other") |
| `flag` | string | Flag type when applicable (e.g., "YELLOW", "GREEN", "RED") |
| `scope` | string | Scope of the message (e.g., "Track", "Sector") |
| `sector` | string | Track sector affected, if applicable |
| `car_number` | string | Car number involved, if applicable |
| `message` | string | Full message text |
| `event_id` | string | Composite ID for deduplication |
| `sequence` | number | Message counter |
| `history` | list | Rolling list of recent messages (up to 5), each with `event_id`, `utc`, `category`, `flag`, and `message` |
| `raw_message` | object | Full source message details |

## Related references

<span id="next-steps"></span>

<RelatedReferences id="race-control" />
