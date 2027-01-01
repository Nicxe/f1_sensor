---
id: session-status
title: "Sessiestatus"
description: "Activeer een automatisering wanneer een sessie begint, wordt gepauzeerd of eindigt."
keywords: ["sensor.f1_session_status", "lights out session started"]
---

import {EntityMeta, RelatedReferences, FlowSteps} from '@site/src/components/Docs';

Activeer een automatisering wanneer een sessie begint, wordt gepauzeerd of eindigt.

<EntityMeta id="session-status" />

<span id="state-and-attributes"></span>

De `pre`-fase begint meestal 15–60 minuten vóór de sessie. Bij races begint `live` bij het doven van de lichten, na de formatieronde.

## Status {/* #state */}

De mogelijke waarden zijn `pre`, `live`, `suspended`, `break`, `finished`, `finalised`, `ended`.

**Voorbeeld**
```text
live
```

### Typische sessiestroom {/* #typical-session-flow */}

Dit is een overzicht, geen uitputtende toestandsmachine. Kwalificatie en Sprint Qualifying kunnen ook `break` gebruiken tussen segmenten.

<FlowSteps label="Gebruikelijke fasen van een sessie" steps={[
  {title: "Voor de sessie", description: "De fase pre gaat vooraf aan de officiële start."},
  {title: "Tijdens de sessie en bij onderbrekingen", description: "De sessie kan worden stilgelegd en hervat. Ook kan er een pauze zijn tussen de kwalificatiesessies."},
  {title: "Na de finish", description: "Finished, finalised en ended beschrijven de afsluitende fasen."},
]} />

**Typische overgangen**
`pre → live → suspended ↔ live → finished → finalised → ended`
Na finalised of ended wordt de logica gereset en begint de volgende sessie bij **pre**.

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `meeting_name` | string | Sessienaam (bijv. "Monaco Grand Prix") |
| `meeting_location` | string | Locatie van de sessie (bijv. "Monte Carlo") |
| `meeting_country` | string | Land van de sessie (bijv. "Monaco") |
| `circuit_short_name` | string | Korte circuitnaam (bijv. "Monaco") |
| `gmt_offset` | string | GMT-offset van het evenement |
| `start` | string | Sessionstart ISO‑8601 |
| `end` | string | Sessie-einde ISO‑8601 |
| `track_grip` | string of null | De meest recente officiële gripverklaring voor deze sessie, `low` of `normal`. Het attribuut heeft geen waarde totdat Race Control een toestand verklaart. |

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="session-status" />
