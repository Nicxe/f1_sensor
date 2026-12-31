---
id: track-status
title: "Track Status"
description: "Use track flags and Safety Car states to control your lights or trigger an automation."
keywords: ["sensor.f1_track_status", "track flags yellow flag lights safety car"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Use the current track flag to [control a light](/blueprints/track-status-light) or trigger your own automation.

<EntityMeta id="track-status" />

<span id="state-and-attributes"></span>

## State

| Value | Meaning |
| --- | --- |
| `CLEAR` | Track clear in the reporting session |
| `YELLOW` | Yellow flag |
| `VSC` | Virtual Safety Car |
| `SC` | Safety Car |
| `RED` | Red flag |

A scheduled break gives `unknown`. Do not treat a missing value as `CLEAR`. Replay can reproduce the same flag changes and trigger automations again.

**Example**
```text
CLEAR
```

## Attributes

| Attribute | Type | Description |
| --- | --- | --- |
| (none) |  | No extra attributes |

## Related references

<span id="next-steps"></span>

<RelatedReferences id="track-status" />
