---
id: race-lap
title: "Race Lap"
description: "Show the current lap and race distance on a dashboard."
keywords: ["sensor.f1_race_lap_count"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Show the current lap and race distance on a dashboard.

<EntityMeta id="race-lap" />

<span id="state-and-attributes"></span>

## State

  - Integer: current lap, or `unknown` if none available or stale cleared.

**Example**
```text
23
```

## Attributes

| Attribute | Type | Description |
| --- | --- | --- |
| `total_laps` | number | Total laps when known; preserved across updates |
:::info[Info]
This sensor is active only during sprint and race sessions.
:::

## Related references

<span id="next-steps"></span>

<RelatedReferences id="race-lap" />
