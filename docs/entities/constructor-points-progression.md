---
id: constructor-points-progression
title: "Constructor Points Progression"
description: "Chart each constructor’s points and wins across rounds, including sprint points."
keywords: ["sensor.f1_constructor_points_progression"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Chart each constructor’s points and wins across rounds, including sprint points.

<EntityMeta id="constructor-points-progression" />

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
| `constructors` | object | Map of constructor IDs to their progression data |
| `series` | object | Progression series data for charts |

### `rounds` entries

| Field | Type | Description |
| --- | --- | --- |
| `round` | integer | Round number |
| `race_name` | string or null | Grand Prix name when known |
| `date` | string or null | Race date and time when published |

### `constructors` entries (keyed by constructor ID)

| Field | Type | Description |
| --- | --- | --- |
| `identity.name` | string | Team name |
| `identity.constructorId` | string | Constructor identifier |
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
| `key` | string | Constructor ID |
| `name` | string | Team name |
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
<summary>Templates for totals, rounds and wins</summary>

**Get a team's total points:**
```jinja2
{% set constructors = state_attr('sensor.f1_constructor_points_progression', 'constructors') or {} %}
{% if constructors.get('red_bull') %}
  Red Bull total: {{ constructors.red_bull.totals.points }} points
{% endif %}
```

**Get points scored in the last round:**
```jinja2
{% set constructors = state_attr('sensor.f1_constructor_points_progression', 'constructors') or {} %}
{% set ferrari = constructors.get('ferrari') %}
{% if ferrari %}
  {% set pts = ferrari.points_per_round %}
  Ferrari last round: {{ pts[-1] if pts else "unknown" }} points
{% endif %}
```

**Calculate gap between two teams:**
```jinja2
{% set c = state_attr('sensor.f1_constructor_points_progression', 'constructors') or {} %}
{% if c.get('red_bull') and c.get('ferrari') %}
  {% set gap = c.red_bull.totals.points - c.ferrari.totals.points %}
  Red Bull minus Ferrari: {{ gap }} points
{% endif %}
```

**Get team with most wins:**
```jinja2
{% set constructors = state_attr('sensor.f1_constructor_points_progression', 'constructors') or {} %}
{% set winner = constructors.values() | sort(attribute='totals.wins', reverse=true) | first | default(none) %}
{% if winner %}
  Most wins: {{ winner.identity.name }} with {{ winner.totals.wins }}
{% endif %}
```

**List all teams by points:**
```jinja2
{% set constructors = state_attr('sensor.f1_constructor_points_progression', 'constructors') or {} %}
{% for c in constructors.values() | sort(attribute='totals.points', reverse=true) %}
  {{ c.identity.name }}: {{ c.totals.points }} pts
{% endfor %}
```

</details>
:::tip[Season progression]
Use the **Season progression** module in the [F1 Sensor card](/cards/cards-overview) to show constructor championship point progression without installing another chart card.
:::

## Related references

<span id="next-steps"></span>

<RelatedReferences id="constructor-points-progression" />
