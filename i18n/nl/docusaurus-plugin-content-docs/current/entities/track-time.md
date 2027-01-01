---
id: track-time
title: "Track Time"
description: "Toon de lokale tijd op het circuit van de volgende Grand Prix."
keywords: ["sensor.f1_track_time"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Toon de lokale tijd op het circuit van de volgende Grand Prix.

<EntityMeta id="track-time" />

<span id="state-and-attributes"></span>

## Status {/* #state */}

- String: lokale tijd op het circuit, opgemaakt als `HH:MM`, of `unknown`.

**Voorbeeld**
```text
14:05
```

## Kenmerken {/* #attributes */}

| Kenmerk | Type | Beschrijving |
| --- | --- | --- |
| `timezone` | string | Tijdzone van het circuit (IANA, beste poging) |
| `utc_offset` | string | UTC-offset op het circuit, opgemaakt als `+HHMM` |
| `offset_from_home` | string | Verschil tussen de tijd op het circuit en de tijd van Home Assistant (beste poging) |
| `circuit_name` | string | Circuitnaam |
| `circuit_locality` | string | Stad/regio |
| `circuit_country` | string | Land |

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="track-time" />
