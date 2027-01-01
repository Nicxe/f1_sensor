---
id: lap-history
title: "Rondegeschiedenis en eventfocus"
description: "Plot rondetijden of Race Trace en bekijk vervolgens de ronde achter een sessiegebeurtenis."
---

import {Figure} from '@site/src/components/Docs';

Plot rondetijden of Race Trace en bekijk vervolgens de ronde achter een sessiegebeurtenis. Gebruik live timing of een geladen replay met geregistreerde ronden. Voeg **Session timeline** toe aan dezelfde kaart om gebeurtenissen naast de grafiek te bekijken.

Bewerk een kaart van **F1 Sensor**, kies **Module toevoegen** en selecteer hieronder de module. Controleer de preview en sla de kaart op wanneer je klaar bent.

## Module voor rondetijdgrafiek {/* #lap-chart-module */}

Voeg **Rondegeschiedenisgrafiek** toe. Kies rondetijd, verschil tussen ronden of **Race Trace**, selecteer coureurs en een rondebereik, en gebruik een grafiek, tabel of beide. Bestaande configuraties voor rondetijd en rondetijdverschil behouden hun gedrag.

<Figure src="/img/cards/examples/replay-lap-times.png" width={754} height={605} alt="Rondetijden van Hamilton, Piastri en Hadjar van ronde 10 tot en met 25, met pieken in ronde 16 en 17." caption="In deze replay van Abu Dhabi loopt de rondetijd van Hadjar op in ronde 16 en die van Hamilton in ronde 17. Kies Show data table voor de exacte tijden." />

De module gebruikt de [waargenomen coureurstiming](/entities/driver-positions) van de sessie. Gebruik [Historisch archief](/features/historical-results) voor gepubliceerde resultaten van een ander jaar of beschikbare historische rondedata. Classificatie en ronde-dekking zijn afzonderlijk.

**Race Trace** vergelijkt geaccumuleerde geregistreerde rondetijden in een geïdentificeerde **Race** of **Sprint**, live of in replay. Het vereist geen extra F1 TV-toegang bovenop de timinggegevens die al beschikbaar zijn voor de kaart.

1. Selecteer **Race Trace** als de meting.
2. Kies een vaste **referentiecoureur** en maximaal drie vergelijkingscoureurs. De referentie telt mee voor de limiet van vier coureurs. Als je de vergelijkingsselectie leeg laat, wordt alleen de referentie getoond.
3. Laat **Reset after lap** op `0` staan om de vroegste gemeenschappelijke voltooide ronde met bevestigde timingkoppeling te gebruiken, of kies een expliciete ronde. De kaart toont het daadwerkelijke anker, ook wanneer de opname laat begint.
4. Kies **Grafiek**, **Tabel** of **Beide**. Pas **Eerste ronde** en **Laatste ronde** aan om het weergegeven interval te wijzigen.

Elke vergelijking begint bij nul **na** de anker-ronde. De rondetijd van het anker is niet inbegrepen in de som:

```text
Delta at lap n = sum of (driver lap time − reference lap time)
                for laps after the anchor through lap n
```

Positieve waarden betekenen dat de coureur sinds het anker meer geregistreerde rondetijd heeft opgebouwd dan de referentie; negatieve waarden betekenen minder. Bijvoorbeeld, met een anker na ronde 1:

| Ronde | Referentie | Vergelijkingscoureur | Geaccumuleerd verschil |
| --- | --- | --- | --- |
| 1 | 90.0 s | 91.0 s | 0.0 s |
| 2 | 90.0 s | 89.5 s | −0.5 s |
| 3 | 91.0 s | 92.0 s | +0.5 s |
| 4 | 90.0 s | 110.0 s | +20.5 s |

De automatische ankerpositie blijft vast voor dezelfde sessiecontext, referentie en coureurselectie. Een oudere ronde later ontvangen verplaatst deze niet. Het wijzigen van het weergegeven interval reset de som niet; gebruik daarvoor **Reset after lap**. Het wijzigen van de referentie- of vergelijkingscoureurs zet een nieuwe vergelijking op. Gedeelde coureurfocus vervangt de referentie niet.

Een ontbrekende, ongeldige of onzekere ronde breekt die lijn van de coureur en alle volgende cumulatieve waarden. Een ontbrekende referentieronde beïnvloedt elke vergelijking. Het vullen van de leemte of het ontvangen van een geaccepteerde correctie herberekent de volgende waarden. Als het vergrendelde anker niet beschikbaar komt, wacht de weergave tot dat anker terugkeert of totdat je een ander kiest. Het begint nooit stilzwijgend opnieuw bij nul.

Race Trace vergelijkt dezelfde rondenummers, met een maximum van 500 ronden. Het meet **niet** de gelijktijdige kloof tussen auto's, de afstand tot de leider of de race-tijd op de klok. Kruisingen zijn geen bewijs van een inhaalactie, en minder geregistreerde ronden bewijzen geen uitval of een ronde achterstand. Geregistreerde pit- en geneutraliseerde ronden blijven inbegrepen; er wordt geen rode-vlagpauze toegevoegd of afgetrokken. Een officiële verwijdering van een rondetijd alleen verwijdert geen anderszins beschikbare geregistreerde duur.

[Live Delay en No Spoiler](/cards/shared-options) gelden voor de grafiek, tabel en eventdetails. Oudere backends zonder het vereiste [lap-history-contract](/reference/card-data-api#lap-history-for-race-trace) tonen Race Trace als niet ondersteund, terwijl bestaande rondetijdgrafieken beschikbaar blijven. Een ondersteunde backend wacht wanneer sessie-identiteit of bevestigde rondedata nog ontbreekt.

**Gebeurtenismarkeringen** zijn optioneel en staan standaard uit. Selecteer **Pitstop**, **Safety Car**, **Virtual Safety Car** of **Red flag** om waargenomen gebeurtenissen toe te voegen. In YAML staat de `event_markers` optie standaard op `[]` en accepteert `pit`, `sc`, `vsc` en `red_flag`.

Pitmarkeringen gebruiken een expliciete coureur en ronde. Globale vlagmarkeringen gebruiken de laatst bevestigde voltooide ronde van de referentiecoureur op het moment van de gebeurteniswaarneming, gelabeld als **na waargenomen referentieronde**. Dit lokaliseert de gebeurtenis niet op een exact moment en betekent niet dat deze de hele ronde beïnvloedde. Gebeurtenissen zonder veilig anker blijven in de tijdlijn staan in plaats van aan een vermoedelijke ronde te worden toegewezen.

Start, aankondiging van einde en waargenomen einde zijn afzonderlijke punten. **Einde aangekondigd** betekent niet dat de baan vrij is. Ontbrekende starts of einden worden niet aangevuld, en er wordt geen gearceerd interval of verzonnen eindpunt getekend. Markeringen verschijnen in een aparte eventstrook, ook wanneer de cumulatieve delta van die ronde ontbreekt. Gebruik **Inspecteer ronde** met het toetsenbord om details te lezen; de tabel bevat dezelfde gebeurtenissen. Markeringen veranderen geen deltawaarden en zoeken de replay niet op.

De markergeschiedenis is beperkt door de gedeelde tijdlijn van 500 bewaarde gebeurtenissen, inclusief voltooide ronden voor elke coureur. Eerdere pitstops en vlaggen kunnen daardoor tegen het einde van een race ontbreken, zelfs wanneer Race Trace nog steeds de volledige geregistreerde rondengeschiedenis heeft. De markeringen vormen geen volledig race-evenementarchief.

De basisgrafiek blijft beschikbaar wanneer markergegevens niet worden ondersteund of in afwachting zijn. Met name wachten gebeurtenissen als de analyse verder is gevorderd dan de timingwaarneming die door de grafiek wordt gebruikt. Tijdens een onderbreking, of na de laatste timingupdate, kunnen ze blijven wachten totdat er een andere timingwaarneming binnenkomt. Oudere backends met het lap-history-contract kunnen daarom de grafiek tonen, zelfs wanneer ze geen markeringen kunnen leveren.

Het inschakelen van markeringen gebruikt het gedeelde analysesubscriptie van de kaart en de bestaande F1-verbinding. Pitmarkeringen zijn afhankelijk van de beschikbare pitstopfeed, die zijn bestaande vereiste voor live-authenticatie behoudt; het selecteren van de optie ontgrendelt die feed niet.

## Focus op gebeurtenis in sessietijdlijn {/* #session-timeline-event-focus */}

In **Sessietijdlijn**, schakel **Gebeurtenisfocus inschakelen** in om een gebeurtenis te inspecteren. Wanneer de gebeurtenis een geverifieerde tijdstempel en sessiecontext heeft, toont **Gebeurtenis inspecteren** de beschikbare details. Als een Race Trace-grafiek in dezelfde kaart de bevestigde ronde van de gebeurtenis bevat, inspecteert de grafiek ook die ronde; de referentiecoureur en het anker veranderen niet.

Om een selectie tussen kaarten te delen, plaats je ze in dezelfde kaartcontrolegroep en schakel je **Gebeurtenisfocus delen** in. Andere groepen, dashboards, weergaven en verbindingen blijven onafhankelijk. De selectie wijzigt geen integratiesensoren en start geen replaynavigatie.

Gebeurtenisfocus wacht wanneer de bron, sessie, vertraging of No Spoiler-status niet kan worden geverifieerd. Een Race Control- of pitbericht zonder geverifieerde gebeurtenistijd is niet selecteerbaar. Een waargenomen track-statusmarkering kan in plaats daarvan het geverifieerde bronframe gebruiken zonder een gebeurtenistijdstempel te verzinnen. In replay is gebeurtenisfocus alleen beschikbaar voor een geverifieerd track-statusframe; gebundelde berichten en replaynavigatie blijven niet beschikbaar totdat een afzonderlijk bericht kan worden gekoppeld aan een geverifieerde positie in de geladen opname. De tijdlijn zelf blijft beschikbaar volgens de bestaande zichtbaarheidsregels.

## Gerelateerde gidsen {/* #related-guides */}

[Zoek een andere module](/cards/cards-overview#find-a-module) · [Wijzig de indeling](/cards/layout) · [Controleer ontbrekende gegevens](/help/overview#no-live-updates)
