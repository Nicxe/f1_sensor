---
id: f1tv-auth
title: Data availability and F1TV access
keywords: [no F1TV account, live timing permissions, free account, subscription, token]
sidebar_label: F1TV access and data
description: Compare public live timing with authenticated live, archive media and Replay Mode before connecting F1TV access.
---

You can follow schedules, flags and public timing without an F1TV account. Connect a Formula 1 account for Replay Mode or additional live feeds.

## Availability matrix

| You want | Account access | What to expect |
| --- | --- | --- |
| Schedules, standings and public live timing | No token | Session status, flags, Race Control, weather, driver timing, tyres and confirmed incident alerts |
| Extra live features | Connected access plus permission for the feed | Track Map, Pit Stops, Team Radio, Championship Prediction and extra telemetry depend on the account and published session data |
| Recorded timing with Replay Mode | Accepted Formula 1 account access | A free account worked for the tested archive resources; files and coverage vary by session |
| Published historical classifications | No F1TV Auth | Use [Historical archive](/features/historical-results); it does not start Replay Mode |

For the differences between free and paid accounts, [check the dated observations](/features/f1tv-access-evidence#availability-matrix). Coverage varies by session and plan.

## Connect an account

1. Install the [F1TV Token Helper](https://chromewebstore.google.com/detail/f1tv-token-helper-beta/bbpgdcjohdjcechlffloekhpgdbjoafh) in a Chromium browser.
2. In **Settings → Devices & services → F1 Sensor → Reconfigure**, select **Connect F1TV access with Token Helper**, then **Open website**.
3. Keep the original pairing tab active and open the extension. Sign in to Formula 1 if prompted. Return to that tab, select **Fetch**, then **Send to Home Assistant**.
4. After the integration reloads, check `sensor.f1_f1tv_token_status` and try the feature in an appropriate session. If the link expires, [restart pairing from Home Assistant](/help/f1tv-auth-setup#step-1---start-pairing-from-home-assistant).

Never share tokens, callback URLs or pairing screenshots. The helper sends the authorization value to your own Home Assistant instance.

### What the live checks establish

[Read the full live observations](/features/f1tv-access-evidence#what-the-live-checks-establish), including quiet feeds, tested windows, radio metadata and partial pit timing. An accepted token alone never proves that a particular feed is available.

## How F1TV Auth changes live timing

Public live timing continues when access is missing, expired, invalid or rejected. Connected access adds requests for extra live feeds and for Formula 1 archive discovery, downloads, telemetry and Team Radio media. Your account still needs permission and the session must publish suitable data.

## What can I watch without an F1TV account? {/* #what-works-without-f1tv-auth */}

Public live timing covers the normal live features most dashboards and automations use:

| Public live data | Examples |
| --- | --- |
| Session state | Current session, session status, session clocks, lap count |
| Track and race control | Track status, Safety Car, Race Control messages, track limits, investigations |
| Weather | Live trackside weather during active sessions |
| Driver timing | Driver list, classification, timing app data, tyres, tyre statistics, top three |
| Incident detection | Confirmed likely stopped-car or on-track incident alerts from public timing, Track Status, and Race Control context |

A quiet event-driven feed does not by itself mean authentication has failed. See the [public-feed observations](/features/f1tv-access-evidence#public-feed-observations) for the tested session limits.

## What F1TV Auth can add during live sessions

Besides the extra feeds in the table, authenticated car data can refine [formation start](/entities/formation-start) and help identify [earlier incident candidates](/features/incident-detection).

## Account and access requirements {/* #subscription-requirement */}

A free Formula 1 account accessed the tested timing archives, including Replay Mode resources. Live car positions and telemetry arrived only with the tested paid account. These findings do not establish every subscription plan or guarantee every archive file. [Read the dated account and archive checks](/features/f1tv-access-evidence#archive-access-checks).

Timing archives do not provide F1 TV video replay access. Formula 1 can change permissions or publication on its unofficial timing API.

:::info[If a feature stays empty]
Check the token locally, then confirm that Formula 1 accepts it. The account must have permission for the feed and the session must publish the data.
:::

## Token Helper and renewal

Home Assistant does not ask for your Formula 1 password. F1 Sensor tries to renew the token during its final 24 hours, even with your browser closed. Temporary failures are retried. You need to pair again when the underlying session expires, is revoked or is missing from the token.

[Check expiry, renew or clear access](/help/f1tv-auth-setup#step-3---understand-token-lifetime) using the status sensors and controls. The observed session lifetime of about 30 days is measured from sign-in.

## Privacy and safety

F1 Sensor stores only the authorization value needed for live timing. Diagnostics and public issue reports should never include tokens, full `Authorization` headers, cookies, callback URLs, nonce values, or browser session data.

The saved authorization value is part of the Home Assistant config entry and normally follows that entry into Home Assistant backups. Before sharing a backup, treat it as containing credentials. Use `button.f1_clear_f1tv_access` to remove the saved value and revoke the Formula 1 browser session if you suspect exposure.

Downloaded diagnostics can include redacted token health and live timing activity. They should not include secrets or high-frequency telemetry.

## Limitations

- Live driver race information and prediction data arrived with the tested paid account during a race. A single prediction snapshot cannot establish how often predictions change.
- Pit counts, pit-lane duration and stationary time have separate coverage. Live stationary time remains unverified.
- Replay Mode uses the same saved authorization as authenticated live features. Access to an archive and permission to receive a live feed are separate.

## Related pages

- [Track Map](/features/track-map)
- [Incident Detection](/features/incident-detection)
- [Replay Mode](/features/replay-mode)
- [F1TV Token Helper](/help/f1tv-token-helper)
- [F1TV Auth Setup](/help/f1tv-auth-setup)
- [Diagnostics](/entities/diagnostics)
