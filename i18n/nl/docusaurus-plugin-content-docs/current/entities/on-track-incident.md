---
id: on-track-incident
title: "Incident op het circuit"
description: "Controleer of de timing wijst op een mogelijk stilgevallen auto of incident met bevestigd bewijs."
keywords: ["binary_sensor.f1_on_track_incident"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Controleer of de timing wijst op een mogelijk stilgevallen auto of incident met bevestigd bewijs.

<EntityMeta id="on-track-incident" />

<span id="state-and-attributes"></span>

Aan wanneer F1 Sensor een bevestigd waarschijnlijk stilgevallen auto of incident op het circuit heeft voor de actieve sessie.

:::warning[Geen crashdetectie]
Deze entiteit detecteert waarschijnlijk stilgevallen auto's en incidenten op het circuit op basis van live timing, baanstatus en context van Race Control. Het bewijst niet dat er een crash is gebeurd, en het kan ook een technisch mankement, spin, rode-vlagstilstand of een andere neutrale situatie op de baan weergeven.
:::

## Status {/* #state */}

- `on` wanneer ten minste één bevestigd incident actief is.
- `off` wanneer geen bevestigd incident actief is.
- `unknown` tijdens een bevestigd geplande onderbreking.
- `unavailable` wanneer de verwachte gegevensbron niet bereikbaar is.

**Voorbeeld**
```text
on
```

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `active_count` | nummer | Aantal bevestigde actieve incidenten |
| `highest_confidence` | string | Hoogste actieve betrouwbaarheid: `medium` of `high` |
| `latest_incident_id` | string | Stabiele id voor de meest recente incidentupdate |
| `latest_driver_number` | string | Autonummer voor de meest recente incidentupdate |
| `latest_driver_tla` | string | Afkorting van coureur voor de meest recente incidentupdate |
| `latest_reason` | string | Neutrale redencode voor de meest recente update |
| `latest_phase` | string | Laatste fase: `candidate`, `confirmed`, `updated`, of `cleared` |
| `session_type` | string | Kleine letters voor sessietype, zoals `race`, `sprint`, `qualifying`, of `practice` |
| `session_name` | string | Leesbare sessienaam |
| `data_quality` | string | Databronkwaliteit, zoals `live`, `replay`, `stale`, of `bootstrap` |

De entiteit houdt attributen opzettelijk klein en stabiel. Gebruik het [`f1_sensor_incident` event](/entities/events#on-track-incident) voor gedetailleerde automatiseringstriggers en meldingstekst.

Voor het volledige gedrag, de betrouwbaarheid en het meldingsmodel, zie [Incident Detection](/features/incident-detection).

:::info[Sessieondersteuning]
Incidentdetectie is ontworpen voor race-, sprint-, kwalificatie- en trainingssessies. Trainingswaarschuwingen zijn conservatiever omdat trainingssessies van nature meer langzaam rijden, pitactiviteiten en testachtig gedrag bevatten.
:::

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="on-track-incident" />
