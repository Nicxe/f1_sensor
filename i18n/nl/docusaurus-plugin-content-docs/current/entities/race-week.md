---
id: race-week
title: "Raceweek"
description: "Toon raceweekbediening alleen wanneer de volgende Grand Prix in de geconfigureerde week valt."
keywords: ["binary_sensor.f1_race_week"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Toon raceweekbediening alleen wanneer de volgende Grand Prix in de geconfigureerde week valt.

<EntityMeta id="race-week" />

<span id="state-and-attributes"></span>

Kies **Eerste dag van de raceweek** in de integratie-instellingen. Maandag is de standaard. Zaterdag en zondag zijn ook beschikbaar.

## Status {/* #state */}

- `on` tijdens weken waarin de volgende racedatum valt; anders `off`.

**Voorbeeld**
```text
on
```

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `days_until_next_race` | getal | Aantal dagen vanaf vandaag tot de volgende racedatum |
| `next_race_name` | tekenreeks | Grand Prix-naam van de volgende race |
| `schedule_source` | tekenreeks of null | `jolpica` voor API-gegevens, `official_calendar_fallback` voor de tijdelijke opener van 2027, of `null` wanneer er geen volgende race beschikbaar is |
| `race_start_estimated` | boolean | `true` voor de fallback of wanneer Jolpica geen starttijd voor de race heeft aangeleverd; anders `false` |
| `schedule_source_url` | tekenreeks of null | Officiële kalenderbron voor de fallback; anders `null` |

## Tussen seizoenen {/* #between-seasons */}

Als de tijdelijke [fallback voor de opener van 2027](/entities/next-race#between-the-2026-and-2027-seasons) actief is, telt `days_until_next_race` af naar de Grand Prix van Bahrein op 14 maart 2027. De sensor blijft `off` totdat die race in de kalenderweek valt. De bronattributen geven de fallback en de voorlopige starttijd aan; een aankomende Jolpica-race heeft voorrang wanneer de schema-update deze aanlevert.

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="race-week" />
