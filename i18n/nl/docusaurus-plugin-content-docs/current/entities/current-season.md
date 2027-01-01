---
id: current-season
title: "Huidig Seizoen"
description: "Zoek het seizoensschema op, inclusief rondenummers, circuits en sessiedatums."
keywords: ["sensor.f1_current_season"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Zoek het seizoensschema op, inclusief rondenummers, circuits en sessiedatums.

<EntityMeta id="current-season" />

<span id="state-and-attributes"></span>

Aantal races in het huidige seizoen.

## Status {/* #state */}

  - Geheel getal: aantal races in het seizoen.

**Voorbeeld**
```text
24
```

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `season` | string | Seizoensjaar |
| `races` | lijst | Uitgebreide races-array voor het seizoen |

Elk item in `races` bevat de standaard Ergast-racegegevens plus:

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `country_code` | string | ISO-landcode (bijv. "GB", "IT", "US") |
| `country_flag_url` | string | URL naar afbeelding van de landenvlag |
| `circuit_map_url` | string | URL naar officiële afbeelding van het circuitkaartje |
| `circuit_outline_url` | string | URL naar afbeelding van de omtrek van het circuit wanneer beschikbaar |
| `scheduled_laps` | number | Geplande race-ronde, wanneer beschikbaar uit Jolpica's alpha-sessiegegevens |

Tijdens sprintweekenden bevat het geneste object `Sprint` ook `scheduled_laps` wanneer Jolpica dit levert. Deze geplande aantallen kunnen afwijken van de daadwerkelijk voltooide ronden.

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="current-season" />
