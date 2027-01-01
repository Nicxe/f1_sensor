---
id: live-data
title: "Livegegevens-entiteiten"
description: "Vind live entiteiten voor F1-sessies, coureurs, circuits en raceleiding met links naar hun volledige referenties."
---

import {EntityCatalog} from '@site/src/components/Docs';

Zoek individuele live sensoren op voor sjablonen en automatiseringen. Om de timingtabel op je dashboard te zetten, [stel Live Timing in](/features/live-timing).

## Beschikbaarheidsmodel {/* #availability-model */}

De meeste live-entiteiten hebben **Schakel de live F1 API in** nodig in [Configuratie](/getting-started/add-integration). Wanneer het schema een pauze tussen sessies of het einde van het seizoen bevestigt, tonen live waarnemingen zoals weer op het circuit, vlaggen en rondeaantal `unknown`. Home Assistant telt deze entiteiten als beschikbaar in Integratiegezondheid. Driver List bewaart de laatst bekende gegevens voor dashboardgrafieken.

Als een verwachte gegevensbron tijdens een live sessie niet meer reageert, krijgen de bijbehorende metingen de status `unavailable`. De documentatie van afzonderlijke entiteitsreferenties beschrijft de toegangsvereisten en welke sessies een meting leveren. Gebruik voor automatiseringen die een bruikbare meting nodig hebben `has_value(entity_id)`. Volg voor een actie aan het einde van een sessie de fasen van Session Status. Een automatisering die alleen let op `unavailable` zal niet langer afgaan voor een bevestigde geplande pauze.

| Gegevensmodus | Wat te verwachten |
| --- | --- |
| Openbare live timing | Sessiestatus, circuitstatus, Safety Car, Race Control, weer, coureurstiming, banden, top drie en bevestigde incidentdetectie |
| Optionele F1TV-auth | Extra livegegevens zijn afhankelijk van tokenacceptatie, de rechten van je account en de streams die voor de sessie zijn gepubliceerd |
| Replay Mode | Gegevens van voltooide sessies worden via dezelfde entiteiten afgespeeld wanneer het archief die bevat |

[De beschikbaarheid van F1TV](/features/f1tv-auth) vergelijkt anonieme toegang, een gratis account en een betaald account. Een geldig token garandeert niet elke extra live feed. [Track Map](/features/track-map) is een dashboardfunctie, geen normale Home Assistant-entiteit. De onofficiële live timing-API kan zonder kennisgeving wijzigen.

## Referentie: enumwaarden {/* #reference-enum-values */}

Vind [circuitvlaggen, sessiefasen, bandensamenstellingen en timingmodi](/reference/values) in de referentie voor waarde van de status.

:::info[Entiteits-ID's en weergavenamen]
De links gebruiken standaard entiteits-ID's. Weergavenamen kunnen worden vertaald, en oudere of hernoemde entiteiten kunnen andere ID's hebben. Selecteer de entiteit uit je installatie wanneer je een voorbeeld kopieert.
:::

## Samenvatting van entiteiten {/* #entities-summary */}

Zoek op naam, standaard entiteits-ID of attribuut. Open een willekeurig resultaat voor de volledige status, velden, voorbeelden en beperkingen.

<EntityCatalog scope="live">
<span id="session-status"></span>
<span id="current-session"></span>
<span id="session-time-elapsed"></span>
<span id="session-time-remaining"></span>
<span id="race-three-hour-limit"></span>
<span id="track-status"></span>
<span id="safety-car"></span>
<span id="on-track-incident"></span>
<span id="possible-on-track-incident"></span>
<span id="race-lap"></span>
<span id="track-weather"></span>
<span id="session-rain-risk"></span>
<span id="driver-list"></span>
<span id="pit-stops"></span>
<span id="team-radio"></span>
<span id="current-tyres"></span>
<span id="tyre-statistics"></span>
<span id="favorite-driver"></span>
<span id="driver-positions"></span>
<span id="starting-grid"></span>
<span id="grid-context-and-source"></span>
<span id="weekend-flow"></span>
<span id="top-three"></span>
<span id="race-control"></span>
<span id="track-limits"></span>
<span id="investigations"></span>
<span id="championship-prediction-drivers"></span>
<span id="championship-prediction-teams"></span>
<span id="formation-start"></span>
<span id="overtake-mode"></span>
<span id="straight-mode"></span>
</EntityCatalog>

## Blader door alle referentieonderwerpen {/* #browse-all-reference-topics */}

De [complete referentiecatalogus](/reference/overview) bevat alle gegevensbronnen, eventpayloads, apparaattriggers en afspeelbedieningen.
