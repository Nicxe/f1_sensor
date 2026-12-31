---
id: marshal-flags
title: Replay marshal flags
description: Follow local yellow flags by marshal sector during a supported replay.
keywords: [sensor.f1_marshal_flags, double yellow, marshal sector, WLED]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Use local yellow flags to light individual sections of a circuit display during a replay. For live track status, use [Track Status](/entities/track-status).

<EntityMeta id="marshal-flags" />

Enable **Replay marshal flags** on the F1 Sensor system device **before loading a session**. The sensor is disabled by default. Enabling it can reload the integration and stop an existing replay. Its default entity ID is `sensor.f1_marshal_flags`.

The sensor covers [all weekends with map highlights](/features/track-map#yellow-flags-in-replay). It also reports sector numbers for Jeddah in 2025 and Shanghai, Suzuka, Miami, Monaco, the Hungaroring, Madrid and Yas Marina in 2026. It works without a map card or car positions. It receives no live flags.

## State

- `active` means at least one local yellow or double yellow is reported.
- `clear` means no local yellow flags are active. Other track restrictions can still apply.
- `unknown` means the current flags cannot be verified. This includes seeking, stopped playback and unsupported sessions.

**Example**

During São Paulo practice, two sectors can be active at the same time.

```yaml
state: active
attributes:
  source: replay
  season: 2026
  circuit_key: "14"
  session_key: "11405"
  binding: "2026/14/11405"
  sectors:
    "12": YELLOW
    "13": DOUBLE YELLOW
```

## Attributes

| Attribute | Type | Description |
| --- | --- | --- |
| `source` | string | Always `replay` in this pilot |
| `season` | number | Selected year |
| `circuit_key` | string | Circuit identifier |
| `session_key` | string | Recorded session identifier |
| `binding` | string | Year, circuit and session separated by slashes |
| `sectors` | object | Complete set of active marshal sector numbers and flags |

When no session is bound, the year and identifiers are null and the sector set is empty. A pause keeps the last verified observation.

## Example for two WLED segments

Choose the sectors and segments to match your strip. For the São Paulo example above, a mapping in your automation could look like this.

```yaml
binding: "2026/14/11405"
sector_to_segment:
  "12": 7
  "13": 3
```

This example shows the mapping only. F1 Sensor supplies the signal and your automation controls the lights.

1. Read the sensor when the automation starts or reloads. A warning may already be active.
2. Use a state trigger without a `from` or `to` filter. This catches changes to `sectors` while the state stays `active`.
3. Check that `binding` matches the selected recording. Read the latest complete sector set before each update. Here, segment 7 shows yellow and segment 3 shows double yellow. When sector 13 clears, turn off the effect on segment 3 and keep segment 7 yellow.
4. Remove the effect from both mapped segments on `clear`, `unknown`, loss of the sensor or a binding mismatch. Leave unrelated segments alone.

A slow light may miss short changes. After an interruption, apply the current set again. If the archived flag data differs from the reviewed recording, the sensor stays `unknown` and the rest of the replay can continue.

## Related references

<RelatedReferences id="marshal-flags" />
