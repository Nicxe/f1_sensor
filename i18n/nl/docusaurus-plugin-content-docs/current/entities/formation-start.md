---
id: formation-start
title: "Vormingsstart"
description: "Start een automatisering wanneer het vormingsstartsignaal beschikbaar komt in live timing of replay."
keywords: ["binary_sensor.f1_formation_start"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Start een automatisering wanneer het vormingsstartsignaal beschikbaar komt in live timing of replay.

<EntityMeta id="formation-start" />

<span id="state-and-attributes"></span>

:::info[Replay Mode of F1TV Auth live timing]
Deze entiteit blijft geregistreerd in Home Assistant. Ze wordt bijgewerkt in [Replay Mode](/features/replay-mode) en kan live worden bijgewerkt wanneer je [F1TV Auth-account](/features/f1tv-auth) de vereiste auto-telemetrie ontvangt. Een geldig token alleen garandeert die feed niet. Live telemetrie arriveerde alleen met het geteste betaalde account tijdens de FP1-vergelijking van 23 oktober 2026; het gedrag van de vormingsstart bij race of sprint moet nog afzonderlijk per sessie worden geverifieerd.
:::

Geeft aan wanneer de procedure voor de vormingsstart gereed is. Nuttig om automatiseringen te activeren bij de race-start tijdens replay of geauthenticeerde live sessies.

## Status {/* #state */}

- `on` wanneer de procedure voor de vormingsstart gereed is.
- `off` wanneer de huidige gegevens aantonen dat de procedure nog niet gereed is.
- `unknown` tussen geplande sessies.

**Voorbeeld**
```text
on
```

## Eigenschappen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `status` | string | Huidige status (bijv. "gereed", "wachten", "actief") |
| `scheduled_start` | string | Geplande starttijd in ISO‑8601 |
| `formation_start` | string | ISO‑8601-tijdstempel waarop de vormingsstart daadwerkelijk plaatsvond |
| `delta_seconds` | number | Seconden tussen geplande en daadwerkelijke start |
| `source` | string | Hoe de gegevens zijn afgeleid |
| `session_type` | string | Type sessie (bijv. "Race", "Sprint") |
| `session_name` | string | Naam van de sessie |
| `error` | string | Foutmelding als er een probleem is opgetreden |
:::info[INFO]
Beschikbaar tijdens race- en sprintsessies in Replay Mode, en tijdens live F1TV Auth-timing wanneer de vereiste extra live data beschikbaar is.
:::

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="formation-start" />
