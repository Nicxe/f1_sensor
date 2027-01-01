---
id: lap-position-progression
title: "Lap Position Progression"
description: "Voltooide sessies vinden en controleren of positiegegevens per ronde kunnen worden geladen."
keywords: ["sensor.f1_lap_position_progression"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Voltooide sessies vinden en controleren of positiegegevens per ronde kunnen worden geladen.

<EntityMeta id="lap-position-progression" />

<span id="state-and-attributes"></span>

Lichtgewicht sessiemetadata na de race voor de meegeleverde grafiek van de positie per ronde.

## Status {/* #state */}

  - Geheel getal: aantal sessies dat in de attributen is opgenomen. Dit omvat racesessies die op aanvraag kunnen worden geladen en sprintsessies die expliciet zijn gemarkeerd als `unsupported`.

**Voorbeeld**
```text
18
```

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `season` | string | Seizoensjaar |
| `source` | string | Gegevensbron, momenteel `jolpica` |
| `updated_at` | string | Laatste bijwerktijd van de coördinator als een ISO-8601-tijdstempel |
| `data_mode` | string | `metadata`; grafiekgegevens worden op aanvraag geladen in plaats van opgeslagen in statusattributen |
| `session_data_api` | string | `websocket` |
| `session_data_type` | string | WebSocket-opdrachttype gebruikt door de meegeleverde kaart: `f1_sensor/lap_position/session` |
| `sessions` | lijst | Metadata van race- en sprintsessies voor het huidige seizoen |

### `sessions` items {/* #sessions-entries */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `key` | string | Stabiele sessiesleutel zoals `race:2026:1` of `sprint:2026:5` |
| `type` | string | `race` of `sprint` |
| `status` | string | Metadatastatus. Hoofdwedstrijden met classificatiegegevens gebruiken `available`; sprintsessies zonder rondedata gebruiken `unsupported` |
| `source` | string | Brondetail zoals `jolpica_laps` of `jolpica_sprint_results` |
| `reason` | string | Uitleg voor `unsupported`-sessies |
| `season` | string | Seizoenjaar |
| `round` | string | Rondenummer |
| `race_name` | string | Naam van de Grand Prix |
| `date` | string | Sessiedatum (YYYY-MM-DD) |
| `total_laps` | number | `null` in de metadata. De waarde wordt alleen ingevuld wanneer je de grafiek opvraagt. |
| `driver_count` | number | Aantal geklasseerde coureurs wanneer beschikbaar vanuit resultatenmetadata |

De positiegegevens van de hoofdrace komen uit Jolpica-rondetijdengegevens, maar worden niet opgeslagen in de attributen van deze sensor. De meegeleverde kaart vraagt de backend van de integratie om telkens één geselecteerde race via de WebSocket API van Home Assistant, zodat Home Assistant niet een heel seizoen aan ronde-voor-ronde posities hoeft uit te zenden in `hass.states`.

Sprintsessies kunnen in het model voorkomen zodat de dashboardselector overeenkomt met het seizoen, maar ze zijn gemarkeerd als `unsupported` omdat Jolpica sprintclassificatieresultaten biedt, en geen sprintposities per ronde.

:::info[Gedrag van de recorder]
Het `sessions`-attribuut is opzettelijk alleen metadata en wordt door de integratie uitgesloten van Home Assistant Recorder. Klaar-voor-grafiek coureursposities worden op aanvraag geleverd aan de meegeleverde kaart en worden niet opgeslagen als entiteitsstatusattributen.
:::

:::tip[Grafiek van rondepositie]
Gebruik de **Historisch archief**-module in de [F1 Sensor-kaart](/cards/cards-overview) met de weergave **Rondepositie** om een native positiegrafiek na de race te tonen zonder een extra grafiekkaart te installeren.
:::

## Gerelateerde referenties {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="lap-position-progression" />
