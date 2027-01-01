---
id: overview
title: "Referentie voor entiteiten en automatiseringen"
sidebar_label: "Zoek een entiteit"
description: "Blader door alle F1 Sensor-entiteiten per onderwerp en zoek vervolgens staten, attributen, gebeurtenissen en apparaattriggers op."
---

import {EntityCatalog} from '@site/src/components/Docs';

Zoek op naam, entiteits-ID of attribuut. Open een resultaat om te zien wanneer de waarde wordt bijgewerkt en hoe je deze gebruikt.

[Statuswaarden](/reference/values) · [Gebeurtenissen](/entities/events) · [Acties](/reference/actions) · [Bedieningen](#controls) · [Andere referenties](#choose-a-reference)

## Zoek een entiteit {/* #find-an-entity */}

<EntityCatalog>
<span id="schedule-and-weather"></span>
<span id="session-and-track"></span>
<span id="drivers-and-timing"></span>
<span id="results-and-championship"></span>
<span id="officials-and-incidents"></span>
</EntityCatalog>

## Kies een referentie {/* #choose-a-reference */}

| Je hebt nodig | Begin hier |
| --- | --- |
| Een entiteits-ID of attribuut | [Zoek en filter de entiteitscatalogus](#find-an-entity) |
| Waarde van vlag of sessiefase bijhouden | [Statuswaarden en terminologie](/reference/values) |
| Een trigger in de automatiseringseditor | [Apparaattriggers](/reference/device-triggers) |
| Een gebeurtenispayload | [Gebeurtenissen](/entities/events) |
| Een Race Control-log wissen of een radiofragment uitschrijven | [Acties](/reference/actions) |
| Hulpwaarden en kalibratie voor Live Delay | [Bedieningselementen voor Live Delay](/reference/live-delay-controls) |
| Selectors, knoppen en mediaspeleracties voor replay | [Replay-bediening](/reference/replay-controls) |
| Token-, replay- of verbindingsgezondheid | [Diagnostiek](/entities/diagnostics) |
| Directe kaartgegevens zonder sensors-entiteiten | [Kaartgegevensprotocol](/reference/card-data-api) |
| Een werkend automatiseringsvoorbeeld | [Automatiseringsrecepten](/automation#yaml-examples) |

### Bediening {/* #controls */}

- [Bedieningselementen voor Live Delay](/reference/live-delay-controls): hulpfuncties en kalibratie.
- [Replay-bediening](/reference/replay-controls): sessieselectors, knoppen en afspeelacties.

## Entiteits-ID's {/* #entity-ids */}

De referenties tonen de standaard-ID's voor nieuwe installaties. Je weergavenamen kunnen vertaald zijn, en oudere installaties of hernoemde entiteiten kunnen andere ID's gebruiken. Controleer **Instellingen > Apparaten & diensten > Entiteiten** voordat je een voorbeeld kopieert. Selecteer de entiteit uit je eigen installatie wanneer je een sjabloon, kaart of automatisering gebruikt.

Als je F1 Sensor voor het eerst instelt, begin dan met [Installatie](/getting-started/installation) en [Configuratie](/getting-started/add-integration).

## Welke weerentiteit? {/* #which-weather-entity */}

| Je wilt | Kies |
| --- | --- |
| Native Home Assistant-voorwaarden en uur-, dag- of tweemaal-daagse voorspellingen | [Volgend Race Weer](/entities/next-race-weather) (`weather.f1_weather`) |
| Compacte huidige/race-start-voorspellingsattributen voor sjablonen of bestaande dashboards | [Weeroverzicht](/entities/weather-summary) (`sensor.f1_weather`) |
| Waarnemingen die tijdens de sessie worden gepubliceerd, inclusief baantemperatuur | [Baanweer](/entities/track-weather) (`sensor.f1_track_weather`) |
| Het regenrisico-percentage dat Race Control voor een specifieke sessie publiceert | [Sessieregenrisico](/entities/session-rain-risk) (`sensor.f1_session_rain_risk`) |

Sessieregenrisico, gedetecteerde regen en de voorspelling van de weerprovider zijn verschillende waarnemingen. Een ontbrekend bericht over regenrisico betekent niet `0 %`.

## Welke sessieklok? {/* #which-session-clock */}

| Je wilt | Kiezen |
| --- | --- |
| Verstreken tijd op de beschikbare sessieklok | [Verstreken sessietijd](/entities/session-time-elapsed) |
| Nog resterende geplande sessietijd | [Resterende sessietijd](/entities/session-time-remaining) |
| Aftelling tot drie uur na de geregistreerde race-start | [Drie-uurslimiet van de race](/entities/race-three-hour-limit) |
| Voortgang van race of sprint gemeten in ronden | [Raceronde](/entities/race-lap) |

De klokken volgen hun gedocumenteerde bron- en beschikbaarheidsregels. Een Safety Car betekent op zichzelf niet dat een klok pauzeert, en een tijdsinschatting voorspelt geen officiële beslissing om de race te beëindigen.

## Beschikbaarheid vóór probleemoplossing {/* #availability-before-troubleshooting */}

Live entiteiten zijn afhankelijk van de sessie en gegevensbron. [Beschikbaarheid van livegegevens](/entities/live-data#availability-model) en [F1TV Auth](/features/f1tv-auth) leggen normale wachttijden of niet-beschikbare statussen uit. Schema's en voltooide resultaten hebben een apart updategedrag, gedocumenteerd op elke pagina.
