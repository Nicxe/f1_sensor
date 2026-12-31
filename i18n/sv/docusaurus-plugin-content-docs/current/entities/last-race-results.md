---
id: last-race-results
title: "Senaste raceresultat"
description: "Hitta vinnaren och resultatlistan för det senast publicerade Grand Prix-loppet."
keywords: ["sensor.f1_last_race_results"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Hitta vinnaren och resultatlistan för det senast publicerade Grand Prix-loppet.

<EntityMeta id="last-race-results" />

<span id="state-and-attributes"></span>

Resultaten från det senaste racet; tillståndet är vinnarens efternamn.

## Tillstånd {/* #state */}

  - Sträng: vinnarens efternamn, eller `unknown`.

**Exempel**
```text
Verstappen
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `round` | sträng | Omgångens nummer |
| `race_name` | sträng | Grand Prix-namn |
| `race_url` | sträng | Ergast-URL |
| `circuit_id` | sträng | Banidentifierare |
| `circuit_name` | sträng | Bannamn |
| `circuit_url` | sträng | Banans URL |
| `circuit_lat` | sträng | Latitud |
| `circuit_long` | sträng | Longitud |
| `circuit_locality` | sträng | Stad/område |
| `circuit_country` | sträng | Land |
| `circuit_timezone` | sträng | Lokal tidszon, så långt den går att fastställa |
| `race_start_utc` | sträng | Racestart (UTC enligt ISO‑8601) |
| `race_start` | sträng | Racestart i Home Assistants lokala tid |
| `race_start_local` | sträng | Racestart i banans lokala tid |
| `results` | lista | Rensad resultatlista: `{number, grid, position, laps, time, points, status, driver{permanentNumber, code, givenName, familyName}, constructor{constructorId, name}}`. `time` innehåller totaltiden eller avståndet i tid som Jolpica tillhandahåller |

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="last-race-results" />
