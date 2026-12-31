---
id: overview
title: Find and fix a problem
description: Start with the symptom, distinguish waiting for data from a setup issue, and collect useful F1 Sensor logs.
---

A quiet timing table between sessions is normal. During a session, start with [the live data checks](#no-live-updates).

## Where to start

- **Integration missing.** [Finish installation](/getting-started/installation) and restart Home Assistant.
- **Card missing.** Refresh the browser after the restart, then [check the card resource](/cards/installation#card-loading-checks).
- **Empty module.** Confirm the selected installation and [check the module’s data requirements](/features/card-data-and-sensors).
- **Automation stopped working.** [Check the entity ID](#missing-entity-or-old-card) and confirm that the sensor is still selected.
- **No cars on Track Map.** [Read the map status](/features/track-map#status-messages) to check access and position data.
- **Timing ahead of TV.** [Set Live Delay](/features/live-delay) for your broadcast.
- **Missing replay.** [Check the year and refresh the list](#a-replay-session-is-missing).
- **Frozen results.** Check whether [No Spoiler Mode](/features/no-spoiler-mode) is still on.
- **Pairing failed.** Keep the original tab active and [check whether the link expired](/help/f1tv-token-helper#troubleshooting).
- **Recorder warning.** [Check large attributes](/help/issues) on result sensors.

## No live updates

If you see no live data, try **Sample data** in the card editor first. A working demo confirms that the card can render. It does not check the live feed.

1. Open F1 Sensor **Reconfigure** and confirm **Enable live F1 API** is on.
2. For modular cards, check the selected installation and module explanation. Their automatic data does not require matching sensors. For an automation, template, standard card or older F1 card, confirm that its required entities are selected.
3. Read the card’s session context, or `sensor.f1_current_session` and `sensor.f1_session_status` if selected. Between sessions, some live observations show `unknown`. During a session, `unavailable` can mean an expected feed has stopped responding.
4. Check `switch.f1_no_spoiler_mode`. If it is on, live delivery is intentionally stopped.
5. If Replay Mode is active, stop it when you want to return to live timing.
6. For an authenticated feature, check `sensor.f1_f1tv_token_status` and the [availability matrix](/features/f1tv-auth#availability-matrix).

If a diagnostic entity is disabled or has a different ID, find it in the integration's entity list before copying a reference into your dashboard.

## A replay session is missing

1. Check the year selected in `select.f1_replay_year`.
2. Refresh the session list with `button.f1_replay_refresh`.
3. Inspect `sensor.f1_replay_status` for `index_error` or `download_error`.
4. If the session just ended, try again later. Formula 1 controls when archived timing becomes available.

See [Replay Mode](/features/replay-mode#using-replay-mode) for loading and playback, and [Replay controls](/reference/replay-controls#replay-status-sensor) for status fields.

## Missing entity or old card

The modular F1 Sensor card discovers data from its selected installation. It does not need an entity enabled for each module.

Standard cards, older F1 cards, templates and automations use actual entity IDs, which may differ from the examples. Use the ID shown in **Settings → Devices & services → Entities**. Check [your sensor choices](/getting-started/add-integration) if it is missing.

After updating, restart Home Assistant and refresh the browser. Follow the [migration guide](/cards/modular-migration) if you used the old standalone card. Confirm the bundled card works before removing old resources.

## Still not working?

[Collect debug logs](/help/debug-logging), reproduce the issue once, and [choose the right support channel](/help/contact). Include the F1 Sensor and Home Assistant versions, session/mode, expected result and actual result. Review files for credentials before sharing them.

For short answers, browse the [FAQ](/help/faq).
