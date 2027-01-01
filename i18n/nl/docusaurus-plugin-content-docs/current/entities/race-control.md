---
id: race-control
title: "Race Control"
description: "Lees het nieuwste officiële bericht over vlaggen, incidenten of sessiewijzigingen."
keywords: ["sensor.f1_race_control", "flag messages"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Lees het nieuwste officiële bericht over vlaggen, incidenten of sessiewijzigingen.

<EntityMeta id="race-control" />

<span id="state-and-attributes"></span>

Gebruik voor elk gepubliceerd bericht, inclusief herhaalde tekst, de [Race Control-gebeurtenis](/entities/events#race-control). Gebruik [Het Race Control-logboek wissen](/reference/actions#clear-the-race-control-log) om opgeslagen berichten te verwijderen.

[Session Rain Risk](/entities/session-rain-risk) haalt het percentage uit sessiespecifieke berichten over regenrisico. Gebruik die waarde wanneer je wilt dat de beoordeling beschikbaar blijft nadat het volgende niet-gerelateerde Race Control-bericht binnenkomt.

## Status {/* #state */}

- De laatste tekst van het Race Control-bericht (maximaal 255 tekens), of `unknown` wanneer er geen beschikbaar zijn.

**Voorbeeld**
```text
YELLOW FLAG IN TURN 4
```

## Kenmerken {/* #attributes */}

| Kenmerk | Type | Beschrijving |
| --- | --- | --- |
| `utc` | string | ISO‑8601-tijdstempel wanneer het bericht werd uitgegeven |
| `received_at` | string | ISO‑8601-tijdstempel wanneer Home Assistant het ontving |
| `category` | string | Type bericht (bijv. "Flag", "SafetyCar", "Other") |
| `flag` | string | Vlagtype indien van toepassing (bijv. "YELLOW", "GREEN", "RED") |
| `scope` | string | Bereik van het bericht (bijv. "Track", "Sector") |
| `sector` | string | Betrokken baansector, indien van toepassing |
| `car_number` | string | Autonummer betrokken, indien van toepassing |
| `message` | string | Volledige berichttekst |
| `event_id` | string | Samengestelde ID voor deduplicatie |
| `sequence` | number | Berichtteller |
| `history` | list | Rollende lijst met recente berichten (maximaal 5), elk met `event_id`, `utc`, `category`, `flag` en `message` |
| `raw_message` | object | Volledige details van het bronbericht |

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="race-control" />
