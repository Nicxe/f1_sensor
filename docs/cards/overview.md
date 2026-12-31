---
id: cards-overview
title: F1 Sensor dashboard card
sidebar_label: Find a module
description: Build one Formula 1 dashboard card from presets and configurable modules.
---

import {ModuleCatalog, Figure} from '@site/src/components/Docs';
import {cardsCatalog} from '@site/src/data/cardsCatalog';
import ModuleBookmarks from '@site/src/components/ModuleBookmarks';

Choose a preset for a complete dashboard or add individual modules to the **F1 Sensor** card. [Build and configure the card](/cards/modular) in the visual editor.

<span id="module-options-and-data-notes" />

## Find a module

<ModuleBookmarks />

Edit your card, select **Add module**, choose the module and save. Use the list below for settings and data requirements.

<ModuleCatalog cards={cardsCatalog} />

<span id="adding-cards" />
<span id="bundled-installation" />
<span id="installation" />

## Add your first card

Open **Edit dashboard → Add card → F1 Sensor**. Select the installation if you have several. The editor opens on **Build your own**. Choose **Race weekend** to see a schedule between sessions or **Follow the session** for [live timing](/features/live-timing).

<Figure src="/img/cards/f1-sensor-race-weekend.png" width={355} height={480} alt="F1 Sensor Race weekend card showing the Azerbaijan Grand Prix, circuit, countdown and schedule" caption="The Race weekend preset running in Home Assistant." />

For a YAML dashboard, this is the smallest working configuration.

```yaml
type: custom:f1-sensor-card
```

With one F1 Sensor installation, the card discovers it and requests data for its modules automatically. Matching sensors are optional for modules. Keep them enabled for automations, templates, standard cards and older F1 cards.

<span id="available-cards" />
<span id="card-reference" />

<span id="choose-which-cards-to-install" />

## Dashboard card installation

**Install the F1 Sensor dashboard card** in the integration settings controls registration of the modular card. Turn this off if you only use the entities and automations. For dashboards with an older card type, see [Move to the F1 Sensor card](/cards/modular-migration).

## Choose a starting preset

[Compare the six starting templates](/cards/modular#start-with-a-preset) before replacing the content of an existing card. You can change its appearance without replacing the modules.

## Combine the available modules

Modules can be reordered, duplicated, temporarily disabled or shown only during selected session phases. Each module has its own fields, filters, data availability rules and optional driver or team focus.

For example, combine [Timing](/cards/timing) with [Minisectors](/cards/minisectors) and [Race Control](/cards/session#race-control-module). Minisectors show the status of each segment in S1, S2 and S3. They do not measure a time for each segment.

<Figure src="/img/cards/examples/replay-session.png" width={658} height={672} alt="Overview shows lap 35 of 58 above three timing rows and a Race Control message." caption="Abu Dhabi replay. This card shows three drivers and the latest official message. You can set each limit separately." />

## Configure the card visually

Start with the content and finish with the appearance.

1. Choose a preset or add modules.
2. Select the fields, filters and presentation for each module.
3. Choose a [stacked, tabbed or column layout](/cards/layout) and set the shared driver, team and session focus.
4. Adjust the style, density, typography and timing signals.
5. Preview the result before saving.

You can export the complete card configuration or a named reusable template as JSON. Import shows a review before replacing the current editor draft.

## Continue from here

<span id="shared-options" />
<span id="migrating-from-the-old-standalone-card" />
<span id="related" />
<span id="f1-weekend-hub-card" />
<span id="f1-live-session-card" />
<span id="f1-next-race-card" />
<span id="f1-race-weather-card" />
<span id="f1-season-calendar-card" />
<span id="f1-race-control-card" />
<span id="f1-fia-documents-card" />
<span id="f1-qualifying-timing-card" />
<span id="f1-practice-timing-card" />
<span id="f1-race-lap-card" />
<span id="f1-starting-grid-card" />
<span id="f1-results-card" />
<span id="f1-lap-position-progression-card" />
<span id="f1-tyre-statistics-card" />
<span id="f1-pit-stop-overview-card" />
<span id="f1-driver-lap-times-card" />
<span id="f1-investigations-card" />
<span id="f1-track-limits-card" />
<span id="f1-championship-prediction-drivers-card" />
<span id="f1-championship-prediction-teams-card" />
<span id="f1-season-progression-card" />
<span id="f1-replay-control-card" />
<span id="f1-track-map-card" />

- [Understand shared configuration](/cards/shared-options)
- [Move from a deprecated card](/cards/modular-migration)
- [Improve readability and keyboard access](/cards/modular-accessibility)
- [Fix card loading problems](/cards/installation#card-loading-checks)
