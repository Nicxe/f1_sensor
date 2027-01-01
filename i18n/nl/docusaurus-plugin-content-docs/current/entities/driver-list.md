---
id: driver-list
title: "Coureurslijst"
description: "Koppel een racenummer aan een coureur, team, kleur of foto."
keywords: ["sensor.f1_driver_list"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Koppel een racenummer aan een coureur, team, kleur of foto.

<EntityMeta id="driver-list" />

<span id="state-and-attributes"></span>

Live overzicht van coureurs met identiteits- en teaminformatie voor de sessie.

## Status {/* #state */}

- Geheel getal: aantal coureurs in de lijst.

**Voorbeeld**
```text
20
```

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `drivers` | lijst | Lijst met coureurinformatie, gesorteerd op autnummer |

### `drivers` items {/* #drivers-entries */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `racing_number` | string | Autnummer |
| `tla` | string | Drieletterafkorting (coureurscode) |
| `name` | string | Volledige naam |
| `first_name` | string | Voornaam |
| `last_name` | string | Achternaam |
| `team` | string | Teamnaam |
| `team_color` | string | Teamkleur als hexcode (bijv. "#3671C6") |
| `team_color_rgb` | list | Teamkleur als RGB-waarden (bijv. `[54, 113, 198]`) |
| `headshot_small` | string | URL naar kleine portretfoto van de coureur |
| `headshot_large` | string | URL naar grote portretfoto van de coureur |
| `reference` | string | Externe referentie-URL of ID |

## Voorbeelden {/* #examples */}

<details>
<summary>Voorbeeld van JSON-structuur</summary>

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
<summary>Voorbeelden van Jinja2-sjablonen</summary>

**Haal de portret-URL van een coureur op:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_list', 'drivers') or [] %}
{% set ver = drivers | selectattr('tla', 'eq', 'VER') | first | default(none) %}
{% if ver %}
  {{ ver.headshot_large }}
{% endif %}
```

**Haal de teamkleur op voor opmaak:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_list', 'drivers') or [] %}
{% set driver = drivers | selectattr('racing_number', 'eq', '44') | first | default(none) %}
{% if driver %}
  background-color: {{ driver.team_color }};
{% endif %}
```

**Stel een lamp in op de teamkleur van een coureur:**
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

**Maak een lijst van alle coureurs voor een team:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_list', 'drivers') or [] %}
{% for d in drivers if d.team == 'Ferrari' %}
  {{ d.name }} (#{{ d.racing_number }})
{% endfor %}
```

**Maak een coureur-opzoeking op basis van TLA:**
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

**Genereer afbeeldingselementen voor alle coureurs:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_list', 'drivers') or [] %}
{% for d in drivers %}
  <img src="{{ d.headshot_small }}" alt="{{ d.name }}" style="border: 2px solid {{ d.team_color }}">
{% endfor %}
```

</details>
:::tip[Portretafbeeldingen]
De portret-URL's worden verstrekt door F1 en kunnen tussen sessies veranderen. Deze sensor bewaart zijn laatst bekende status tussen sessies om dashboardafbeeldingen te ondersteunen, zelfs wanneer er geen sessie actief is.
:::

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="driver-list" />
