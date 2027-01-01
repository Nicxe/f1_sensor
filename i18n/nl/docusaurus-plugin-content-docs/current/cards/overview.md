---
id: cards-overview
title: "F1 Sensor-dashboardkaart"
sidebar_label: "Zoek een module"
description: "Bouw één Formula 1-dashboardkaart met presets en configureerbare modules."
---

import {ModuleCatalog, Figure} from '@site/src/components/Docs';
import {cardsCatalog} from '@site/src/data/cardsCatalog';
import ModuleBookmarks from '@site/src/components/ModuleBookmarks';

Kies een preset voor een compleet dashboard of voeg afzonderlijke modules toe aan de **F1 Sensor**-kaart. [Bouw en configureer de kaart](/cards/modular) in de visuele editor.

<span id="module-options-and-data-notes" />

## Zoek een module {/* #find-a-module */}

<ModuleBookmarks />

Bewerk je kaart, selecteer **Module toevoegen**, kies de module en sla op. Gebruik de onderstaande lijst voor instellingen en gegevensvereisten.

<ModuleCatalog cards={cardsCatalog} />

<span id="adding-cards" />
<span id="bundled-installation" />
<span id="installation" />

## Voeg je eerste kaart toe {/* #add-your-first-card */}

Open **Dashboard bewerken → Kaart toevoegen → F1 Sensor**. Selecteer de installatie als je er meerdere hebt. De editor opent op **Je eigen bouwen**. Kies **Raceweekend** om een planning tussen sessies te zien of **Volg de sessie** voor [live timing](/features/live-timing).

<Figure src="/img/cards/f1-sensor-race-weekend.png" width={355} height={480} alt="De F1 Sensor-kaart Race weekend met de Grand Prix van Azerbeidzjan, het circuit, de aftelklok en het tijdschema." caption="De voorinstelling Race weekend in Home Assistant." />

Voor een YAML-dashboard is dit de kleinste werkende configuratie.

```yaml
type: custom:f1-sensor-card
```

Met één F1 Sensor-installatie ontdekt de kaart deze automatisch en vraagt gegevens voor de modules op. Overeenkomende sensoren zijn optioneel voor modules. Laat ze ingeschakeld voor automatiseringen, sjablonen, standaardkaarten en oudere F1-kaarten.

<span id="available-cards" />
<span id="card-reference" />

<span id="choose-which-cards-to-install" />

## Installatie van dashboardkaart {/* #dashboard-card-installation */}

**Het installeren van de F1 Sensor-dashboardkaart** in de integratie-instellingen regelt de registratie van de modulaire kaart. Schakel dit uit als je alleen de entiteiten en automatiseringen gebruikt. Zie voor dashboards met een ouder kaarttype [Overschakelen naar de F1 Sensor-kaart](/cards/modular-migration).

## Kies een startpreset {/* #choose-a-starting-preset */}

[Vergelijk de zes startsjablonen](/cards/modular#start-with-a-preset) voordat je de inhoud van een bestaande kaart vervangt. Je kunt het uiterlijk wijzigen zonder de modules te vervangen.

## Combineer de beschikbare modules {/* #combine-the-available-modules */}

Modules kunnen worden herschikt, gedupliceerd, tijdelijk uitgeschakeld of alleen getoond tijdens geselecteerde sessiefasen. Elke module heeft eigen velden, filters, regels voor gegevensbeschikbaarheid en optionele focus op coureur of team.

Combineer bijvoorbeeld [Timing](/cards/timing) met [Minisectors](/cards/minisectors) en [Race Control](/cards/session#race-control-module). Minisectors tonen de status van elk segment in S1, S2 en S3. Ze meten niet de tijd voor elk segment.

<Figure src="/img/cards/examples/replay-session.png" width={658} height={672} alt="Overview toont ronde 35 van 58 boven drie rijen met rondetijden en een bericht van Race Control." caption="Replay van Abu Dhabi. Deze kaart toont drie coureurs en het laatste officiële bericht. Je kunt beide limieten afzonderlijk instellen." />

## Configureer de kaart visueel {/* #configure-the-card-visually */}

Begin met de inhoud en eindig met de weergave.

1. Kies een preset of voeg modules toe.
2. Selecteer de velden, filters en presentatie voor elke module.
3. Kies een [gestapelde, getabblatte of kolomindeling](/cards/layout) en stel de gedeelde focus op coureur, team en sessie in.
4. Pas de stijl, dichtheid, typografie en timingsignalen aan.
5. Bekijk het resultaat vóór het opslaan.

Je kunt de volledige kaartconfiguratie of een benoemde herbruikbare sjabloon als JSON exporteren. Import toont een controle voordat het huidige concept in de editor wordt vervangen.

## Ga vanaf hier verder {/* #continue-from-here */}

<span id="shared-options" />
<span id="migrating-from-the-old-standalone-card" />
<span id="related" />
<span id="f1-weekend-hub-card" />
<span id="f1-live-session-card" />
<span id="f1-next-race-card" />
<span id="f1-race-weather-card" />
<span id="f1-season-calendar-card" />
<span id="f1-race-control-card" />
<span id="f1-fia-documents-card" />
<span id="f1-qualifying-timing-card" />
<span id="f1-practice-timing-card" />
<span id="f1-race-lap-card" />
<span id="f1-starting-grid-card" />
<span id="f1-results-card" />
<span id="f1-lap-position-progression-card" />
<span id="f1-tyre-statistics-card" />
<span id="f1-pit-stop-overview-card" />
<span id="f1-driver-lap-times-card" />
<span id="f1-investigations-card" />
<span id="f1-track-limits-card" />
<span id="f1-championship-prediction-drivers-card" />
<span id="f1-championship-prediction-teams-card" />
<span id="f1-season-progression-card" />
<span id="f1-replay-control-card" />
<span id="f1-track-map-card" />

- [Begrijp gedeelde configuratie](/cards/shared-options)
- [Migreren vanaf een verouderde kaart](/cards/modular-migration)
- [Verbeter de leesbaarheid en toetsenbordtoegang](/cards/modular-accessibility)
- [Los problemen met het laden van kaarten op](/cards/installation#card-loading-checks)
