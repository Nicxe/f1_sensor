---
id: current-season
title: "Aktuell säsong"
description: "Slå upp säsongens schema med omgångsnummer, banor och sessionsdatum."
keywords: ["sensor.f1_current_season"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Slå upp säsongens schema med omgångsnummer, banor och sessionsdatum.

<EntityMeta id="current-season" />

<span id="state-and-attributes"></span>

Antal race under aktuell säsong.

## Tillstånd {/* #state */}

  - Heltal: antalet race under säsongen.

**Exempel**
```text
24
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `season` | sträng | Säsongens år |
| `races` | lista | Säsongens lista med kompletterade racedata |

Varje post i `races` innehåller Ergasts vanliga racedata samt:

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `country_code` | sträng | ISO-landskod (t.ex. "GB", "IT", "US") |
| `country_flag_url` | sträng | URL till landsflaggan |
| `circuit_map_url` | sträng | URL till den officiella bankartan |
| `circuit_outline_url` | sträng | URL till bild av banans kontur när den finns |
| `scheduled_laps` | tal | Planerat antal racevarv när det finns i Jolpicas sessionsdata i alfaformat |

Under sprinthelger innehåller även det nästlade objektet `Sprint` fältet `scheduled_laps` när Jolpica tillhandahåller det. Det planerade antalet kan skilja sig från antalet varv som faktiskt fullföljts.

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="current-season" />
