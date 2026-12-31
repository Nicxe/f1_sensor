---
id: current-tyres
title: "Aktuella däck"
description: "Kontrollera varje förares däckblandning, däckålder och tillgängliga stinthistorik."
keywords: ["sensor.f1_current_tyres", "tires tire age"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Kontrollera varje förares däckblandning, däckålder och tillgängliga stinthistorik.

<EntityMeta id="current-tyres" />

<span id="state-and-attributes"></span>

## Tillstånd {/* #state */}

- Heltal: antalet förare med tillgänglig däckinformation.

**Exempel**
```text
20
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `drivers` | lista | Lista med förarnas däckinformation, sorterad efter startnummer |
| `lap_current` | tal eller null | Aktuellt rapporterat sessionsvarv |
| `lap_total` | tal eller null | Planerade sessionsvarv, när källan anger dem |

Home Assistant Recorder lagrar förarantalet och varvattributen. Listan `drivers`, inklusive varje förares stinthistorik, finns i liveentiteten för dashboards och automationer och utesluts från Recorder-historiken.

### Poster i `drivers` {/* #drivers-entries */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `racing_number` | sträng | Bilnummer |
| `tla` | sträng | Förkortning med tre bokstäver (förarkod) |
| `team_color` | sträng | Stallfärg som hexkod (t.ex. "#3671C6") |
| `team_color_rgb` | lista | Stallfärg som RGB-värden (t.ex. `[54, 113, 198]`) |
| `position` | sträng | Aktuell position i sessionen |
| `compound` | sträng | Däckblandningens namn (t.ex. "SOFT", "MEDIUM", "HARD", "INTERMEDIATE", "WET") |
| `compound_short` | sträng | Förkortning med en bokstav ("S", "M", "H", "I", "W") |
| `compound_color` | sträng | Hexfärgkod för blandningen (t.ex. "#FF0000" för soft) |
| `compound_color_rgb` | lista | Blandningens färg som RGB-värden (t.ex. `[255, 0, 0]` för soft) |
| `new` | booleskt värde eller null | Om aktuell uppsättning var ny när den monterades; `null` betyder okänt |
| `stint_laps` | tal eller null | Rapporterad total ålder på aktuell uppsättning, inklusive varv körda före monteringen |
| `completed_laps` | tal eller null | Förarens rapporterade antal slutförda sessionsvarv |
| `retired` | booleskt värde eller null | Om föraren rapporteras ha brutit; `null` betyder okänt |
| `in_pit` | booleskt värde eller null | Om föraren för närvarande rapporteras vara i depågatan; `null` betyder okänt |
| `stint_history_complete` | booleskt värde | Om tillgänglig stinthistorik omfattar föraren från sessionens början |
| `stints` | lista | Kända däckstinter i kronologisk ordning; se fälten nedan |

### Poster i `stints` {/* #stints-entries */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `stint_index` | tal | Källans stintidentifierare; det är inte ett antal depåstopp |
| `compound` | sträng eller null | Däckblandning för denna stint |
| `new` | booleskt värde eller null | Om uppsättningen var ny när den monterades |
| `first_lap` | tal eller null | Första sessionsvarvet som tillhör stinten, när känt |
| `last_lap` | tal eller null | Senaste slutförda sessionsvarvet som tillhör stinten, när känt |
| `stint_laps` | tal eller null | Varv körda i denna stint, exklusive körsträcka före monteringen |
| `tyre_age_at_start` | tal eller null | Varv som redan körts på uppsättningen vid montering; noll och okänt är olika |
| `total_laps` | tal eller null | Rapporterad total däckålder; slutlig ålder för avslutad stint, senaste ålder för aktuell stint |
| `is_current` | booleskt värde | Om detta är den senast monterade uppsättningen; kan förbli `true` efter brutet lopp eller sessionsslut |
| `coverage` | sträng | `complete` eller `partial`, som beskriver om stintens varvgränser och ålder är kända |

Förarens `stint_laps` på översta nivån behåller sin befintliga betydelse: aktuell total däckålder. Det nästlade `stints[].stint_laps` är körsträckan under en stint. En uppsättning som monteras med tre tidigare varv och sedan körs i fjorton varv har till exempel `tyre_age_at_start: 3`, `stint_laps: 14` och `total_laps: 17`. Lägg inte till startåldern i `total_laps` igen.

[Däckhistorikvyn](/cards/modular#show-tyre-history) behåller avslutade stinter synliga och visar deras totala ålder vid däckbytet. En källuppdatering som fortsätter samma uppsättning visas inte som ett nytt däckbyte.

:::info
Historiken tillhör den valda sessionen och kan vara ofullständig efter en sen anslutning, omstart av integrationen eller en ofullständig ögonblicksbild från källan. Okända numeriska fält förblir `null` och visas som **—** i kortet. En rapporterad nolla förblir noll; saknade data fastställer inte att däcken var nya.
:::

## Exempel {/* #examples */}

<details>
<summary>Exempel på JSON-struktur</summary>

```json
{
  "drivers": [
    {
      "racing_number": "1",
      "tla": "VER",
      "team_color": "#3671C6",
      "team_color_rgb": [54, 113, 198],
      "position": "1",
      "compound": "MEDIUM",
      "compound_short": "M",
      "compound_color": "#FFFF00",
      "compound_color_rgb": [255, 255, 0],
      "new": false,
      "stint_laps": 15
    },
    {
      "racing_number": "44",
      "tla": "HAM",
      "team_color": "#ED1131",
      "team_color_rgb": [237, 17, 49],
      "position": "2",
      "compound": "HARD",
      "compound_short": "H",
      "compound_color": "#FFFFFF",
      "compound_color_rgb": [255, 255, 255],
      "new": true,
      "stint_laps": 3
    },
    {
      "racing_number": "4",
      "tla": "NOR",
      "team_color": "#FF8000",
      "team_color_rgb": [255, 128, 0],
      "position": "3",
      "compound": "SOFT",
      "compound_short": "S",
      "compound_color": "#FF0000",
      "compound_color_rgb": [255, 0, 0],
      "new": true,
      "stint_laps": 1
    }
  ]
}
```

</details>

<details>
<summary>Exempel på Jinja2-mallar</summary>

**Hämta en förares aktuella däck:**
```jinja2
{% set drivers = state_attr('sensor.f1_current_tyres', 'drivers') or [] %}
{% set ver = drivers | selectattr('tla', 'eq', 'VER') | first | default(none) %}
{% if ver %}
  VER on {{ ver.compound }} ({{ ver.stint_laps }} laps{% if ver.new %}, NEW{% endif %})
{% endif %}
```

**Räkna förare på varje blandning:**
```jinja2
{% set drivers = state_attr('sensor.f1_current_tyres', 'drivers') or [] %}
{% if drivers %}
  SOFT: {{ drivers | selectattr('compound', 'eq', 'SOFT') | list | length }}
  MEDIUM: {{ drivers | selectattr('compound', 'eq', 'MEDIUM') | list | length }}
  HARD: {{ drivers | selectattr('compound', 'eq', 'HARD') | list | length }}
{% endif %}
```

**Lista förare vars aktuella uppsättning monterades ny:**
```jinja2
{% set drivers = state_attr('sensor.f1_current_tyres', 'drivers') or [] %}
{% for d in drivers if d.new %}
  {{ d.tla }} - {{ d.compound }}, fitted new
{% endfor %}
```

**Hitta den äldsta aktuella däckuppsättningen:**
```jinja2
{% set drivers = state_attr('sensor.f1_current_tyres', 'drivers') or [] %}
{% if drivers %}
  {% set longest = drivers | sort(attribute='stint_laps', reverse=true) | first | default(none) %}
  {{ longest.tla }} has {{ longest.stint_laps }} laps on {{ longest.compound }}
{% endif %}
```

**Skapa en däcköversikt i positionsordning:**
```jinja2
{% set drivers = state_attr('sensor.f1_current_tyres', 'drivers') or [] %}
{% set ranked = namespace(rows=[]) %}
{% for driver in drivers %}
  {% set position = driver.position | int(999) %}
  {% set ranked.rows = ranked.rows + [{'position': position, 'driver': driver}] %}
{% endfor %}
{% for row in ranked.rows | sort(attribute='position') %}
  {% set d = row.driver %}
  P{{ d.position }} {{ d.tla }}: {{ d.compound_short }} ({{ d.stint_laps }} laps)
{% endfor %}
```

</details>

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="current-tyres" />
