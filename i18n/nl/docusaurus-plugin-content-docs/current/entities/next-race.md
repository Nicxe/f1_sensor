---
id: next-race
title: "Volgende race"
description: "Tel af naar de volgende Grand Prix en bekijk de tijden voor vrije training, kwalificatie en sprint."
keywords: ["sensor.f1_next_race", "calendar start time timetable"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Tel af naar de volgende Grand Prix en bekijk de tijden voor vrije training, kwalificatie en sprint.

<EntityMeta id="next-race" />

<span id="state-and-attributes"></span>

## Status {/* #state */}

  - ISO‑8601-tijdstempel (UTC) van de start van de race, of `unknown` indien niet beschikbaar.

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `season` | string | Seizoensjaar |
| `round` | string | Rondenummer |
| `race_name` | string | Naam van de Grand Prix |
| `race_date` | string of null | Gepubliceerde racedatum (`YYYY-MM-DD`), ook wanneer de starttijd onbekend is |
| `schedule_source` | string | `jolpica` voor API-gegevens of `official_calendar_fallback` voor de tijdelijke opener van 2027 |
| `race_start_estimated` | boolean | `true` wanneer de specifieke opener van 2027 de voorlopige tijdstempel gebruikt die hieronder wordt beschreven; onbekende tijden voor andere races leiden niet tot schattingen |
| `schedule_source_url` | string of null | Officiële kalenderbron voor de fallback; anders `null` |
| `scheduled_laps` | number of null | Geplande raceronden; `null` wanneer Jolpica geen waarde heeft of de alfagegevens niet beschikbaar zijn |
| `sprint_scheduled_laps` | number of null | Geplande sprint-ronden; `null` wanneer er geen sprint is of geen alfawaarde beschikbaar is |

### Circuit en locatie {/* #circuit-and-location */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `race_url` | string | Ergast race-URL |
| `circuit_id` | string | Circuit-ID |
| `circuit_name` | string | Circuitnaam |
| `circuit_url` | string | Circuit-URL |
| `circuit_lat` | string | Breedtegraad |
| `circuit_long` | string | Lengtegraad |
| `circuit_locality` | string | Stad/regio |
| `circuit_country` | string | Land |
| `country_code` | string | ISO-landcode (bijv. "GB", "IT", "US") |
| `country_flag_url` | string | URL naar afbeelding van de landsvlag |
| `circuit_map_url` | string | URL naar officiële afbeelding van het circuitkaartje |
| `circuit_outline_url` | string | URL naar omtrekafbeelding van het circuit wanneer beschikbaar |
| `circuit_timezone` | string | Lokale tijdzone (beste poging) |

### Tijdstippen van race en sessies {/* #race-and-session-timestamps */}

Startkenmerken zijn `null` wanneer een geldige starttijd nog niet is gepubliceerd. Een datum alleen wordt niet omgezet naar middernacht. De bijbehorende `first_practice_date`, `second_practice_date`, `third_practice_date`, `qualifying_date`, `sprint_qualifying_date` en `sprint_date`-kenmerken behouden een gepubliceerde datum, of `null` wanneer die niet beschikbaar is.

| Kenmerk | Type | Beschrijving |
| --- | --- | --- |
| `race_start_utc` | string | Start van de race (UTC ISO‑8601) |
| `race_start` | string | Start van de race in de lokale tijd van Home Assistant |
| `race_start_local` | string | Start van de race in lokale tijd van het circuit |
| `first_practice_start_utc` | string | Start van FP1 (UTC ISO‑8601) |
| `first_practice_start` | string | FP1-start in Home Assistant lokale tijd |
| `first_practice_start_local` | string | FP1-start in lokale tijd van het circuit |
| `second_practice_start_utc` | string | FP2-start (UTC ISO‑8601) |
| `second_practice_start` | string | FP2-start in Home Assistant lokale tijd |
| `second_practice_start_local` | string | FP2-start in lokale tijd van het circuit |
| `third_practice_start_utc` | string | FP3-start (UTC ISO‑8601) |
| `third_practice_start` | string | FP3-start in Home Assistant lokale tijd |
| `third_practice_start_local` | string | FP3-start in lokale tijd van het circuit |
| `qualifying_start_utc` | string | Kwalificatie-start (UTC ISO‑8601) |
| `qualifying_start` | string | Kwalificatie-start in Home Assistant lokale tijd |
| `qualifying_start_local` | string | Kwalificatie-start in lokale tijd van het circuit |
| `sprint_qualifying_start_utc` | string | Sprintkwalificatie/Shootout-start (UTC ISO‑8601) |
| `sprint_qualifying_start` | string | Sprintkwalificatie/Shootout-start in Home Assistant lokale tijd |
| `sprint_qualifying_start_local` | string | Sprintkwalificatie/Shootout-start in lokale tijd van het circuit |
| `sprint_start_utc` | string | Sprint-start (UTC ISO‑8601) |
| `sprint_start` | string | Sprint-start in Home Assistant lokale tijd |
| `sprint_start_local` | string | Sprint-start in lokale tijd van het circuit |

De geplande aantallen ronden komen uit de alfa-sessiedata van Jolpica. Ze beschrijven de geplande afstand, die kan afwijken van het aantal ronden dat daadwerkelijk wordt voltooid.

## Wanneer de starttijd onbekend is {/* #when-the-start-time-is-unknown */}

De sensorstatus is `unknown`, terwijl de racenaam, het circuit en de gepubliceerde data beschikbaar blijven. De planning van de kaart toont de datum met **Starttijd niet gepubliceerd** en laat de aftelklok leeg. Een timestamp-automatisering kan geen verzonnen middernacht-start gebruiken. Een daadwerkelijk gepubliceerde middernacht blijft een geldige starttijd.

Een race zonder tijd blijft geselecteerd gedurende de hele gepubliceerde dag in de tijdzone van het circuit. Als die tijdzone onbekend is, wacht de selectie totdat de datum in alle tijdzones is verstreken. Het selecteren van het evenement bevestigt niet dat het is gestart of dat er resultaten beschikbaar zijn.

## Tussen de seizoenen 2026 en 2027 {/* #between-the-2026-and-2027-seasons */}

Wanneer het bekende schema voor 2026 geen resterende races meer heeft en Jolpica nog geen aankomende race heeft geleverd, gebruikt F1 Sensor tijdelijk de seizoensopener van 2027. Als de laatste race van 2026 geen starttijd heeft, wacht de fallback tot drie uur nadat de UTC-datum van die race is afgelopen. Deze fallback geldt ook voor een lege kalender van 2027 na Nieuwjaar. Alleen een mislukte API-aanvraag activeert dit niet.

De fallback wijst naar de **Grand Prix van Bahrein op het Bahrain International Circuit, Sakhir, Bahrein, op 14 maart 2027**. Formula 1 publiceerde de [officiële kalender voor 2027](https://www.formula1.com/en/latest/article/formula-1-reveals-calendar-for-2027-season-with-10-sprint-events.5J8ePLyjRuMyWEIDNUKgY4) op 16 september 2026.

:::warning[Voorlopige starttijd]
De fallback gebruikt **15:00 UTC op 14 maart 2027**, of **18:00 in Bahrein**, om dashboards en aftellingen op basis van tijdstempels te laten werken. Dit is een voorlopige tijd, gekozen door de integratie. De [Bahrein-kalender](https://www.formula1.com/en/racing/2027/bahrain) van Formule 1 vermeldt de racetijd als **TBC** per 1 november 2026. Controleer `race_start_estimated` voordat je deze tijdstempel gebruikt in een automatisering die een exacte starttijd nodig heeft.
:::

Terwijl de fallback actief is, is `schedule_source` `official_calendar_fallback` en is `race_start_estimated` `true`. De datum, locatie, racetijdstempel, tracktijd en aftelling voor [Race Week](/entities/race-week) blijven beschikbaar. Sessietijden en geplande aantal ronden blijven onbekend totdat Jolpica deze levert.

Een aankomende race van Jolpica krijgt voorrang zodra deze binnenkomt via de normale schemaverversing. De schema-cache kan gegevens tot 24 uur bewaren; de fallback voegt geen extra API-polling toe. Hij verloopt drie uur na de voorlopige racestart en biedt geen volledige kalender voor het seizoen 2027, resultaten of live timing.

Als Jolpica de opener in Bahrein op 14 maart 2027 aanlevert zonder starttijd, behoudt de sensor de voorlopige tijdstempel van 15:00 UTC. Zijn `schedule_source` wordt `jolpica` en `schedule_source_url` wordt `null`, terwijl `race_start_estimated` `true` blijft. Een door Jolpica aangeleverde starttijd vervangt de voorlopige tijd en wist de schattingsvlag. Andere races met een datum maar zonder geldige API-starttijd hebben een onbekende tijdstempel; ze vallen niet langer terug op 00:00 UTC.

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="next-race" />
