---
id: driver-points-progression
title: "Förarnas poängutveckling"
description: "Visa en förares poäng och segrar över omgångarna, inklusive sprintpoäng."
keywords: ["sensor.f1_driver_points_progression"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Visa en förares poäng och segrar över omgångarna, inklusive sprintpoäng.

<EntityMeta id="driver-points-progression" />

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
| `drivers` | objekt | Mappning av förarkoder till utvecklingsdata |
| `series` | objekt | Dataserier för utvecklingsdiagram |

### Poster i `rounds` {/* #rounds-entries */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `round` | heltal | Omgångens nummer |
| `race_name` | sträng eller null | Grand Prix-namn när känt |
| `date` | sträng eller null | Loppets datum och tid när publicerade |

### Poster i `drivers` (med förarkod som nyckel) {/* #drivers-entries-keyed-by-driver-code */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `identity.name` | sträng | Förarens fullständiga namn |
| `identity.code` | sträng | Förarkod med tre bokstäver |
| `identity.driverId` | sträng | Föraridentifierare |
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
| `key` | sträng | Förarkod |
| `name` | sträng | Förarens fullständiga namn |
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
<summary>Mallar för totalsummor, omgångar och segrar</summary>

**Hämta en förares totalpoäng:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_points_progression', 'drivers') or {} %}
{% if drivers.get('VER') %}
  VER total: {{ drivers.VER.totals.points }} points, {{ drivers.VER.totals.wins }} wins
{% endif %}
```

**Hämta poäng i den senaste omgången:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_points_progression', 'drivers') or {} %}
{% if drivers.get('VER') %}
  {% set pts = drivers.VER.points_per_round %}
  Last round: {{ pts[-1] if pts else "unknown" }} points
{% endif %}
```

**Lista omgångar med namn:**
```jinja2
{% set rounds = state_attr('sensor.f1_driver_points_progression', 'rounds') or [] %}
{% for r in rounds %}
  R{{ r.round }}: {{ r.race_name }} ({{ r.date }})
{% endfor %}
```

**Beräkna intjänade poäng i de tre senaste omgångarna:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_points_progression', 'drivers') or {} %}
{% set ver = drivers.get('VER') %}
{% if ver %}
  {% set last_3 = ver.points_per_round[-3:] | sum %}
  VER last 3 rounds: {{ last_3 }} points
{% endif %}
```

**Hämta föraren med flest segrar:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_points_progression', 'drivers') or {} %}
{% set winner = drivers.values() | sort(attribute='totals.wins', reverse=true) | first | default(none) %}
{% if winner %}
  Most wins: {{ winner.identity.code }} with {{ winner.totals.wins }}
{% endif %}
```

</details>
:::tip[Säsongsutveckling]
Använd modulen **Season progression** i [F1 Sensor-kortet](/cards/cards-overview) för att visa poängutvecklingen i förarmästerskapet utan att installera ett annat diagramkort.
:::

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="driver-points-progression" />
