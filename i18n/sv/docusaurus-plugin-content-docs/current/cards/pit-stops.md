---
id: pit-stops
title: Visa depåbesök och stopptider
sidebar_label: Depåstopp
description: Konfigurera Pit stops-modulen och skilj mellan rapporterade besök, stillastående tid och tid i depågatan.
toc_max_heading_level: 3
---

import {Figure} from '@site/src/components/Docs';

Se hur ofta en förare besökte depån och hur lång tid varje registrerat stopp tog. Detaljer live beror på [kontoåtkomst och täckning](/features/f1tv-auth). En replay behöver arkiverade stoppuppgifter.

1. Redigera ett **F1 Sensor**-kort och välj **Add module → Pit stops**.
2. Välj **All stops** eller **Latest stop** och välj de tidsfält du vill ha.
3. Spara kortet. Om bara ett antal finns, se **Reported pit visits**.

<Figure src="/img/cards/examples/replay-pit-stops.png" width={710} height={615} alt="BOT har ett rapporterat depåbesök. PIA, RUS och ANT har separata rader med stoppvarv och tider." caption="I denna replay har BOT bara ett antal. På varv 34 stod PIA stilla i 2,200 sekunder och tillbringade 21,265 sekunder i depågatan inklusive stoppet." />

## Läs antal och detaljer {/* #read-counts-and-details */}

Matcha föraren och stoppvarvet mot [sessionens tidslinje](/features/weekend-analysis#read-the-session-timeline). Saknade tider förblir `null` i datan och visas som otillgängliga i kortet.

| Uppgift | Vad den berättar | Viktig begränsning |
| --- | --- | --- |
| **Reported pit visits** (`count`) | Förarens rapporterade antal depåbesök, eller antalet sparade detaljposter om det är större | Ett antal fastställer inte varvet eller längden på ett enskilt stopp och bevisar inte stillastående service. Antal och detaljposter kan skilja sig åt. |
| **Stationary time** (`pit_stop_time`) | Stillastående tid under ett stopp, i sekunder | Saknad stillastående tid förblir `null`. Tid i depågatan kan inte ersätta den. |
| **Pit lane time** (`pit_lane_time`) | Tid för hela passagen genom depågatan, i sekunder | En tid live kan komma med ett varv men utan stillastående tid eller händelsetidsstämpel. Saknad tid förblir `null`. |
| **Estimated lap loss** (`pit_delta`) | En uppskattning utifrån varvtider av tidsförlusten kring ett stopp, i sekunder | Den kräver användbar varvhistorik, kan komma senare eller förbli `null` och påverkas av trafik, däck och Safety Car-förhållanden. |

**All stops** och **Latest stop** filtrerar detaljraderna. Förare med bara ett antal finns kvar under **Reported pit visits**. **Current status** beskriver föraren vid den punkt du tittar på, även när stoppet skedde tidigare.

En liveuppdatering kan ge varv och tid i depågatan innan stillastående tid eller tidsstämpel kommer. Förar- och teamfilter, Live Delay och No Spoiler Mode gäller för båda avsnitten.

## Fortsätt {/* #continue */}

- [Exakta depåstoppsattribut och betydelsen av antal](/entities/pit-stops)
- [Kontrollera kontoåtkomst och dataflöden](/features/f1tv-auth)
- [Jämför strategi och däckstintar](/features/weekend-analysis#understand-strategy-estimates)
