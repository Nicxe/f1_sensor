---
id: sprint-results
title: "Sprintresultaten"
description: "Vind gepubliceerde sprintklasseringen voor het huidige seizoen."
keywords: ["sensor.f1_sprint_results"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Vind gepubliceerde sprintklasseringen voor het huidige seizoen.

<EntityMeta id="sprint-results" />

<span id="state-and-attributes"></span>

## Status {/* #state */}

- Geheel getal: aantal sprintraces met resultaten, of `0` wanneer er geen beschikbaar zijn.

**Voorbeeld**
```text
6
```

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `races` | lijst | Lijst van sprintraces met resultaten |

### `races` entries {/* #races-entries */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `round` | string | Rondenummer |
| `race_name` | string | Grand Prix-naam |
| `results` | lijst | Lijst van classificatieresultaten |

### `results` entries {/* #results-entries */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `number` | string | Autonummer |
| `grid` | string | Startpositie in de sprintgrid |
| `position` | string | Eindpositie |
| `laps` | string | Voltooide ronden |
| `time` | string | Totale tijd of achterstand verstrekt door Jolpica |
| `points` | string | Toegekende punten |
| `status` | string | Finishstatus |
| `driver` | object | `{ permanentNumber, code, givenName, familyName }` |
| `constructor` | object | `{ name }` |

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="sprint-results" />
