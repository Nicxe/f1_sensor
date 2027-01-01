---
id: track-status
title: "Track Status"
description: "Gebruik trackvlaggen en Safety Car-statussen om je lampen te bedienen of een automatisering te activeren."
keywords: ["sensor.f1_track_status", "track flags yellow flag lights safety car"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Gebruik de huidige trackvlag om [een lamp te bedienen](/blueprints/track-status-light) of je eigen automatisering te activeren.

<EntityMeta id="track-status" />

<span id="state-and-attributes"></span>

## Status {/* #state */}

| Waarde | Betekenis |
| --- | --- |
| `CLEAR` | Baan vrij in de rapportagesessie |
| `YELLOW` | Gele vlag |
| `VSC` | Virtuele Safety Car |
| `SC` | Safety Car |
| `RED` | Rode vlag |

Een geplande pauze geeft `unknown`. Behandel een ontbrekende waarde niet als `CLEAR`. Replay kan dezelfde vlagwisselingen opnieuw weergeven en automatiseringen opnieuw activeren.

**Voorbeeld**
```text
CLEAR
```

## Kenmerken {/* #attributes */}

| Kenmerk | Type | Beschrijving |
| --- | --- | --- |
| (geen) |  | Geen extra kenmerken |

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="track-status" />
