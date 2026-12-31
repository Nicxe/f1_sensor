---
id: race-three-hour-limit
title: "Racets tretimmarsgräns"
description: "Följ tiden som återstår till tre timmar efter den registrerade racestarten."
keywords: ["sensor.f1_race_time_to_three_hour_limit"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Följ tiden som återstår till tre timmar efter den registrerade racestarten.

<EntityMeta id="race-three-hour-limit" />

<span id="state-and-attributes"></span>

:::warning[Racets starttid]
Kontrollera den registrerade starttiden innan du förlitar dig på nedräkningen. En korrigerad starttid ändrar tretimmarsgränsen.
:::

Tid som återstår tills FIA:s tretimmarsgräns för racelängd nås. Sensorn är bara tillgänglig under huvudracet (inte sprintrace).

Sensorn räknar ned till tre timmar efter den registrerade racestarten, oberoende av sessionsklockan. Den är ett tidshjälpmedel och förutser inte det sista varvet eller ett officiellt beslut om när racet slutar.

## Tillstånd {/* #state */}

- Återstående tid i formatet `H:MM:SS` (till exempel `2:14:30`). Ett schemalagt uppehåll visar `unknown`.

**Exempel**
```text
2:14:30
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `session_type` | sträng | Sessionstyp (t.ex. "Race") |
| `session_name` | sträng | Sessionsnamn (t.ex. "Race") |
| `session_part` | tal | Sessionsdel, när den finns |
| `session_status` | sträng | Aktuell sessionsstatus från dataflödet |
| `clock_phase` | sträng | Klockans tillstånd: `idle`, `running`, `paused`, `overtime` eller `finished` |
| `clock_running` | booleskt värde | Om klockan räknar aktivt |
| `source_quality` | sträng | Datakällans tillförlitlighet; se [källkvalitet](/entities/session-time-elapsed#source-quality) |
| `session_start_utc` | sträng | Tidsstämpel enligt ISO‑8601 för sessionsstarten |
| `reference_utc` | sträng | Tidsstämpel enligt ISO‑8601 som används som klockans referenspunkt |
| `last_server_utc` | sträng | Tidsstämpel enligt ISO‑8601 för serverns senaste livstecken |
| `value_seconds` | tal | Återstående tid till tretimmarsgränsen i hela sekunder |
| `formatted_hms` | sträng | Återstående tid i formatet `H:MM:SS` |
| `race_start_utc` | sträng | Tidsstämpel enligt ISO‑8601 för racestarten |
| `race_three_hour_cap_utc` | sträng | Tidsstämpel enligt ISO‑8601 för tretimmarsgränsen |
:::info[Info]
Bara huvudracet har en tretimmarsgräns. Under andra sessioner har ett fungerande livedataflöde ingen sådan nedräkning att rapportera.
:::

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="race-three-hour-limit" />
