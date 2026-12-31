---
id: teammate-duels
title: Stallkamratsdueller
description: "Se vilken stallkamrat som kom före i varje Grand Prix och vilka omgångar som räknades."
keywords: ["sensor.f1_teammate_duels"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Jämför de två förare som tävlade för samma stall i ett Grand Prix. Ett förarbyte startar en separat parning från den omgång där stallet ändrade sin föraruppställning.

<EntityMeta id="teammate-duels" />

## Välj dashboard eller sensor {/* #choose-the-dashboard-or-sensor */}

Lägg till [Stallkamratsdueller](/cards/comparisons#teammate-duels-module) i F1 Sensor-kortet och välj stallnamnet på dashboarden för att byta par. Både **Comparison** och **Table** fungerar med sensorn avstängd.

För att använda Grand Prix-poängen i en Home Assistant-automation eller mall väljer du **Teammate duels** under **Inställningar → Enheter och tjänster → F1 Sensor → Konfigurera → Enabled sensors**. Använd det faktiska entitets-ID som Home Assistant tilldelat.

## Tillstånd {/* #state */}

Sensorn räknar avgjorda stallkamratsdueller för alla stall under källans säsong. Ett Grand Prix kan bidra med ett resultat för varje stall. I ett par får föraren som kom före en seger när båda förarna har olika publicerade, klassificerade placeringar. En förare som brutit kan räknas om föraren klassificerades.

McLarens resultat 2025 var till exempel **Norris 12–10 Piastri** över 22 räknade Grand Prix. Kanada räknades eftersom Norris klassificerades som 18:e efter att ha brutit. Azerbajdzjan och Las Vegas undantogs från parets poäng. [Officiell resultatlista för Kanadas GP](https://www.formula1.com/en/results/2025/races/1263/canada/race-result).

## Attribut {/* #attributes */}

| Attribut | Betydelse |
| --- | --- |
| `season` | Året som anges i de publicerade resultaten. |
| `round_count` | Antalet Grand Prix som ingår i resultaten. |
| `pairs` | Stall- och föraridentiteter, segrar i förarordning samt antal avgjorda och undantagna omgångar för varje par. |
| `unpaired` | Stalldeltaganden där inget par kunde fastställas. |

Sensorn omfattar alla par oavsett valet på dashboarden. Kortet erbjuder även GP-statistik, kval, sprintrace och antal brutna lopp. Att välja dessa fält ändrar inte sensorns tillstånd eller attribut.

## Relaterade referenser {/* #related-references */}

<RelatedReferences id="teammate-duels" />
