---
id: overview
title: "Een probleem vinden en oplossen"
description: "Begin bij het symptoom, onderscheid wachten op gegevens van een configuratieprobleem, en verzamel nuttige F1 Sensor-logs."
---

Een stille timingtabel tussen sessies is normaal. Begin tijdens een sessie met [de live datacontroles](#no-live-updates).

## Waar te beginnen {/* #where-to-start */}

- **Integratie ontbreekt.** [Rond de installatie af](/getting-started/installation) en start Home Assistant opnieuw op.
- **Kaart ontbreekt.** Vernieuw de browser na de herstart en [controleer vervolgens de kaartresource](/cards/installation#card-loading-checks).
- **Lege module.** Bevestig de geselecteerde installatie en [controleer de gegevensvereisten van de module](/features/card-data-and-sensors).
- **Automatisering werkt niet meer.** [Controleer de entity-ID](#missing-entity-or-old-card) en bevestig dat de sensor nog steeds is geselecteerd.
- **Geen auto’s op Track Map.** [Lees de kaartstatus](/features/track-map#status-messages) om toegang en positiedata te controleren.
- **Timing loopt voor op tv.** [Stel Live Delay](/features/live-delay) in voor je uitzending.
- **Replay ontbreekt.** [Controleer het jaar en vernieuw de lijst](#a-replay-session-is-missing).
- **Bevroren resultaten.** Controleer of [No Spoiler Mode](/features/no-spoiler-mode) nog steeds aan staat.
- **Koppelen mislukt.** Houd het oorspronkelijke tabblad actief en [controleer of de link is verlopen](/help/f1tv-token-helper#troubleshooting).
- **Waarschuwing van de Recorder.** [Controleer grote attributen](/help/issues) op resultsensoren.

## Geen live updates {/* #no-live-updates */}

Als je geen livegegevens ziet, probeer dan eerst **voorbeeldgegevens** in de kaarteditor. Een werkende demo bevestigt dat de kaart kan worden weergegeven. Daarmee wordt de live feed niet gecontroleerd.

1. Open F1 Sensor **Opnieuw configureren** en bevestig dat **Live F1 API inschakelen** aan staat.
2. Controleer voor modulaire kaarten de geselecteerde installatie en de module-uitleg. Hun automatische gegevens vereisen geen overeenkomende sensoren. Bevestig voor een automatisering, template, standaardkaart of oudere F1-kaart dat de vereiste entiteiten zijn geselecteerd.
3. Lees de sessiecontext van de kaart, of `sensor.f1_current_session` en `sensor.f1_session_status` indien geselecteerd. Tussen sessies laten sommige live waarnemingen `unknown` zien. Tijdens een sessie kan `unavailable` betekenen dat een verwachte feed niet meer reageert.
4. Controleer `switch.f1_no_spoiler_mode`. Als dit aan staat, is live levering bewust gestopt.
5. Als Replay Mode actief is, stop deze dan wanneer je wilt terugkeren naar live timing.
6. Controleer voor een geverifieerde functie `sensor.f1_f1tv_token_status` en de [beschikbaarheidsmatrix](/features/f1tv-auth#availability-matrix).

Als een diagnostische entiteit is uitgeschakeld of een andere ID heeft, vind deze dan in de entiteitenlijst van de integratie voordat je een verwijzing naar je dashboard kopieert.

## Een replay-sessie ontbreekt {/* #a-replay-session-is-missing */}

1. Controleer het geselecteerde jaar in `select.f1_replay_year`.
2. Vernieuw de sessielijst met `button.f1_replay_refresh`.
3. Controleer `sensor.f1_replay_status` op `index_error` of `download_error`.
4. Als de sessie net is beëindigd, probeer het later opnieuw. Formula 1 bepaalt wanneer gearchiveerde timing beschikbaar komt.

Zie [Replay Mode](/features/replay-mode#using-replay-mode) voor laden en afspelen, en [afspeelbediening](/reference/replay-controls#replay-status-sensor) voor statusvelden.

## Ontbrekende entiteit of oude kaart {/* #missing-entity-or-old-card */}

De modulaire F1 Sensor-kaart ontdekt gegevens uit de geselecteerde installatie. Er hoeft niet voor elke module een entiteit ingeschakeld te zijn.

Standaardkaarten, oudere F1-kaarten, templates en automatiseringen gebruiken echte entity-ID’s, die kunnen afwijken van de voorbeelden. Gebruik de ID die wordt getoond in **Settings → Devices & services → Entities**. Controleer [je sensorselecties](/getting-started/add-integration) als deze ontbreekt.

Start na het bijwerken Home Assistant opnieuw op en vernieuw de browser. Volg de [migratiegids](/cards/modular-migration) als je de oude zelfstandige kaart hebt gebruikt. Bevestig dat de meegeleverde kaart werkt voordat je oude resources verwijdert.

## Werkt het nog steeds niet? {/* #still-not-working */}

[Verzamel debuglogs](/help/debug-logging), reproduceer het probleem één keer en [kies het juiste ondersteuningskanaal](/help/contact). Vermeld de versies van F1 Sensor en Home Assistant, sessie/mode, verwacht resultaat en werkelijk resultaat. Controleer bestanden op inloggegevens voordat je ze deelt.

Blader voor korte antwoorden door de [FAQ](/help/faq).
