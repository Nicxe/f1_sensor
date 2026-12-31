---
id: cards-overview
title: F1 Sensors dashboardkort
sidebar_label: Hitta en modul
description: Bygg ett Formel 1-kort för din dashboard med förval och anpassningsbara moduler.
---

import {ModuleCatalog, Figure} from '@site/src/components/Docs';
import {cardsCatalog} from '@site/src/data/cardsCatalog';
import ModuleBookmarks from '@site/src/components/ModuleBookmarks';

Välj ett förval för en komplett dashboard eller lägg till enskilda moduler i **F1 Sensor**-kortet. [Bygg och konfigurera kortet](/cards/modular) i den visuella redigeraren.

<span id="module-options-and-data-notes" />

## Hitta en modul {/* #find-a-module */}

<ModuleBookmarks />

Redigera kortet, välj **Add module**, välj modul och spara. Listan nedan beskriver inställningar och datakrav.

<ModuleCatalog cards={cardsCatalog} />

<span id="adding-cards" />
<span id="bundled-installation" />
<span id="installation" />

## Lägg till ditt första kort {/* #add-your-first-card */}

Öppna **Redigera dashboard → Lägg till kort → F1 Sensor**. Välj installation om du har flera. Redigeraren öppnas på **Build your own**. Välj **Race weekend** för att se schemat mellan sessionerna eller **Follow the session** för [livetiming](/features/live-timing).

<Figure src="/img/cards/f1-sensor-race-weekend.png" width={355} height={480} alt="F1 Sensors Race weekend-kort visar Azerbajdzjans Grand Prix, banan, nedräkning och schema" caption="Förvalet Race weekend i Home Assistant." />

För en dashboard i YAML är detta den minsta fungerande konfigurationen.

```yaml
type: custom:f1-sensor-card
```

Med en enda F1 Sensor-installation hittar kortet den och begär automatiskt data för sina moduler. Motsvarande sensorer är valfria för moduler. Behåll dem aktiverade för automationer, mallar, standardkort och äldre F1-kort.

<span id="available-cards" />
<span id="card-reference" />

<span id="choose-which-cards-to-install" />

## Installera dashboardkortet {/* #dashboard-card-installation */}

**Install the F1 Sensor dashboard card** i integrationens inställningar styr registreringen av modulkortet. Stäng av detta om du bara använder entiteter och automationer. För dashboards med en äldre korttyp, se [Byt till F1 Sensor-kortet](/cards/modular-migration).

## Välj ett förval att börja med {/* #choose-a-starting-preset */}

[Jämför de sex startmallarna](/cards/modular#start-with-a-preset) innan du ersätter innehållet i ett befintligt kort. Du kan ändra utseendet utan att ersätta modulerna.

## Kombinera modulerna {/* #combine-the-available-modules */}

Du kan ändra modulernas ordning, duplicera dem, stänga av dem tillfälligt eller visa dem bara under valda sessionsfaser. Varje modul har egna fält, filter, regler för datatillgänglighet och valfritt förar- eller teamfokus.

Kombinera till exempel [Timing](/cards/timing) med [Minisectors](/cards/minisectors) och [Race Control](/cards/session#race-control-module). Minisektorer visar status för varje segment i S1, S2 och S3. De mäter inte tiden för varje segment.

<Figure src="/img/cards/examples/replay-session.png" width={658} height={672} alt="Overview visar varv 35 av 58 ovanför tre timingrader och ett Race Control-meddelande." caption="Replay från Abu Dhabi. Kortet visar tre förare och det senaste officiella meddelandet. Du kan ställa in varje gräns separat." />

## Konfigurera kortet visuellt {/* #configure-the-card-visually */}

Börja med innehållet och avsluta med utseendet.

1. Välj ett förval eller lägg till moduler.
2. Välj fält, filter och presentation för varje modul.
3. Välj en [layout med staplade moduler, flikar eller kolumner](/cards/layout) och ställ in gemensamt förar-, team- och sessionsfokus.
4. Anpassa stil, täthet, typografi och timingsignaler.
5. Förhandsgranska resultatet innan du sparar.

Du kan exportera hela kortkonfigurationen eller en namngiven återanvändbar mall som JSON. Vid import visas en granskning innan det aktuella utkastet i redigeraren ersätts.

## Fortsätt härifrån {/* #continue-from-here */}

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

- [Förstå gemensamma inställningar](/cards/shared-options)
- [Byt från ett utfasat kort](/cards/modular-migration)
- [Förbättra läsbarhet och tangentbordsåtkomst](/cards/modular-accessibility)
- [Lös problem med att ladda kortet](/cards/installation#card-loading-checks)
