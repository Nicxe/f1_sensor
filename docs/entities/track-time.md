---
id: track-time
title: "Track Time"
description: "Show the local time at the next Grand Prix circuit."
keywords: ["sensor.f1_track_time"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Show the local time at the next Grand Prix circuit.

<EntityMeta id="track-time" />

<span id="state-and-attributes"></span>

## State

- String: local time at the circuit, formatted as `HH:MM`, or `unknown`.

**Example**
```text
14:05
```

## Attributes

| Attribute | Type | Description |
| --- | --- | --- |
| `timezone` | string | Circuit timezone (IANA, best effort) |
| `utc_offset` | string | UTC offset at the circuit, formatted as `+HHMM` |
| `offset_from_home` | string | Difference between circuit time and Home Assistant time (best effort) |
| `circuit_name` | string | Circuit name |
| `circuit_locality` | string | City/area |
| `circuit_country` | string | Country |

## Related references

<span id="next-steps"></span>

<RelatedReferences id="track-time" />
