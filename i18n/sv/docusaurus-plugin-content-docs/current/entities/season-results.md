---
id: season-results
title: "Säsongsresultat"
description: "Slå upp raceresultat från tidigare omgångar under aktuell säsong."
keywords: ["sensor.f1_season_results"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Slå upp raceresultat från tidigare omgångar under aktuell säsong.

<EntityMeta id="season-results" />

<span id="state-and-attributes"></span>

## Tillstånd {/* #state */}

  - Heltal: antal race med resultat.

**Exempel**
```text
22
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `races` | lista | För varje race: `{round, race_name, results:[...]}` där varje resultat har samma struktur som i [Senaste raceresultat](/entities/last-race-results), inklusive fältet `grid` |

## Hantering i Recorder {/* #recorder-behavior */}

Integrationen undantar det stora attributet `races` från Recorder. Det är fortfarande tillgängligt för dashboards och mallar, men Recorder lagrar inte hela säsongens resultatlista. I den aktuella versionen behöver du inte lägga till ett Recorder-undantag enbart för att undvika att attributet lagras.

<details>
<summary>Äldre versioner: varning om attributstorlek och manuellt undantag</summary>

Äldre versioner utan det automatiska attributundantaget kan visa följande varning i Home Assistants loggar:

```text
Logger: homeassistant.components.recorder.db_schema
Source: components/recorder/db_schema.py:663
Integration: Recorder
State attributes for sensor.f1_season_results exceed maximum size of 16384 bytes. This can cause database performance issues; Attributes will not be stored
```

Sensorn kan fortfarande visa resultat i gränssnittet. Om du använder en äldre version utan det automatiska undantaget, eller avsiktligt vill undanta hela sensorn från historiken, använder du följande `recorder:`-konfiguration:

```yaml
recorder:
  exclude:
    entities:
      - sensor.f1_season_results
```

</details>

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="season-results" />
