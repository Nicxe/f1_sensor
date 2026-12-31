---
id: next-race
title: "Nästa lopp"
description: "Räkna ned till nästa Grand Prix och slå upp tider för träning, kval och sprint."
keywords: ["sensor.f1_next_race", "calendar start time timetable"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Räkna ned till nästa Grand Prix och slå upp tider för träning, kval och sprint.

<EntityMeta id="next-race" />

<span id="state-and-attributes"></span>

## Tillstånd {/* #state */}

  - ISO‑8601-tidsstämpel (UTC) för loppstart, eller `unknown` om den inte är tillgänglig.

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `season` | sträng | Säsongens år |
| `round` | sträng | Omgångens nummer |
| `race_name` | sträng | Grand Prix-namn |
| `race_date` | sträng eller null | Publicerat loppdatum (`YYYY-MM-DD`), även när starttiden är okänd |
| `schedule_source` | sträng | `jolpica` för API-data eller `official_calendar_fallback` för den tillfälliga premiären 2027 |
| `race_start_estimated` | booleskt värde | `true` när den specifika premiären 2027 använder den preliminära tidsstämpeln nedan; okända tider för andra lopp skapar inga uppskattningar |
| `schedule_source_url` | sträng eller null | Officiell kalenderkälla för reservlösningen; annars `null` |
| `scheduled_laps` | tal eller null | Planerat antal loppvarv; `null` när Jolpica saknar värde eller dess alfadata inte är tillgängliga |
| `sprint_scheduled_laps` | tal eller null | Planerat antal sprintvarv; `null` när ingen sprint finns eller alfavärdet inte är tillgängligt |

### Bana och plats {/* #circuit-and-location */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `race_url` | sträng | Ergast-URL för loppet |
| `circuit_id` | sträng | Banidentifierare |
| `circuit_name` | sträng | Bannamn |
| `circuit_url` | sträng | Banans URL |
| `circuit_lat` | sträng | Latitud |
| `circuit_long` | sträng | Longitud |
| `circuit_locality` | sträng | Stad/område |
| `circuit_country` | sträng | Land |
| `country_code` | sträng | ISO-landskod (t.ex. "GB", "IT", "US") |
| `country_flag_url` | sträng | URL till bild av landets flagga |
| `circuit_map_url` | sträng | URL till officiell bankarta |
| `circuit_outline_url` | sträng | URL till bild av banans kontur när tillgänglig |
| `circuit_timezone` | sträng | Lokal tidszon (efter bästa förmåga) |

### Tidsstämplar för lopp och sessioner {/* #race-and-session-timestamps */}

Startattribut är `null` när en giltig starttid inte har publicerats. Ett datum utan tid omvandlas inte till midnatt. Motsvarande attribut `first_practice_date`, `second_practice_date`, `third_practice_date`, `qualifying_date`, `sprint_qualifying_date` och `sprint_date` behåller ett publicerat datum, eller `null` när inget finns.

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `race_start_utc` | sträng | Loppets start (UTC ISO‑8601) |
| `race_start` | sträng | Loppets start i Home Assistants lokala tid |
| `race_start_local` | sträng | Loppets start i banans lokala tid |
| `first_practice_start_utc` | sträng | FP1:s start (UTC ISO‑8601) |
| `first_practice_start` | sträng | FP1:s start i Home Assistants lokala tid |
| `first_practice_start_local` | sträng | FP1:s start i banans lokala tid |
| `second_practice_start_utc` | sträng | FP2:s start (UTC ISO‑8601) |
| `second_practice_start` | sträng | FP2:s start i Home Assistants lokala tid |
| `second_practice_start_local` | sträng | FP2:s start i banans lokala tid |
| `third_practice_start_utc` | sträng | FP3:s start (UTC ISO‑8601) |
| `third_practice_start` | sträng | FP3:s start i Home Assistants lokala tid |
| `third_practice_start_local` | sträng | FP3:s start i banans lokala tid |
| `qualifying_start_utc` | sträng | Kvalets start (UTC ISO‑8601) |
| `qualifying_start` | sträng | Kvalets start i Home Assistants lokala tid |
| `qualifying_start_local` | sträng | Kvalets start i banans lokala tid |
| `sprint_qualifying_start_utc` | sträng | Sprint Qualifying/Shootouts start (UTC ISO‑8601) |
| `sprint_qualifying_start` | sträng | Sprint Qualifying/Shootouts start i Home Assistants lokala tid |
| `sprint_qualifying_start_local` | sträng | Sprint Qualifying/Shootouts start i banans lokala tid |
| `sprint_start_utc` | sträng | Sprintens start (UTC ISO‑8601) |
| `sprint_start` | sträng | Sprintens start i Home Assistants lokala tid |
| `sprint_start_local` | sträng | Sprintens start i banans lokala tid |

De planerade varvantalen kommer från Jolpicas alfadata för sessioner. De beskriver planerad distans, som kan skilja sig från antalet faktiskt körda varv.

## När starttiden är okänd {/* #when-the-start-time-is-unknown */}

Sensortillståndet är `unknown`, medan loppnamn, bana och publicerade datum finns kvar. Kortets schema visar datumet med **Start time not published** och lämnar nedräkningen tom. En tidsstämpelbaserad automation kan inte använda en påhittad midnattsstart. En faktiskt publicerad midnatt är fortfarande en giltig starttid.

Ett lopp utan starttid förblir valt under hela sitt publicerade datum i banans tidszon. Om tidszonen är okänd väntar urvalet tills datumet har passerat i alla tidszoner. Att evenemanget är valt innebär inte att det har startat eller att resultat finns.

## Mellan säsongerna 2026 och 2027 {/* #between-the-2026-and-2027-seasons */}

När det kända schemat för 2026 saknar återstående lopp och Jolpica ännu inte har tillhandahållit ett kommande lopp använder F1 Sensor tillfälligt säsongspremiären 2027. Om sista loppet 2026 saknar starttid väntar reservlösningen till tre timmar efter att loppets UTC-datum har avslutats. Reservlösningen omfattar också en tom kalender för 2027 efter nyår. Enbart ett misslyckat API-anrop aktiverar den inte.

Reservlösningen identifierar **Bahrains Grand Prix på Bahrain International Circuit, Sakhir, Bahrain, den 14 mars 2027**. Formula 1 publicerade den [officiella kalendern för 2027](https://www.formula1.com/en/latest/article/formula-1-reveals-calendar-for-2027-season-with-10-sprint-events.5J8ePLyjRuMyWEIDNUKgY4) den 16 september 2026.

:::warning[Preliminär starttid]
Reservlösningen använder **15:00 UTC den 14 mars 2027**, eller **18:00 i Bahrain**, så att tidsstämpelbaserade dashboards och nedräkningar fungerar. Det är en preliminär tid som integrationen har valt. Formula 1:s [Bahrain-schema](https://www.formula1.com/en/racing/2027/bahrain) anger lopptiden som **TBC** per den 1 november 2026. Kontrollera `race_start_estimated` innan du använder tidsstämpeln i en automation som kräver exakt starttid.
:::

Medan reservlösningen är aktiv är `schedule_source` lika med `official_calendar_fallback` och `race_start_estimated` lika med `true`. Datum, plats, loppets tidsstämpel, bantid och nedräkningen i [Race Week](/entities/race-week) finns kvar. Sessionstider och planerade varvantal förblir okända tills Jolpica tillhandahåller dem.

Ett kommande lopp från Jolpica prioriteras så snart det kommer via den vanliga schemauppdateringen. Schemacachen kan behålla data i upp till 24 timmar; reservlösningen lägger inte till extra API-pollning. Den upphör tre timmar efter den preliminära loppstarten och ger inte en fullständig säsongskalender för 2027, resultat eller livetidtagning.

Om Jolpica tillhandahåller Bahrain-premiären den 14 mars 2027 utan starttid behåller sensorn den preliminära tidsstämpeln 15:00 UTC. `schedule_source` blir `jolpica` och `schedule_source_url` blir `null`, medan `race_start_estimated` förblir `true`. En starttid från Jolpica ersätter den preliminära tiden och tar bort uppskattningsflaggan. Andra lopp med datum men utan giltig API-starttid har okänd tidsstämpel; de får inte längre standardtiden 00:00 UTC.

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="next-race" />
