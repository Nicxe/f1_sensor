---
id: race-lap
title: "Tävlingsvarv"
description: "Visa aktuellt varv och tävlingsdistans på en dashboard."
keywords: ["sensor.f1_race_lap_count"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Visa aktuellt varv och tävlingsdistans på en dashboard.

<EntityMeta id="race-lap" />

<span id="state-and-attributes"></span>

## Tillstånd {/* #state */}

  - Heltal: aktuellt varv, eller `unknown` om inget värde finns eller ett inaktuellt värde har rensats.

**Exempel**
```text
23
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `total_laps` | tal | Totalt antal varv när det är känt; bevaras mellan uppdateringar |
:::info[Info]
Den här sensorn är bara aktiv under sprint- och racesessioner.
:::

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="race-lap" />
