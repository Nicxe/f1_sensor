---
id: session
title: Race Control, tyres and incidents
description: Follow official messages, tyre choices and steward decisions during a session.
---

import {Figure} from '@site/src/components/Docs';

Follow official messages, tyre choices and steward decisions during a session. Turn on [live timing](/features/live-timing) for session updates. Official messages and decisions appear only when published. An empty list can be normal.

Edit an **F1 Sensor** card, choose **Add module** and select the module below. Check the preview and save the card when you finish.

## Race Control module {/* #race-control-module */}

Add **Race Control** and choose a list or the latest message. **Module options** control text search, message categories, ordering and the number of messages. With driver focus, you can include or hide session-wide messages.

<Figure src="/img/cards/examples/replay-race-control.png" width={596} height={487} alt="Race Control lists deleted lap times, a blue flag for car 11 and a penalty served by car 18." caption="This replay shows the four latest messages, newest first. Filter by category to follow flags alone." />

Use the [Race Control reference](/entities/race-control) to understand message fields. The card's automatic data channel and the [public automation event](/entities/events#race-control) have separate demand rules; displaying the module does not enable additional public automation events.

## Tyres module {/* #tyres-module */}

Add **Tyres** and choose current tyres or compound statistics. The current view follows drivers and their compounds or stint age; statistics compare recorded best runs, usage and sets. Compound filters, sorting and row limits control what you see.

<details>
<summary>Compare tyre ages on lap 35</summary>

<Figure src="/img/cards/examples/replay-tyres.png" width={620} height={557} alt="Six drivers on medium tyres. PIA has a tyre age of zero and HAM has a tyre age of 18." caption="In this replay, HAM and PIA use the same compound. Compare Tyre age to see how long each set has been in use." />

</details>

[Current Tyres](/entities/current-tyres) and [Tyre Statistics](/entities/tyre-statistics) describe these different datasets. For pace estimates and clean-lap comparisons, use [Strategy analysis](/features/weekend-analysis#understand-strategy-estimates).

## Incidents module {/* #incidents-module */}

Add **Incidents** and choose investigations, track-limit events or a track-limit summary. Filter statuses or text and choose list or table presentation; driver/team focus can narrow the records.

<details>
<summary>See an investigation before a decision</summary>

<Figure src="/img/cards/examples/replay-incidents.png" width={618} height={337} alt="The investigation for CAM lists a reason and lap 1, with no penalty shown." caption="At this point in the replay the investigation is still open. Check its status before looking for a penalty." />

</details>

This module uses [steward investigations and penalties](/entities/investigations) and [track-limit violations](/entities/track-limits). The separate [Incident Detection feature](/features/incident-detection) exposes likely stopped-car and on-track incident candidates through its own entities and events; the module name does not make these the same dataset.

## FIA documents module {/* #documents-module */}

Add **FIA documents** and choose a list or the latest document. Search titles, select ordering and row count, and choose whether document links open in a new tab. Optional document type, count and race-context fields help identify what is being shown.

<details>
<summary>See the latest documents for a weekend</summary>

<Figure src="/img/cards/examples/fia-documents.png" width={640} height={445} alt="Three linked FIA documents for Abu Dhabi with document numbers, types and publication times." caption="The published list shows a decision above two earlier summonses. Select a title to read the PDF." />

</details>

The [FIA Documents reference](/entities/fia-decision-documents) explains the rolling document list, current-weekend context and source limitations. Open the published document for its official contents.

## Related guides

[Find another module](/cards/cards-overview#find-a-module) · [Change the layout](/cards/layout) · [Check missing data](/help/overview#no-live-updates)
