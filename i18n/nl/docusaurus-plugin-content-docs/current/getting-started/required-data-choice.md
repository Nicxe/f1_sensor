---
id: required-data-choice
title: "Upgraden naar automatische kaartgegevens"
sidebar_label: "Kaartgegevens na een update"
description: "Bestaande F1 Sensor-installaties blijven werken terwijl kaartgegevens automatisch worden en sensorkeuzes optioneel blijven."
---

Na het bijwerken start F1 Sensor normaal met je bestaande sensorkeuzes, instellingen en authenticatie. De modulaire F1 Sensor-kaart krijgt automatisch de gegevens die zijn modules nodig hebben. Je hoeft geen upgradekeuze te bevestigen of kaartgegevens te selecteren.

## Lees de informatiemelding {/* #read-the-information-notification */}

Een eenmalige melding die je kunt wegklikken legt de automatische kaartgegevens uit en linkt naar de integratie-instellingen. Je integratie blijft normaal gegevens verzamelen en bijwerken zolang het bericht zichtbaar is.

![Wegklikbare informatie over automatische kaartgegevens in Home Assistant](/img/features/card-data-automatic-notification.png)

Het wegklikken ervan, inclusief **Dismiss all**, laat je configuratie ongewijzigd. Het bericht verschijnt niet opnieuw na 24 uur, herladen of opnieuw opstarten. Nieuwe installaties bevestigen hun gewone installatie-instellingen en ontvangen deze upgrade-melding niet.

## Optioneel sensoren verminderen {/* #optionally-reduce-sensors */}

1. Open **Instellingen → Apparaten & diensten → F1 Sensor**.
2. Selecteer je installatie en kies **Configureren**.
3. Pas **Ingeschakelde sensoren** aan als je minder entiteiten in Home Assistant wilt.
4. Controleer en bevestig eventuele verwijderde sensoren.

![Sensorinstellingen zonder een aparte selectie van kaartgegevens](/img/features/card-data-automatic-settings.png)

De afbeeldingen tonen een ontwikkelinstallatie van Home Assistant.

Behoud sensoren die worden gebruikt door sjablonen, automatiseringen, standaardkaarten en oudere F1-kaarten. Het verwijderen ervan kan ervoor zorgen dat die onderdelen niet meer werken. De modulaire kaart kan zijn gegevens rechtstreeks blijven lezen.

Normaal uitschakelen van een Home Assistant-entiteit behoudt metagegevens van het register. Een sensor verwijderen via de integratieselectie kan de registervermelding verwijderen; het opnieuw aanmaken ervan kan aangepaste namen of entiteits-ID's wijzigen. Zie [Automatische kaartgegevens en optionele sensoren](/features/card-data-and-sensors).

## Bestaande toegang en bescherming {/* #existing-access-and-protection */}

Automatische kaartgegevens schakelen live timing of geverifieerde toegang niet in. Je live-instellingen, F1TV-toegang, No Spoiler Mode, Live Delay en afspeelregels blijven van kracht. De verzameling volgt de bestaande sessievensters.
