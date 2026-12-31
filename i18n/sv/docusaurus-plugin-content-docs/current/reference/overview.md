---
id: overview
title: "Referens för entiteter och automationer"
sidebar_label: Hitta en entitet
description: "Bläddra bland alla F1 Sensor-entiteter efter ämne och slå upp tillstånd, attribut, händelser och enhetsutlösare."
---

import {EntityCatalog} from '@site/src/components/Docs';

Sök efter namn, entitets-ID eller attribut. Öppna ett resultat för att se när värdet uppdateras och hur du använder det.

[Tillståndsvärden](/reference/values) · [Händelser](/entities/events) · [Åtgärder](/reference/actions) · [Kontroller](#controls) · [Andra referenser](#choose-a-reference)

## Hitta en entitet {/* #find-an-entity */}

<EntityCatalog>
<span id="schedule-and-weather"></span>
<span id="session-and-track"></span>
<span id="drivers-and-timing"></span>
<span id="results-and-championship"></span>
<span id="officials-and-incidents"></span>
</EntityCatalog>

## Välj en referens {/* #choose-a-reference */}

| Du behöver | Börja här |
| --- | --- |
| Ett entitets-ID eller attribut | [Sök och filtrera entitetskatalogen](#find-an-entity) |
| Värden för banflaggor eller sessionsfaser | [Tillståndsvärden och terminologi](/reference/values) |
| En utlösare i automationsredigeraren | [Enhetsutlösare](/reference/device-triggers) |
| En händelses nyttolast | [Händelser](/entities/events) |
| Rensa en Race Control-logg eller transkribera ett radioklipp | [Åtgärder](/reference/actions) |
| Hjälparvärden och kalibrering för Live Delay | [Live Delay-kontroller](/reference/live-delay-controls) |
| Replayväljare, knappar och mediespelaråtgärder | [Replaykontroller](/reference/replay-controls) |
| Token-, replay- eller anslutningshälsa | [Diagnostik](/entities/diagnostics) |
| Direkta kortdata utan sensorentiteter | [Kortdataprotokoll](/reference/card-data-api) |
| Ett fungerande automationsexempel | [Automationsrecept](/automation#yaml-examples) |

### Kontroller {/* #controls */}

- [Live Delay-kontroller](/reference/live-delay-controls): fördröjningshjälpare och kalibrering.
- [Replaykontroller](/reference/replay-controls): sessionsväljare, knappar och uppspelningsåtgärder.

## Entitets-ID:n {/* #entity-ids */}

Referenserna visar standard-ID:n för nya installationer. Dina visningsnamn kan vara översatta, och äldre installationer eller omdöpta entiteter kan använda andra ID:n. Kontrollera **Inställningar > Enheter och tjänster > Entiteter** innan du kopierar ett exempel. Välj entiteten från din egen installation i mallar, kort och automationer.

Om du ställer in F1 Sensor för första gången, börja med [installation](/getting-started/installation) och [konfiguration](/getting-started/add-integration).

## Vilken väderentitet? {/* #which-weather-entity */}

| Du vill ha | Välj |
| --- | --- |
| Home Assistants inbyggda väderförhållanden och prognoser per timme, dag eller två gånger dagligen | [Next Race Weather](/entities/next-race-weather) (`weather.f1_weather`) |
| Kompakta attribut för aktuellt väder/prognos vid loppstart till mallar eller befintliga dashboards | [Weather Summary](/entities/weather-summary) (`sensor.f1_weather`) |
| Mätningar publicerade under sessionen, inklusive bantemperatur | [Track Weather](/entities/track-weather) (`sensor.f1_track_weather`) |
| Regnriskprocenten som Race Control publicerat för en specifik session | [Session Rain Risk](/entities/session-rain-risk) (`sensor.f1_session_rain_risk`) |

Sessionens regnrisk, upptäckt regn och väderleverantörens prognos är olika observationer. Ett saknat regnriskmeddelande betyder inte `0 %`.

## Vilken sessionsklocka? {/* #which-session-clock */}

| Du vill ha | Välj |
| --- | --- |
| Förfluten tid på tillgänglig sessionsklocka | [Session Time Elapsed](/entities/session-time-elapsed) |
| Återstående planerad sessionstid | [Session Time Remaining](/entities/session-time-remaining) |
| Nedräkning till tre timmar efter registrerad loppstart | [Race Three Hour Limit](/entities/race-three-hour-limit) |
| Loppets eller sprintens förlopp mätt i varv | [Race Lap](/entities/race-lap) |

Klockorna följer dokumenterade regler för källa och tillgänglighet. En Safety Car betyder inte i sig att en klocka pausas, och en tidsuppskattning förutsäger inget officiellt beslut om att avsluta loppet.

## Tillgänglighet före felsökning {/* #availability-before-troubleshooting */}

Liveentiteter beror på session och datakälla. [Tillgänglighet för livedata](/entities/live-data#availability-model) och [F1TV Auth](/features/f1tv-auth) förklarar normala väntande eller otillgängliga tillstånd. Scheman och avslutade resultat har separat uppdateringsbeteende, dokumenterat på respektive sida.
