---
id: session-rain-risk
title: "Sessieregenrisico"
description: "Controleer het regenrisico dat Race Control voor de huidige sessie heeft gepubliceerd."
keywords: ["sensor.f1_session_rain_risk"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Controleer het regenrisico dat Race Control voor de huidige sessie heeft gepubliceerd.

<EntityMeta id="session-rain-risk" />

<span id="state-and-attributes"></span>

Deze beoordeling staat los van de [weersverwachting](/entities/weather-summary) van de weerprovider en de regenindicator [Track Weather](/entities/track-weather). Een percentage betekent niet dat er regen op het circuit is gedetecteerd.

## Status {/* #state */}

- Getal: regenrisico van `0` tot `100`, in procenten.
- `unknown` tijdens een geplande pauze of terwijl wordt gewacht op een geldige beoordeling voor de huidige sessie.
- `unavailable` wanneer een verwachte livebron onbereikbaar is.

Ontbrekende gegevens betekenen niet `0 %`; een expliciet gepubliceerde `0 %` is geldige informatie.

**Voorbeeld**

```text
30
```

Zo levert `RISK OF RAIN FOR F1 FREE PRACTICE 3 IS 30%` een waarde van `30` voor Vrije training 3.

## Kenmerken {/* #attributes */}

| Kenmerk | Type | Beschrijving |
| --- | --- | --- |
| `percentage` | getal | Gepubliceerd regenrisico, overeenkomend met de status van de sensor |
| `session_key` | string | F1-sessiesleutel die de sessie van de beoordeling identificeert |
| `meeting_key` | string | F1-meetingsleutel die het evenement identificeert |
| `session_name` | string | Sessienaam uit de bron, zoals `Practice 3` |
| `utc` | string | ISO-8601-tijdstempel van het Race Control-bericht |
| `message` | string | Origineel Race Control-bericht |
| `source` | string | `race_control` |

Onbekende attribuutwaarden gebruiken `null`. Bekende sessiemetadata kan aanwezig blijven terwijl er geen percentage beschikbaar is.

## Beschikbaarheid en sessiewijzigingen {/* #availability-and-session-changes */}

De waarde vereist een geïdentificeerde sessie en een overeenkomend F1 Race Control-bericht over regenrisico. Ze kan verschijnen voordat de sessie begint en blijft beschikbaar via niet-gerelateerde berichten, rode-vlagonderbrekingen en pauzes tussen kwalificatieonderdelen. Een nieuwere beoordeling vervangt de vorige; wanneer de sessie eindigt of verandert, wordt deze gewist.

[Live Delay](/features/live-delay) en [No Spoiler Mode](/features/no-spoiler-mode) zijn van toepassing. Tijdens terugkijken komt de waarde uit berichten die tot aan de huidige positie zijn afgespeeld. Naar een punt vóór het bericht springen verwijdert de latere beoordeling.

Na een herstart kan de integratie een opgeslagen beoordeling alleen herstellen voor dezelfde geïdentificeerde sessie en alleen nadat de berichttijd achter je vertraagde kijktijd ligt. Een live beoordeling wordt nooit hergebruikt als terugkijkgegevens. Als noch de bron noch overeenkomende opgeslagen gegevens een beoordeling leveren, blijft de waarde onbekend.

## Toon het op een dashboard {/* #show-it-on-a-dashboard */}

De F1 Sensor-kaart biedt **Session rain risk** in de modules [Overview en Weather](/cards/weekend#overview-module). Het veld wordt verborgen zolang er geen geldige percentagewaarde beschikbaar is. Hiervoor is geen aparte Race Control-module of een ingeschakelde sensorexentiteit nodig.

Selecteer **Session rain risk** onder **Configure → Enabled sensors** wanneer je het percentage wilt gebruiken in standaard Home Assistant-kaarten, sjablonen of automatiseringen. Zie [kaartgegevens en sensorselectie](/features/card-data-and-sensors).

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="session-rain-risk" />
