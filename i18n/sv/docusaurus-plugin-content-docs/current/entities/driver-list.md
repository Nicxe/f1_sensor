---
id: driver-list
title: "Förarlista"
description: "Koppla ett startnummer till en förare, ett stall, en färg eller ett porträtt."
keywords: ["sensor.f1_driver_list"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Koppla ett startnummer till en förare, ett stall, en färg eller ett porträtt.

<EntityMeta id="driver-list" />

<span id="state-and-attributes"></span>

Aktuell förarlista med identitets- och stallinformation för sessionen.

## Tillstånd {/* #state */}

- Heltal: antalet förare i listan.

**Exempel**
```text
20
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `drivers` | lista | Lista med förarinformation, sorterad efter startnummer |

### Poster i `drivers` {/* #drivers-entries */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `racing_number` | sträng | Bilnummer |
| `tla` | sträng | Förkortning med tre bokstäver (förarkod) |
| `name` | sträng | Fullständigt namn |
| `first_name` | sträng | Förnamn |
| `last_name` | sträng | Efternamn |
| `team` | sträng | Stallnamn |
| `team_color` | sträng | Stallfärg som hexkod (t.ex. "#3671C6") |
| `team_color_rgb` | lista | Stallfärg som RGB-värden (t.ex. `[54, 113, 198]`) |
| `headshot_small` | sträng | URL till litet förarporträtt |
| `headshot_large` | sträng | URL till stort förarporträtt |
| `reference` | sträng | Extern referens-URL eller ID |

## Exempel {/* #examples */}

<details>
<summary>Exempel på JSON-struktur</summary>

```json
{
  "drivers": [
    {
      "racing_number": "1",
      "tla": "VER",
      "name": "Max VERSTAPPEN",
      "first_name": "Max",
      "last_name": "Verstappen",
      "team": "Red Bull Racing",
      "team_color": "#3671C6",
      "team_color_rgb": [54, 113, 198],
      "headshot_small": "https://media.formula1.com/content/dam/fom-website/drivers/M/MAXVER01_Max_Verstappen/maxver01.png",
      "headshot_large": "https://media.formula1.com/content/dam/fom-website/drivers/M/MAXVER01_Max_Verstappen/maxver01-large.png",
      "reference": "max_verstappen"
    },
    {
      "racing_number": "44",
      "tla": "HAM",
      "name": "Lewis HAMILTON",
      "first_name": "Lewis",
      "last_name": "Hamilton",
      "team": "Ferrari",
      "team_color": "#ED1131",
      "team_color_rgb": [237, 17, 49],
      "headshot_small": "https://media.formula1.com/content/dam/fom-website/drivers/L/LEWHAM01_Lewis_Hamilton/lewham01.png",
      "headshot_large": "https://media.formula1.com/content/dam/fom-website/drivers/L/LEWHAM01_Lewis_Hamilton/lewham01-large.png",
      "reference": "lewis_hamilton"
    }
  ]
}
```

</details>

<details>
<summary>Exempel på Jinja2-mallar</summary>

**Hämta URL till en förares porträtt:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_list', 'drivers') or [] %}
{% set ver = drivers | selectattr('tla', 'eq', 'VER') | first | default(none) %}
{% if ver %}
  {{ ver.headshot_large }}
{% endif %}
```

**Hämta stallfärg för formatering:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_list', 'drivers') or [] %}
{% set driver = drivers | selectattr('racing_number', 'eq', '44') | first | default(none) %}
{% if driver %}
  background-color: {{ driver.team_color }};
{% endif %}
```

**Ställ in en lampa på en förares stallfärg:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_list', 'drivers') or [] %}
{% set ver = drivers | selectattr('tla', 'eq', 'VER') | first | default(none) %}
{% if ver and ver.team_color_rgb %}
service: light.turn_on
data:
  entity_id: light.living_room
  rgb_color: {{ ver.team_color_rgb }}
{% endif %}
```

**Lista alla förare i ett stall:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_list', 'drivers') or [] %}
{% for d in drivers if d.team == 'Ferrari' %}
  {{ d.name }} (#{{ d.racing_number }})
{% endfor %}
```

**Skapa en uppslagning av förare via TLA:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_list', 'drivers') or [] %}
{% set pairs = namespace(items=[]) %}
{% for driver in drivers if driver.tla is defined %}
  {% set pairs.items = pairs.items + [(driver.tla, driver)] %}
{% endfor %}
{% set lookup = dict(pairs.items) %}
{% if lookup.VER is defined %}
  {{ lookup.VER.name }} drives for {{ lookup.VER.team }}
{% endif %}
```

**Skapa bildelement för alla förare:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_list', 'drivers') or [] %}
{% for d in drivers %}
  <img src="{{ d.headshot_small }}" alt="{{ d.name }}" style="border: 2px solid {{ d.team_color }}">
{% endfor %}
```

</details>
:::tip[Förarporträtt]
URL:erna till porträtten tillhandahålls av F1 och kan ändras mellan sessioner. Sensorn behåller sitt senast kända tillstånd mellan sessioner så att grafiken på din dashboard fungerar även när ingen session pågår.
:::

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="driver-list" />
