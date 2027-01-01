---
id: possible-on-track-incident
title: "Mogelijk incident op de baan"
description: "Neem zowel vroege kandidaten als bevestigde incidentmeldingen op in een dashboardindicator."
keywords: ["binary_sensor.f1_possible_on_track_incident"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Neem zowel vroege kandidaten als bevestigde incidentmeldingen op in een dashboardindicator.

<EntityMeta id="possible-on-track-incident" />

<span id="state-and-attributes"></span>

Aan wanneer F1 Sensor voor de actieve sessie een mogelijk of bevestigd waarschijnlijk stilstaande auto of een incident op de baan heeft.

Deze entiteit bevat vroege `candidate`-incidenten. Kandidaten kunnen afkomstig zijn uit openbare timing en Race Control-context, en kunnen ook afkomstig zijn uit optionele F1TV Auth-gegevens over autobewegingen wanneer die worden gecorreleerd met context van gele vlag, Virtual Safety Car, Safety Car of rode vlag. De Track Map kan optionele locatiecontext toevoegen wanneer die beschikbaar is, maar dat is niet vereist voor deze entiteit.

:::warning[Gebruik kandidaten zorgvuldig]
Kandidaat-incidenten zijn eerder en minder zeker dan bevestigde incidenten. Gebruik deze entiteit voor geavanceerde automatiseringen, dashboardindicatoren of optionele waarschuwingen. Voor conservatieve meldingen gebruik je `binary_sensor.f1_on_track_incident` of de standaardinstellingen van het blauwdruk voor incidentmeldingen.
:::

## Status {/* #state */}

- `on` wanneer ten minste één `candidate`-, `confirmed`- of `updated`-incident actief is.
- `off` wanneer geen mogelijk of bevestigd incident actief is.
- `unknown` tijdens een bevestigde geplande onderbreking.
- `unavailable` wanneer de verwachte gegevensbron niet bereikbaar is.

**Voorbeeld**
```text
on
```

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `active_count` | getal | Aantal mogelijke of bevestigde actieve incidenten |
| `highest_confidence` | string | Hoogste actieve betrouwbaarheid: `low`, `medium`, of `high` |
| `latest_incident_id` | string | Stabiele identificatie voor de meest recente incidentupdate |
| `latest_driver_number` | string | Startnummer voor de laatste incidentupdate |
| `latest_driver_tla` | string | Afkorting van de coureur voor de laatste incidentupdate |
| `latest_reason` | string | Neutrale redencode voor de laatste update |
| `latest_phase` | string | Laatste fase: `candidate`, `confirmed`, `updated`, of `cleared` |
| `session_type` | string | Kleine letters sessietype, zoals `race`, `sprint`, `qualifying`, of `practice` |
| `session_name` | string | Menselijk leesbare sessienaam |
| `data_quality` | string | Datakwaliteit van de bron, zoals `live`, `replay`, `stale`, of `bootstrap` |

Gedetailleerde voorbeelden van voertuigbewegingen worden niet als statuseigenschappen blootgesteld.

Gebruik voor conservatieve meldingen [Incident Detection](/features/incident-detection) en de [Incident Notifications-blueprint](/blueprints/incident-notifications).

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="possible-on-track-incident" />
