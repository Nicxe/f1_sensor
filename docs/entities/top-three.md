---
id: top-three
title: "Top Three"
description: "Follow the drivers in first, second and third place with three separate sensors."
keywords: ["sensor.f1_top_three_p1", "sensor.f1_top_three_p2", "sensor.f1_top_three_p3"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Follow the drivers in first, second and third place with three separate sensors.

<EntityMeta id="top-three" />

<span id="state-and-attributes"></span>

Three dedicated sensors for the current P1, P2, and P3 positions: `sensor.f1_top_three_p1`, `sensor.f1_top_three_p2`, and `sensor.f1_top_three_p3`.

## State

- Driver TLA code (e.g., "VER", "HAM", "NOR"), or `unknown` when data is withheld or unavailable.

**Example**
```text
VER
```

## Attributes

| Attribute | Type | Description |
| --- | --- | --- |
| `withheld` | boolean | Whether the position is currently withheld by broadcast rules |
| `position` | number | Position in the standings (1, 2, or 3) |
| `racing_number` | string | Car number |
| `tla` | string | Three-letter abbreviation (driver code) |
| `broadcast_name` | string | Name as shown on broadcast |
| `full_name` | string | Driver's full name |
| `first_name` | string | Driver's first name |
| `last_name` | string | Driver's last name |
| `team` | string | Team name |
| `team_color` | string | Team color as hex code (e.g., "#3671C6") |
| `team_color_rgb` | list | Team color as RGB values (e.g., `[54, 113, 198]`) |
| `lap_time` | string | Current lap time when available |
| `overall_fastest` | boolean | Whether this is the overall fastest lap |
| `personal_fastest` | boolean | Whether this is the driver's personal best |
| `last_update_ts` | string | ISO‑8601 timestamp of the last update |
:::info[INFO]
Available during qualifying, sprint, and race sessions. When the broadcast withholds position data (common at session start), the `withheld` attribute will be `true` and the state will be `unknown`.
:::

## Related references

<span id="next-steps"></span>

<RelatedReferences id="top-three" />
