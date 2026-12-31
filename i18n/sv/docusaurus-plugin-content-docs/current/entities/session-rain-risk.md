---
id: session-rain-risk
title: "Regnrisk för sessionen"
description: "Kontrollera regnrisken som Race Control publicerat för den aktuella sessionen."
keywords: ["sensor.f1_session_rain_risk"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Kontrollera regnrisken som Race Control publicerat för den aktuella sessionen.

<EntityMeta id="session-rain-risk" />

<span id="state-and-attributes"></span>

Bedömningen är separat från väderleverantörens [prognos](/entities/weather-summary) och regnindikatorn i [Banväder](/entities/track-weather). En procentsats innebär inte att regn har upptäckts på banan.

## Tillstånd {/* #state */}

- Tal: regnrisk från `0` till `100`, i procent.
- `unknown` under ett schemalagt uppehåll eller i väntan på en giltig bedömning för aktuell session.
- `unavailable` när en förväntad livekälla inte kan nås.

Saknade data betyder inte `0 %`; en uttryckligen publicerad uppgift på `0 %` är giltig information.

**Exempel**

```text
30
```

Till exempel ger `RISK OF RAIN FOR F1 FREE PRACTICE 3 IS 30%` värdet `30` för Practice 3.

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `percentage` | tal | Publicerad regnrisk som motsvarar sensortillståndet |
| `session_key` | sträng | F1-sessionsnyckel som identifierar bedömningens session |
| `meeting_key` | sträng | F1-tävlingsnyckel som identifierar tävlingen |
| `session_name` | sträng | Sessionsnamn från källan, som `Practice 3` |
| `utc` | sträng | Tidsstämpel enligt ISO-8601 för Race Control-meddelandet |
| `message` | sträng | Ursprungligt Race Control-meddelande |
| `source` | sträng | `race_control` |

Okända attributvärden använder `null`. Kända sessionsmetadata kan finnas kvar även när ingen procentsats är tillgänglig.

## Tillgänglighet och sessionsbyten {/* #availability-and-session-changes */}

Värdet kräver en identifierad session och ett matchande regnriskmeddelande från F1 Race Control. Det kan visas före sessionsstart och finns kvar genom orelaterade meddelanden, rödflaggsavbrott och pauser mellan kvaldelar. En nyare bedömning ersätter det; när sessionen avslutas eller byts rensas värdet.

[Live Delay](/features/live-delay) och [No Spoiler Mode](/features/no-spoiler-mode) gäller. Under replay kommer värdet från meddelanden som spelats upp till den aktuella positionen. Om du söker till en punkt före meddelandet tas den senare bedömningen bort.

Efter en omstart kan integrationen återställa en sparad bedömning endast för samma identifierade session och först när meddelandets tid har passerats i din fördröjda visning. En livebedömning återanvänds aldrig som replaydata. Om varken källan eller matchande sparade data ger en bedömning förblir värdet okänt.

## Visa på en dashboard {/* #show-it-on-a-dashboard */}

F1 Sensor-kortet erbjuder **Session rain risk** i sina [Overview- och Weather-moduler](/cards/weekend#overview-module). Fältet är dolt när ingen giltig procentsats finns. Det kräver varken en separat Race Control-modul eller en aktiverad sensorentitet.

Välj **Session rain risk** under **Konfigurera → Enabled sensors** för att använda procentsatsen i vanliga Home Assistant-kort, mallar eller automationer. Se [kortdata och sensorval](/features/card-data-and-sensors).

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="session-rain-risk" />
