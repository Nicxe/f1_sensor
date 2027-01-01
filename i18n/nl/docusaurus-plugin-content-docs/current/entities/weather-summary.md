---
id: weather-summary
title: "Weersamenvatting"
description: "Lees de huidige omstandigheden en de voorspelling voor de race-start in een sjabloon of standaardkaart."
keywords: ["sensor.f1_weather"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Lees de huidige omstandigheden en de voorspelling voor de race-start in een sjabloon of standaardkaart.

<EntityMeta id="weather-summary" />

<span id="state-and-attributes"></span>

`sensor.f1_weather` biedt compacte weergegevens voor de circuitlocatie, zowel nu als bij de start van de race.

De onderstaande prognosepercentages komen van de weerprovider. [Session Rain Risk](/entities/session-rain-risk) geeft daarnaast afzonderlijk Race Control's beoordeling weer voor een geïdentificeerde sessie.

## Status {/* #state */}

- Getal: huidige luchttemperatuur in de door Home Assistant gekozen temperatuureenheid, of `unknown`.

**Voorbeeld**
```text
18.6
```

:::info
Home Assistant kan de sensorstatus in een andere temperatuureenheid weergeven, zoals Fahrenheit, wanneer je systeem die eenheid gebruikt. De weerattributen blijven in de gedocumenteerde broneenheden, zoals Celsius voor temperaturen en meter per seconde voor windsnelheid.
:::

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `season` | string | Seizoensjaar voor de volgende race |
| `round` | string | Rondenummer voor de volgende race |
| `race_name` | string | Naam van de Grand Prix |
| `race_url` | string | Ergast-race-URL |
| `circuit_id` | string | Circuit-ID |
| `circuit_name` | string | Circuitnaam |
| `circuit_url` | string | Circuit-URL |
| `circuit_lat` | string | Breedtegraad |
| `circuit_long` | string | Lengtegraad |
| `circuit_locality` | string | Stad/gebied |
| `circuit_country` | string | Land |

### Huidige omstandigheden {/* #current-conditions */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `current_temperature` | getal | Huidige luchttemperatuur (°C) |
| `current_temperature_unit` | string | “celsius” |
| `current_humidity` | number | % RV |
| `current_humidity_unit` | string | “%” |
| `current_cloud_cover` | number | % bewolking |
| `current_cloud_cover_unit` | string | “%” |
| `current_precipitation` | number | Geselecteerde neerslaghoeveelheid (mm, beste inschatting) |
| `current_precipitation_amount_min` | number | Min. neerslaghoeveelheid (mm) indien opgegeven |
| `current_precipitation_amount_max` | number | Max. neerslaghoeveelheid (mm) indien opgegeven |
| `current_precipitation_probability` | number | Kans op neerslag (%) indien opgegeven |
| `current_precipitation_probability_unit` | string | “%” |
| `current_precipitation_unit` | string | “mm” |
| `current_wind_speed` | number | Windsnelheid (m/s) |
| `current_wind_speed_unit` | string | “m/s” |
| `current_wind_direction` | string | Hoekafkorting (bijv. "NW") |
| `current_wind_from_direction_degrees` | number | Windrichting (graden) |
| `current_wind_from_direction_unit` | string | "graden" |
| `current_wind_gusts` | number | Windvlaag-snelheid (m/s) |
| `current_wind_gusts_unit` | string | "m/s" |
| `current_visibility` | number | Zicht (m) |
| `current_visibility_unit` | string | "m" |
| `current_weather_code` | number | WMO-weersinterpretatiecode |
| `current_weather_source` | string | "open-meteo" |

### Weersverwachting bij de start van de race {/* #forecast-at-race-start */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `race_temperature` | number | Verwachte luchttemperatuur bij de start van de race (°C) |
| `race_temperature_unit` | string | “celsius” |
| `race_humidity` | number | % RV bij de start van de race |
| `race_humidity_unit` | string | “%” |
| `race_cloud_cover` | number | % bij de start van de race |
| `race_cloud_cover_unit` | string | “%” |
| `race_precipitation` | number | Geselecteerde neerslag bij de start van de race (mm) |
| `race_precipitation_amount_min` | number | Min. hoeveelheid neerslag (mm) indien opgegeven |
| `race_precipitation_amount_max` | number | Max. hoeveelheid neerslag (mm) indien opgegeven |
| `race_precipitation_probability` | number | Kans op neerslag (%) indien opgegeven |
| `race_precipitation_probability_unit` | string | “%” |
| `race_precipitation_unit` | string | “mm” |
| `race_wind_speed` | number | Windsnelheid bij de start van de race (m/s) |
| `race_wind_speed_unit` | string | “m/s” |
| `race_wind_direction` | string | Windstreekafkorting |
| `race_wind_from_direction_degrees` | number | Windrichting (graden) |
| `race_wind_from_direction_unit` | string | "graden" |
| `race_wind_gusts` | number | Verwachte windstootsnelheid bij de start van de race (m/s) |
| `race_wind_gusts_unit` | string | "m/s" |
| `race_visibility` | number | Verwachte zichtbaarheid bij de start van de race (m) |
| `race_visibility_unit` | string | "m" |
| `race_weather_code` | number | WMO-weersinterpretatiecode bij de start van de race |
| `race_weather_source` | string | "open-meteo" |
| `race_weather_icon` | string | MDI-pictogramnaam die overeenkomt met het weersymbool |

## Gerelateerde referenties {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="weather-summary" />
