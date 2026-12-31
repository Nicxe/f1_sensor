---
id: pit-stops
title: Show pit visits and stop times
sidebar_label: Pit Stops
description: Configure the Pit stops module and distinguish reported visits, stationary time and pit-lane time.
toc_max_heading_level: 3
---

import {Figure} from '@site/src/components/Docs';

Check how often a driver visited the pits and how long each recorded stop took. Live detail depends on [account access and coverage](/features/f1tv-auth). A replay needs archived stop records.

1. Edit an **F1 Sensor** card and select **Add module → Pit stops**.
2. Choose **All stops** or **Latest stop** and select the time fields you want.
3. Save the card. If only a count is available, look under **Reported pit visits**.

<Figure src="/img/cards/examples/replay-pit-stops.png" width={710} height={615} alt="BOT has one reported pit visit. PIA, RUS and ANT have separate rows with stop laps and durations." caption="In this replay BOT has a count only. On lap 34 PIA spent 2.200 seconds stationary and 21.265 seconds in the pit lane, including the stop." />

## Read counts and details

Match the driver and stop lap to the [session timeline](/features/weekend-analysis#read-the-session-timeline). Missing times stay `null` in the data and appear as unavailable in the card.

| Reading | What it tells you | Important limit |
| --- | --- | --- |
| **Reported pit visits** (`count`) | The driver’s reported pit count, or the number of retained detail records if larger | A count does not establish the lap or duration of an individual stop, or prove a stationary service. Counts and detail records can differ. |
| **Stationary time** (`pit_stop_time`) | Time spent stationary during a stop, in seconds | Missing stationary time remains `null`; pit-lane time cannot fill it. |
| **Pit lane time** (`pit_lane_time`) | Time for the full passage through the pit lane, in seconds | A live duration can arrive with a lap but no stationary time or event timestamp. Missing duration remains `null`. |
| **Estimated lap loss** (`pit_delta`) | A lap-time estimate of the time lost around a stop, in seconds | It needs usable lap history, can arrive later or remain `null`, and is affected by traffic, tyres and Safety Car conditions. |

**All stops** and **Latest stop** filter the detailed rows. Drivers with only a count stay under **Reported pit visits**. **Current status** describes the driver at the point you are watching, even when the stop occurred earlier.

A live update can supply a lap and pit lane time before a stationary time or timestamp arrives. Driver and team filters, Live Delay and No Spoiler Mode apply to both sections.

## Continue

- [Exact pit-stop attributes and count semantics](/entities/pit-stops)
- [Check account and feed availability](/features/f1tv-auth)
- [Compare strategy and tyre stints](/features/weekend-analysis#understand-strategy-estimates)
