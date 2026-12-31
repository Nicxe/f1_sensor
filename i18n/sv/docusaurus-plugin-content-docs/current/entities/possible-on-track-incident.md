---
id: possible-on-track-incident
title: "Möjlig incident på banan"
description: "Ta med tidiga kandidater och bekräftade incidentsignaler i en dashboardindikator."
keywords: ["binary_sensor.f1_possible_on_track_incident"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Ta med tidiga kandidater och bekräftade incidentsignaler i en dashboardindikator.

<EntityMeta id="possible-on-track-incident" />

<span id="state-and-attributes"></span>

På när F1 Sensor har en möjlig eller bekräftad indikation på en troligen stillastående bil eller incident på banan under den aktiva sessionen.

Entiteten tar med tidiga incidenter i fasen `candidate`. Kandidater kan komma från publik tidtagning och Race Control-sammanhang, samt från valfria bilrörelsedata via F1TV Auth när dessa kopplas till gulflagg, Virtual Safety Car, Safety Car eller rödflagg. Track Map kan komplettera med platsinformation när den finns, men krävs inte för att entiteten ska fungera.

:::warning[Använd kandidater med försiktighet]
Kandidatincidenter är tidigare och mindre säkra än bekräftade incidenter. Använd entiteten för avancerade automationer, dashboardindikatorer eller uttryckligen valda aviseringar. För försiktigare aviseringar använder du `binary_sensor.f1_on_track_incident` eller standardinställningarna i blueprinten för incidentaviseringar.
:::

## Tillstånd {/* #state */}

- `on` när minst en incident i fasen `candidate`, `confirmed` eller `updated` är aktiv.
- `off` när ingen möjlig eller bekräftad incident är aktiv.
- `unknown` under ett bekräftat schemalagt uppehåll.
- `unavailable` när den förväntade datakällan inte kan nås.

**Exempel**
```text
on
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `active_count` | tal | Antal möjliga eller bekräftade aktiva incidenter |
| `highest_confidence` | sträng | Högsta aktiva säkerhetsnivå: `low`, `medium` eller `high` |
| `latest_incident_id` | sträng | Stabil identifierare för den senaste incidentuppdateringen |
| `latest_driver_number` | sträng | Bilnummer för den senaste incidentuppdateringen |
| `latest_driver_tla` | sträng | Förarförkortning för den senaste incidentuppdateringen |
| `latest_reason` | sträng | Neutral orsakskod för den senaste uppdateringen |
| `latest_phase` | sträng | Senaste fas: `candidate`, `confirmed`, `updated` eller `cleared` |
| `session_type` | sträng | Sessionstyp med gemener, som `race`, `sprint`, `qualifying` eller `practice` |
| `session_name` | sträng | Läsbart sessionsnamn |
| `data_quality` | sträng | Datakällans kvalitet, som `live`, `replay`, `stale` eller `bootstrap` |

Detaljerade mätvärden för bilrörelser exponeras inte som tillståndsattribut.

För försiktigare aviseringar använder du [Incidentdetektering](/features/incident-detection) och [blueprinten för incidentaviseringar](/blueprints/incident-notifications).

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="possible-on-track-incident" />
