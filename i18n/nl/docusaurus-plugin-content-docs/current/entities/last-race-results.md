---
id: last-race-results
title: "Laatste race-resultaten"
description: "Vind de winnaar en classificatie van de laatst gepubliceerde Grand Prix."
keywords: ["sensor.f1_last_race_results"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Vind de winnaar en classificatie van de laatst gepubliceerde Grand Prix.

<EntityMeta id="last-race-results" />

<span id="state-and-attributes"></span>

Resultaten van de meest recente race; de status is de achternaam van de winnaar.

## Status {/* #state */}

  - String: achternaam van de winnaar, of `unknown`.

**Voorbeeld**
```text
Verstappen
```

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `round` | string | Rondenummer |
| `race_name` | string | Naam van de Grand Prix |
| `race_url` | string | Ergast-URL |
| `circuit_id` | string | Circuit-ID |
| `circuit_name` | string | Circuitnaam |
| `circuit_url` | string | Circuit-URL |
| `circuit_lat` | string | Breedtegraad |
| `circuit_long` | string | Lengtegraad |
| `circuit_locality` | string | Stad/regio |
| `circuit_country` | string | Land |
| `circuit_timezone` | string | Lokale tijdzone (beste poging) |
| `race_start_utc` | string | Race start (UTC ISO‑8601) |
| `race_start` | string | Race start in lokale tijd van Home Assistant |
| `race_start_local` | string | Race start in lokale tijd van het circuit |
| `results` | list | Opgeschoonde resultatenarray: `{number, grid, position, laps, time, points, status, driver{permanentNumber, code, givenName, familyName}, constructor{constructorId, name}}`. `time` bevat de totale tijd of het tijdsverschil dat door Jolpica is geleverd |

## Gerelateerde referenties {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="last-race-results" />
