---
id: results
title: "Resultaten en klassementen"
description: "Vergelijk gepubliceerde resultaten, kampioenschapspunten en voortgang over de rondes heen."
---

import {Figure} from '@site/src/components/Docs';

Vergelijk gepubliceerde resultaten, kampioenschapspunten en voortgang over de rondes heen. Kies **Resultaten en kampioenschap** voor alle drie modules. Het nieuwste gepubliceerde klassement kan achterlopen op het einde van een race. Open voor een ander seizoen [Historisch archief](/features/historical-results).

Bewerk een kaart **F1 Sensor**, kies **Module toevoegen** en selecteer hieronder de module. Controleer de preview en sla de kaart op wanneer je klaar bent.

## Resultatenmodule {/* #results-module */}

Voeg **Resultaten** toe. Kies als inhoud de nieuwste race, race-resultaten, sprintresultaten of startopstelling. Selecteer een ronde waar ondersteund, kies de velden en sortering, en gebruik een tabel- of rasterweergave.

<details>
<summary>Toon de race resultaten van Abu Dhabi 2026</summary>

<Figure src="/img/cards/examples/race-results.png" width={690} height={498} alt="De eerste vijf finishers in Abu Dhabi met hun team, racetijd of achterstand en punten." caption="De eerste rij toont de racetijd van de winnaar. In de volgende rijen staat de achterstand op de winnaar." />

</details>

[Raceclassificatie](/entities/last-race-results), [sprintclassificatie](/entities/sprint-results) en de [huidige startgrid](/entities/starting-grid) zijn verschillende bronnen. Een voorlopige startgrid is geen definitief race-resultaat, en de wachtende of voltooide staten van de grid betekenen niet dat het resultatenarchief leeg is.

## Kampioenschapsmodule {/* #standings-module */}

Voeg **Kampioenschap** toe en kies coureurs of teams. Selecteer positie, punten en overwinningen en pas vervolgens sortering, aantal rijen en focus op coureur/team aan.

<details>
<summary>Toon het klassement van de coureurs van 2026 na ronde 23</summary>

<Figure src="/img/cards/examples/driver-standings.png" width={690} height={498} alt="De gepubliceerde stand in het coureurskampioenschap voor ronde 23, met posities, teams, punten en overwinningen." caption="Vergelijk Points en Wins voor het hele seizoen tot en met deze ronde. Kies Show all om de rest van de stand te zien." />

</details>

Bekijk [Resultaten en Kampioenschap naast elkaar](/features/card-data-and-sensors#data-without-standings-sensors) op een Home Assistant-dashboard.

Gepubliceerde [stand van de coureurs](/entities/driver-standings) en [stand van de constructeurs](/entities/constructor-standings) verschillen van optionele voorspellingsvelden. [Kampioenschapsvoorspelling](/entities/championship-prediction-drivers) heeft zijn eigen bron en live-/replayvereisten; een tabel met het klassement garandeert niet dat voorspelde posities of punten beschikbaar zijn.

## Module voor seizoensverloop {/* #progression-module */}

Voeg **Seizoensverloop** toe en kies coureurs of teams. Vergelijk cumulatieve punten, punten per ronde of overwinningen; beperk het rondetraject en de geselecteerde deelnemers en kies vervolgens een grafiek, tabel of beide.

<details>
<summary>Toon de puntenkaart van 2026</summary>

<Figure src="/img/cards/examples/season-progression.png" width={718} height={622} alt="Het puntentotaal van vier coureurs over 23 rondes, met een eigen symbool voor elke lijn." caption="Volg een lijn om te zien hoe het puntentotaal van een coureur veranderde. Kies Show data table om de exacte waarden per ronde te vergelijken." />

</details>

Gebruik de verwijzingen [coureur](/entities/driver-points-progression) en [constructeursverloop](/entities/constructor-points-progression) voor de onderliggende reeks. [Legendaselectie](/cards/shared-options#module-specific-presentation) kan een reeks tijdelijk verbergen of herstellen zonder de opgeslagen kaartconfiguratie te wijzigen.

## Gerelateerde handleidingen {/* #related-guides */}

[Vind een andere module](/cards/cards-overview#find-a-module) · [Wijzig de indeling](/cards/layout) · [Controleer ontbrekende gegevens](/help/overview#no-live-updates)
