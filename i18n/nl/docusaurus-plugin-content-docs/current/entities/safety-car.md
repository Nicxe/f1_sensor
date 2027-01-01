---
id: safety-car
title: "Safety Car"
description: "Reageer wanneer een Safety Car of Virtual Safety Car actief is."
keywords: ["binary_sensor.f1_safety_car"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Reageer wanneer een Safety Car of Virtual Safety Car actief is.

<EntityMeta id="safety-car" />

<span id="state-and-attributes"></span>

## Status {/* #state */}

- `on` wanneer de baanstatus `SC` of `VSC` is.
- `off` wanneer een huidige baanstatus bevestigt dat geen van beide actief is.
- `unknown` tussen geplande sessies.

**Voorbeeld**
```text
on
```

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `track_status` | tekenreeks | Genormaliseerde baanstatus (`CLEAR`, `YELLOW`, `VSC`, `SC`, `RED`) |

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="safety-car" />
