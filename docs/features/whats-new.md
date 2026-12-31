---
id: whats-new
title: What's new
description: Explore the F1 Sensor 7.0, including Next race, teammate comparisons, historical results, replay flags and podium automations.
---

In F1 Sensor 7.0, you can count down to the next session, compare teammates and explore past races from one dashboard card. You can also follow local yellow flags in replays and trigger an automation when the Grand Prix podium is published.

Check your installed version and [documentation channel](/getting-started/release-channels#documentation-previews) before trying these features.

After updating F1 Sensor, restart Home Assistant and reload the dashboard to load the matching card files. See [card installation and updates](/cards/installation) if the card or an option is missing.

## What's new in 7.0

### Plan the next race weekend

In **Overview**, open **Module options** and set **Overview mode** to **Next race**. Between sessions, you can see the countdown, weekend format, schedule and lap counts. Explore recent winners and fastest laps, plus the race lap records for Sakhir and Monza in 2027.

Sign in to Formula 1 in the integration to see the provisional or confirmed front row when a sprint or Grand Prix grid is available. Your saved layout returns when the session starts. See [Next race between sessions](/cards/cards-overview#next-race-between-sessions).

### Compare drivers and teams

- [Teammate duels](/cards/cards-overview#teammate-duels-module) lets you compare two drivers in **Comparison** or **Table** view. See Grand Prix and sprint results, retirements and qualifying gaps in seconds and percent.
- [Team statistics](/cards/cards-overview#team-statistics-module) tracks a constructor's season across driver changes.
- [Pit service](/cards/cards-overview#pit-service) lets you compare stationary stop times in both modules. See which teammate had the lower median stop time at each Grand Prix.

### Explore past sessions

In **Historical archive**, add the [Best lap column](/features/historical-results#add-the-archive-module) to a Grand Prix classification to see each driver's quickest lap. You can also browse [practice and sprint qualifying results](/features/historical-results#practice-and-sprint-qualifying) or compare [pit stops by team](/features/historical-results#pit-stops-by-team) across a season.

### Follow flags and automate podium updates

- Enable [Replay marshal flags](/features/replay-mode#replay-marshal-flags) before loading a recording to see which sectors have local yellow or double yellow flags.
- Enable **Last Race Results** and use the [Grand Prix podium event](/entities/events#grand-prix-podium) to trigger an automation once all three podium places are published.

### Control when modules appear

New **NOT** groups show a module only when none of the conditions match. Saved groups keep their original behavior. See [Visibility conditions](/cards/shared-options#show-modules-conditionally) to choose how the group works.

## Start with one card

Add **F1 Sensor** from the Home Assistant card picker and choose one of six presets:

| You want to… | Start with |
| --- | --- |
| Plan the next event | **Race weekend** |
| Compare current and forecast weather | **Weather comparison** |
| Follow practice, qualifying, sprint or race | **Follow the session** |
| Keep one driver in focus | **My driver** |
| Review results and championship progress | **Results and championship** |
| Choose every module yourself | **Build your own** |

Presets are editable starting points. All use `custom:f1-sensor-card` and the same editor.

## Combine modules {/* #combine-20-modules */}

The card includes modules for Overview, Schedule, Timing, Race Control, Team Radio (experimental), Minisectors, Results, Teammate duels, Team statistics, Championship, Historical archive, Replay, Replay telemetry, Lap history chart, Season progression, FIA documents, Track map, Battles and position changes, Strategy analysis, Session timeline, Tyres, Pit stops, Incidents and Weather.

Modules can be reordered, duplicated, disabled or limited to selected session phases. They can inherit the card's driver, team and session focus or keep independent choices.

## Configure content and presentation together

The visual editor now covers:

- module fields, filters and presentation
- shared or pinned live, replay and archive sessions
- stacked or tabbed layouts
- F1, Home Assistant and Minimal visual styles
- density, typography, logos, flags, team colors and tyre display
- timing colors with shape or text signals
- unavailable-data behavior, retained readings and Freeze view
- reusable templates and complete JSON export/import

See [Build your F1 Sensor card](/cards/modular) for the full workflow, [focused module guides](/cards/modular#choose-the-information-you-want) for detailed behavior and [shared settings](/cards/shared-options) for exact card-wide controls.

## Move an existing dashboard

The single-purpose card types have been removed from the integration. See [Move to the F1 Sensor card](/cards/modular-migration) to replace a tile or find the archived package.

## Use archive, replay and analysis deliberately

| Need | Use |
| --- | --- |
| Browse a published past classification | Historical archive |
| Play a recorded session through F1 entities | Replay |
| Compare recorded driver laps | Replay telemetry |
| Examine pace and pit-cycle evidence | Strategy analysis |
| Review detected session events | Session timeline |
| Examine close running and position changes | Battles and position changes |

Historical archive selection does not start Replay Mode. Replay and Live Delay remain shared integration controls rather than independent players inside each card.

## Know the data limits

Public timing, optional F1TV data, historical providers and replay archives have different coverage. Missing information is shown as unavailable rather than guessed. A result can exist without lap progression or telemetry, and a live map still requires usable car-position data.

If something does not appear, confirm that F1 Sensor and the card resource are current, then check the selected installation, module explanation and enabled integration features. Follow [troubleshooting](/help/overview) for the next checks.
