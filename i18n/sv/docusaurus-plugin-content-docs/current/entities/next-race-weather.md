---
id: next-race-weather
title: "Väder för nästa race"
description: "Använd Home Assistants väderkort för att se förhållanden och prognoser för nästa bana."
keywords: ["weather.f1_weather", "weather forecast"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Använd Home Assistants väderkort för att se förhållanden och prognoser för nästa bana.

<EntityMeta id="next-race-weather" />

<span id="state-and-attributes"></span>

`weather.f1_weather` ger aktuella förhållanden och inbyggda prognoser för banan som arrangerar nästa race. Visningsnamnet innehåller bana och stad när båda finns, och uppdateras när platsen för nästa race ändras.

## Tillstånd {/* #state */}

- Home Assistants vädertillstånd, som `sunny`, `cloudy`, `rainy` eller `lightning-rainy`.

**Exempel**

```text
partlycloudy
```

**Prognoser**

Entiteten stöder Home Assistants prognostyper per timme, per dygn och två gånger per dygn. Prognosvärden visas med de enheter du har valt i Home Assistant.

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `temperature` | tal | Aktuell lufttemperatur |
| `humidity` | tal | Aktuell relativ luftfuktighet (%) |
| `cloud_coverage` | tal | Aktuell molnighet (%) |
| `wind_speed` | tal | Aktuell vindhastighet |
| `wind_gust_speed` | tal | Aktuell hastighet i vindbyar |
| `wind_bearing` | tal | Aktuell vindriktning i grader |
| `visibility` | tal | Aktuell sikt |
| `race_start` | sträng | Tidsstämpel för racestart |
| `race_forecast_available` | booleskt värde | Om en prognos för racestarten finns |
| `season` | sträng | Säsongsår för nästa race |
| `round` | sträng | Omgångsnummer för nästa race |
| `race_name` | sträng | Grand Prix-namn |
| `circuit_id` | sträng | Banidentifierare |
| `circuit_name` | sträng | Bannamn |
| `circuit_locality` | sträng | Stad/område |
| `circuit_country` | sträng | Land |

:::info[Befintlig vädersensor]
Den befintliga `sensor.f1_weather` finns kvar för bakåtkompatibilitet och för F1 Sensor-kortets vädermoduler.
:::

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="next-race-weather" />
