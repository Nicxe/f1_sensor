---
id: track-status
title: "Banstatus"
description: "Använd flaggor och Safety Car-status för att styra belysning eller utlösa en automation."
keywords: ["sensor.f1_track_status", "track flags yellow flag lights safety car"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Använd den aktuella flaggan för att [styra en lampa](/blueprints/track-status-light) eller utlösa en egen automation.

<EntityMeta id="track-status" />

<span id="state-and-attributes"></span>

## Tillstånd {/* #state */}

| Värde | Betydelse |
| --- | --- |
| `CLEAR` | Fri bana i den rapporterande sessionen |
| `YELLOW` | Gul flagga |
| `VSC` | Virtual Safety Car |
| `SC` | Safety Car |
| `RED` | Röd flagga |

Ett schemalagt uppehåll ger `unknown`. Tolka inte ett saknat värde som `CLEAR`. Replay kan återge samma flaggändringar och utlösa automationer igen.

**Exempel**
```text
CLEAR
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| (inga) |  | Inga extra attribut |

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="track-status" />
