---
id: session
title: Race Control, däck och incidenter
description: Följ officiella meddelanden, däckval och domarbeslut under en session.
---

import {Figure} from '@site/src/components/Docs';

Följ officiella meddelanden, däckval och domarbeslut under en session. Aktivera [livetiming](/features/live-timing) för sessionsuppdateringar. Officiella meddelanden och beslut visas först när de publiceras. En tom lista kan vara normalt.

Redigera ett **F1 Sensor**-kort, välj **Add module** och välj modulen nedan. Kontrollera förhandsvisningen och spara kortet när du är klar.

## Race Control-modulen {/* #race-control-module */}

Lägg till **Race Control** och välj en lista eller det senaste meddelandet. **Module options** styr textsökning, meddelandekategorier, ordning och antal meddelanden. Med förarfokus kan du inkludera eller dölja meddelanden som gäller hela sessionen.

<Figure src="/img/cards/examples/replay-race-control.png" width={596} height={487} alt="Race Control listar strukna varvtider, en blå flagga för bil 11 och ett avtjänat straff för bil 18." caption="Denna replay visar de fyra senaste meddelandena, nyast först. Filtrera efter kategori för att bara följa flaggor." />

Använd [Race Control-referensen](/entities/race-control) för att förstå meddelandefälten. Kortets automatiska datakanal och den [publika automationshändelsen](/entities/events#race-control) har separata regler för när data behövs. Att visa modulen aktiverar inte ytterligare publika automationshändelser.

## Däckmodulen {/* #tyres-module */}

Lägg till **Tyres** och välj aktuella däck eller statistik per gummiblandning. Den aktuella vyn följer förare och deras gummiblandningar eller stintålder. Statistiken jämför registrerade bästa körningar, användning och uppsättningar. Filter för gummiblandning, sortering och radgränser styr vad du ser.

<details>
<summary>Jämför däckålder på varv 35</summary>

<Figure src="/img/cards/examples/replay-tyres.png" width={620} height={557} alt="Sex förare på mediumdäck. PIA har en däckålder på noll och HAM har en däckålder på 18." caption="I denna replay använder HAM och PIA samma gummiblandning. Jämför Tyre age för att se hur länge varje uppsättning har använts." />

</details>

[Current Tyres](/entities/current-tyres) och [Tyre Statistics](/entities/tyre-statistics) beskriver dessa olika datamängder. För tempouppskattningar och jämförelser av rena varv, använd [strategianalys](/features/weekend-analysis#understand-strategy-estimates).

## Incidentmodulen {/* #incidents-module */}

Lägg till **Incidents** och välj utredningar, banbegränsningshändelser eller en sammanställning av banbegränsningar. Filtrera på status eller text och välj lista eller tabell. Förar-/teamfokus kan begränsa posterna.

<details>
<summary>Se en utredning före beslutet</summary>

<Figure src="/img/cards/examples/replay-incidents.png" width={618} height={337} alt="Utredningen för CAM visar en orsak och varv 1, utan något straff." caption="Vid denna punkt i replay är utredningen fortfarande öppen. Kontrollera statusen innan du letar efter ett straff." />

</details>

Modulen använder [domarutredningar och straff](/entities/investigations) samt [överträdelser av banbegränsningar](/entities/track-limits). Den separata funktionen [Incident Detection](/features/incident-detection) exponerar sannolika stillastående bilar och möjliga banincidenter via egna entiteter och händelser. Modulnamnet gör dem inte till samma datamängd.

## FIA-dokumentmodulen {/* #documents-module */}

Lägg till **FIA documents** och välj en lista eller det senaste dokumentet. Sök i titlar, välj ordning och antal rader och ange om dokumentlänkar ska öppnas i en ny flik. Valfria fält för dokumenttyp, antal och loppkontext hjälper dig att identifiera det som visas.

<details>
<summary>Se de senaste dokumenten för en helg</summary>

<Figure src="/img/cards/examples/fia-documents.png" width={640} height={445} alt="Tre länkade FIA-dokument för Abu Dhabi med dokumentnummer, typer och publiceringstider." caption="Den publicerade listan visar ett beslut ovanför två tidigare kallelser. Välj en titel för att läsa PDF-filen." />

</details>

[Referensen för FIA Documents](/entities/fia-decision-documents) förklarar den rullande dokumentlistan, aktuell helgkontext och källans begränsningar. Öppna det publicerade dokumentet för dess officiella innehåll.

## Relaterade guider {/* #related-guides */}

[Hitta en annan modul](/cards/cards-overview#find-a-module) · [Ändra layouten](/cards/layout) · [Kontrollera saknade data](/help/overview#no-live-updates)
