---
id: faq
title: Frequently asked questions
description: Short answers about setup, live data, the F1 Sensor card, replay and optional F1TV access.
---

Find a short answer here, or use [symptom-based troubleshooting](/help/overview) for checks in order.

## General Questions

### Which release channel should I use?

Use stable for everyday use. Beta is for testing the next release; dev is for development or a specific maintainer-led test. See [updates and release channels](/getting-started/release-channels).

### Do I need an API key or a separate weather account?

No API key is required for normal setup or public live timing. Replay Mode requires accepted Formula 1 account access. A free account worked for the tested archives. Additional authenticated live features depend on account permissions and session availability. Start with [installation](/getting-started/installation).

### Can I show the data on an ESPHome display?

Yes, through Home Assistant. F1 Sensor runs in Home Assistant; an ESPHome device can consume the entity states through its Home Assistant connection. The [e-ink example](/example/e-ink) is a separate display project.

### Where are practice and qualifying times?

Use the **Schedule** module in the [F1 Sensor card](/cards/cards-overview) for weekend or season starts. Add **Timing** to follow an active practice or qualifying session. The same schedule data is also available through the [Next race entity](/entities/next-race).

## Live Data Questions

### Do I need F1TV Auth or an F1 TV Pro subscription?

Public live timing supports session status, track flags, Race Control, weather, driver timing, tyres and confirmed incident alerts without F1TV Auth. Replay Mode needs accepted account access. [Historical archive](/features/historical-results) uses published results without pairing. This does not establish access to extra live feeds or F1 TV video replays. Read the [account and access guidance](/features/f1tv-auth) before pairing.

### Why does Track Map work in replay but not live?

Replay can contain archived car-position data. Live positions require optional F1TV access and usable data from the current session. A replay working does not prove that live position access is available. See [Track Map](/features/track-map).

### Why are Pit Stops, Team Radio or Championship Prediction unavailable?

They depend on extra data published for the session. During live timing they can need F1TV Auth; during replay the archive must contain the data. An accepted token alone does not guarantee all feeds. See the [availability matrix](/features/f1tv-auth#availability-matrix).

### Why does Pit Stops have a count but no stop times?

Reported pit counts and timed stop records come from separate data. A positive count with an empty `stops` list is valid when timing reports pit visits but usable detail records have not arrived. Counts can include a visit that ends in retirement; they do not establish stationary time, pit-lane duration or a stop lap.

Tyre stints in Strategy analysis are also separate from stop timing. A valid token or a working replay does not prove that every live pit detail is available. See [Pit Stops](/entities/pit-stops) for nullable fields, count semantics and the difference between stationary time, pit-lane time and estimated loss.

The card's [Pit stops module](/cards/pit-stops) shows reported counts separately when a driver has no detail records. A live pit-lane duration can add a partial detail row, but cannot fill the missing stationary time or event timestamp.

### Why do live sensors stop between sessions?

Between scheduled sessions, live observations show `unknown` until new data arrives. This is normal in Integration Health. If a live source fails during a session, affected entities show `unavailable`. The [live entity guide](/entities/live-data#availability-model) explains how to use these states in automations.

### How do I match updates to the TV?

Set `number.f1_live_delay` manually or measure the delay with guided calibration. [Live Delay](/features/live-delay) explains both. For recorded sessions, use [Replay Mode](/features/replay-mode) and its playback controls instead.

### Can I watch a session later without seeing results first?

Turn on [No Spoiler Mode](/features/no-spoiler-mode) before the session. Later, load the session archive with [Replay Mode](/features/replay-mode). No Spoiler Mode is not a recording service, and archive coverage varies.

### Replay Mode or Developer mode?

Use Replay Mode for watching completed sessions. [Developer mode](/help/developer-mode) uses a local timing dump for testing; it is a different workflow with different controls.

### How do I find Race Control, flags or the current session?

Use [Race Control](/entities/race-control) for messages, [Track Status](/entities/track-status) for flags, and [Current Session](/entities/current-session) for the session name. [Session Status](/entities/session-status) reports the phase, such as `live` or `suspended`. A live phase alone does not identify a Race rather than a practice session.

### Can I display the lap counter and total laps?

Use `sensor.f1_race_lap_count` and its `total_laps` attribute when available. The [Race Lap reference](/entities/race-lap) explains the state. Missing total laps can mean the source has not supplied them yet.

### Can I show minisector times?

No. The live timing source supplies a status for each minisector, but no time for
each one. In the modular F1 Sensor card, add **S1/S2/S3 minisectors** for status
blocks only, or **S1/S2/S3 with minisectors** to place those blocks under the
existing full-sector time. Purple with a diamond means overall best, green with a
circle means personal best, and yellow with a square means recorded. Yellow does
not prove that the minisector was slower than the preceding lap.

Minisectors are card data rather than Home Assistant sensors because they update
quickly for many drivers and are useful only in the current session context. If a
session or archive has no segment data, the card shows its configured unavailable
state and keeps ordinary sector timing separate. See [the modular card guide](/cards/modular#show-minisectors).

## Troubleshooting

### Do I need a sensor for every card module?

No. On current backends, the modular card gets [data automatically](/features/card-data-and-sensors) for its modules. Keep sensor entities for automations, templates, standard cards and older F1 cards. Live timing, account permissions and session availability still apply. Manual Team Radio transcription also [requires its sensor entity](/features/team-radio-transcription).

### Do I install the cards separately?

The modular F1 Sensor card comes with the integration. Restart Home Assistant after installation and refresh your browser, then follow [Your first dashboard](/getting-started/first-dashboard). The retired single-purpose cards are available separately in the [frozen archive](https://github.com/Nicxe/f1-sensor-live-data-card).

### Why do I still see an old card after updating?

The browser may have cached an older resource, or a standalone resource may remain configured. Follow [card installation and loading checks](/cards/installation). If the dashboard still uses a deprecated card type, follow [card migration](/cards/modular-migration).

### Why does my entity name differ from the documentation?

Display names can be translated; older or customized installations can also have different entity IDs. Select the actual entity in the visual editor. Examples use standard IDs; they are not instructions to rename yours.

### Why are newly added sensors missing?

Open **F1 Sensor → Reconfigure**, enable live data if needed, and select the feature. Some features, including Favorite Driver, are opt-in. Use the [configuration guide](/getting-started/add-integration).

## Can't find the answer you're looking for?

Start with [troubleshooting](/help/overview), then [collect logs](/help/debug-logging) and [get help](/help/contact).
