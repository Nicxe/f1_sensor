---
id: minisectors
title: Add minisector status
sidebar_label: Minisectors
description: Show source status for small track segments beside sector times or in a dedicated Minisectors module.
toc_max_heading_level: 3
---

import {Figure} from '@site/src/components/Docs';

Compare short segments of a lap during a live session or replay. Open the **F1 Sensor** card editor and choose **Add module → Minisectors** for a separate view, or edit the fields in **Timing** to keep sector times visible.

## Choose a presentation

Minisectors show the status published for each small segment of S1, S2 and S3.
The source does not publish a time for each minisector, so the card does not
calculate or estimate one.

Choose the presentation that fits each module:

| Presentation | Fields to select |
| --- | --- |
| Sector time only | **S1**, **S2** and **S3** in Timing. |
| Sector time with status blocks | **S1 with minisectors**, **S2 with minisectors** and **S3 with minisectors**. |
| Status blocks only | **S1 minisectors**, **S2 minisectors** and **S3 minisectors**, either in Timing or in a separate **Minisectors** module. |

These are ordinary optional fields. You can reorder them, combine them with other
fields and configure each Timing or Minisectors module independently. The separate
Minisectors module starts with Driver and the three status strips. No existing
Timing profile adds minisectors automatically.

Status strips are available for live and replay practice, qualifying, sprint
qualifying, sprint and race sessions when the source has supplied segment data.
Different circuits can have different numbers of blocks. Before the first segment
frame, or when a selected archive has no segment data, the module follows its
**When data is unavailable** setting. Ordinary sector timing remains available
when only minisector data is unavailable.


## Interpret colors and shapes

The blocks use the same purple diamond, green circle and yellow square as other timing status. Yellow means a recorded source status; it does not prove a slower segment than the preceding lap. Missing and unrecognized states remain neutral. Enable the module's status legend to keep this explanation beside the data.

<Figure src="/img/cards/examples/replay-minisectors.png" width={690} height={500} alt="S1, S2 and S3 segment strips for five drivers. PIA has filled strips in S1 and S2 and two empty blocks at the end of S3." caption="Read PIA’s row from left to right. At this point in the replay the last two segments of S3 have no reported status." />

For the complete timing legend and short-lived card-data behavior, see [timing colors and symbols](/cards/timing#read-timing-colors-and-symbols).

## Continue

- [Choose timing columns and driver details](/cards/timing)
- [Improve contrast and keyboard access](/cards/modular-accessibility)
- [Understand automatic card data](/features/card-data-and-sensors)
