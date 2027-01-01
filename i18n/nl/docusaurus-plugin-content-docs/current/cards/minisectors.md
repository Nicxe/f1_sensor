---
id: minisectors
title: "Minisectorstatus toevoegen"
sidebar_label: Minisectors
description: "Toon bronstatus voor kleine baansegmenten naast sector­tijden of in een speciale Minisectors-module."
toc_max_heading_level: 3
---

import {Figure} from '@site/src/components/Docs';

Vergelijk korte segmenten van een ronde tijdens een live sessie of herhaling. Open de **F1 Sensor**-kaarteditor en kies **Add module → Minisectors** voor een aparte weergave, of bewerk de velden in **Timing** om sector­tijden zichtbaar te houden.

## Kies een weergave {/* #choose-a-presentation */}

Minisectors tonen de status die voor elk klein segment van S1, S2 en S3 wordt gepubliceerd.
De bron publiceert geen tijd voor elk minisector, dus de kaart
berekent of schat er geen.

Kies de weergave die bij elke module past:

| Weergave | Te selecteren velden |
| --- | --- |
| Alleen sector­tijd | **S1**, **S2** en **S3** in Timing. |
| Sector­tijd met statusblokken | **S1 met minisectors**, **S2 met minisectors** en **S3 met minisectors**. |
| Alleen statusblokken | **S1 minisectors**, **S2 minisectors** en **S3 minisectors**, ofwel in Timing of in een aparte **Minisectors**-module. |

Dit zijn gewone optionele velden. Je kunt ze herordenen, combineren met andere
velden en elke Timing- of Minisectors-module onafhankelijk configureren. De aparte
Minisectors-module begint met Driver en de drie statusstroken. Geen bestaande
Timing-profiel voegt minisectors automatisch toe.

Statusstroken zijn beschikbaar voor live- en replaytraining, kwalificatie, sprint
kwalificatie-, sprint- en racesessies wanneer de bron segmentgegevens heeft aangeleverd.
Verschillende circuits kunnen verschillende aantallen blokken hebben. Vóór het eerste segment
frame, of wanneer een geselecteerd archief geen segmentgegevens heeft, volgt de module zijn
**Wanneer gegevens niet beschikbaar zijn** instelling. Gewone sector-timing blijft beschikbaar
wanneer alleen minisectorgegevens niet beschikbaar zijn.


## Kleuren en vormen interpreteren {/* #interpret-colors-and-shapes */}

De blokken gebruiken dezelfde paarse ruit, groene cirkel en gele vierkant als andere timingstatussen. Geel betekent een geregistreerde bronstatus; het bewijst niet dat een segment langzamer was dan de voorafgaande ronde. Ontbrekende en niet-herkende statussen blijven neutraal. Schakel de statuslegende van de module in om deze uitleg naast de gegevens te houden.

<Figure src="/img/cards/examples/replay-minisectors.png" width={690} height={500} alt="Segmentbalken voor S1, S2 en S3 van vijf coureurs. Bij PIA zijn de balken voor S1 en S2 gevuld en zijn de laatste twee vakjes van S3 leeg." caption="Lees de rij van PIA van links naar rechts. Op dit punt in de replay is er voor de laatste twee segmenten van S3 nog geen status gemeld." />

Voor de volledige timinglegende en het kortstondige kaartgegevensgedrag, zie [timingkleuren en symbolen](/cards/timing#read-timing-colors-and-symbols).

## Doorgaan {/* #continue */}

- [Kies timingkolommen en coureurdetails](/cards/timing)
- [Verbeter contrast en toetsenbordtoegang](/cards/modular-accessibility)
- [Begrijp automatische kaartgegevens](/features/card-data-and-sensors)
