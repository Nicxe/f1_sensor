---
id: overtake-mode
title: "Inhaalmodus"
description: "Controleer of Inhaalmodus tijdens een live sessie of replay op het hele circuit is toegestaan."
keywords: ["binary_sensor.f1_overtake_mode"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Controleer of Inhaalmodus tijdens een live sessie of replay op het hele circuit is toegestaan.

De geschiktheid van elke coureur en het gebruik van extra elektrische energie staan los van toestemming voor het hele circuit.

<EntityMeta id="overtake-mode" />

<span id="state-and-attributes"></span>

## Status {/* #state */}

| Waarde | Wanneer je het ziet |
| --- | --- |
| `on` | Race Control heeft Inhalen ingeschakeld. |
| `off` | Race Control heeft Inhalen uitgeschakeld, er is tijdens een race of sprint een fysieke Safety Car ingezet, of een officiële verklaring van lage grip schakelt Inhalen uit volgens de regels voor die sessie. |
| `unknown` | Een geplande onderbreking is bevestigd of een gezonde live feed heeft de toestemming nog niet bevestigd. |
| `unavailable` | De verwachte live feed is onbereikbaar of replay kan de status niet vaststellen. |

Na een fysieke Safety Car wacht de sensor op een nieuw `OVERTAKE ENABLED` bericht. Een groene vlag of alleen terugkeer naar normale grip geeft geen toestemming. Een Virtual Safety Car alleen laat de laatst bevestigde Inhaalstatus intact. Voor sessies in 2026 geldt de beperking bij lage grip vanaf de Grand Prix van Oostenrijk. [Sportief reglement van de FIA, artikel B7.2.2](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_b_sporting_-_iss_07_-_2026-06-25.pdf)

**Voorbeeld**

Tijdens de Chinese Grand Prix van 2026 kwam de Safety Car op ronde 10 naar buiten. De sensor toont `off` totdat Race Control Inhalen inschakelt op ronde 14.

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `straight_mode` | string of null | Bevestigde toestemming voor [Straight Mode](/entities/straight-mode) voor dezelfde sessie, indien bekend. |
| `restored` | boolean | Aanwezig en waar wanneer de sensor een voor dezelfde sessie herstelde waarde gebruikt. |

Na een herstart wacht de integratie op de sessie-identiteit voordat opgeslagen livegegevens worden gebruikt. Door van sessie te wisselen wordt de vorige waarde gewist.

Replay volgt de opgenomen berichten van de sessie en de toepasselijke regels. Een hiaat in het archief kan ertoe leiden dat een wijziging niet wordt gerapporteerd.

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="overtake-mode" />
