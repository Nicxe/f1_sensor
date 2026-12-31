---
id: on-track-incident
title: "Incident på banan"
description: "Kontrollera om tidtagningsdata tyder på en troligen stillastående bil eller incident med bekräftat underlag."
keywords: ["binary_sensor.f1_on_track_incident"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Kontrollera om tidtagningsdata tyder på en troligen stillastående bil eller incident med bekräftat underlag.

<EntityMeta id="on-track-incident" />

<span id="state-and-attributes"></span>

På när F1 Sensor har bekräftat underlag för en troligen stillastående bil eller incident på banan under den aktiva sessionen.

:::warning[Ingen kraschdetektering]
Entiteten upptäcker troligen stillastående bilar och incidenter på banan utifrån livetiming, banstatus och sammanhang från Race Control. Den bevisar inte att en krasch har inträffat och kan även representera ett tekniskt fel, en snurrning, ett stopp vid rödflagg eller en annan neutral situation på banan.
:::

## Tillstånd {/* #state */}

- `on` när minst en bekräftad incident är aktiv.
- `off` när ingen bekräftad incident är aktiv.
- `unknown` under ett bekräftat schemalagt uppehåll.
- `unavailable` när den förväntade datakällan inte kan nås.

**Exempel**
```text
on
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `active_count` | tal | Antal bekräftade aktiva incidenter |
| `highest_confidence` | sträng | Högsta aktiva säkerhetsnivå: `medium` eller `high` |
| `latest_incident_id` | sträng | Stabil identifierare för den senaste incidentuppdateringen |
| `latest_driver_number` | sträng | Bilnummer för den senaste incidentuppdateringen |
| `latest_driver_tla` | sträng | Förarförkortning för den senaste incidentuppdateringen |
| `latest_reason` | sträng | Neutral orsakskod för den senaste uppdateringen |
| `latest_phase` | sträng | Senaste fas: `candidate`, `confirmed`, `updated` eller `cleared` |
| `session_type` | sträng | Sessionstyp med gemener, som `race`, `sprint`, `qualifying` eller `practice` |
| `session_name` | sträng | Läsbart sessionsnamn |
| `data_quality` | sträng | Datakällans kvalitet, som `live`, `replay`, `stale` eller `bootstrap` |

Entitetens attribut hålls avsiktligt små och stabila. Använd [händelsen `f1_sensor_incident`](/entities/events#on-track-incident) för detaljerade automationsutlösare och aviseringstext.

Se [Incidentdetektering](/features/incident-detection) för fullständigt beteende, säkerhetsnivåer och aviseringsmodell.

:::info[Sessionsstöd]
Incidentdetektering är utformad för race, sprint, kval och träning. Aviseringar under träning är mer försiktiga eftersom träningssessioner naturligt innehåller mer långsam körning, depåaktivitet och testbeteende.
:::

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="on-track-incident" />
