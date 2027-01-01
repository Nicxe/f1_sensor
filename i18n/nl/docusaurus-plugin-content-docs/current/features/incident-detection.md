---
id: incident-detection
title: "Begrijp incidentmeldingen"
sidebar_label: "Incidentmeldingen"
description: "Gebruik conservatieve meldingen voor stilstaande auto's, begrijp betrouwbaarheid en fasen, en kies notificatiefilters."
---

import {FlowSteps} from '@site/src/components/Docs';

Incident Detection identificeert waarschijnlijk stilstaande auto's en incidenten op de baan op basis van live of herhaalde timingcontext. Het is ontworpen voor neutrale meldingen, dashboardindicatoren en automatiseringen die moeten reageren wanneer een sessie mogelijk een waarschuwing-relevant evenement bevat.

:::warning[Geen crashdetectie]
Incident Detection bewijst niet dat er een crash is gebeurd. Gebruik neutrale formuleringen zoals "mogelijk incident op de baan" of "coureur kan op de baan zijn gestopt" tenzij Race Control expliciet meer zegt.
:::

## Begin met een melding {/* #start-with-a-notification */}

Gebruik de [Incident Notifications-blauwdruk](/blueprints/incident-notifications) om een doel in te stellen en de conservatieve standaardwaarden te behouden. Publieke live timing ondersteunt bevestigde meldingen; extra authenticatie is niet vereist voor de basisworkflow.

## Wat het detecteert {/* #what-it-detects */}

F1 Sensor zoekt naar signalen van stilstaande auto's en incidenten op de baan op basis van openbare timing, Track Status, Race Control-berichten en optionele geauthenticeerde autogegevens. Dezelfde waarschuwing kan staan voor een stilstaande auto, spin, technisch defect, stilstand door een rode vlag of een andere neutrale situatie op de baan.

Bevestigde incidentdetectie werkt zonder F1TV Auth. Optionele [F1TV Auth](/features/f1tv-auth) kan eerdere kandidaatsignalen verbeteren wanneer extra live autogegevens beschikbaar zijn, en [Track Map](/features/track-map) kan optionele locatiedetails toevoegen wanneer het verse positiedata heeft.

## Wat het niet detecteert {/* #what-it-does-not-detect */}

Incident Detection classificeert crashernst, medische respons, schade, schuld of straffen niet. Het vervangt ook geen officiële Race Control-berichten.

Vrije trainingen bevatten van nature langzaam rijden, pitwerk, installatie­ronden en testprocedures, dus meldingen voor trainingen moeten conservatief blijven.

## Betrouwbaarheid en fasen {/* #confidence-and-phases */}

<FlowSteps label="Verloop van een incident" steps={[
  {title: "Mogelijk", description: "Een eerste aanwijzing voor een incident vereist meer bewijs."},
  {title: "Bevestigd", description: "Er zijn voldoende aanwijzingen voor een gewone, neutrale melding. Updates kunnen meer context geven."},
  {title: "Voorbij", description: "Het actieve incident lijkt voorbij te zijn."},
]} />

Deze labels beschrijven betrouwbaarheid en levenscyclus, niet crashernst. Een update voegt informatie toe aan een bestaand incident.


| Fase | Betekenis |
| --- | --- |
| `candidate` | Vroeg mogelijk incident. Handig voor geavanceerde dashboards of opt-inmeldingen |
| `confirmed` | Sterk genoeg bewijs voor een normale melding voor eindgebruikers |
| `updated` | Nieuwe informatie voor hetzelfde `incident_id`, zoals hogere betrouwbaarheid |
| `cleared` | Het incident lijkt voorbij te zijn |

| Betrouwbaarheid | Betekenis |
| --- | --- |
| `low` | Zwak of vroeg signaal, normaal niet zichtbaar voor de gebruiker |
| `medium` | Redelijke stilstaande-auto- of incidentkandidaat |
| `high` | Sterke context uit stilstandstiming, Track Status, Safety Car, rode vlag, Race Control of verse Track Map-ondersteuning |

## Entiteiten en gebeurtenissen {/* #entities-and-events */}

| Oppervlak | Doel |
| --- | --- |
| `binary_sensor.f1_on_track_incident` | Schakelt in wanneer ten minste één bevestigd incident actief is |
| `binary_sensor.f1_possible_on_track_incident` | Schakelt in voor kandidaat-, bevestigde of bijgewerkte incidenten |
| `f1_sensor_incident` gebeurtenis | Gebeurtenis voor de volledige levenscyclus voor meldingen en automatiseringen |
| Apparaattriggers | Gebruikersvriendelijke triggers voor mogelijke en bevestigde incidentwijzigingen |

Apparaattriggers omvatten:

- `possible_on_track_incident_detected`
- `possible_on_track_incident_cleared`
- `on_track_incident_detected`
- `on_track_incident_cleared`

Gebruik de [`f1_sensor_incident` gebeurtenis](/entities/events#on-track-incident) wanneer je één melding per incidentupdate nodig hebt. Gebruik de binaire sensoren wanneer je alleen een actieve status nodig hebt voor dashboards, lampen of eenvoudige voorwaarden.

## Openbaar live gedrag zonder F1TV Auth {/* #public-live-behavior-without-f1tv-auth */}

Zonder F1TV Auth kan F1 Sensor nog steeds bevestigde waarschuwingen voor waarschijnlijk stilstaande auto’s en incidenten op de baan detecteren op basis van openbare live timing. Hiervoor worden de openbare timingstatus, Track Status en context van Race Control gebruikt.

Dit is het aanbevolen basisgedrag voor de meeste gebruikers, omdat het niet afhankelijk is van tokens of extra live-authgegevens.

## Verbeteringen met F1TV Auth {/* #improvements-with-f1tv-auth */}

Wanneer F1TV Auth is geconfigureerd en extra live-autogegevens beschikbaar zijn, kan F1 Sensor eerdere `candidate` signalen genereren op basis van beweging van auto’s met lage snelheid of stilstand. Deze kandidaten worden gecorreleerd met gele vlag, Virtual Safety Car, Safety Car of rode vlag-context.

Kandidaten zijn eerder en minder zeker dan bevestigde waarschuwingen. Houd kandidaatmeldingen opt-in en conservatief, vooral voor oefensessies.

## Context van Track Map-locatie {/* #track-map-location-context */}

Wanneer live- of replay-Track Map-gegevens beschikbaar zijn, kunnen incidentgebeurtenissen optionele locatiecontext bevatten, zoals een korte beschrijving, een benaderd baansegment, pitlane-status en of de locatie vers of verouderd is.

Een benaderd segment is een van drie gelijke lengtes van de omtrek van de kaart, niet een officieel timingsector. De gebeurtenis toont `approximate_track_third` en `sector_basis`; het oudere `sector`-veld en `track_map_sector_*`-signalen blijven compatibiliteitsaliassen voor geometrisch gebaseerde derden. Verouderde of ambiguë locatiedata, en geometrie die expliciet bij een ander circuit hoort, leveren geen huidige benaderde sectie op in de beschrijving. Onbewerkte positiecoördinaten zijn niet opgenomen in incidentgebeurtenissen.

Locatiecontext kan de betrouwbaarheid verbeteren of duidelijke fout-positieven in de pitlane onderdrukken wanneer de gegevens recent genoeg zijn. Het is niet vereist voor incidentdetectie.

## Meldingssjabloon {/* #notification-blueprint */}

Het [Incident Notifications-sjabloon](/blueprints/incident-notifications) is het aanbevolen startpunt voor meldingen. De standaardinstellingen zijn conservatief:

- Fasen: `confirmed` en `updated`
- Betrouwbaarheid: `medium` en `high`
- Sessies: Race, Sprint en Kwalificatie
- Training: standaard uitgesloten
- Kandidaatmeldingen: standaard uitgesloten

Schakel kandidaat- of trainingsmeldingen alleen in wanneer je het hogere ruisrisico begrijpt.

## Goede formulering voor automatiseringen {/* #good-automation-wording */}

Gebruik neutrale bewoordingen in automatiseringen:

```text
Possible on-track incident: GAS may have stopped
```

Vermijd formuleringen die een crash claimen, tenzij Race Control die term expliciet gebruikt.

## Beperkingen {/* #limitations */}

- Incident Detection is een best-effort-functie en is afhankelijk van upstream live timing- of replaygegevens.
- Het kan incidenten missen als timing- of Race Control-gegevens vertraagd of onvolledig zijn.
- Het kan fout-positieven opleveren tijdens langzaam rijden, pitsequenties, rode vlaggen, testen of het vooruit- en terugspoelen van een replay.
- Kandidaatmeldingen uit extra live-autogegevens vereisen F1TV Auth tijdens livesessies.
- Locatiecontext vereist verse Track Map-gegevens, live met F1TV Auth of vanuit Replay Mode wanneer gearchiveerde gegevens beschikbaar zijn.

## Gerelateerde pagina's {/* #related-pages */}

- [Incidentgebeurtenissen](/entities/events#on-track-incident)
- [Live Data-entiteiten](/entities/on-track-incident)
- [Incidentmeldingen blueprint](/blueprints/incident-notifications)
- [Automatiseringsvoorbeelden](/automation#possible-on-track-incident-notification)
- [F1TV Auth](/features/f1tv-auth)
- [Track Map](/features/track-map)
