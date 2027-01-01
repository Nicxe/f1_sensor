---
id: track-weather
title: "Track Weather"
description: "Controleer de gemeten baan- en luchttemperaturen, neerslag en wind tijdens een sessie."
keywords: ["sensor.f1_track_weather"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Controleer de gemeten baan- en luchttemperaturen, neerslag en wind tijdens een sessie.

<EntityMeta id="track-weather" />

<span id="state-and-attributes"></span>

Metingen worden bijgewerkt tijdens een sessie. Een bevestigde onderbreking geeft `unknown`. Als een verwachte live feed niet meer reageert, kan de entiteit `unavailable` worden. Gebruik voor een voorspelling tussen sessies [Next Race Weather](/entities/next-race-weather).

Gebruik voor het percentage dat Race Control voor een specifieke sessie publiceert [Session Rain Risk](/entities/session-rain-risk). Die beoordeling staat los van waargenomen regen in deze feed.

## Status {/* #state */}

- Getal: luchttemperatuur in de door Home Assistant gekozen temperatuureenheid, of `unknown`.

**Voorbeeld**
```text
18.6
```

:::info
Home Assistant kan de sensorstatus weergeven in een andere temperatuureenheid, zoals Fahrenheit, wanneer je systeem die eenheid gebruikt. De weersattributen blijven in de gedocumenteerde broneenheden, zoals Celsius voor temperaturen en meters per seconde voor windsnelheid.
:::

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `air_temperature` | nummer | Luchttemperatuur (°C) |
| `air_temperature_unit` | string | “celsius” |
| `humidity` | nummer | % RV |
| `humidity_unit` | string | “%” |
| `pressure` | nummer | hPa |
| `pressure_unit` | string | “hPa” |
| `rainfall` | nummer | mm |
| `rainfall_unit` | string | “mm” |
| `track_temperature` | nummer | Baan temperatuur (°C) |
| `track_temperature_unit` | string | “celsius” |
| `wind_speed` | nummer | m/s |
| `wind_speed_unit` | string | “m/s” |
| `wind_from_direction_degrees` | number | Windrichting (graden) |
| `wind_from_direction_unit` | string | “graden” |
| `measurement_inferred` | boolean | Waar als de payload geen expliciete timestamp had |
:::info
Wordt ongeveer elke minuut bijgewerkt tijdens een actieve sessie.
:::

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="track-weather" />
