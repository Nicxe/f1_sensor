---
id: race-control
title: "Race Control"
description: "Läs det senaste officiella meddelandet om flaggor, incidenter eller sessionsändringar."
keywords: ["sensor.f1_race_control", "flag messages"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Läs det senaste officiella meddelandet om flaggor, incidenter eller sessionsändringar.

<EntityMeta id="race-control" />

<span id="state-and-attributes"></span>

Använd [Race Control-händelsen](/entities/events#race-control) för varje publicerat meddelande, även upprepad text. Använd [Rensa Race Control-loggen](/reference/actions#clear-the-race-control-log) för att ta bort sparade meddelanden.

[Regnrisk för sessionen](/entities/session-rain-risk) hämtar procentsatsen ur sessionsspecifika meddelanden om regnrisk. Använd det värdet när bedömningen ska finnas kvar även efter nästa orelaterade Race Control-meddelande.

## Tillstånd {/* #state */}

- Texten i det senaste Race Control-meddelandet (högst 255 tecken), eller `unknown` när inget finns.

**Exempel**
```text
YELLOW FLAG IN TURN 4
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `utc` | sträng | Tidsstämpel enligt ISO‑8601 när meddelandet utfärdades |
| `received_at` | sträng | Tidsstämpel enligt ISO‑8601 när Home Assistant tog emot det |
| `category` | sträng | Meddelandetyp (t.ex. "Flag", "SafetyCar", "Other") |
| `flag` | sträng | Flaggtyp när det är tillämpligt (t.ex. "YELLOW", "GREEN", "RED") |
| `scope` | sträng | Meddelandets omfattning (t.ex. "Track", "Sector") |
| `sector` | sträng | Berörd bansektor, om tillämpligt |
| `car_number` | sträng | Berört bilnummer, om tillämpligt |
| `message` | sträng | Fullständig meddelandetext |
| `event_id` | sträng | Sammansatt ID för att ta bort dubbletter |
| `sequence` | tal | Meddelanderäknare |
| `history` | lista | Löpande lista med de senaste meddelandena (högst 5), vart och ett med `event_id`, `utc`, `category`, `flag` och `message` |
| `raw_message` | objekt | Fullständiga detaljer från källmeddelandet |

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="race-control" />
