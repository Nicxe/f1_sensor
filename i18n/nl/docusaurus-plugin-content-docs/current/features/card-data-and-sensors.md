---
id: card-data-and-sensors
title: "Automatische kaartgegevens en optionele sensoren"
sidebar_label: "Kaartgegevens en sensoren"
description: "Voeg F1 Sensor-kaartmodules toe zonder gegevensbronnen te kiezen of bijpassende Home Assistant-sensoren aan te maken."
---

De [F1 Sensor-kaart](/cards/modular) haalt automatisch gegevens op voor de modules die je toevoegt. Je kunt deze gebruiken zonder de bijbehorende datasensoren. Er is geen kaartgegevenschecklist in de integratie-instellingen.

## Kies modules en sensoren onafhankelijk van elkaar {/* #choose-modules-and-sensors-independently */}

Kies de modules die je wilt in de kaarteditor. F1 Sensor deelt hun gegevensbronnen en caches tussen kaarten en Home Assistant-sensoren.

Gebruik **Instellingen → Apparaten en diensten → F1 Sensor → Configureren → Ingeschakelde sensoren** om de entiteiten te kiezen die je in Home Assistant wilt. Deze keuzes dienen voor automatiseringen, sjablonen, standaardkaarten en oudere F1-kaarten. Ze beperken de gegevens die beschikbaar zijn voor de modulaire kaart niet.

Nieuwe installaties behouden de bestaande standaard sensorselectie. Bestaande installaties behouden hun sensorkeuzes na een update. Je kunt optioneel een kleine selectie behouden, zoals Race week, sessiestatus, circuitstatus, Safety car en aantal raceronden.

## Behoud automatiseringsentiteiten {/* #keep-automation-entities */}

Houd elke entiteit die door een automatisering, template of oudere dashboardkaart wordt gebruikt geselecteerd. Directe kaartgegevens maken een verwijderde entiteit niet opnieuw aan. Standaard-entiteit-ID's in de documentatie zijn voorbeelden: gebruik je eigen registry-ID's.

Het uitschakelen van een entiteit in Home Assistant behoudt de registry-metadata. Het verwijderen ervan via de sensorselectie van de integratie kan de registryvermelding verwijderen. Deze later opnieuw aanmaken kan een aangepaste naam of entiteit-ID wijzigen. Een controle toont verwijderde sensoren en vereist bevestiging voordat een verkleinde selectie wordt opgeslagen.

## Verzameling volgt behoefte {/* #collection-follows-need */}

Statische bronnen worden opgehaald wanneer een actieve sensor of kaartmodule ze nodig heeft en hergebruiken de bestaande caches. Meerdere kaarten delen dezelfde bronnen. Het sluiten van de laatste kaart geeft de listeners op aanvraag vrij wanneer geen andere verbruiker ze nodig heeft.

Noodzakelijke sessiegeschiedenis, inclusief timing, Race Control en Team Radio, blijft verzamelen binnen de bestaande sessievensters van de integratie wanneer live timing is ingeschakeld. Je kunt het dashboard later openen zonder een aparte gegevensselectie te maken. Gegevens die de bron nooit heeft geleverd, kunnen niet worden hersteld.

## Beschikbaarheid en bescherming {/* #availability-and-protection */}

Livegegevens vereisen dat live timing is ingeschakeld. Geauthenticeerde functies vereisen geldige F1TV-toegang. Het kiezen van een module schakelt deze instellingen nooit automatisch in. Zie [Beschikbaarheid van gegevens](/features/f1tv-auth).

No Spoiler Mode, Live Delay en afspeelregels gelden ook voor directe gegevens. Wanneer gegevens worden geblokkeerd of niet beschikbaar zijn, leest de kaart niet stilzwijgend een oude sensorwaarde in plaats daarvan.

## Een bestaande installatie bijwerken {/* #updating-an-existing-installation */}

Updates starten normaal met je bestaande sensorkeuzes. Een eenmalige melding die je kunt wegklikken legt de automatische kaartgegevens en de optionele sensorinstellingen uit. Er is geen configuratiewijziging vereist. Zie [Overstappen op automatische kaartgegevens](/getting-started/required-data-choice).

## Gegevens zonder standings-sensoren {/* #data-without-standings-sensors */}

De ontwikkelinstantie hieronder toont gepubliceerde coureursstanden terwijl beide standings-sensoren zijn uitgeschakeld in Home Assistant en ontbreken in de state machine. De [voorbeeldweergave in de kaarteditor](/img/features/card-data-automatic-constructors.png) gebruikt **Actual data** onder dezelfde voorwaarden.

![Coureursstanden worden rechtstreeks gelezen terwijl de standings-sensoren zijn uitgeschakeld](/img/features/card-data-automatic-standings.png)
