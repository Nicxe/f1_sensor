---
id: current-tyres
title: "Huidige banden"
description: "Controleer de compound, bandleeftijd en beschikbare stintgeschiedenis van elke coureur."
keywords: ["sensor.f1_current_tyres", "tires tire age"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Controleer de compound, bandleeftijd en beschikbare stintgeschiedenis van elke coureur.

<EntityMeta id="current-tyres" />

<span id="state-and-attributes"></span>

## Status {/* #state */}

- Geheel getal: aantal coureurs waarvoor bandinformatie beschikbaar is.

**Voorbeeld**
```text
20
```

## Kenmerken {/* #attributes */}

| Kenmerk | Type | Beschrijving |
| --- | --- | --- |
| `drivers` | lijst | Lijst met bandeninformatie van de coureur, gesorteerd op startnummer |
| `lap_current` | nummer of null | Huidige gerapporteerde sessieronde |
| `lap_total` | nummer of null | Geplande sessieronden, indien door de bron opgegeven |

Home Assistant Recorder slaat het aantal coureurs en de ronde-attributen op. De `drivers`-lijst, inclusief de stintgeschiedenis van elke coureur, is beschikbaar in de live-entiteit voor dashboards en automatiseringen en is uitgesloten van de geschiedenis van Recorder.

### `drivers` items {/* #drivers-entries */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `racing_number` | string | Startnummer |
| `tla` | string | Drieletterige afkorting (coureurscode) |
| `team_color` | string | Teamkleur als hexcode (bijv. "#3671C6") |
| `team_color_rgb` | lijst | Teamkleur als RGB-waarden (bijv. `[54, 113, 198]`) |
| `position` | string | Huidige positie in de sessie |
| `compound` | string | Naam van de bandencompound (bijv. "SOFT", "MEDIUM", "HARD", "INTERMEDIATE", "WET") |
| `compound_short` | string | Éénletterige afkorting ("S", "M", "H", "I", "W") |
| `compound_color` | string | Hexadecimale kleurcode voor de compound (bijv. "#FF0000" voor soft) |
| `compound_color_rgb` | lijst | Compoundkleur als RGB-waarden (bijv. `[255, 0, 0]` voor soft) |
| `new` | boolean of null | Of de huidige set nieuw was toen deze werd gemonteerd; `null` betekent onbekend |
| `stint_laps` | nummer of null | Gerapporteerde totale leeftijd van de huidige set, inclusief ronden gereden voordat deze werd gemonteerd |
| `completed_laps` | nummer of null | Gerapporteerd aantal voltooide sessieronden van de coureur |
| `retired` | boolean of null | Of de coureur als uitgevallen wordt gerapporteerd; `null` betekent onbekend |
| `in_pit` | boolean of null | Of de coureur momenteel als in de pitstraat gerapporteerd wordt; `null` betekent onbekend |
| `stint_history_complete` | boolean | Of de beschikbare stintgeschiedenis de coureur vanaf het begin van de sessie dekt |
| `stints` | lijst | Bekende stintsets van banden in chronologische volgorde; zie de velden hieronder |

### `stints` items {/* #stints-entries */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `stint_index` | nummer | Bron-stint-id; het is geen pitstop-telling |
| `compound` | string of null | Bandencompound voor deze stint |
| `new` | boolean of null | Of de set nieuw was bij montage |
| `first_lap` | nummer of null | Eerste sessieronde die aan de stint is toegewezen, indien bekend |
| `last_lap` | nummer of null | Laatste voltooide sessieronde die aan de stint is toegewezen, indien bekend |
| `stint_laps` | nummer of null | Aantal gereden ronden in deze stint, exclusief kilometers vóór montage |
| `tyre_age_at_start` | nummer of null | Aantal ronden dat de set al had toen die werd gemonteerd; nul en onbekend zijn verschillend |
| `total_laps` | nummer of null | Gemelde totale bandleeftijd; eindleeftijd voor een voltooide stint, meest recente leeftijd voor de huidige stint |
| `is_current` | boolean | Of dit de laatst gemonteerde set is; dit kan `true` blijven na uitval of het einde van de sessie |
| `coverage` | string | `complete` of `partial`, wat aangeeft of de rondegrenzen en leeftijd van de stint bekend zijn |

De top-level `stint_laps` van de coureur behoudt zijn bestaande betekenis: totale leeftijd van de huidige banden. De geneste `stints[].stint_laps` is de afstand die in één stint is afgelegd. Een set die met drie eerdere ronden is gemonteerd en daarna veertien ronden is gebruikt, heeft bijvoorbeeld `tyre_age_at_start: 3`, `stint_laps: 14` en `total_laps: 17`. Tel de startleeftijd niet opnieuw bij `total_laps` op.

De [Bandenhistorieweergave](/cards/modular#show-tyre-history) houdt voltooide stints zichtbaar en toont hun totale leeftijd op het moment van de bandenwissel. Een bronupdate die dezelfde set voortzet, wordt niet als een nieuwe bandenwissel getoond.

:::info
Geschiedenis hoort bij de geselecteerde sessie en kan onvolledig zijn na een late verbinding, een integratieherstart of een onvolledige bronsnapshot. Onbekende numerieke velden blijven `null` en verschijnen als **—** in de kaart. Een gerapporteerde nul blijft nul; ontbrekende gegevens bewijzen niet dat de banden nieuw waren.
:::

## Voorbeelden {/* #examples */}

<details>
<summary>Voorbeeld van JSON-structuur</summary>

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
<summary>Voorbeelden van Jinja2-sjablonen</summary>

**Haal de huidige band van een coureur op:**
```jinja2
{% set drivers = state_attr('sensor.f1_current_tyres', 'drivers') or [] %}
{% set ver = drivers | selectattr('tla', 'eq', 'VER') | first | default(none) %}
{% if ver %}
  VER on {{ ver.compound }} ({{ ver.stint_laps }} laps{% if ver.new %}, NEW{% endif %})
{% endif %}
```

**Tel coureurs per compound:**
```jinja2
{% set drivers = state_attr('sensor.f1_current_tyres', 'drivers') or [] %}
{% if drivers %}
  SOFT: {{ drivers | selectattr('compound', 'eq', 'SOFT') | list | length }}
  MEDIUM: {{ drivers | selectattr('compound', 'eq', 'MEDIUM') | list | length }}
  HARD: {{ drivers | selectattr('compound', 'eq', 'HARD') | list | length }}
{% endif %}
```

**Geef een lijst van coureurs van wie de huidige set nieuw was gemonteerd:**
```jinja2
{% set drivers = state_attr('sensor.f1_current_tyres', 'drivers') or [] %}
{% for d in drivers if d.new %}
  {{ d.tla }} - {{ d.compound }}, fitted new
{% endfor %}
```

**Vind de oudste huidige bandenset:**
```jinja2
{% set drivers = state_attr('sensor.f1_current_tyres', 'drivers') or [] %}
{% if drivers %}
  {% set longest = drivers | sort(attribute='stint_laps', reverse=true) | first | default(none) %}
  {{ longest.tla }} has {{ longest.stint_laps }} laps on {{ longest.compound }}
{% endif %}
```

**Maak een bandensamenvatting in volgorde van positie:**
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

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="current-tyres" />
