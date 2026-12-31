---
id: modular-migration
title: Move to the F1 Sensor card
sidebar_label: Migrate older cards
description: Replace retired single-purpose dashboard cards and find the archived card package.
toc_max_heading_level: 2
---

F1 Sensor 7.0 ships one dashboard card, `custom:f1-sensor-card`. An upgrade leaves your saved dashboard configuration in place. A dashboard tile that still uses a retired card type will show a missing custom element unless you install that card separately.

<span id="convert-an-existing-card" />
<span id="read-the-conversion-review" />
<span id="restore-or-export-the-original" />

## Before upgrading

Back up your dashboard. If your installed version still offers **Review conversion** in the old card editor, duplicate the card and convert the copy. Review changed settings and custom entity sources, save the modular card, and compare both tiles before removing the original. Already converted cards use `custom:f1-sensor-card` and can be kept as they are.

<span id="build-the-replacement-manually" />
<span id="finish-the-new-configuration" />

## After upgrading

Add an **F1 Sensor** card alongside the old tile. Choose the closest [preset](/cards/modular#start-with-a-preset) and select the modules below. Check your installation, columns, driver filters and appearance before saving. Keep the old tile's YAML until you have compared the result.

To continue using the retired cards, follow the manual installation instructions in the [frozen standalone archive](https://github.com/Nicxe/f1-sensor-live-data-card). Its README lists the tested versions and resource URL. The archive has no ongoing maintenance or guarantee of compatibility with future releases.

<span id="understand-what-the-converter-creates" />

## Choose replacement modules

| Former card | Suggested modules |
| --- | --- |
| Weekend Hub | Overview, Session timeline, Strategy analysis, Battles and position changes, Replay telemetry |
| Next Race | Overview, Schedule, current weather and race-start forecast |
| Race Weather | Current weather and race-start forecast |
| Season Calendar | Schedule with the whole season selected |
| Live Session | Overview and track weather |
| Practice, qualifying or race timing | Timing, with Pit stops added for the race view |
| Starting Grid | Results in starting-grid mode |
| Race Control | Race Control |
| FIA Documents | FIA documents |
| Investigations or Track Limits | Incidents in the matching view |
| Tyre Statistics | Tyres in statistics mode |
| Pit Stops | Pit stops and Tyres |
| Driver Lap Times | Timing with gap controls |
| Results | Results and Historical archive |
| Session Archive or Lap Position Progression | Historical archive in the matching view |
| Driver or constructor championship | Championship for drivers or teams |
| Season Progression | Season progression |
| Replay Control | Replay |
| Track Map | Track map |
