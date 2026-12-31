---
id: comparisons
title: Team and driver comparisons
description: Compare teammates, teams and pit service using published results for the rounds you select.
---

import {Figure} from '@site/src/components/Docs';

Compare teammates, teams and pit service using published results for the rounds you select. Use **Teammate duels** for drivers on the same team or **Team statistics** for a comparison across teams. The card requests its own results even when the optional Teammate duels sensor is off.

Edit an **F1 Sensor** card, choose **Add module** and select the module below. Check the preview and save the card when you finish.

## Teammate duels module {/* #teammate-duels-module */}

Select the team name on the dashboard to switch pairs without editing the card. Each option shows the team and both drivers. If a team changes its lineup, each pairing has its own results.

In the visual editor, select **Teammate duels** and open **Module options**.

1. Set **View** to **Comparison** for side-by-side bars and values, or **Table** for rows and columns. The card opens directly in that view.
2. Under **Open with**, choose **Last selected pair** to resume on this device. Choose **Preset driver pair** and set **Driver pair** to start with the same pair every time.
3. Leave **Show driver pair selector** on to switch pairs on the dashboard. Turning it off hides **Open with** and uses the preset.

<details>
<summary>Show the 2026 Alpine teammate comparison</summary>

<Figure src="/img/cards/examples/teammate-duels.png" width={720} height={499} alt="The Alpine driver selector sits above the Colapinto and Gasly score and a grid of 23 Grands Prix." caption="The score covers 19 of 23 races. The four boxes marked with a cross show which rounds the comparison excludes." />

</details>

New modules in the visual editor start with **Comparison** and **Last selected pair**. Existing modules keep **Table** and their saved pair. With no previous choice or an unavailable last pair, the first available pair appears. A missing preset shows a message instead.

Your browser remembers the last pair separately for each Home Assistant user, F1 Sensor installation, dashboard view, module and season. The editor preview leaves it unchanged. If browser storage is blocked, you can still switch pairs while the card is open.

Under **Content and columns**, choose and reorder the fields. The default fields are **Head-to-head score** and **Round details**. You can select **Qualifying** alone before the first Grand Prix results arrive.

| Field | What you can compare |
| --- | --- |
| Head-to-head score | How often each teammate finished ahead when both had a classified GP result. |
| Round details | The two GP classifications and the reason a round was excluded. |
| GP statistics | Points, wins, podiums, points finishes, average grid and finish positions, net position changes and fastest laps. |
| Qualifying | Qualifying results, average position, first places, recorded Q2 and Q3 times and the median gap in seconds and percent. |
| Sprint | Sprint race results, points, podiums and retirements. Sprint qualifying is separate. |
| DNF and race status | GP retirements, non-starts, disqualifications, unclassified results and uncertain statuses. |
| [Pit service](#pit-service) | Choose individual measures for the service each car received, including a separate pit stop duel. |

In **Comparison**, the count below the score shows how many shared Grands Prix counted towards the duel. Open **More statistics** for the other measures and the number of sessions included or excluded. Bold values show the better result, including fewer retirements. A dash means a value is unavailable.

With **Round details** enabled, **GP by GP** shows each shared Grand Prix by round number and the code of the driver who finished ahead. A dashed box with **×** marks an excluded race. Select **Show round details** in either view to see why a round was excluded.

Qualifying uses published positions before grid penalties. A missing Q1 time or a conflicting position can exclude a comparison. The Q2 and Q3 counts require a recorded time. A driver can reach Q3 without setting a time there.

For each counted qualifying session, the card compares the last segment in which both drivers set a time. The percentage uses the quicker of those two times as its reference. The card shows the median of each measure separately. If the two medians favour different drivers, each value has its own driver code.

A driver who retires late can still be classified. That GP can count towards both the head-to-head score and the driver's DNF total. An ambiguous retirement with zero completed laps goes under unknown status because the result alone cannot confirm a start.

The card requests results for the selected fields only. Other cards share those results, even with the [optional GP sensor](/entities/teammate-duels) switched off. Qualifying and sprint scores stay separate from the GP score.

<details>
  <summary>YAML example with the six results sections in Comparison</summary>

Give each module its own `preference_id` when you copy this example. The visual editor creates one automatically.

```yaml
type: custom:f1-sensor-card
modules:
  - type: teammate_duels
    options:
      presentation: comparison
      start_pair: last
      preference_id: weekend-duels
    fields:
      - duel_score
      - duel_gp_stats
      - duel_qualifying
      - duel_sprint
      - duel_dnf
      - duel_rounds
```

</details>

## Team statistics module {/* #team-statistics-module */}

Add **Team statistics** to follow a constructor throughout the current season. Each result counts towards the team the driver represented that weekend. A driver change keeps the team's record intact.

1. Under **Choose statistics**, start with **Season overview**, **Race status** or another preset. Open **Content and columns** to select and reorder individual measures.
2. Under **Module options**, leave **Team layout** on **Automatic**. Select one team for a profile, two or three for a side-by-side comparison, or four or more for a sortable table. Leave all teams unchecked to show the full table.
3. Choose **Full season**, the last 3, 5 or 10 weekends, or a range of rounds. You can also show driver contributions and open round details to check both cars' results.

<details>
<summary>Compare McLaren and Ferrari over the last five weekends of 2026</summary>

<Figure src="/img/cards/examples/team-statistics.png" width={679} height={720} alt="McLaren and Ferrari shown side by side for rounds 19 to 23, with GP points for each round below the totals." caption="Set Period to Last 5 weekends to compare the same rounds. Use the rows under Recent GP points to check individual races." />

</details>

Choose **Pit stop performance** for the [pit service measures](#pit-service), or select any of them individually.

The module uses published Jolpica results. Each period covers the same completed Grands Prix for every team. Qualifying and sprint results join a weekend once its GP results arrive. The form table shows GP points only.

| Measure | How to read it |
| --- | --- |
| Points | **Full season** uses the [constructor standings](/entities/constructor-standings) for position and points. A shorter period adds GP and sprint points from the selected weekends. |
| Podiums | Each car in the top three counts once. A one-two finish gives the team two podiums and one double podium. |
| Retirements | A classified car can still have a DNF. Non-starts, disqualifications and uncertain starts have separate counts. |
| Finish rate | The percentage of cars that finished among those recorded as finishing or retiring. |
| Qualifying | Q2 and Q3 counts require a recorded time. The average gap uses each car's last timed segment in common with the fastest qualifier. |

A dash means the value is unavailable. For example, if a scheduled sprint result is missing, you can still see the GP points. The combined weekend total shows a dash.

<details>
  <summary>Compare McLaren and Ferrari over the last five weekends</summary>

```yaml
type: custom:f1-sensor-card
modules:
  - type: team_statistics
    fields:
      - team_points
      - team_wins
      - team_podiums
      - team_both_points
      - team_dnf
      - team_finish_rate
    options:
      selected: [mclaren, ferrari]
      period: last_5
      show_rounds: true
```

</details>

## Pit service {/* #pit-service */}

Open **Content and columns** in **Teammate duels** or **Team statistics**. Select just the measures you want and move them into your preferred order. Existing cards keep their settings. Only a visible module with a selected pit stop measure requests times. The two modules share the [historical archive](/features/historical-results) cache across visits and restarts.

[DHL InMotion](https://inmotion.dhl/en/formula-1/fastest-pit-stop-award) measures how long the car stands still. A long stop can include other work or a penalty. A car that spends longer in the box has received longer service, which says little about its driver's performance. DHL points are separate from championship points.

- **Teammates** share a sample of races where both cars had timed stops for that team. The lower median stop time wins the pit stop duel for each GP. Equal medians give neither car a win. The GP score stays unchanged. Choose the fastest, median, slowest or total stationary time, timed stops, stops per GP, counts below 3 s or at least 5 s, DHL points, fastest stops in the field and average first stop lap. A car with an unknown stop lap skips that race for the first lap average.
- **Teams** use the selected period. Selecting two or three teams limits the sample to races with stops for every selected team. Other selections use each team's available races. Compare fastest, median and slowest times, timed stops, GPs covered, stops under 2 s, shares under 3 s and at least 5 s, fastest stops in the field and DHL points. **Both cars under 3 s** counts races where each car received at least one such stop, among races with times for both.
- **Consistency and form** show how times vary. **Pit stop variation** is the median absolute deviation from the team's median, using at least two stops. **Gap to field median** takes the median of the per-race differences between team and field medians. Negative is faster. **Median stop by round** shows each GP in the chosen period, including gaps.

Each timed stop counts equally in the period median, including stops worth zero points. A fastest-stop win requires one clear winner across the field. Two teammates sharing the fastest time earn one team win and no individual win. Missing points leave the points total blank. Check the sample size before comparing totals.

The first read can take up to a minute. The card can show published times on race day. While visible, it automatically checks for updates when the shared cache expires and retries after a temporary error. You can also choose **Check for updated results**. The card distinguishes unpublished, unavailable and unmatched races from saved results. A dash means no usable measurement.

```yaml
type: custom:f1-sensor-card
modules:
  - type: team_statistics
    fields: [team_pit_median, team_pit_under_three_pct, team_pit_gap, team_pit_form]
    options:
      selected: [mclaren, ferrari]
      period: last_5
      show_form: false
  - type: teammate_duels
    fields: [duel_score, duel_pit_wins, duel_pit_median, duel_pit_five_plus]
    options:
      pair: mclaren/norris/piastri
      presentation: comparison
```

## Related guides

[Find another module](/cards/cards-overview#find-a-module) · [Change the layout](/cards/layout) · [Check missing data](/help/overview#no-live-updates)
