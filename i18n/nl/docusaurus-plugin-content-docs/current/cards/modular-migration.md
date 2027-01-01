---
id: modular-migration
title: "Ga over naar de F1 Sensor-kaart"
sidebar_label: "Migreer oudere kaarten"
description: "Vervang uitgefaseerde dashboardkaarten voor enkelvoudige doeleinden en vind het gearchiveerde kaartpakket."
toc_max_heading_level: 2
---

F1 Sensor 7.0 wordt geleverd met één dashboardkaart, `custom:f1-sensor-card`. Een upgrade laat je opgeslagen dashboardconfiguratie intact. Een dashboardtegel die nog steeds een uitgefaseerd kaarttype gebruikt, toont een ontbrekend aangepast element, tenzij je die kaart apart installeert.

<span id="convert-an-existing-card" />
<span id="read-the-conversion-review" />
<span id="restore-or-export-the-original" />

## Voor het upgraden {/* #before-upgrading */}

Maak een back-up van je dashboard. Als je geïnstalleerde versie in de oude card-editor nog **Review conversion** aanbiedt, dupliceer de kaart dan en converteer de kopie. Controleer de gewijzigde instellingen en aangepaste entiteitsbronnen, sla de modulaire kaart op en vergelijk beide tegels voordat je het origineel verwijdert. Reeds geconverteerde kaarten gebruiken `custom:f1-sensor-card` en kunnen zo blijven.

<span id="build-the-replacement-manually" />
<span id="finish-the-new-configuration" />

## Na het upgraden {/* #after-upgrading */}

Voeg een **F1 Sensor**-kaart toe naast de oude tegel. Kies de dichtstbijzijnde [preset](/cards/modular#start-with-a-preset) en selecteer de modules hieronder. Controleer je installatie, kolommen, driverfilters en uiterlijk voordat je opslaat. Behoud de YAML van de oude tegel totdat je het resultaat hebt vergeleken.

Om de buiten gebruik gestelde kaarten te blijven gebruiken, volg je de installatie-instructies in het [bevroren standalone-archief](https://github.com/Nicxe/f1-sensor-live-data-card). De README bevat de geteste versies en de resource-URL. Het archief heeft geen doorlopend onderhoud en geen garantie op compatibiliteit met toekomstige releases.

<span id="understand-what-the-converter-creates" />

## Kies vervangende modules {/* #choose-replacement-modules */}

| Voormalige kaart | Voorgestelde modules |
| --- | --- |
| Weekend Hub | Overzicht, sessietijdlijn, strategie-analyse, gevechten en positiewijzigingen, replay-telemetrie |
| Volgende race | Overzicht, schema, huidige weersomstandigheden en voorspelling voor de race-start |
| Raceweer | Huidige weersomstandigheden en voorspelling voor de race-start |
| Seizoenskalender | Schema met het hele seizoen geselecteerd |
| Live sessie | Overzicht en baanweer |
| Training, kwalificatie of racetiming | Timing, met pitstops toegevoegd voor de raceweergave |
| Startopstelling | Resultaten in startopstellingsmodus |
| Race Control | Race Control |
| FIA-documenten | FIA-documenten |
| Onderzoeken of baanlimieten | Incidenten in de overeenkomende weergave |
| Bandenstatistieken | Banden in statistiekenmodus |
| Pitstops | Pitstops en banden |
| Rondetijden van coureurs | Timing met gap-controls |
| Resultaten | Resultaten en historisch archief |
| Sessiearchief of voortgang van rondepositie | Historisch archief in de overeenkomende weergave |
| Kampioenschap voor coureurs of constructeurs | Kampioenschap voor coureurs of teams |
| Seizoensverloop | Seizoensverloop |
| Afspeelbediening | Terugspelen |
| Kaart van het circuit | Kaart van het circuit |
