---
id: issues
title: "Recorder en grote attributen"
description: "Begrijp waarschuwingen van Recorder over grote attributen en houd dashboardgegevens zonder onnodige geschiedenis."
---
## Grote attributen voor seizoensresultaten {/* #large-season-result-attributes */}

De waarschuwing heeft betrekking op opgeslagen geschiedenis, niet op het feit of de huidige sensor resultaten kan tonen.

:::info[Waarschuwing van Recorder]
De sensor kan een waarschuwing in de Home Assistant-logboeken veroorzaken:

```text
Logger: homeassistant.components.recorder.db_schema
Source: components/recorder/db_schema.py:663
Integration: Recorder
State attributes for sensor.f1_season_results exceed maximum size of 16384 bytes. This can cause database performance issues; Attributes will not be stored
```

De huidige entiteit blijft bruikbaar in dashboards. Als je de attribuutgeschiedenis niet nodig hebt, sluit deze dan uit van Recorder. Voeg dit samen in je bestaande `recorder` configuratie; voeg geen tweede top-level `recorder` sleutel toe:

```yaml
recorder:
  exclude:
    entities:
      - sensor.f1_season_results
```
:::

Start Home Assistant opnieuw op nadat je de Recorder-configuratie hebt gewijzigd. Historische attributen die niet zijn opgeslagen, kunnen later niet uit Recorder worden hersteld. Gebruik voor een ander symptoom [de gids voor probleemoplossing](/help/overview).

## Een ander probleem melden {/* #report-a-different-problem */}

Gebruik de [F1 Sensor issue tracker](https://github.com/Nicxe/f1_sensor/issues) voor zowel integratie- als Live Data Card-bugs. Voor problemen met dashboardkaarten selecteer je **Live data card** in het veld component van het issueformulier en voeg je een screenshot of schermopname toe wanneer het probleem visueel is.
