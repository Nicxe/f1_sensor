---
id: sprint-results
title: "Sprintresultat"
description: "Hitta publicerade sprintresultat för aktuell säsong."
keywords: ["sensor.f1_sprint_results"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Hitta publicerade sprintresultat för aktuell säsong.

<EntityMeta id="sprint-results" />

<span id="state-and-attributes"></span>

## Tillstånd {/* #state */}

- Heltal: antal sprintrace med resultat, eller `0` om inga finns.

**Exempel**
```text
6
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `races` | lista | Lista med sprintrace som har resultat |

### Poster i `races` {/* #races-entries */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `round` | sträng | Omgångens nummer |
| `race_name` | sträng | Grand Prix-namn |
| `results` | lista | Lista med resultatplaceringar |

### Poster i `results` {/* #results-entries */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `number` | sträng | Bilnummer |
| `grid` | sträng | Startposition i sprinten |
| `position` | sträng | Slutplacering |
| `laps` | sträng | Fullföljda varv |
| `time` | sträng | Totaltid eller avstånd i tid enligt Jolpica |
| `points` | sträng | Tilldelade poäng |
| `status` | sträng | Slutstatus |
| `driver` | objekt | `{ permanentNumber, code, givenName, familyName }` |
| `constructor` | objekt | `{ name }` |

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="sprint-results" />
