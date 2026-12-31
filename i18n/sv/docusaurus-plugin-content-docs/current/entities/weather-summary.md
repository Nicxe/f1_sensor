---
id: weather-summary
title: "Väderöversikt"
description: "Läs aktuellt väder och prognosen vid loppstart i en mall eller ett standardkort."
keywords: ["sensor.f1_weather"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Läs aktuellt väder och prognosen vid loppstart i en mall eller ett standardkort.

<EntityMeta id="weather-summary" />

<span id="state-and-attributes"></span>

`sensor.f1_weather` tillhandahåller kompakta väderdata för banans plats, både nu och vid loppstart.

Prognosprocenten nedan kommer från väderleverantören. [Session Rain Risk](/entities/session-rain-risk) visar separat tävlingsledningens bedömning för en identifierad session.

## Tillstånd {/* #state */}

- Tal: aktuell lufttemperatur i Home Assistants valda temperaturenhet, eller `unknown`.

**Exempel**
```text
18.6
```

:::info
Home Assistant kan visa sensortillståndet i en annan temperaturenhet, till exempel Fahrenheit, när systemet använder den enheten. Väderattributen behåller de dokumenterade källenheterna, till exempel Celsius för temperatur och meter per sekund för vindhastighet.
:::

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `season` | sträng | Säsongsår för nästa lopp |
| `round` | sträng | Omgångsnummer för nästa lopp |
| `race_name` | sträng | Grand Prix-namn |
| `race_url` | sträng | Ergast-URL för loppet |
| `circuit_id` | sträng | Banidentifierare |
| `circuit_name` | sträng | Bannamn |
| `circuit_url` | sträng | Banans URL |
| `circuit_lat` | sträng | Latitud |
| `circuit_long` | sträng | Longitud |
| `circuit_locality` | sträng | Stad/område |
| `circuit_country` | sträng | Land |

### Aktuellt väder {/* #current-conditions */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `current_temperature` | tal | Aktuell lufttemperatur (°C) |
| `current_temperature_unit` | sträng | “celsius” |
| `current_humidity` | tal | % RH |
| `current_humidity_unit` | sträng | “%” |
| `current_cloud_cover` | tal | Molnighet i % |
| `current_cloud_cover_unit` | sträng | “%” |
| `current_precipitation` | tal | Vald nederbördsmängd (mm, efter bästa förmåga) |
| `current_precipitation_amount_min` | tal | Minsta nederbördsmängd (mm) om den anges |
| `current_precipitation_amount_max` | tal | Största nederbördsmängd (mm) om den anges |
| `current_precipitation_probability` | tal | Sannolikhet för nederbörd (%) när den anges |
| `current_precipitation_probability_unit` | sträng | “%” |
| `current_precipitation_unit` | sträng | “mm” |
| `current_wind_speed` | tal | Vindhastighet (m/s) |
| `current_wind_speed_unit` | sträng | “m/s” |
| `current_wind_direction` | sträng | Förkortat väderstreck (t.ex. "NW") |
| `current_wind_from_direction_degrees` | tal | Vindriktning (grader) |
| `current_wind_from_direction_unit` | sträng | "degrees" |
| `current_wind_gusts` | tal | Vindbyarnas hastighet (m/s) |
| `current_wind_gusts_unit` | sträng | "m/s" |
| `current_visibility` | tal | Sikt (m) |
| `current_visibility_unit` | sträng | "m" |
| `current_weather_code` | tal | WMO:s väderkod |
| `current_weather_source` | sträng | "open-meteo" |

### Prognos vid loppstart {/* #forecast-at-race-start */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `race_temperature` | tal | Förväntad lufttemperatur vid loppstart (°C) |
| `race_temperature_unit` | sträng | “celsius” |
| `race_humidity` | tal | % relativ luftfuktighet vid loppstart |
| `race_humidity_unit` | sträng | “%” |
| `race_cloud_cover` | tal | % vid loppstart |
| `race_cloud_cover_unit` | sträng | “%” |
| `race_precipitation` | tal | Vald nederbörd vid loppstart (mm) |
| `race_precipitation_amount_min` | tal | Minsta nederbördsmängd (mm) om den anges |
| `race_precipitation_amount_max` | tal | Största nederbördsmängd (mm) om den anges |
| `race_precipitation_probability` | tal | Sannolikhet för nederbörd (%) när den anges |
| `race_precipitation_probability_unit` | sträng | “%” |
| `race_precipitation_unit` | sträng | “mm” |
| `race_wind_speed` | tal | Vindhastighet vid loppstart (m/s) |
| `race_wind_speed_unit` | sträng | “m/s” |
| `race_wind_direction` | sträng | Förkortat väderstreck |
| `race_wind_from_direction_degrees` | tal | Vindriktning (grader) |
| `race_wind_from_direction_unit` | sträng | "degrees" |
| `race_wind_gusts` | tal | Förväntad vindbyhastighet vid loppstart (m/s) |
| `race_wind_gusts_unit` | sträng | "m/s" |
| `race_visibility` | tal | Förväntad sikt vid loppstart (m) |
| `race_visibility_unit` | sträng | "m" |
| `race_weather_code` | tal | WMO:s väderkod vid loppstart |
| `race_weather_source` | sträng | "open-meteo" |
| `race_weather_icon` | sträng | MDI-ikonnamn som motsvarar vädersymbolen |

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="weather-summary" />
