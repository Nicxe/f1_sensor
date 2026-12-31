---
id: results
title: Results and standings
description: Compare published results, championship points and progress across rounds.
---

import {Figure} from '@site/src/components/Docs';

Compare published results, championship points and progress across rounds. Choose **Results and championship** for all three modules. The latest published standings can lag behind a race finish. For a different season, open [Historical archive](/features/historical-results).

Edit an **F1 Sensor** card, choose **Add module** and select the module below. Check the preview and save the card when you finish.

## Results module {/* #results-module */}

Add **Results**. Choose the latest race, race results, sprint results or starting grid as the content. Select a round where supported, choose the fields and sorting, and use a table or grid presentation.

<details>
<summary>Show the 2026 Abu Dhabi race results</summary>

<Figure src="/img/cards/examples/race-results.png" width={690} height={498} alt="The top five finishers in Abu Dhabi, with team, time or gap and points." caption="The first row gives the winner’s race time. Each following row shows the gap to the winner." />

</details>

[Race classification](/entities/last-race-results), [sprint classification](/entities/sprint-results) and the [current Starting Grid](/entities/starting-grid) are different sources. A provisional starting grid is not a final race result, and the grid's waiting or completed states do not mean the results archive is empty.

## Championship module {/* #standings-module */}

Add **Championship** and choose drivers or teams. Select position, points and wins, then adjust sorting, row count and driver/team focus.

<details>
<summary>Show the 2026 driver standings after round 23</summary>

<Figure src="/img/cards/examples/driver-standings.png" width={690} height={498} alt="The published driver standings for round 23, with positions, teams, points and wins." caption="Compare Points and Wins for the whole season up to this round. Show all opens the rest of the standings." />

</details>

See [Results and Championship side by side](/features/card-data-and-sensors#data-without-standings-sensors) on a Home Assistant dashboard.

Published [driver standings](/entities/driver-standings) and [constructor standings](/entities/constructor-standings) differ from optional prediction fields. [Championship prediction](/entities/championship-prediction-drivers) has its own source and live/replay requirements; a standings table does not guarantee that predicted positions or points are available.

## Season progression module {/* #progression-module */}

Add **Season progression** and choose drivers or teams. Compare cumulative points, points per round or wins; narrow the round range and selected competitors, then choose a chart, table or both.

<details>
<summary>Show the 2026 points chart</summary>

<Figure src="/img/cards/examples/season-progression.png" width={718} height={622} alt="Cumulative points for four drivers across 23 rounds, with a different marker shape for each line." caption="Follow a line to see how a driver’s total changed. Select Show data table to compare exact values by round." />

</details>

Use the [driver](/entities/driver-points-progression) and [constructor progression](/entities/constructor-points-progression) references for the underlying series. [Legend selection](/cards/shared-options#module-specific-presentation) can temporarily hide or restore a series without changing the saved card configuration.

## Related guides

[Find another module](/cards/cards-overview#find-a-module) · [Change the layout](/cards/layout) · [Check missing data](/help/overview#no-live-updates)
