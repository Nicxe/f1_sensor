---
id: constructor-points-progression
title: "Constructeurpuntenverloop"
description: "Breng de punten en overwinningen van elke constructeur per ronde in kaart, inclusief sprintpunten."
keywords: ["sensor.f1_constructor_points_progression"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Breng de punten en overwinningen van elke constructeur per ronde in kaart, inclusief sprintpunten.

<EntityMeta id="constructor-points-progression" />

<span id="state-and-attributes"></span>

## Status {/* #state */}

De status is het aantal gedekte rondes.

**Voorbeeld**
```text
3
```

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `season` | string | Seizoensjaar |
| `rounds` | lijst | Lijst van rondes met metadata |
| `constructors` | object | Kaart van constructeur-ID's naar hun voortgangsgegevens |
| `series` | object | Voortgangsreeksgegevens voor grafieken |

### `rounds` items {/* #rounds-entries */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `round` | integer | Rondenummer |
| `race_name` | string or null | Naam van de Grand Prix indien bekend |
| `date` | string or null | Datum en tijd van de race wanneer gepubliceerd |

### `constructors` items (gesleuteld op constructeur-ID) {/* #constructors-entries-keyed-by-constructor-id */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `identity.name` | string | Teamnaam |
| `identity.constructorId` | string | Constructeur-ID |
| `points_per_round` | lijst | Per ronde gescoorde punten |
| `cumulative_points` | lijst | Cumulatief puntentotaal na elke ronde |
| `wins_per_round` | lijst | Grand Prix-overwinningen per ronde (1 of 0). Een ronde zonder racegegevens kan een null-vermelding hebben. |
| `totals` | object | `{ points, wins }` - seizoentotalen |

### `series` object {/* #series-object */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `labels` | lijst | Ronde-labels voor de X-as van de grafiek (bijv. ["R1", "R2", ...]) |
| `series` | lijst | Array van serie-objecten voor grafieken |

### `series.series` entries {/* #seriesseries-entries */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `key` | string | Constructeur-ID |
| `name` | string | Teamnaam |
| `data` | lijst | Cumulatieve punten bij elk ronde-label |

## Voorbeelden {/* #examples */}

Het voorbeeld gebruikt drie fictieve rondes en twee coureurs om de datastructuur te tonen. Sprintpunten kunnen ook bijdragen aan een ronde. Als gepubliceerde standen de som van beschikbare resultaten overschrijden, worden de extra punten toegevoegd aan de laatste ronde. Een ronde op basis van alleen de standen kan zonder racenaam en datum zijn.

Probeer de sjablonen in **Ontwikkelaarstools → Sjabloon** met je eigen entiteits-ID.

<details>
<summary>Voorbeeld-JSON</summary>

```json
{
  "season": "2025",
  "rounds": [
    {
      "round": 1,
      "race_name": "Example GP 1",
      "date": "2025-03-07T12:00:00+00:00"
    },
    {
      "round": 2,
      "race_name": "Example GP 2",
      "date": "2025-03-14T12:00:00+00:00"
    },
    {
      "round": 3,
      "race_name": "Example GP 3",
      "date": "2025-03-21T12:00:00+00:00"
    }
  ],
  "constructors": {
    "red_bull": {
      "identity": {
        "constructorId": "red_bull",
        "name": "Red Bull"
      },
      "points_per_round": [
        25.0,
        18.0,
        25.0
      ],
      "cumulative_points": [
        25.0,
        43.0,
        68.0
      ],
      "wins_per_round": [
        1,
        0,
        1
      ],
      "totals": {
        "points": 68.0,
        "wins": 2
      }
    },
    "ferrari": {
      "identity": {
        "constructorId": "ferrari",
        "name": "Ferrari"
      },
      "points_per_round": [
        18.0,
        25.0,
        18.0
      ],
      "cumulative_points": [
        18.0,
        43.0,
        61.0
      ],
      "wins_per_round": [
        0,
        1,
        0
      ],
      "totals": {
        "points": 61.0,
        "wins": 1
      }
    }
  },
  "series": {
    "labels": [
      "R1",
      "R2",
      "R3"
    ],
    "series": [
      {
        "key": "red_bull",
        "name": "Red Bull",
        "data": [
          25.0,
          43.0,
          68.0
        ]
      },
      {
        "key": "ferrari",
        "name": "Ferrari",
        "data": [
          18.0,
          43.0,
          61.0
        ]
      }
    ]
  }
}
```

</details>

<details>
<summary>Sjablonen voor totaal, rondes en overwinningen</summary>

**Krijg de totale punten van een team:**
```jinja2
{% set constructors = state_attr('sensor.f1_constructor_points_progression', 'constructors') or {} %}
{% if constructors.get('red_bull') %}
  Red Bull total: {{ constructors.red_bull.totals.points }} points
{% endif %}
```

**Krijg de punten die in de laatste ronde zijn gescoord:**
```jinja2
{% set constructors = state_attr('sensor.f1_constructor_points_progression', 'constructors') or {} %}
{% set ferrari = constructors.get('ferrari') %}
{% if ferrari %}
  {% set pts = ferrari.points_per_round %}
  Ferrari last round: {{ pts[-1] if pts else "unknown" }} points
{% endif %}
```

**Bereken het verschil tussen twee teams:**
```jinja2
{% set c = state_attr('sensor.f1_constructor_points_progression', 'constructors') or {} %}
{% if c.get('red_bull') and c.get('ferrari') %}
  {% set gap = c.red_bull.totals.points - c.ferrari.totals.points %}
  Red Bull minus Ferrari: {{ gap }} points
{% endif %}
```

**Krijg het team met de meeste overwinningen:**
```jinja2
{% set constructors = state_attr('sensor.f1_constructor_points_progression', 'constructors') or {} %}
{% set winner = constructors.values() | sort(attribute='totals.wins', reverse=true) | first | default(none) %}
{% if winner %}
  Most wins: {{ winner.identity.name }} with {{ winner.totals.wins }}
{% endif %}
```

**Geef alle teams op basis van punten weer:**
```jinja2
{% set constructors = state_attr('sensor.f1_constructor_points_progression', 'constructors') or {} %}
{% for c in constructors.values() | sort(attribute='totals.points', reverse=true) %}
  {{ c.identity.name }}: {{ c.totals.points }} pts
{% endfor %}
```

</details>
:::tip[Seizoensvoortgang]
Gebruik de module **Seizoensvoortgang** in de [F1 Sensor-kaart](/cards/cards-overview) om de voortgang van het constructeurskampioenschap te tonen zonder een andere grafiekkaart te installeren.
:::

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="constructor-points-progression" />
