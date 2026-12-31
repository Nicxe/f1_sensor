---
id: team-radio
title: Listen to Team Radio
sidebar_label: Team Radio
description: Configure the experimental Team Radio module, playback, filters and manual transcripts.
toc_max_heading_level: 3
---

import {Figure} from '@site/src/components/Docs';

Listen to selected radio clips from a live session or replay. Formula 1 publishes individual clips, so a quiet list can be normal.

## Set up the module

:::warning[Experimental feature]
Playback, transcript display and saved options can change. Audio and transcription start only when you request them.
:::

1. Turn on [live timing](/features/live-timing) and [connect F1TV access](/features/f1tv-auth#connect-an-account) for live Team Radio, or load a replay
   that contains radio clips.
2. Edit an **F1 Sensor** card and choose **Add module → Team Radio (experimental)**.
3. Select **Latest matching message** or **Recent messages** and save.
4. When a matching clip arrives, select **Play**. Clear any driver or team filter if you expected more clips.

<Figure src="/img/cards/examples/replay-team-radio.png" width={576} height={606} alt="Two recent messages, eight seconds for PIA and twelve for NOR, each with a Play button." caption="In this replay the New Team Radio badge marks PIA’s clip. Select Play on either message to listen without requesting a transcript." />

## Find and play a clip

**Latest matching message** shows one clip. **Recent messages** shows up to ten clips still in the rolling history. Use the card’s driver or team focus to narrow the list, or set a separate driver or team under **Module options**.

Each item can show the racing number, driver, team colors and logo, time, playback controls and transcript. If a clip only identifies the car number, the card can look up the driver and team in Driver List.

With **Mark new messages** on, a new clip shows **New Team Radio** until you play it. Transcript changes leave the indicator unchanged. Each card tracks its own indicator. Reloading starts with the latest clip as the baseline.

If playback stops working, reload the dashboard once the integration refreshes the clip. The card uses a signed local media URL that can expire. The Formula 1 token stays out of the browser.

## Optional transcription

Playback works without a Team Radio sensor. For a transcript, keep `sensor.f1_team_radio` enabled, [set up Google Gemini AI Task](/features/team-radio-transcription) and select **AI Task entity for transcription** in the module options. You supply the API key. Sending audio to the provider may incur charges.

Select **Transcribe** beside **Play** on the latest untranscribed clip. The button runs `f1_sensor.transcribe_team_radio` without forcing a repeat request. You can hide the button in module options. It is disabled in previews and frozen views and absent on older clips.

The card displays the saved transcript. Speaker turns alternate between the two sides of the card. If turns are unavailable, the text spans the full width. Transcripts may contain errors. Voice separation cannot identify the driver or engineer.

See [transcription status and errors](/features/team-radio-transcription#troubleshooting) if the request fails.

## Continue

- [Watch Team Radio in the introduction on YouTube (01:18)](https://www.youtube.com/watch?v=R72LXKdiNxA&t=78s)
- [Set up manual transcription](/features/team-radio-transcription)
- [Look up clips, history and transcript fields](/entities/team-radio)
- [Check account and feed availability](/features/f1tv-auth)
