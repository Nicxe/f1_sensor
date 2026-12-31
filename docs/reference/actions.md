---
id: actions
title: F1 Sensor actions
description: Choose the action to clear saved Race Control messages or request a Team Radio transcript.
keywords: [services, service call, clear race control log, transcribe team radio]
---

F1 Sensor adds two actions to Home Assistant. Open **Developer tools → Actions** to find them or select the action in an automation. Use the IDs from your installation.

## Clear the Race Control log

`f1_sensor.clear_race_control_log` clears the saved messages for the current session on one F1 Sensor installation. Run it only if you want to discard those messages.

Supply **one** of these fields.

| Field | Value |
| --- | --- |
| `entity_id` | Your [Race Control sensor](/entities/race-control), for example `sensor.f1_race_control` |
| `entry_id` | The F1 Sensor configuration entry if you use the card without exposing the sensor |

If the log is unavailable, check the selected installation and the sensor ID.

## Transcribe Team Radio

`f1_sensor.transcribe_team_radio` sends the latest published clip to your selected AI Task provider. This experimental action can incur charges. Keep the Team Radio sensor enabled for this action even if you already see clips in a module.

| Field | Value |
| --- | --- |
| `entity_id` | Your [Team Radio sensor](/entities/team-radio) |
| `ai_task_entity_id` | A Google Gemini AI Task entity. Other providers have not been validated for MP3 transcription. |
| `force` | Optional. The default is `false`. Setting it to `true` requests a new transcript even if one is cached. |

[Set up transcription and check the result](/features/team-radio-transcription) before adding the action to an automation.

## Control playback or delay

Use the [Replay buttons and media player](/reference/replay-controls) to control a recording. Use the [Live Delay number and calibration helpers](/reference/live-delay-controls) to match a live broadcast.
