---
id: session-status
title: "Sessionsstatus"
description: "Utlös en automation när en session startar, pausas eller avslutas."
keywords: ["sensor.f1_session_status", "lights out session started"]
---

import {EntityMeta, RelatedReferences, FlowSteps} from '@site/src/components/Docs';

Utlös en automation när en session startar, pausas eller avslutas.

<EntityMeta id="session-status" />

<span id="state-and-attributes"></span>

Fasen `pre` börjar vanligtvis 15–60 minuter före sessionen. För race börjar `live` när startljusen slocknar, efter formationsvarvet.

## Tillstånd {/* #state */}

Möjliga värden är `pre`, `live`, `suspended`, `break`, `finished`, `finalised`, `ended`.

**Exempel**
```text
live
```

### Typiskt sessionsförlopp {/* #typical-session-flow */}

Detta är en översikt, inte en fullständig tillståndsmaskin. Qualifying och Sprint Qualifying kan även använda `break` mellan delarna.

<FlowSteps label="Typiska sessionsfaser" steps={[
  {title: 'Före sessionen', description: 'Fasen pre kommer före den officiella starten.'},
  {title: 'Körning och avbrott', description: 'Pågående körning kan avbrytas och återupptas, eller pausa mellan kvaldelarna.'},
  {title: 'Efter målgång', description: 'Finished, finalised och ended beskriver avslutningsfaserna.'},
]} />

**Typiska övergångar**
`pre → live → suspended ↔ live → finished → finalised → ended`
Efter finalised eller ended återställs logiken och nästa session börjar i **pre**.

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `meeting_name` | sträng | Tävlingshelgens namn (t.ex. "Monaco Grand Prix") |
| `meeting_location` | sträng | Tävlingsplats (t.ex. "Monte Carlo") |
| `meeting_country` | sträng | Tävlingens land (t.ex. "Monaco") |
| `circuit_short_name` | sträng | Banans kortnamn (t.ex. "Monaco") |
| `gmt_offset` | sträng | Tävlingens GMT-avvikelse |
| `start` | sträng | Sessionens start enligt ISO‑8601 |
| `end` | sträng | Sessionens slut enligt ISO‑8601 |
| `track_grip` | sträng eller null | Den senaste officiella greppdeklarationen för sessionen, `low` eller `normal`. Attributet saknar värde tills Race Control deklarerar ett förhållande. |

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="session-status" />
