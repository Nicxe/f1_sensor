---
id: tyre-statistics
title: "Däckstatistik"
description: "Jämför däckblandningar efter användning och registrerad prestanda."
keywords: ["sensor.f1_tyre_statistics", "tire statistics"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Jämför däckblandningar efter användning och registrerad prestanda.

<EntityMeta id="tyre-statistics" />

<span id="state-and-attributes"></span>

Sammanställd däckprestanda per blandning med snabbaste tider och användning för alla förare.

## Tillstånd {/* #state */}

- Sträng: namnet på den snabbaste blandningen (t.ex. "SOFT"), eller `unknown` när den inte är tillgänglig.

**Exempel**
```text
SOFT
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `fastest_time` | sträng | Snabbaste varvtid för samtliga blandningar |
| `fastest_time_secs` | tal | Snabbaste varvtid i sekunder |
| `deltas` | objekt | Tidsskillnad till den snabbaste för varje blandning (t.ex. `{"MEDIUM": "+0.342", "HARD": "+0.891"}`) |
| `start_compounds` | lista | Lista över blandningar vid loppstart, en post per förare med startnummer och blandning |
| `compounds` | objekt | Detaljerad statistik per blandning |

### Poster i `compounds` (med blandningens namn som nyckel) {/* #compounds-entries-keyed-by-compound-name */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `best_times` | lista | De tre snabbaste varvtiderna på denna blandning |
| `total_laps` | tal | Totalt antal körda varv på denna blandning |
| `sets_used` | tal | Antal använda nya däckuppsättningar |
| `sets_used_total` | tal | Totalt antal stinter på denna blandning |
| `compound_color` | sträng | Hexfärgkod för blandningen |
| `compound_color_rgb` | lista | Blandningens färg som RGB-värden (t.ex. `[255, 0, 0]` för soft) |

### Poster i `best_times` {/* #best_times-entries */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `time` | sträng | Varvtid (t.ex. "1:31.234") |
| `racing_number` | sträng | Bilnummer |
| `tla` | sträng | Förarkod |

### Poster i `start_compounds` {/* #start_compounds-entries */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `racing_number` | sträng | Bilnummer |
| `compound` | sträng | Däckblandning vid loppstart |

## Exempel {/* #examples */}

<details>
<summary>Exempel på JSON-struktur</summary>

```json
{
  "fastest_time": "1:31.234",
  "fastest_time_secs": 91.234,
  "deltas": {
    "SOFT": "+0.000",
    "MEDIUM": "+0.342",
    "HARD": "+0.891"
  },
  "start_compounds": [
    { "racing_number": "1", "compound": "MEDIUM" },
    { "racing_number": "44", "compound": "HARD" },
    { "racing_number": "4", "compound": "MEDIUM" }
  ],
  "compounds": {
    "SOFT": {
      "best_times": [
        { "time": "1:31.234", "racing_number": "1", "tla": "VER" },
        { "time": "1:31.456", "racing_number": "4", "tla": "NOR" },
        { "time": "1:31.567", "racing_number": "44", "tla": "HAM" }
      ],
      "total_laps": 45,
      "sets_used": 8,
      "sets_used_total": 12,
      "compound_color": "#FF0000",
      "compound_color_rgb": [255, 0, 0]
    },
    "MEDIUM": {
      "best_times": [
        { "time": "1:31.576", "racing_number": "1", "tla": "VER" },
        { "time": "1:31.789", "racing_number": "16", "tla": "LEC" }
      ],
      "total_laps": 120,
      "sets_used": 15,
      "sets_used_total": 20,
      "compound_color": "#FFFF00",
      "compound_color_rgb": [255, 255, 0]
    },
    "HARD": {
      "best_times": [
        { "time": "1:32.125", "racing_number": "63", "tla": "RUS" }
      ],
      "total_laps": 80,
      "sets_used": 6,
      "sets_used_total": 8,
      "compound_color": "#FFFFFF",
      "compound_color_rgb": [255, 255, 255]
    }
  }
}
```

</details>

<details>
<summary>Exempel på Jinja2-mallar</summary>

**Hämta den snabbaste blandningen:**
```jinja2
Fastest compound: {{ states('sensor.f1_tyre_statistics') }}
```

**Hämta snabbaste tiden på en viss blandning:**
```jinja2
{% set compounds = state_attr('sensor.f1_tyre_statistics', 'compounds') or {} %}
{% if compounds and compounds.SOFT %}
  {% set best = compounds.SOFT.best_times | first | default(none) %}
  Fastest on SOFT: {{ best.time }} by {{ best.tla }}
{% endif %}
```

**Visa tidsskillnad mellan blandningar:**
```jinja2
{% set deltas = state_attr('sensor.f1_tyre_statistics', 'deltas') or {} %}
{% if deltas %}
  MEDIUM vs SOFT: {{ deltas.MEDIUM | default('N/A') }}
  HARD vs SOFT: {{ deltas.HARD | default('N/A') }}
{% endif %}
```

**Räkna förare som startade på varje blandning:**
```jinja2
{% set starts = state_attr('sensor.f1_tyre_statistics', 'start_compounds') or [] %}
{% if starts %}
  {% set mediums = starts | selectattr('compound', 'eq', 'MEDIUM') | list | length %}
  {% set hards = starts | selectattr('compound', 'eq', 'HARD') | list | length %}
  Started on MEDIUM: {{ mediums }}
  Started on HARD: {{ hards }}
{% endif %}
```

**Hämta totalt antal varv på alla blandningar:**
```jinja2
{% set compounds = state_attr('sensor.f1_tyre_statistics', 'compounds') or {} %}
{% if compounds %}
  {% set total = namespace(laps=0) %}
  {% for name, data in compounds.items() %}
    {% set total.laps = total.laps + (data.total_laps | default(0)) %}
  {% endfor %}
  Total tyre laps recorded: {{ total.laps }}
{% endif %}
```

</details>
:::tip[Däckblandningarnas färger]
Använd fältet `compound_color` för att formatera dashboardelement. Färgerna motsvarar Pirellis officiella däckfärger: SOFT (röd), MEDIUM (gul), HARD (vit), INTERMEDIATE (grön), WET (blå).
:::

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="tyre-statistics" />
