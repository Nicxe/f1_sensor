---
id: constructor-points-progression
title: "Konstruktörernas poängutveckling"
description: "Visa varje konstruktörs poäng och segrar över omgångarna, inklusive sprintpoäng."
keywords: ["sensor.f1_constructor_points_progression"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Visa varje konstruktörs poäng och segrar över omgångarna, inklusive sprintpoäng.

<EntityMeta id="constructor-points-progression" />

<span id="state-and-attributes"></span>

## Tillstånd {/* #state */}

Tillståndet är antalet omgångar som omfattas.

**Exempel**
```text
3
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `season` | sträng | Säsongens år |
| `rounds` | lista | Lista över omgångar med metadata |
| `constructors` | objekt | Mappning av konstruktörs-ID:n till utvecklingsdata |
| `series` | objekt | Dataserier för utvecklingsdiagram |

### Poster i `rounds` {/* #rounds-entries */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `round` | heltal | Omgångens nummer |
| `race_name` | sträng eller null | Grand Prix-namn när känt |
| `date` | sträng eller null | Loppets datum och tid när publicerade |

### Poster i `constructors` (med konstruktörs-ID som nyckel) {/* #constructors-entries-keyed-by-constructor-id */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `identity.name` | sträng | Stallnamn |
| `identity.constructorId` | sträng | Konstruktörsidentifierare |
| `points_per_round` | lista | Poäng i varje omgång |
| `cumulative_points` | lista | Ackumulerade poäng efter varje omgång |
| `wins_per_round` | lista | Grand Prix-segrar per omgång (1 eller 0). En omgång utan loppdata kan ha en null-post. |
| `totals` | objekt | `{ points, wins }` – säsongens totalsummor |

### Objektet `series` {/* #series-object */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `labels` | lista | Omgångsetiketter för diagrammets X-axel (t.ex. ["R1", "R2", ...]) |
| `series` | lista | Array med serieobjekt för diagram |

### Poster i `series.series` {/* #seriesseries-entries */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `key` | sträng | Konstruktörs-ID |
| `name` | sträng | Stallnamn |
| `data` | lista | Ackumulerade poäng vid varje omgångsetikett |

## Exempel {/* #examples */}

Exemplet använder tre fiktiva omgångar och två förare för att visa datastrukturen. Sprintpoäng kan också ingå i en omgång. Om publicerad ställning överstiger summan av tillgängliga resultat läggs de extra poängen till i den senaste omgången. En omgång som bara har ställningsdata kan sakna loppnamn och datum.

Prova mallarna i **Utvecklarverktyg → Mall** med ditt eget entitets-ID.

<details>
<summary>JSON-exempel</summary>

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
<summary>Mallar för totalsummor, omgångar och segrar</summary>

**Hämta ett stalls totalpoäng:**
```jinja2
{% set constructors = state_attr('sensor.f1_constructor_points_progression', 'constructors') or {} %}
{% if constructors.get('red_bull') %}
  Red Bull total: {{ constructors.red_bull.totals.points }} points
{% endif %}
```

**Hämta poäng i den senaste omgången:**
```jinja2
{% set constructors = state_attr('sensor.f1_constructor_points_progression', 'constructors') or {} %}
{% set ferrari = constructors.get('ferrari') %}
{% if ferrari %}
  {% set pts = ferrari.points_per_round %}
  Ferrari last round: {{ pts[-1] if pts else "unknown" }} points
{% endif %}
```

**Beräkna avståndet mellan två stall:**
```jinja2
{% set c = state_attr('sensor.f1_constructor_points_progression', 'constructors') or {} %}
{% if c.get('red_bull') and c.get('ferrari') %}
  {% set gap = c.red_bull.totals.points - c.ferrari.totals.points %}
  Red Bull minus Ferrari: {{ gap }} points
{% endif %}
```

**Hämta stallet med flest segrar:**
```jinja2
{% set constructors = state_attr('sensor.f1_constructor_points_progression', 'constructors') or {} %}
{% set winner = constructors.values() | sort(attribute='totals.wins', reverse=true) | first | default(none) %}
{% if winner %}
  Most wins: {{ winner.identity.name }} with {{ winner.totals.wins }}
{% endif %}
```

**Lista alla stall efter poäng:**
```jinja2
{% set constructors = state_attr('sensor.f1_constructor_points_progression', 'constructors') or {} %}
{% for c in constructors.values() | sort(attribute='totals.points', reverse=true) %}
  {{ c.identity.name }}: {{ c.totals.points }} pts
{% endfor %}
```

</details>
:::tip[Säsongsutveckling]
Använd modulen **Season progression** i [F1 Sensor-kortet](/cards/cards-overview) för att visa poängutvecklingen i konstruktörsmästerskapet utan att installera ett annat diagramkort.
:::

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="constructor-points-progression" />
