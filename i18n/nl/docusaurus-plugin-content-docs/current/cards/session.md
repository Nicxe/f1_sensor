---
id: session
title: "Race Control, banden en incidenten"
description: "Volg officiële berichten, bandenkeuzes en beslissingen van de stewards tijdens een sessie."
---

import {Figure} from '@site/src/components/Docs';

Volg officiële berichten, bandenkeuzes en beslissingen van de stewards tijdens een sessie. Schakel [live timing](/features/live-timing) in voor sessie-updates. Officiële berichten en beslissingen verschijnen alleen wanneer ze gepubliceerd zijn. Een lege lijst kan normaal zijn.

Bewerk een kaart van **F1 Sensor**, kies **Module toevoegen** en selecteer de onderstaande module. Controleer de voorbeeldweergave en sla de kaart op wanneer je klaar bent.

## Module Race Control {/* #race-control-module */}

Voeg **Race Control** toe en kies een lijst of het nieuwste bericht. **Module-opties** bepalen het zoeken in tekst, berichtcategorieën, sortering en het aantal berichten. Met focus op de coureur kun je sessiebrede berichten opnemen of verbergen.

<Figure src="/img/cards/examples/replay-race-control.png" width={596} height={487} alt="Race Control meldt geschrapte rondetijden, een blauwe vlag voor auto 11 en een straf die auto 18 heeft uitgezeten." caption="Deze replay toont de vier meest recente berichten, met het nieuwste bovenaan. Filter op categorie om alleen vlaggen te volgen." />

Gebruik de [Race Control-verwijzing](/entities/race-control) om berichtvelden te begrijpen. Het automatische gegevenskanaal van de kaart en de [publieke automatiseringsgebeurtenis](/entities/events#race-control) hebben afzonderlijke vraagregels; het tonen van de module schakelt geen extra publieke automatiseringsgebeurtenissen in.

## Module Banden {/* #tyres-module */}

Voeg **Banden** toe en kies huidige banden of statistieken per compound. De huidige weergave volgt coureurs en hun compounds of stintleeftijd; statistieken vergelijken geregistreerde beste runs, gebruik en sets. Compoundfilters, sortering en rijlimieten bepalen wat je ziet.

<details>
<summary>Vergelijk de bandenleeftijd op ronde 35</summary>

<Figure src="/img/cards/examples/replay-tyres.png" width={620} height={557} alt="Zes coureurs op mediumbanden. De banden van PIA zijn nul rondes oud en die van HAM 18 rondes." caption="In deze replay rijden HAM en PIA op dezelfde compound. Vergelijk Tyre age om te zien hoelang elke set al in gebruik is." />

</details>

[Huidige banden](/entities/current-tyres) en [Bandstatistieken](/entities/tyre-statistics) beschrijven deze verschillende datasets. Gebruik voor tempo-schattingen en vergelijkingen van schone ronden [Strategieanalyse](/features/weekend-analysis#understand-strategy-estimates).

## Module Incidenten {/* #incidents-module */}

Voeg **Incidenten** toe en kies onderzoeken, baanlimietgebeurtenissen of een samenvatting van baanlimieten. Filter op status of tekst en kies lijst- of tabelweergave; focus op coureur/team kan de records beperken.

<details>
<summary>Zie een onderzoek vóór een beslissing</summary>

<Figure src="/img/cards/examples/replay-incidents.png" width={618} height={337} alt="Bij het onderzoek naar CAM staan de reden en ronde 1 vermeld. Er is geen straf te zien." caption="Op dit punt in de replay loopt het onderzoek nog. Controleer de status voordat je naar een straf zoekt." />

</details>

Deze module gebruikt [onderzoeken en straffen van stewards](/entities/investigations) en [overtredingen van baanlimieten](/entities/track-limits). De aparte [functie Incident Detection](/features/incident-detection) maakt waarschijnlijke kandidaten voor stilgevallen auto's en incidenten op de baan zichtbaar via de eigen entiteiten en gebeurtenissen; de modulenaam maakt hiervan nog geen dezelfde dataset.

## Module FIA-documenten {/* #documents-module */}

Voeg **FIA-documenten** toe en kies een lijst of het nieuwste document. Zoek op titels, selecteer sortering en aantal rijen, en kies of documentlinks in een nieuw tabblad worden geopend. Optionele velden voor documenttype, aantal en racecontext helpen identificeren wat wordt getoond.

<details>
<summary>Bekijk de nieuwste documenten voor een weekend</summary>

<Figure src="/img/cards/examples/fia-documents.png" width={640} height={445} alt="Drie links naar FIA-documenten voor Abu Dhabi met documentnummers, documenttypen en publicatietijden." caption="De gepubliceerde lijst toont een beslissing boven twee eerdere oproepen om te verschijnen. Kies een titel om de pdf te lezen." />

</details>

De [FIA-documentenverwijzing](/entities/fia-decision-documents) legt de rollende documentenlijst, context van het huidige weekend en bronbeperkingen uit. Open het gepubliceerde document voor de officiële inhoud ervan.

## Gerelateerde handleidingen {/* #related-guides */}

[Vind een andere module](/cards/cards-overview#find-a-module) · [Wijzig de indeling](/cards/layout) · [Controleer ontbrekende gegevens](/help/overview#no-live-updates)
