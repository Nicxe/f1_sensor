---
id: issues
title: Recorder och stora attribut
description: Förstå Recorders varningar om stora attribut och behåll dashboarddata utan onödig historik.
---
## Stora attribut för säsongsresultat {/* #large-season-result-attributes */}

Varningen gäller lagrad historik, inte om den aktuella sensorn kan visa resultat.

:::info[Recorder-varning]
Sensorn kan orsaka en varning i Home Assistant-loggarna:

```text
Logger: homeassistant.components.recorder.db_schema
Source: components/recorder/db_schema.py:663
Integration: Recorder
State attributes for sensor.f1_season_results exceed maximum size of 16384 bytes. This can cause database performance issues; Attributes will not be stored
```

Den aktuella entiteten går fortfarande att använda i dashboards. Om du inte behöver dess attributhistorik kan du undanta den från Recorder. Slå ihop detta med din befintliga `recorder`-konfiguration; lägg inte till en andra `recorder`-nyckel på toppnivå:

```yaml
recorder:
  exclude:
    entities:
      - sensor.f1_season_results
```
:::

Starta om Home Assistant efter att du ändrat Recorder-konfigurationen. Historiska attribut som inte lagrades kan inte återställas från Recorder senare. För andra symtom använder du [felsökningen](/help/overview).

## Rapportera ett annat problem {/* #report-a-different-problem */}

Använd [F1 Sensors ärendehantering](https://github.com/Nicxe/f1_sensor/issues) för fel i både integrationen och Live Data Card. För dashboardkort väljer du **Live data card** i ärendeformulärets komponentfält och bifogar en skärmbild eller skärminspelning när problemet är visuellt.
