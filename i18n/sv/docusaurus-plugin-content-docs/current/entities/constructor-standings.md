---
id: constructor-standings
title: "Konstruktörsmästerskapet"
description: "Hitta den ledande konstruktören och jämför poäng och segrar i den publicerade ställningen."
keywords: ["sensor.f1_constructor_standings"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Hitta den ledande konstruktören och jämför poäng och segrar i den publicerade ställningen.

<EntityMeta id="constructor-standings" />

<span id="state-and-attributes"></span>

En ögonblicksbild av konstruktörsmästerskapet från Jolpicas Ergast-kompatibla API.

## Tillstånd {/* #state */}

- Heltal: antalet konstruktörer i mästerskapslistan.

**Exempel**
```text
10
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `season` | sträng | Säsongens år |
| `round` | sträng | Omgången som mästerskapsbilden avser |
| `constructor_standings` | lista | Ergasts lista ”ConstructorStandings” (placeringar, poäng, segrar och konstruktörsinformation) |

### Poster i `constructor_standings` {/* #constructor_standings-entries */}

Integrationen vidarebefordrar källans Ergast-kompatibla mästerskapsposter. De vanliga fälten är:

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `position` | sträng | Placering i mästerskapet |
| `positionText` | sträng | Placering som visningstext |
| `points` | sträng | Mästerskapspoäng |
| `wins` | sträng | Segrar |
| Constructor | objekt | Konstruktörens identitet |

### Objektet `Constructor` {/* #constructor-object */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `constructorId` | sträng | Konstruktörens identifierare |
| `url` | sträng | Extern URL med konstruktörsinformation |
| `name` | sträng | Konstruktörens namn |
| `nationality` | sträng | Konstruktörens nationalitet |

Fälten beror på vad källposten innehåller. Använd listan `constructor_standings` när du behöver hela posten; sensorns tillstånd är bara antalet poster.

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="constructor-standings" />
