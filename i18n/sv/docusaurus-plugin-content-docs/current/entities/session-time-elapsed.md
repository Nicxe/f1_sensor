---
id: session-time-elapsed
title: "Förfluten sessionstid"
description: "Visa tiden som har gått på sessionsklockan."
keywords: ["sensor.f1_session_time_elapsed"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Visa tiden som har gått på sessionsklockan.

<EntityMeta id="session-time-elapsed" />

<span id="state-and-attributes"></span>

:::warning[Sessionsklocka]
Vid rödflagg, avbrott och kvaluppehåll ska du kontrollera klockfas och körstatus innan du förlitar dig på den visade tiden.
:::

Hur mycket av den schemalagda sessionstiden som har gått, baserat på F1-flödet ExtrapolatedClock. Värdet följer den tillgängliga sessionsklockan och dess körflagga. En Safety Car i sig innebär inte att klockan pausas; kontrollera `clock_running` och `clock_phase`.

## Tillstånd {/* #state */}

- Förfluten tid i formatet `H:MM:SS` (till exempel `0:23:45`). Ett schemalagt uppehåll visar `unknown`.

**Exempel**
```text
0:23:45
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
| `source_quality` | sträng | Datakällans tillförlitlighet (se nedan) |
| `session_start_utc` | sträng | Tidsstämpel enligt ISO‑8601 för sessionsstarten |
| `reference_utc` | sträng | Tidsstämpel enligt ISO‑8601 som används som klockans referenspunkt |
| `last_server_utc` | sträng | Tidsstämpel enligt ISO‑8601 för serverns senaste livstecken |
| `value_seconds` | tal | Förfluten tid i hela sekunder |
| `formatted_hms` | sträng | Förfluten tid i formatet `H:MM:SS` |
| `clock_total_s` | tal | Sessionens totala schemalagda längd i sekunder, när den är känd |
| `clock_remaining_s` | tal | Återstående tid i sekunder, när den är känd |

### Källkvalitet {/* #source-quality */}

| Värde | Beskrivning |
| --- | --- |
| `official` | Klockdata från ExtrapolatedClock med bekräftande livstecken från servern |
| `official_no_heartbeat` | Klockdata från ExtrapolatedClock, men inget livstecken har ännu tagits emot |
| `sessiondata_fallback` | Förfluten tid uppskattad från sessionsschemat, inte från klockans livedataflöde |
| `unavailable` | Inga användbara tidsdata finns |

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="session-time-elapsed" />
