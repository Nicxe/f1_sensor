---
id: teammate-duels
title: Teammate duels
description: "See which teammate finished ahead in each Grand Prix and which rounds counted."
keywords: ["sensor.f1_teammate_duels"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Compare the two drivers who raced for the same team in a Grand Prix. A driver swap starts a separate pairing from the round when the team changed its lineup.

<EntityMeta id="teammate-duels" />

## Choose the dashboard or sensor

Add [Teammate duels](/cards/comparisons#teammate-duels-module) to the F1 Sensor card and select the team name on the dashboard to switch pairs. Both **Comparison** and **Table** work with the sensor switched off.

To use the Grand Prix score in a Home Assistant automation or template, select **Teammate duels** under **Settings → Devices & services → F1 Sensor → Configure → Enabled sensors**. Use the actual entity ID assigned by Home Assistant.

## State

The sensor counts decided teammate duels across all teams in the source season. A single Grand Prix can contribute a result for each team. A duo earns one win for the driver who finished ahead when both drivers have distinct published classified places. A retirement can count if the driver was classified.

For example, the 2025 McLaren score was **Norris 12–10 Piastri** across 22 counted Grands Prix. Canada counted because Norris was classified 18th after retiring. Azerbaijan and Las Vegas were excluded from that pairing's score. [Official Canadian GP classification](https://www.formula1.com/en/results/2025/races/1263/canada/race-result).

## Attributes

| Attribute | Meaning |
| --- | --- |
| `season` | Year supplied with the published results. |
| `round_count` | Number of Grands Prix present in those results. |
| `pairs` | Team and driver identities, wins in driver order, and counts of decided and excluded rounds for each pairing. |
| `unpaired` | Team appearances where a pair could not be established. |

The sensor covers all pairs regardless of the dashboard selection. The card also offers GP statistics, qualifying, sprint races and retirement counts. Choosing these fields leaves the sensor's state and attributes unchanged.

## Related references

<RelatedReferences id="teammate-duels" />
