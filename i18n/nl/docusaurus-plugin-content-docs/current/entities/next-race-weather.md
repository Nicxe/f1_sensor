---
id: next-race-weather
title: "Weer voor volgende race"
description: "Gebruik de weerkaart van Home Assistant om de omstandigheden en voorspellingen voor het volgende circuit te bekijken."
keywords: ["weather.f1_weather", "weather forecast"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Gebruik de weerkaart van Home Assistant om de omstandigheden en voorspellingen voor het volgende circuit te bekijken.

<EntityMeta id="next-race-weather" />

<span id="state-and-attributes"></span>

`weather.f1_weather` geeft de huidige omstandigheden en native voorspellingen voor het circuit waar de volgende race plaatsvindt. De weergavenaam bevat het circuit en de stad wanneer beide beschikbaar zijn, en wordt bijgewerkt wanneer de bestemming van de volgende race verandert.

## Status {/* #state */}

- Weerconditie van Home Assistant, zoals `sunny`, `cloudy`, `rainy` of `lightning-rainy`.

**Voorbeeld**

```text
partlycloudy
```

**Voorspellingen**

De entiteit ondersteunt de uurlijkse, dagelijkse en tweemaal-daagse voorspellingstypen van Home Assistant. Voorspellingswaarden gebruiken je Home Assistant-voorkeuren voor eenheden wanneer ze in de UI worden weergegeven.

## Kenmerken {/* #attributes */}

| Kenmerk | Type | Beschrijving |
| --- | --- | --- |
| `temperature` | number | Huidige luchttemperatuur |
| `humidity` | number | Huidige relatieve luchtvochtigheid (%) |
| `cloud_coverage` | number | Huidige bewolking (%) |
| `wind_speed` | number | Huidige windsnelheid |
| `wind_gust_speed` | number | Huidige windstootsnelheid |
| `wind_bearing` | number | Huidige windrichting in graden |
| `visibility` | number | Huidig zicht |
| `race_start` | string | Tijdstempel van de race-start |
| `race_forecast_available` | boolean | Of er een voorspelling voor de race-start beschikbaar is |
| `season` | string | Seizoenjaar voor de volgende race |
| `round` | string | Rondenummer voor de volgende race |
| `race_name` | string | Grand Prix-naam |
| `circuit_id` | string | Circuit-ID |
| `circuit_name` | string | Circuitnaam |
| `circuit_locality` | string | Stad/regio |
| `circuit_country` | string | Land |

:::info[Bestaande weersensor]
De bestaande `sensor.f1_weather` blijft beschikbaar voor achterwaartse compatibiliteit en voor de weermodules van de F1 Sensor-kaart.
:::

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="next-race-weather" />
