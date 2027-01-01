---
id: constructor-standings
title: "Constructeursstand"
description: "Vind de leidende constructeur en vergelijk punten en overwinningen in de gepubliceerde stand."
keywords: ["sensor.f1_constructor_standings"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Vind de leidende constructeur en vergelijk punten en overwinningen in de gepubliceerde stand.

<EntityMeta id="constructor-standings" />

<span id="state-and-attributes"></span>

Momentopname van de constructeursstand uit de Ergast-compatibele API van Jolpica.

## Status {/* #state */}

- Geheel getal: aantal constructeurs in de standslijst.

**Voorbeeld**
```text
10
```

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `season` | string | Seizoenjaar |
| `round` | string | Ronde van de standen-snapshot |
| `constructor_standings` | lijst | Ergast “ConstructorStandings” array (posities, punten, overwinningen, constructorinfo) |

### `constructor_standings` items {/* #constructor_standings-entries */}

De integratie geeft de upstream Ergast-compatibele standenrecords door. De gebruikelijke velden zijn:

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `position` | string | Kampioenschapspositie |
| `positionText` | string | Positie als weergavetekst |
| `points` | string | Kampioenschapspunten |
| `wins` | string | Overwinningen |
| Constructor | object | Constructoridentiteit |

### `Constructor` object {/* #constructor-object */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `constructorId` | string | Constructor-ID |
| `url` | string | Externe URL met constructorinformatie |
| `name` | string | Constructeursnaam |
| `nationality` | string | Nationaliteit van de constructeur |

Velden zijn afhankelijk van wat het upstream record aanlevert. Gebruik de `constructor_standings` lijst wanneer je het volledige record nodig hebt; de sensorstatus is alleen het aantal items.

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="constructor-standings" />
