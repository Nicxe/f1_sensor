---
id: track-weather
title: "Banväder"
description: "Kontrollera uppmätt ban- och lufttemperatur, nederbörd och vind under en session."
keywords: ["sensor.f1_track_weather"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Kontrollera uppmätt ban- och lufttemperatur, nederbörd och vind under en session.

<EntityMeta id="track-weather" />

<span id="state-and-attributes"></span>

Mätvärdena uppdateras under en session. Ett bekräftat uppehåll ger `unknown`. Om ett förväntat livedataflöde slutar svara kan entiteten bli `unavailable`. Använd [Väder för nästa race](/entities/next-race-weather) för en prognos mellan sessionerna.

Använd [Regnrisk för sessionen](/entities/session-rain-risk) för procentsatsen som Race Control publicerar för en viss session. Den bedömningen är separat från observerat regn i detta dataflöde.

## Tillstånd {/* #state */}

- Tal: lufttemperatur i Home Assistants valda temperaturenhet, eller `unknown`.

**Exempel**
```text
18.6
```

:::info
Home Assistant kan visa sensortillståndet i en annan temperaturenhet, till exempel Fahrenheit, när systemet använder den enheten. Väderattributen behåller källans dokumenterade enheter, som Celsius för temperatur och meter per sekund för vindhastighet.
:::

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `air_temperature` | tal | Lufttemperatur (°C) |
| `air_temperature_unit` | sträng | “celsius” |
| `humidity` | tal | % RH |
| `humidity_unit` | sträng | “%” |
| `pressure` | tal | hPa |
| `pressure_unit` | sträng | “hPa” |
| `rainfall` | tal | mm |
| `rainfall_unit` | sträng | “mm” |
| `track_temperature` | tal | Bantemperatur (°C) |
| `track_temperature_unit` | sträng | “celsius” |
| `wind_speed` | tal | m/s |
| `wind_speed_unit` | sträng | “m/s” |
| `wind_from_direction_degrees` | tal | Vindriktning (grader) |
| `wind_from_direction_unit` | sträng | “degrees” |
| `measurement_inferred` | booleskt värde | Sant om datainnehållet saknade en uttrycklig tidsstämpel |
:::info
Uppdateras ungefär varje minut under en aktiv session.
:::

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="track-weather" />
