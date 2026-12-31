---
id: results
title: Resultat och mästerskapsställning
description: Jämför publicerade resultat, mästerskapspoäng och utveckling mellan deltävlingar.
---

import {Figure} from '@site/src/components/Docs';

Jämför publicerade resultat, mästerskapspoäng och utveckling mellan deltävlingar. Välj **Results and championship** för alla tre modulerna. Den senast publicerade ställningen kan ligga efter målgången. För en annan säsong, öppna [Historical archive](/features/historical-results).

Redigera ett **F1 Sensor**-kort, välj **Add module** och välj modulen nedan. Kontrollera förhandsvisningen och spara kortet när du är klar.

## Resultatmodulen {/* #results-module */}

Lägg till **Results**. Välj senaste loppet, loppresultat, sprintresultat eller startgrid som innehåll. Välj deltävling där det stöds, välj fält och sortering och använd tabell- eller rutnätsvisning.

<details>
<summary>Visa loppresultaten från Abu Dhabi 2026</summary>

<Figure src="/img/cards/examples/race-results.png" width={690} height={498} alt="De fem främsta i Abu Dhabi, med team, tid eller avstånd och poäng." caption="Första raden visar vinnarens lopptid. Varje efterföljande rad visar avståndet till vinnaren." />

</details>

[Loppklassificering](/entities/last-race-results), [sprintklassificering](/entities/sprint-results) och [aktuell Starting Grid](/entities/starting-grid) är olika källor. En preliminär startgrid är inte ett slutligt loppresultat, och gridens väntande eller avslutade tillstånd betyder inte att resultatarkivet är tomt.

## Mästerskapsmodulen {/* #standings-module */}

Lägg till **Championship** och välj förare eller team. Välj position, poäng och segrar och anpassa sedan sortering, antal rader och förar-/teamfokus.

<details>
<summary>Visa förarställningen 2026 efter deltävling 23</summary>

<Figure src="/img/cards/examples/driver-standings.png" width={690} height={498} alt="Den publicerade förarställningen efter deltävling 23, med positioner, team, poäng och segrar." caption="Jämför Points och Wins för hela säsongen fram till denna deltävling. Show all öppnar resten av ställningen." />

</details>

Se [Results och Championship sida vid sida](/features/card-data-and-sensors#data-without-standings-sensors) på en Home Assistant-dashboard.

Publicerad [förarställning](/entities/driver-standings) och [konstruktörsställning](/entities/constructor-standings) skiljer sig från valfria prognosfält. [Championship prediction](/entities/championship-prediction-drivers) har en egen källa och egna krav för live/replay. En ställningstabell garanterar inte att prognostiserade positioner eller poäng finns.

## Modulen för säsongsutveckling {/* #progression-module */}

Lägg till **Season progression** och välj förare eller team. Jämför ackumulerade poäng, poäng per deltävling eller segrar. Begränsa intervallet av deltävlingar och valda deltagare och välj sedan diagram, tabell eller båda.

<details>
<summary>Visa poängdiagrammet för 2026</summary>

<Figure src="/img/cards/examples/season-progression.png" width={718} height={622} alt="Ackumulerade poäng för fyra förare över 23 deltävlingar, med olika markörformer för varje linje." caption="Följ en linje för att se hur en förares total ändrades. Välj Show data table för att jämföra exakta värden per deltävling." />

</details>

Använd referenserna för [förarutveckling](/entities/driver-points-progression) och [konstruktörsutveckling](/entities/constructor-points-progression) för de underliggande serierna. [Val i teckenförklaringen](/cards/shared-options#module-specific-presentation) kan tillfälligt dölja eller återställa en serie utan att ändra kortets sparade konfiguration.

## Relaterade guider {/* #related-guides */}

[Hitta en annan modul](/cards/cards-overview#find-a-module) · [Ändra layouten](/cards/layout) · [Kontrollera saknade data](/help/overview#no-live-updates)
