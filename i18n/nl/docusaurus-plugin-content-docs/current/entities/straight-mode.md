---
id: straight-mode
title: "Straight Mode"
description: "Controleer of actieve aerodynamica is toegestaan in de aangewezen Straight Mode-zones."
keywords: ["sensor.f1_straight_mode"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Controleer of actieve aerodynamica is toegestaan in de aangewezen Straight Mode-zones.

Individuele coureurs kiezen zelf wanneer ze hun vleugels activeren. Deze sensor rapporteert alleen toestemming.

<EntityMeta id="straight-mode" />

<span id="state-and-attributes"></span>

## Status {/* #state */}

| Waarde | Wanneer je het ziet |
| --- | --- |
| `normal_grip` | Normale-grip Straight Mode is toegestaan in de aangewezen zones. |
| `low_grip` | Alleen gedeeltelijke activering is toegestaan in de aangewezen zones met lage grip. |
| `disabled` | Straight Mode is expliciet uitgeschakeld of de integratie heeft bevestigd dat het evenement geen activatiezones heeft. |
| `unknown` | Een geplande onderbreking is bevestigd of een gezonde livefeed moet toestemming nog bevestigen. |
| `unavailable` | De verwachte livefeed is niet bereikbaar of replay kan geen toestemming vaststellen. |

Een expliciete aankondiging van Straight Mode zet de status direct, ook in pre-season replays. Anders gebruikt de sensor geverifieerde zones voor dat evenement samen met de door Race Control verklaarde grip. Zonebedekking is specifiek voor het evenement en het seizoen. Zonder bevestigde gripverklaring of geschikte kaart blijft toestemming bij een droog circuit onduidelijk. Voor de gripverklaring zelf, zie het attribuut [Session Status](/entities/session-status) `track_grip`.

**Voorbeeld**

Tijdens de Grand Prix van Monaco 2026 toont de sensor `disabled` omdat het evenement geen Straight Mode-zones had. Overtake Mode kon nog steeds worden ingeschakeld. [Uitleg van Formule 1 over Monaco](https://www.formula1.com/en/latest/article/explained-why-active-aero-will-not-be-used-at-the-monaco-grand-prix.4nLtpjM9ZTUbPBQLmeAbj4)

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `overtake_enabled` | boolean of null | [Toestemming voor Overtake Mode](/entities/overtake-mode) voor dezelfde sessie, wanneer bekend. |
| `restored` | boolean | Aanwezig en waar wanneer de sensor een waarde gebruikt die voor dezelfde sessie is hersteld. |

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="straight-mode" />
