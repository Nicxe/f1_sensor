---
id: current-session
title: "Aktuell session"
description: "Identifiera den träning, kval-, sprint- eller racesession som F1 Sensor följer."
keywords: ["sensor.f1_current_session"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Identifiera den träning, kval-, sprint- eller racesession som F1 Sensor följer.

<EntityMeta id="current-session" />

<span id="state-and-attributes"></span>

Läsbar etikett för sessionen som följs. Etiketterna Practice, Sprint och Race visas medan den mappade sessionsstatusen är `live`. Qualifying och Sprint Qualifying behåller sin etikett mellan delarna tills sessionen avslutas.

## Tillstånd {/* #state */}

Tillståndstyp: enum/sträng.
- `Practice 1`, `Practice 2`, `Practice 3`, `Qualifying`, `Sprint Qualifying`, `Sprint`, `Race`, eller `unknown` när ingen aktuell etikett finns. Ett bekräftat uppehåll mellan sessioner visar också `unknown`.

**Exempel**
```text
Qualifying
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `type` | sträng | Råvärdet `Type` från dataflödet (Practice/Qualifying/Race) |
| `name` | sträng | Råvärdet `Name` (kan innehålla ”Sprint”/”Sprint Qualifying”) |
| `number` | tal | Sessionsnummer (t.ex. 1/2/3 för träning) |
| `session_part` | tal | Identifierad sessionsdel (t.ex. 1/2/3 för Q1/Q2/Q3), när den finns |
| `meeting_key` | tal | Tävlingshelgens nyckel |
| `meeting_name` | sträng | Tävlingshelgens namn |
| `meeting_location` | sträng | Plats |
| `meeting_country` | sträng | Land |
| `circuit_short_name` | sträng | Banans kortnamn |
| `gmt_offset` | sträng | Tävlingens GMT-avvikelse |
| `start` | sträng | Sessionens start enligt ISO‑8601 |
| `end` | sträng | Sessionens slut enligt ISO‑8601 |
| `live_status` | sträng | Råvärdet i `SessionStatus`-meddelandet (`Started`, `Finished` osv.) |
| `active` | booleskt värde | Sant när sessionen körs live |
| `last_label` | sträng | Senast fastställda etikett när sessionen inte är aktiv |

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="current-session" />
