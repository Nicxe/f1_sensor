---
id: tyre-statistics
title: "Bandenstatistieken"
description: "Vergelijk bandencompounds op gebruik en geregistreerde prestaties."
keywords: ["sensor.f1_tyre_statistics", "tire statistics"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Vergelijk bandencompounds op gebruik en geregistreerde prestaties.

<EntityMeta id="tyre-statistics" />

<span id="state-and-attributes"></span>

Geaggregeerde prestatiestatistieken van banden per compound, met de snelste tijden en het gebruik over alle coureurs.

## Status {/* #state */}

- String: naam van de snelste compound (bijv. "SOFT"), of `unknown` wanneer niet beschikbaar.

**Voorbeeld**
```text
SOFT
```

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `fastest_time` | string | Algemeen snelste rondetijd over alle compounds |
| `fastest_time_secs` | number | Snelste rondetijd in seconden |
| `deltas` | object | Tijdverschil tot de snelste voor elk compound (bijv. `{"MEDIUM": "+0.342", "HARD": "+0.891"}`) |
| `start_compounds` | list | Lijst van compounds gebruikt bij de start van de race, één vermelding per coureur met racenummer en compound |
| `compounds` | object | Gedetailleerde statistieken per compound |

### `compounds` entries (gesleuteld op compoundnaam) {/* #compounds-entries-keyed-by-compound-name */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `best_times` | list | Top 3 snelste rondetijden op dit compound |
| `total_laps` | number | Totaal aantal voltooide ronden op dit compound |
| `sets_used` | getal | Aantal nieuwe gebruikte bandensets |
| `sets_used_total` | getal | Totaal aantal stints op deze compound |
| `compound_color` | string | Hexadecimale kleurcode voor de compound |
| `compound_color_rgb` | lijst | Compoundkleur als RGB-waarden (bijv. `[255, 0, 0]` voor soft) |

### `best_times` entries {/* #best_times-entries */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `time` | string | Rondetijd (bijv. "1:31.234") |
| `racing_number` | string | Autonummer |
| `tla` | string | Coureurscode |

### `start_compounds` entries {/* #start_compounds-entries */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `racing_number` | string | Autonummer |
| `compound` | string | Bandensamenstelling gebruikt bij de start van de race |

## Voorbeelden {/* #examples */}

<details>
<summary>Voorbeeld van JSON-structuur</summary>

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
<summary>Voorbeelden van Jinja2-sjablonen</summary>

**Haal de snelste compound op:**
```jinja2
Fastest compound: {{ states('sensor.f1_tyre_statistics') }}
```

**Haal de snelste tijd op een specifieke compound op:**
```jinja2
{% set compounds = state_attr('sensor.f1_tyre_statistics', 'compounds') or {} %}
{% if compounds and compounds.SOFT %}
  {% set best = compounds.SOFT.best_times | first | default(none) %}
  Fastest on SOFT: {{ best.time }} by {{ best.tla }}
{% endif %}
```

**Toon het verschil tussen compounds:**
```jinja2
{% set deltas = state_attr('sensor.f1_tyre_statistics', 'deltas') or {} %}
{% if deltas %}
  MEDIUM vs SOFT: {{ deltas.MEDIUM | default('N/A') }}
  HARD vs SOFT: {{ deltas.HARD | default('N/A') }}
{% endif %}
```

**Tel het aantal coureurs dat op elke compound is gestart:**
```jinja2
{% set starts = state_attr('sensor.f1_tyre_statistics', 'start_compounds') or [] %}
{% if starts %}
  {% set mediums = starts | selectattr('compound', 'eq', 'MEDIUM') | list | length %}
  {% set hards = starts | selectattr('compound', 'eq', 'HARD') | list | length %}
  Started on MEDIUM: {{ mediums }}
  Started on HARD: {{ hards }}
{% endif %}
```

**Haal het totaal aantal ronden op over alle compounds:**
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
:::tip[Kleuren van compounds]
Gebruik het veld `compound_color` om je dashboardelementen op te maken. De kleuren komen overeen met de officiële Pirelli-bandenkleuren: SOFT (rood), MEDIUM (geel), HARD (wit), INTERMEDIATE (groen), WET (blauw).
:::

## Gerelateerde referenties {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="tyre-statistics" />
