---
id: live-timing
title: Follow a session with Live Timing
sidebar_label: Live Timing
description: Enable live timing in Home Assistant and check the Timing and Race Control modules before the next session.
keywords: [live timing, live leaderboard, lap times, race flags, live timing setup]
---

import {Figure} from '@site/src/components/Docs';

Follow positions, lap times and Race Control messages as they arrive. Public timing works without a Formula 1 account.

## Turn on live timing

1. Open **Settings → Devices & services → F1 Sensor → Reconfigure**. If you are adding the integration, use the same setting during setup.
2. Turn on **Enable live F1 API**. This setting is off by default.
3. Keep **Install the F1 Sensor dashboard card** on. Finish the setup and save your changes.

Under **Enabled sensors**, keep any entities used by automations, templates and standard cards. The F1 Sensor card requests its own data automatically. For example, [flag lights](/blueprints/track-status-light) need Track Status and Session Status even if a dashboard already shows the flags.

## Put timing on a dashboard

1. Select **Edit dashboard → Add card → F1 Sensor**. Choose the installation you just configured if you have several.
2. Choose **Follow the session** for Overview, Timing and Race Control. To keep an existing layout, edit that card and select **Add module → Timing** instead.
3. Check **Preview data**. Between sessions, choose **Sample data** to try a race or qualifying session. The **DEMO** label identifies the preview.
4. Switch back to **Actual data** and save. Sample data only appears in the editor.

During a session, look for driver rows in **Timing**. A lap time needs a recorded lap. Race Control can stay quiet until an official message arrives.

<Figure src="/img/cards/examples/replay-session.png" width={658} height={672} alt="A clear track, three drivers with recorded lap times and a deleted lap message from Race Control." caption="This example uses Replay Mode. Overview shows the current lap, while Timing shows each driver’s last completed lap." />

## If the table is empty

Between sessions, waiting is normal. During a session, check the selected installation, [No Spoiler Mode](/features/no-spoiler-mode) and any loaded replay. Then [check the live connection](/help/overview#no-live-updates).

<details>
<summary>See the inactive source message</summary>

<Figure src="/img/cards/examples/timing-inactive.png" width={612} height={162} alt="Timing reports that the data source is inactive and current session data is unavailable." caption="Here the replay has stopped and no live session is running. Start a replay with timed laps to test the card between sessions." />

</details>

If timing works but the map or radio is empty, check [account access and feed availability](/features/f1tv-auth#availability-matrix). To keep flags from appearing before the TV picture, [set Live Delay](/features/live-delay).

## Adjust your view

[Choose timing columns](/cards/timing#choose-columns) or [compare minisectors](/cards/minisectors). For a finished session, [load a replay](/features/replay-mode).
