---
id: favorite-driver
title: "Volg je favoriete coureur"
sidebar_label: "Favoriete coureur"
description: "Selecteer één coureur en gebruik zijn positie, timing en pitactiviteit in dashboards en automatiseringen."
---

Selecteer één coureur om hun positie en timing te volgen. Je kunt een automatisering activeren wanneer ze een plek winnen, de pits ingaan of uitvallen.

## Inschakelen en selecteren {/* #enable-and-select */}

1. Open **Instellingen → Apparaten en diensten → F1 Sensor → Opnieuw configureren**.
2. Schakel **Live F1 API inschakelen** in en selecteer **Favoriete coureur (live)** onder **Ingeschakelde sensoren**.
3. Open het **Drivers**-apparaat en zoek `select.f1_favorite_driver`.
4. Kies de drieletterige afkorting van de coureur wanneer de coureurslijst beschikbaar is.

De functie is optioneel voor zowel nieuwe als bestaande installaties. Je selectie wordt opgeslagen voor deze integratie-ingang en na een herstart hersteld. Selecteer **Geen coureur** om deze te wissen.

## Voeg het toe aan een dashboard {/* #add-it-to-a-dashboard */}

Gebruik `sensor.f1_favorite_driver` in een standaard Home Assistant-entiteitskaart. De status is de positie van de geselecteerde coureur; de attributen voegen timing-, band-, pit- en teamdetails toe. De sensor kan niet beschikbaar zijn totdat de geselecteerde coureur in timinggegevens verschijnt.

```yaml
type: entities
entities:
  - select.f1_favorite_driver
  - sensor.f1_favorite_driver
```

Gebruik je bestaande entiteits-ID's als Home Assistant andere heeft toegewezen.

## Favoriete coureur of Focus coureur? {/* #favorite-driver-or-focus-driver */}

**Favoriete coureur** wordt opgeslagen door de integratie en stuurt deze sensor en de bijbehorende automatiseringstriggers aan. De **Focus driver** van de kaart is een browser-dashboardselectie die door ondersteunde modules wordt gebruikt. Het wijzigen van het ene verandert het andere niet automatisch. Gebruik [gedeelde kaartfocus](/cards/shared-options#choose-layout-and-shared-focus) om browsersselecties te coördineren of [Timing coureurgegevens](/cards/timing#compare-driver-details) om coureurs te bekijken zonder de focus te wijzigen.

## Reageer op de sessie van die coureur {/* #react-to-that-drivers-session */}

Wanneer je een apparaatautomatisering maakt op het **Drivers**-apparaat, kies je een Favoriete coureur-trigger voor positie gewonnen/verloren, de pits in/uit gegaan of uitgevallen. Begin met één trigger en een eenvoudige melding, en voeg daarna je gebruikelijke aanwezigheid- of tv-voorwaarden toe.

De triggers volgen [Live Delay](/features/live-delay). Afgespeelde wijzigingen kunnen acties opnieuw activeren na terugspoelen; behandel ze niet als een unieke live waarschuwing.

## Als er geen coureurgegevens verschijnen {/* #if-no-driver-data-appears */}

Controleer of de functie en livegegevens zijn ingeschakeld, een coureur is geselecteerd en een live- of replay-sessie die coureur bevat. Het selecteren van een naam creëert geen historische timing die de bron niet heeft gepubliceerd.

Zie de [entiteitsreferentie](/entities/favorite-driver) en [apparaattriggers](/reference/device-triggers) voor exacte velden en gedrag.
