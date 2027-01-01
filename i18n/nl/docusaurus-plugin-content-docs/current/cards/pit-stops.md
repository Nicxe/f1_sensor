---
id: pit-stops
title: "Pitstops en stoptijden weergeven"
sidebar_label: "Pitstops"
description: "Configureer de Pit stops-module en onderscheid gemelde bezoeken, stilstandtijd en pitstraat-tijd."
toc_max_heading_level: 3
---

import {Figure} from '@site/src/components/Docs';

Controleer hoe vaak een coureur de pits bezocht en hoe lang elke vastgelegde stop duurde. Live details zijn afhankelijk van [accounttoegang en dekking](/features/f1tv-auth). Voor een replay zijn gearchiveerde stoprecords nodig.

1. Bewerk een kaart **F1 Sensor** en selecteer **Module toevoegen → Pitstops**.
2. Kies **Alle stops** of **Laatste stop** en selecteer de tijdsvelden die je wilt.
3. Sla de kaart op. Als alleen een telling beschikbaar is, kijk dan onder **Gemelde pitbezoeken**.

<Figure src="/img/cards/examples/replay-pit-stops.png" width={710} height={615} alt="Voor BOT is één bezoek aan de pits gemeld. PIA, RUS en ANT hebben elk een eigen rij met de rondes en de duur van hun stops." caption="In deze replay zie je voor BOT alleen het aantal stops. In ronde 34 stond PIA 2,200 seconden stil en bracht hij in totaal 21,265 seconden in de pitstraat door, inclusief de stop." />

## Tellingen en details lezen {/* #read-counts-and-details */}

Vergelijk de coureur en de stopronde met de [sessietijdlijn](/features/weekend-analysis#read-the-session-timeline). Ontbrekende tijden blijven `null` in de gegevens en verschijnen als niet beschikbaar in de kaart.

| Lezing | Wat het je vertelt | Belangrijke beperking |
| --- | --- | --- |
| **Gemelde pitbezoeken** (`count`) | Het gemelde pit-aantal van de coureur, of het aantal behouden detailrecords als dat hoger is | Een telling bepaalt niet de ronde of duur van een individuele stop, of bewijst een stilstaande service. Tellingen en detailrecords kunnen verschillen. |
| **Stilstandtijd** (`pit_stop_time`) | Tijd stilstaand tijdens een stop, in seconden | Ontbrekende stilstandtijd blijft `null`; pitstraat-tijd kan dit niet invullen. |
| **Pitstraat-tijd** (`pit_lane_time`) | Tijd voor de volledige passage door de pitstraat, in seconden | Een live duur kan binnenkomen met een ronde maar zonder stilstandtijd of gebeurtenistijdstempel. Ontbrekende duur blijft `null`. |
| **Geschat rondeverlies** (`pit_delta`) | Een schatting van de rondetijd die rond een stop verloren gaat, in seconden | Hiervoor is bruikbare rondegeschiedenis nodig, het kan later binnenkomen of `null` blijven, en het wordt beïnvloed door verkeer, banden en Safety Car-omstandigheden. |

**Alle stops** en **Laatste stop** filteren de gedetailleerde rijen. Coureurs met alleen een aantal blijven onder **Gemelde pitstops**. **Huidige status** beschrijft de coureur op het moment dat je kijkt, zelfs wanneer de stop eerder plaatsvond.

Een live-update kan een ronde en pitstraattijd aanleveren voordat een stilstandtijd of tijdstempel binnenkomt. Filters voor coureur en team, Live Delay en No Spoiler Mode gelden voor beide secties.

## Doorgaan {/* #continue */}

- [Exacte attributen van pitstops en betekenis van tellingen](/entities/pit-stops)
- [Controleer de beschikbaarheid van account en feed](/features/f1tv-auth)
- [Vergelijk strategie en bandensets](/features/weekend-analysis#understand-strategy-estimates)
