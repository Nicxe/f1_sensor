---
id: session-time-remaining
title: "Återstående sessionstid"
description: "Kontrollera hur mycket tid som återstår på sessionsklockan."
keywords: ["sensor.f1_session_time_remaining"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Kontrollera hur mycket tid som återstår på sessionsklockan.

<EntityMeta id="session-time-remaining" />

<span id="state-and-attributes"></span>

:::warning[Sessionsklocka]
Vid rödflagg, avbrott och kvaluppehåll ska du kontrollera klockfas och körstatus innan du förlitar dig på den visade tiden.
:::

Hur mycket schemalagd sessionstid som återstår, baserat på F1-flödet ExtrapolatedClock. Liksom sensorn för förfluten tid följer detta värde tillgängliga klockdata och körflaggan. Kontrollera `clock_running` och `clock_phase` i stället för att anta att varje avbrott pausar klockan.

## Tillstånd {/* #state */}

- Återstående tid i formatet `H:MM:SS` (till exempel `0:36:15`). Ett schemalagt uppehåll visar `unknown`.

**Exempel**
```text
0:36:15
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `session_type` | sträng | Sessionstyp (t.ex. "Practice", "Qualifying", "Race") |
| `session_name` | sträng | Sessionsnamn (t.ex. "Practice 1", "Race") |
| `session_part` | tal | Sessionsdel, till exempel kvaldelen (Q1/Q2/Q3) |
| `session_status` | sträng | Aktuell sessionsstatus från dataflödet |
| `clock_phase` | sträng | Klockans tillstånd: `idle`, `running`, `paused`, `overtime` eller `finished` |
| `clock_running` | booleskt värde | Om klockan räknar aktivt |
| `source_quality` | sträng | Datakällans tillförlitlighet; se [källkvalitet](/entities/session-time-elapsed#source-quality) |
| `session_start_utc` | sträng | Tidsstämpel enligt ISO‑8601 för sessionsstarten |
| `reference_utc` | sträng | Tidsstämpel enligt ISO‑8601 som används som klockans referenspunkt |
| `last_server_utc` | sträng | Tidsstämpel enligt ISO‑8601 för serverns senaste livstecken |
| `value_seconds` | tal | Återstående tid i hela sekunder |
| `formatted_hms` | sträng | Återstående tid i formatet `H:MM:SS` |
| `clock_total_s` | tal | Sessionens totala schemalagda längd i sekunder, när den är känd |
:::info[Sessionsklockans beteende]
Sessionsklockan räknar ned sessionens schemalagda längd. Den tar inte hänsyn till racevarv – i ett race avslutas sessionen när ledaren fullföljt det antal varv som krävs, vilket kan ske före eller (sällan) efter att den schemalagda tiden löpt ut. Använd `sensor.f1_race_lap_count` för varvbaserat förlopp.
:::

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="session-time-remaining" />
