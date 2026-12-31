---
id: add-integration
title: Configure F1 Sensor
description: Choose your data, enable live features, and find the entities created by F1 Sensor.
---

Start with the included dashboard card. Turn on live timing if you want to follow a session or make your lights react to flags.

## Open setup {/* #manual-configuration */}

If the form is already open, go straight to the settings below. Otherwise, after [installation](/getting-started/installation), select **Settings → Devices & services → Add integration → F1 Sensor** or [open setup in Home Assistant](https://my.home-assistant.io/redirect/config_flow_start?domain=f1_sensor).

## Choose modules and sensors separately

Add modules in the **F1 Sensor** card editor. The card requests its data automatically. Select **Enabled sensors** for anything you use in automations, templates, standard cards or older dashboards.

Keep your current choices when upgrading. Removing a selection can delete its registry entry and affect existing automations. [Read the upgrade notice](/getting-started/required-data-choice) before reducing the list.

## Configuration choices

Change these choices later in **Settings → Devices & services → F1 Sensor**. Use **Reconfigure** for live settings.

| Setting | What to choose |
| --- | --- |
| **Device name** | Keep the default unless you run multiple F1 Sensor entries |
| **Install the F1 Sensor dashboard card** | Leave this on to make the card available in the dashboard editor |
| **Enabled sensors** | Select the static, live, and helper entities you want Home Assistant to create |
| **Enable live F1 API** | Off by default. Turn it on for live session status, track status, Safety Car, Race Control, weather, timing, tyres, and incident alerts |
| **First day of race week** | Monday by default. Choose when `binary_sensor.f1_race_week` should turn on for your dashboards and automations |
| **Connect F1TV access with Token Helper** | Optional. Connect account access for Replay Mode, Formula 1 timing archives, or extra live features such as Track Map, Pit Stops, Team Radio, Championship Prediction and earlier incident candidates |

## Live data setup

[Public live timing](/features/live-timing) works without pairing. The live setting applies to both the dashboard and the entities you select. To match a TV broadcast, set an initial delay and [calibrate it while watching](/features/live-delay).

Check [account requirements](/features/f1tv-auth#availability-matrix) for extra feeds. [Replay Mode](/features/replay-mode) uses archived timing files. A recording can include data the account could not receive live.

## Check your setup

1. Add the [Race weekend dashboard preset](/getting-started/first-dashboard). Schedule information is useful between sessions.
2. If you selected the Next race entity, open the **Race** device and check its race name and schedule attributes.
3. If you enabled live data, an inactive live state between sessions is normal. Use [data availability](/features/f1tv-auth) before treating waiting as a setup error.
4. For an automation, confirm that its required entities are selected, then use a [device trigger or blueprint](/automation).

## Device structure

Find the six F1 Sensor devices under **Settings → Devices & services → Devices**.

| Device | What it contains |
| --- | --- |
| **Race** | Next race info, track time, race week indicator, season calendar |
| **Championship** | Driver and constructor standings, points progression, championship predictions* |
| **Session** | Session status, track status, safety car, weather, timing sensors, starting grid, formation start*, overtake mode, straight mode |
| **Drivers** | Driver list, tyres, tyre statistics, driver positions, favorite driver, pit stops*, team radio* |
| **Officials** | Race control messages, FIA documents, track limits, investigations |
| **System** | Live delay, calibration controls, replay controls, live timing connectivity, F1TV token status and controls |

*Entities marked with an asterisk depend on either [Replay Mode](/features/replay-mode) or optional [F1TV Auth](/features/f1tv-auth), depending on whether you are using historical replay data or extra live timing data.

See [available device triggers](/reference/device-triggers) to choose a device in the automation editor.
For device changes in older releases, see [upgrading an existing setup](/getting-started/release-channels#upgrading-an-existing-setup).

## Find your entities

This documentation always refers to the standard `entity_id`, for example `sensor.f1_track_status` or `binary_sensor.f1_safety_car`.

Display names in Home Assistant can be localized, and older installations may already have different registry IDs. When you search in Home Assistant, search for `f1_` or check the entity’s `entity_id` in the entity settings instead of relying on the display name alone.
