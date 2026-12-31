---
id: weekend
title: Schedule and weather
description: Plan the weekend with a countdown, session times, forecasts and precipitation radar.
---

import {Figure} from '@site/src/components/Docs';

Plan the weekend with a countdown, session times, forecasts and precipitation radar. Use **Race weekend** to start with Overview, Schedule and two Weather views. You can check the schedule even when no session is running.

Edit an **F1 Sensor** card, choose **Add module** and select the module below. Check the preview and save the card when you finish.

## Overview module {/* #overview-module */}

Add **Overview** and start with the meeting, circuit and countdown fields. Optional session status, track status, lap progress and session clocks use the data available for the card's selected installation and session.

Select **Session rain risk** to show the percentage published by Race Control with its session label, for example **30 % · Practice 3**. The field hides when no valid assessment is available; an explicit **0 %** remains visible. Open the value to read the original message and its timestamp. It does not require a Race Control module or an enabled sensor entity. See [Session Rain Risk](/entities/session-rain-risk).

Use [Next Race](/entities/next-race) for schedule fields, [Current Session](/entities/current-session) for the session label and the [clock comparison](/reference/overview#which-session-clock) to choose the appropriate timer.

<Figure src="/img/cards/f1-sensor-race-weekend.png" width={355} height={480} alt="The Overview module shows the Azerbaijan Grand Prix, Baku City Circuit and a countdown above the practice schedule" caption="The Race weekend preset puts the countdown above Schedule. The date shown is an example." />

### Next race between sessions

Open **Overview > Module options > Overview mode** and choose **Next race**. **Standard** remains the default. Your saved fields and layout stay in place for live sessions, red flags, qualifying breaks and replays. Choose **Standard** to use those fields all the time.

<details>
<summary>See the between-session view for Bahrain</summary>

<Figure src="/img/cards/examples/next-race.png" width={552} height={720} alt="The Next race view shows Sakhir, a countdown, the circuit outline and tabs for winners, fastest laps, circuit and schedule." caption="This example uses the provisional 2027 season opener. Open Schedule for the session times instead of the list of past winners." />

</details>

```yaml
type: custom:f1-sensor-card
modules:
  - type: overview
    options:
      overview_mode: next_race
```

Between weekends the main countdown points to the Grand Prix. From 24 hours before the first session, it follows the next published start and keeps the race time visible. Dates without a confirmed time stay dates. A passed start time alone cannot confirm that a session is live.

- **Winners** shows up to five recent visits, including the winner’s starting position when available. One fact is selected each day. Use **Next circuit fact** to read another one. A statement about all five starts requires five valid grid positions. The starting grid can differ from the qualifying result.
- **Fastest laps** lists the fastest race lap at each visit with a verified time, driver and lap number. These are individual race results, not a circuit record.
- **Circuit** includes the first championship race, number of visits, scheduled laps, winning margin and the leading drivers and constructors by wins when available. A margin requires two finishers on the same lap and a published time gap. The weekend schedule identifies standard and sprint weekends. Sprint laps appear separately when available.
- For the 2027 races at [Sakhir](https://www.formula1.com/en/racing/2027/bahrain) and [Monza](https://www.formula1.com/en/racing/2027/italy), **Circuit** also shows circuit length and the race lap record. The distance is labelled with its reference race, [Bahrain 2025](https://www.formula1.com/en/racing/2025/bahrain) or [Italy 2026](https://www.formula1.com/en/racing/2026/italy).
- **Schedule** follows the weekend format and shows published times in the card’s time zone. **Compact** keeps the countdown and daily fact visible. Expand **Details** for the other information.

When the next session is a sprint or Grand Prix, **Next race** can show the first two starting positions up to 48 hours before the start. The heading identifies a provisional or confirmed grid. A confirmed grid can also show where each driver qualified. Sign in to Formula 1 in the integration so the card can verify the circuit, session and scheduled start against the Live Timing schedule. If the live source is unavailable, delayed or hidden by spoiler protection, you can still use the schedule.

The card reuses the race results already fetched for circuit history. The integration sends the extra details directly to the card and keeps the Next Race sensor attributes unchanged. Incomplete results limit the available facts. If spoiler protection is active or historical data cannot be trusted, the card keeps the calendar visible and omits the results.

During the 2026–27 winter break, the provisional [Bahrain opener](https://www.formula1.com/en/racing/2027/bahrain) shows calendar days at the circuit. **Schedule** shows the five start times from Formula 1 in the card’s time zone. The regular calendar replaces these times as soon as it takes over. The card includes a small set of [Sakhir results through 2025](https://api.jolpi.ca/ergast/f1/circuits/bahrain/results/1.json?limit=100), adapted from [Jolpica F1](https://github.com/jolpica/jolpica-f1/blob/main/TERMS.md). This fallback applies only to the scheduled opener in Sakhir on 14 March 2027. The published calendar takes precedence.

## Schedule module {/* #calendar-module */}

Add **Schedule**. Under **Module options**, choose the weekend or whole season, included session types and Home Assistant, circuit or UTC time. You can dim or hide past starts, mark the next session and show circuit time.

<Figure src="/img/cards/examples/schedule.png" width={632} height={220} alt="The Bahrain race start appears as 3 PM UTC and 6 PM at the circuit, with a provisional start time label." caption="Select UTC and enable Also show circuit time to compare the same start in two time zones. The date and time shown here were provisional." />

The dashboard module uses [next-race](/entities/next-race) and [season schedule](/entities/current-season) data. The native [Season Calendar entity](/entities/season-calendar) is a separate way to display sessions and build calendar automations.

## Weather module {/* #weather-module */}

Add **Weather** and choose its content under **Module options**: current conditions, race-start forecast, track conditions or an overview/automatic view. Choose metrics or a compact list, then select the fields you want.

<Figure src="/img/cards/examples/replay-weather.png" width={630} height={252} alt="Recorded replay weather with air temperature, humidity, wind speed and session rain risk." caption="The Recorded replay label identifies weather from the archived session. This example shows air temperature at the circuit." />

Forecasts and session measurements have different sources and availability. See the [weather comparison](/reference/overview#which-weather-entity) and [Track Weather](/entities/track-weather) before interpreting a missing value as current conditions.

The optional **Session rain risk** field uses [Race Control's assessment](/entities/session-rain-risk) for the identified session. It stays separate from **Rain probability** in the weather provider's forecast and **Rain detected** in track observations. When the field is selected, missing data hides it while a published **0 %** is shown.

## Precipitation radar module (beta) {/* #radar-module */}

Add **Precipitation radar (beta)** to see nearby precipitation in relation to the circuit's geographical outline. The map initially follows the next race from the selected F1 Sensor installation. When the next circuit changes, the map follows it. If the next circuit is unknown, no circuit is selected automatically.

The radar uses a community weather service. Ground-radar coverage varies by circuit, and the map gives an approximate view of approaching rain. Check the image time and data-quality notice when interpreting the map.

Under **Module options**, set **Default map zoom** from 5 to 14; the default is 13. You can also hide the circuit selector with **Show circuit selector**, which is enabled by default. When the selector is visible, you can temporarily view another circuit from the season calendar. Hiding it returns the map to the next race. The zoom buttons adjust the current view, and the scale bar helps you judge the distance between the track and approaching rain.

Turn off **Show explanations** for a more compact map. This hides the general text below the map and the timeline explanation. Image times, playback controls, the colour scale, data-quality information, source credits and any current status or circuit-layout warning remain visible.

The timeline focuses on the 30 minutes before and after the latest available precipitation image. Use **Play**, **Pause** or the timeline to compare those images, and **Latest** to return to the newest recent image. Each image shows its time and whether it is recent data or a forecast; the map also shows the latest image's age and the available time step. LibreWXR currently supplies ten-minute steps. The card does not invent intermediate images or calculate a precise rain arrival time.

Use the colour scale to compare precipitation intensity. Its labelled swatches are reference colours; their dBZ values describe the provider's image intensity, not measured rainfall in mm/h. The same scale applies to all precipitation, including snow. Map smoothing and transparency can soften the colours you see. Expand **Image intensity · dBZ** for the explanation.

Circuit outlines come from [F1 Circuits](https://github.com/bacinger/f1-circuits/tree/8094e957b8d6aa8b9f4510c93968556cccd30e02), a community dataset. These geographical lines help locate the track but are not surveyed boundaries or a guarantee of the layout used for a particular race weekend. Madrid's mapped outline is shown dashed because it may differ from the current race layout. If no outline is available, the map keeps the calendar location marker and explains the missing outline.

LibreWXR combines ground radar, satellite precipitation estimates and weather models over an OpenStreetMap base map. Zooming closer enlarges the available weather data; it does not improve its resolution. Satellite estimates can cover several kilometres per data cell. See [LibreWXR's coverage documentation](https://github.com/JoshuaKimsey/LibreWXR/blob/c917725f5cabf62aaeb8e87978498f8be9719761/docs/coverage.md) for the source differences.

The data-quality information stays visible in compact mode. **Local coverage unverified** means the service does not identify the actual source and original observation time at the circuit. This applies even when the images load successfully, including at Baku, Shanghai, Melbourne, Lusail and Yas Marina. The displayed age is the image's age; it does not verify the age of local observations. A clear map does not confirm dry weather. Expand the quality notice for more detail.

**Current weather only:** The module shows the provider's current weather timeline. It does not reproduce the weather from a recorded F1 session or follow Live Delay. During replay or delayed viewing, select **Show current weather** to view it. This does not override Global No Spoiler or a frozen view. Changing the replay or delay context can require confirmation again.

<details>
<summary>See why the radar waits during replay</summary>

<Figure src="/img/cards/examples/radar-during-replay.png" width={540} height={720} alt="The radar is paused behind a Show current weather button with Bahrain selected." caption="The radar can show a different circuit from the replay. Check the circuit before selecting Show current weather." />

</details>

Requests and playback stop when the module is hidden, leaves the visible area, is removed, or is blocked by the card's viewing controls. Returning to the module loads the map without automatically restarting the animation; select **Play** to resume. Pausing the animation keeps the visible map's periodic updates active.

If a map request fails or exceeds its 15-second timeout, the card clears the image and offers **Try again**. Use it after the connection is available again, then select **Play** if needed. The module does not repeatedly retry a failed request in the background. The public weather service is provided on a best-effort basis; precipitation accuracy and race-weekend reliability have not been validated.

Your browser fetches weather images directly from LibreWXR and base-map tiles from OpenStreetMap. No weather API key is required. The requests use the circuit area, not your device's location, and do not include your Home Assistant login or F1 TV credentials. The services receive your network address; OpenStreetMap also receives your Home Assistant site's origin as the browser referrer. Keep the visible source credits. See [LibreWXR's terms](https://librewxr.net/terms.html) and [OpenStreetMap's privacy policy](https://osmfoundation.org/wiki/Privacy_Policy) for the providers' policies.

For a compact map that always follows the next race:

```yaml
type: custom:f1-sensor-card
modules:
  - type: radar
    options:
      zoom: 13
      show_circuit_selector: false
      show_explanation: false
```

## Related guides

[Find another module](/cards/cards-overview#find-a-module) · [Change the layout](/cards/layout) · [Check missing data](/help/overview#no-live-updates)
