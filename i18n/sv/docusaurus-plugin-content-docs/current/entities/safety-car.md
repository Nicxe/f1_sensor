---
id: safety-car
title: "Safety Car"
description: "Reagera när Safety Car eller Virtual Safety Car är aktiv."
keywords: ["binary_sensor.f1_safety_car"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Reagera när Safety Car eller Virtual Safety Car är aktiv.

<EntityMeta id="safety-car" />

<span id="state-and-attributes"></span>

## Tillstånd {/* #state */}

- `on` när banstatus är `SC` eller `VSC`.
- `off` när aktuell banstatus bekräftar att ingen av dem är aktiv.
- `unknown` mellan schemalagda sessioner.

**Exempel**
```text
on
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `track_status` | sträng | Normaliserad banstatus (`CLEAR`, `YELLOW`, `VSC`, `SC`, `RED`) |

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="safety-car" />
