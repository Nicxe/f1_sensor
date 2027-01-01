---
id: current-session
title: "Huidige sessie"
description: "Bepaal de trainings-, kwalificatie-, sprint- of racesessie die F1 Sensor volgt."
keywords: ["sensor.f1_current_session"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Bepaal de trainings-, kwalificatie-, sprint- of racesessie die F1 Sensor volgt.

<EntityMeta id="current-session" />

<span id="state-and-attributes"></span>

Leesbare label voor de sessie die wordt gevolgd. Labels voor Training, Sprint en Race worden getoond terwijl de toegewezen sessiestatus `live` is. Kwalificatie en Sprintkwalificatie behouden hun label tussen de segmenten totdat de sessie eindigt.

## Status {/* #state */}

Statustype: enum/string.
- `Practice 1`, `Practice 2`, `Practice 3`, `Qualifying`, `Sprint Qualifying`, `Sprint`, `Race` of `unknown` wanneer er geen huidige label is. Een bevestigde onderbreking tussen sessies toont ook `unknown`.

**Voorbeeld**
```text
Qualifying
```

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `type` | string | Ruwe `Type` uit de feed (Practice/Kwalificatie/Race) |
| `name` | string | Ruwe `Name` (kan “Sprint”/“Sprint Kwalificatie” bevatten) |
| `number` | number | Sessienummer (bijv. 1/2/3 voor training) |
| `session_part` | number | Gedetecteerd sessiedeel (bijv. 1/2/3 voor Q1/Q2/Q3) indien beschikbaar |
| `meeting_key` | number | Meetingsleutel |
| `meeting_name` | string | Meetingsnaam |
| `meeting_location` | string | Locatie |
| `meeting_country` | string | Land |
| `circuit_short_name` | string | Korte circuitnaam |
| `gmt_offset` | string | GMT-offset van evenement |
| `start` | string | ISO‑8601 begin van sessie |
| `end` | string | ISO‑8601 einde van sessie |
| `live_status` | string | Ruwe `SessionStatus`-melding (`Started`, `Finished`, enz.) |
| `active` | boolean | Waar wanneer live runnen actief is |
| `last_label` | string | Laatste opgeloste label wanneer niet actief |

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="current-session" />
