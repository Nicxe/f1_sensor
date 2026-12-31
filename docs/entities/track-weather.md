---
id: track-weather
title: "Track Weather"
description: "Check measured track and air temperatures, rainfall and wind during a session."
keywords: ["sensor.f1_track_weather"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Check measured track and air temperatures, rainfall and wind during a session.

<EntityMeta id="track-weather" />

<span id="state-and-attributes"></span>

Measurements update during a session. A confirmed break gives `unknown`. If an expected live feed stops responding, the entity can become `unavailable`. For a forecast between sessions, use [Next Race Weather](/entities/next-race-weather).

For the percentage published by Race Control for a specific session, use [Session Rain Risk](/entities/session-rain-risk). That assessment is separate from observed rain in this feed.

## State

- Number: air temperature in Home Assistant's selected temperature unit, or `unknown`.

**Example**
```text
18.6
```

:::info
Home Assistant may display the sensor state in another temperature unit, such as Fahrenheit, when your system uses that unit. The weather attributes remain in the documented source units, such as Celsius for temperatures and meters per second for wind speed.
:::

## Attributes

| Attribute | Type | Description |
| --- | --- | --- |
| `air_temperature` | number | Air temperature (°C) |
| `air_temperature_unit` | string | “celsius” |
| `humidity` | number | % RH |
| `humidity_unit` | string | “%” |
| `pressure` | number | hPa |
| `pressure_unit` | string | “hPa” |
| `rainfall` | number | mm |
| `rainfall_unit` | string | “mm” |
| `track_temperature` | number | Track temperature (°C) |
| `track_temperature_unit` | string | “celsius” |
| `wind_speed` | number | m/s |
| `wind_speed_unit` | string | “m/s” |
| `wind_from_direction_degrees` | number | Wind direction (degrees) |
| `wind_from_direction_unit` | string | “degrees” |
| `measurement_inferred` | boolean | True if payload had no explicit timestamp |
:::info
Updates approximately every minute during an active session.
:::

## Related references

<span id="next-steps"></span>

<RelatedReferences id="track-weather" />
