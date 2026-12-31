---
id: driver-points-progression
title: "Driver Points Progression"
description: "Chart a driver’s points and wins across rounds, including sprint points."
keywords: ["sensor.f1_driver_points_progression"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Chart a driver’s points and wins across rounds, including sprint points.

<EntityMeta id="driver-points-progression" />

<span id="state-and-attributes"></span>

## State

The state is the number of rounds covered.

**Example**
```text
3
```

## Attributes

| Attribute | Type | Description |
| --- | --- | --- |
| `season` | string | Season year |
| `rounds` | list | List of rounds with metadata |
| `drivers` | object | Map of driver codes to their progression data |
| `series` | object | Progression series data for charts |

### `rounds` entries

| Field | Type | Description |
| --- | --- | --- |
| `round` | integer | Round number |
| `race_name` | string or null | Grand Prix name when known |
| `date` | string or null | Race date and time when published |

### `drivers` entries (keyed by driver code)

| Field | Type | Description |
| --- | --- | --- |
| `identity.name` | string | Driver's full name |
| `identity.code` | string | Three-letter driver code |
| `identity.driverId` | string | Driver identifier |
| `points_per_round` | list | Points scored in each round |
| `cumulative_points` | list | Running total of points after each round |
| `wins_per_round` | list | Grand Prix wins by round (1 or 0). A round without race data can have a null entry. |
| `totals` | object | `{ points, wins }` - season totals |

### `series` object

| Field | Type | Description |
| --- | --- | --- |
| `labels` | list | Round labels for chart X-axis (e.g., ["R1", "R2", ...]) |
| `series` | list | Array of series objects for charting |

### `series.series` entries

| Field | Type | Description |
| --- | --- | --- |
| `key` | string | Driver code |
| `name` | string | Driver's full name |
| `data` | list | Cumulative points at each round label |

## Examples

The sample uses three fictional rounds and two drivers to show the data structure. Sprint points can also contribute to a round. If published standings exceed the sum of available results, the extra points are added to the latest round. A standings-only round can lack a race name and date.

Try the templates in **Developer tools → Template** with your own entity ID.

<details>
<summary>Example JSON</summary>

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
<summary>Templates for totals, rounds and wins</summary>

**Get a driver's total points:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_points_progression', 'drivers') or {} %}
{% if drivers.get('VER') %}
  VER total: {{ drivers.VER.totals.points }} points, {{ drivers.VER.totals.wins }} wins
{% endif %}
```

**Get points scored in the last round:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_points_progression', 'drivers') or {} %}
{% if drivers.get('VER') %}
  {% set pts = drivers.VER.points_per_round %}
  Last round: {{ pts[-1] if pts else "unknown" }} points
{% endif %}
```

**List rounds with names:**
```jinja2
{% set rounds = state_attr('sensor.f1_driver_points_progression', 'rounds') or [] %}
{% for r in rounds %}
  R{{ r.round }}: {{ r.race_name }} ({{ r.date }})
{% endfor %}
```

**Calculate points gained in last 3 rounds:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_points_progression', 'drivers') or {} %}
{% set ver = drivers.get('VER') %}
{% if ver %}
  {% set last_3 = ver.points_per_round[-3:] | sum %}
  VER last 3 rounds: {{ last_3 }} points
{% endif %}
```

**Get driver with most wins:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_points_progression', 'drivers') or {} %}
{% set winner = drivers.values() | sort(attribute='totals.wins', reverse=true) | first | default(none) %}
{% if winner %}
  Most wins: {{ winner.identity.code }} with {{ winner.totals.wins }}
{% endif %}
```

</details>
:::tip[Season progression]
Use the **Season progression** module in the [F1 Sensor card](/cards/cards-overview) to show driver championship point progression without installing another chart card.
:::

## Related references

<span id="next-steps"></span>

<RelatedReferences id="driver-points-progression" />
