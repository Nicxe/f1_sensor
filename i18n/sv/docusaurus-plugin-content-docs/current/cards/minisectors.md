---
id: minisectors
title: Lägg till minisektorstatus
sidebar_label: Minisektorer
description: Visa källans status för små bansegment bredvid sektortider eller i en separat Minisectors-modul.
toc_max_heading_level: 3
---

import {Figure} from '@site/src/components/Docs';

Jämför korta delar av ett varv under en livesession eller replay. Öppna **F1 Sensor**-kortets redigerare och välj **Add module → Minisectors** för en separat vy, eller redigera fälten i **Timing** för att behålla sektortiderna synliga.

## Välj presentation {/* #choose-a-presentation */}

Minisektorer visar den publicerade statusen för varje litet segment av S1, S2 och S3. Källan publicerar ingen tid för varje minisektor, så kortet varken beräknar eller uppskattar en sådan.

Välj den presentation som passar varje modul:

| Presentation | Fält att välja |
| --- | --- |
| Endast sektortid | **S1**, **S2** och **S3** i Timing. |
| Sektortid med statusblock | **S1 with minisectors**, **S2 with minisectors** och **S3 with minisectors**. |
| Endast statusblock | **S1 minisectors**, **S2 minisectors** och **S3 minisectors**, antingen i Timing eller i en separat **Minisectors**-modul. |

Det här är vanliga valfria fält. Du kan ändra deras ordning, kombinera dem med andra fält och konfigurera varje Timing- eller Minisectors-modul oberoende. Den separata Minisectors-modulen börjar med Driver och de tre statusremsorna. Ingen befintlig Timing-profil lägger till minisektorer automatiskt.

Statusremsorna är tillgängliga under live och replay för träning, kval, sprintkval, sprint och lopp när källan har levererat segmentdata. Olika banor kan ha olika antal block. Innan det första segmentdatapaketet kommer, eller när ett valt arkiv saknar segmentdata, följer modulen inställningen **When data is unavailable**. Vanlig sektortiming finns kvar när bara minisektordata saknas.


## Tolka färger och former {/* #interpret-colors-and-shapes */}

Blocken använder samma lila romb, gröna cirkel och gula kvadrat som annan timingstatus. Gult betyder en registrerad källstatus. Det bevisar inte att segmentet var långsammare än på föregående varv. Saknade och okända tillstånd förblir neutrala. Aktivera modulens statusförklaring för att visa den här förklaringen bredvid datan.

<Figure src="/img/cards/examples/replay-minisectors.png" width={690} height={500} alt="Segmentremsor för S1, S2 och S3 för fem förare. PIA har fyllda remsor i S1 och S2 och två tomma block i slutet av S3." caption="Läs PIAs rad från vänster till höger. Vid denna punkt i replay saknar de två sista segmenten av S3 rapporterad status." />

För den fullständiga timingförklaringen och hur kortlivade kortdata hanteras, se [timingfärger och symboler](/cards/timing#read-timing-colors-and-symbols).

## Fortsätt {/* #continue */}

- [Välj timingkolumner och förardetaljer](/cards/timing)
- [Förbättra kontrast och tangentbordsåtkomst](/cards/modular-accessibility)
- [Förstå automatiska kortdata](/features/card-data-and-sensors)
