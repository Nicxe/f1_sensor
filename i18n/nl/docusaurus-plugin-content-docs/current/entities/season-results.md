---
id: season-results
title: "Seizoensresultaten"
description: "Zoek raceklasseringen op uit eerdere rondes van het huidige seizoen."
keywords: ["sensor.f1_season_results"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Zoek raceklasseringen op uit eerdere rondes van het huidige seizoen.

<EntityMeta id="season-results" />

<span id="state-and-attributes"></span>

## Status {/* #state */}

  - Geheel getal: aantal races met resultaten.

**Voorbeeld**
```text
22
```

## Kenmerken {/* #attributes */}

| Kenmerk | Type | Beschrijving |
| --- | --- | --- |
| `races` | lijst | Voor elke race: `{round, race_name, results:[...]}` waarbij elk resultaat dezelfde structuur heeft als in [Laatste race-resultaten](/entities/last-race-results), inclusief het `grid`-veld |

## Recorder-gedrag {/* #recorder-behavior */}

De integratie sluit het grote `races`-kenmerk uit van Recorder. Het blijft beschikbaar voor dashboards en sjablonen, terwijl Recorder de volledige array met seizoensresultaten niet opslaat. Je hebt geen Recorder-uitzondering nodig alleen om te voorkomen dat dat kenmerk in de huidige versie wordt opgenomen.

<details>
<summary>Oudere versies: waarschuwing voor attribuutgrootte en handmatige uitsluiting</summary>

Oudere versies zonder deze automatische attribuutuitsluiting kunnen deze waarschuwing in de Home Assistant-logboeken tonen:

```text
Logger: homeassistant.components.recorder.db_schema
Source: components/recorder/db_schema.py:663
Integration: Recorder
State attributes for sensor.f1_season_results exceed maximum size of 16384 bytes. This can cause database performance issues; Attributes will not be stored
```

De sensor kan resultaten nog steeds in de frontend weergeven. Als je een oudere versie gebruikt zonder de automatische uitsluiting, of bewust de hele sensor uit de geschiedenis wilt uitsluiten, gebruik dan deze `recorder:` configuratie:

```yaml
recorder:
  exclude:
    entities:
      - sensor.f1_season_results
```

</details>

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="season-results" />
