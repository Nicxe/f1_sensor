---
id: race-lap
title: "Ronde in de race"
description: "Toon de huidige ronde en raceafstand op een dashboard."
keywords: ["sensor.f1_race_lap_count"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Toon de huidige ronde en raceafstand op een dashboard.

<EntityMeta id="race-lap" />

<span id="state-and-attributes"></span>

## Status {/* #state */}

  - Geheel getal: huidige ronde, of `unknown` als er geen beschikbaar is of als verouderde gegevens zijn gewist.

**Voorbeeld**
```text
23
```

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `total_laps` | number | Totaal aantal ronden wanneer bekend; behouden tussen updates |
:::info[Info]
Deze sensor is alleen actief tijdens sprint- en racesessies.
:::

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="race-lap" />
