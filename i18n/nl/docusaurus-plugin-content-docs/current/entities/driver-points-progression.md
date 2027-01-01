---
id: driver-points-progression
title: "Progressie van coureurspunten"
description: "Breng de punten en overwinningen van een coureur per ronde in kaart, inclusief sprintpunten."
keywords: ["sensor.f1_driver_points_progression"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Breng de punten en overwinningen van een coureur per ronde in kaart, inclusief sprintpunten.

<EntityMeta id="driver-points-progression" />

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
| `season` | string | Seizoenjaar |
| `rounds` | lijst | Lijst van rondes met metadata |
| `drivers` | object | Kaart van coureurcodes naar hun voortgangsgegevens |
| `series` | object | Voortgangsreeksgegevens voor grafieken |

### `rounds` items {/* #rounds-entries */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `round` | geheel getal | Ronde nummer |
| `race_name` | string of null | Naam van de Grand Prix indien bekend |
| `date` | string of null | Datum en tijd van de race wanneer gepubliceerd |

### `drivers` items (gesleuteld op coureurcode) {/* #drivers-entries-keyed-by-driver-code */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `identity.name` | string | Volledige naam van de coureur |
| `identity.code` | string | Drieletterige coureurcode |
| `identity.driverId` | string | Coureur-ID |
| `points_per_round` | lijst | Punten behaald in elke ronde |
| `cumulative_points` | lijst | Cumulatief puntenaantal na elke ronde |
| `wins_per_round` | lijst | Grand Prix-overwinningen per ronde (1 of 0). Een ronde zonder racegegevens kan een null-invoer hebben. |
| `totals` | object | `{ points, wins }` - seizoentotalen |

### `series` object {/* #series-object */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `labels` | lijst | Ronde-labels voor de x-as van de grafiek (bijv. ["R1", "R2", ...]) |
| `series` | lijst | Array van serie-objecten voor grafieken |

### `series.series` items {/* #seriesseries-entries */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `key` | string | Coureurscode |
| `name` | string | Volledige naam van de coureur |
| `data` | lijst | Cumulatieve punten bij elk ronde-label |

## Voorbeelden {/* #examples */}

Het voorbeeld gebruikt drie fictieve rondes en twee coureurs om de datastructuur te laten zien. Sprinpunten kunnen ook bijdragen aan een ronde. Als gepubliceerde standen de som van beschikbare resultaten overschrijden, worden de extra punten toegevoegd aan de laatste ronde. Een ronde met alleen standen kan een racenaam en datum missen.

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
  "drivers": {
    "VER": {
      "identity": {
        "code": "VER",
        "driverId": "max_verstappen",
        "name": "Max Verstappen"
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
    "HAM": {
      "identity": {
        "code": "HAM",
        "driverId": "hamilton",
        "name": "Lewis Hamilton"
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
        "key": "VER",
        "name": "Max Verstappen",
        "data": [
          25.0,
          43.0,
          68.0
        ]
      },
      {
        "key": "HAM",
        "name": "Lewis Hamilton",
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
<summary>Sjablonen voor totalen, rondes en overwinningen</summary>

**Bekijk de totale punten van een coureur:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_points_progression', 'drivers') or {} %}
{% if drivers.get('VER') %}
  VER total: {{ drivers.VER.totals.points }} points, {{ drivers.VER.totals.wins }} wins
{% endif %}
```

**Bekijk de punten gescoord in de laatste ronde:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_points_progression', 'drivers') or {} %}
{% if drivers.get('VER') %}
  {% set pts = drivers.VER.points_per_round %}
  Last round: {{ pts[-1] if pts else "unknown" }} points
{% endif %}
```

**Lijst met rondes met namen:**
```jinja2
{% set rounds = state_attr('sensor.f1_driver_points_progression', 'rounds') or [] %}
{% for r in rounds %}
  R{{ r.round }}: {{ r.race_name }} ({{ r.date }})
{% endfor %}
```

**Bereken de puntenwinst in de laatste 3 rondes:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_points_progression', 'drivers') or {} %}
{% set ver = drivers.get('VER') %}
{% if ver %}
  {% set last_3 = ver.points_per_round[-3:] | sum %}
  VER last 3 rounds: {{ last_3 }} points
{% endif %}
```

**Bekijk de coureur met de meeste overwinningen:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_points_progression', 'drivers') or {} %}
{% set winner = drivers.values() | sort(attribute='totals.wins', reverse=true) | first | default(none) %}
{% if winner %}
  Most wins: {{ winner.identity.code }} with {{ winner.totals.wins }}
{% endif %}
```

</details>
:::tip[Seizoensprogressie]
Gebruik de module **Seizoensprogressie** in de [F1 Sensor-kaart](/cards/cards-overview) om de progressie van het kampioenschapspuntenverloop van een coureur te tonen zonder een andere grafiekkaart te installeren.
:::

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="driver-points-progression" />
