---
id: track-time
title: "Lokal tid på banan"
description: "Visa lokal tid på banan för nästa Grand Prix."
keywords: ["sensor.f1_track_time"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Visa lokal tid på banan för nästa Grand Prix.

<EntityMeta id="track-time" />

<span id="state-and-attributes"></span>

## Tillstånd {/* #state */}

- Sträng: lokal tid på banan i formatet `HH:MM`, eller `unknown`.

**Exempel**
```text
14:05
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `timezone` | sträng | Banans tidszon (IANA, så långt det går att fastställa) |
| `utc_offset` | sträng | Banans UTC-avvikelse i formatet `+HHMM` |
| `offset_from_home` | sträng | Skillnaden mellan banans tid och Home Assistants tid, så långt den går att fastställa |
| `circuit_name` | sträng | Bannamn |
| `circuit_locality` | sträng | Stad/område |
| `circuit_country` | sträng | Land |

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="track-time" />
