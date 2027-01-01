---
id: teammate-duels
title: "Teammate-duels"
description: "Zie welke teamgenoot in elke Grand Prix als eerste finishte en welke ronden meetelden."
keywords: ["sensor.f1_teammate_duels"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Vergelijk de twee coureurs die voor hetzelfde team reden in een Grand Prix. Een coureurswissel begint een aparte koppeling vanaf de ronde waarin het team zijn opstelling wijzigde.

<EntityMeta id="teammate-duels" />

## Kies het dashboard of de sensor {/* #choose-the-dashboard-or-sensor */}

Voeg [Teammate duels](/cards/comparisons#teammate-duels-module) toe aan de F1 Sensor-kaart en selecteer de teamnaam op het dashboard om van koppeling te wisselen. Zowel **Comparison** als **Table** werken wanneer de sensor is uitgeschakeld.

Om de Grand Prix-score te gebruiken in een Home Assistant-automatisering of sjabloon, selecteer **Teammate duels** onder **Instellingen → Apparaten en services → F1 Sensor → Configureren → Ingeschakelde sensoren**. Gebruik de daadwerkelijke entiteits-ID die door Home Assistant is toegewezen.

## Status {/* #state */}

De sensor telt besliste teamduels mee over alle teams in het bronseizoen. Een enkele Grand Prix kan voor elk team een resultaat opleveren. Een duo krijgt één overwinning voor de coureur die als eerste eindigde wanneer beide coureurs verschillende gepubliceerde geklasseerde posities hebben. Een uitvalbeurt kan meetellen als de coureur geklasseerd werd.

De McLaren-score van 2025 was bijvoorbeeld **Norris 12–10 Piastri** over 22 meegetelde Grands Prix. Canada telde mee omdat Norris als 18e werd geklasseerd na uitval. Azerbeidzjan en Las Vegas werden uitgesloten van de score van die koppeling. [Officiële Canadese GP-klassering](https://www.formula1.com/en/results/2025/races/1263/canada/race-result).

## Kenmerken {/* #attributes */}

| Kenmerk | Betekenis |
| --- | --- |
| `season` | Jaar meegeleverd bij de gepubliceerde resultaten. |
| `round_count` | Aantal Grands Prix in die resultaten. |
| `pairs` | Team- en coureuridentiteiten, overwinningen in volgorde van de coureurs, en aantallen besliste en uitgesloten rondes voor elke koppeling. |
| `unpaired` | Teamoptredens waarbij geen paar kon worden vastgesteld. |

De sensor dekt alle koppels, ongeacht de dashboardselectie. De kaart biedt ook GP-statistieken, kwalificatie, sprintraces en aantallen uitvalbeurten. Het kiezen van deze velden laat de status en kenmerken van de sensor ongewijzigd.

## Gerelateerde verwijzingen {/* #related-references */}

<RelatedReferences id="teammate-duels" />
