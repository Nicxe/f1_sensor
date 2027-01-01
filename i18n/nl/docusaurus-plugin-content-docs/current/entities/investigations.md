---
id: investigations
title: "Onderzoeken"
description: "Controleer welke incidenten de stewards onderzoeken en welke straffen nog openstaan."
keywords: ["sensor.f1_investigations"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Controleer welke incidenten de stewards onderzoeken en welke straffen nog openstaan.

<EntityMeta id="investigations" />

<span id="state-and-attributes"></span>

Actieve stewards-onderzoeken en openstaande straffen. Toont alleen momenteel relevante informatie met automatisch levenscyclusbeheer.

## Status {/* #state */}

- Geheel getal: aantal actiegerichte items (genoteerde incidenten + onder onderzoek + openstaande straffen).
- `unknown` tijdens een geplande pauze of terwijl je wacht op het eerste live Race Control-bericht.

**Voorbeeld**
```text
3
```

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `noted` | lijst | Incidenten die zijn genoteerd maar nog niet onder onderzoek staan |
| `under_investigation` | lijst | Actieve stewards-onderzoeken |
| `no_further_action` | lijst | Recente NFI-beslissingen (verlopen automatisch na 5 minuten) |
| `penalties` | lijst | Opgelegde maar nog niet uitgevoerde straffen |
| `last_update` | string | ISO-8601-tijdstempel van de laatste update |

Elk item in `noted` en `under_investigation` bevat:

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `utc` | string | ISO-8601-tijdstempel waarop het incident werd genoteerd |
| `lap` | nummer | Rondenummer waarop het incident plaatsvond |
| `drivers` | lijst | Betrokken driver-TLA's (alfabetisch gesorteerd) |
| `racing_numbers` | lijst | Betrokken autonnummers |
| `location` | string | Locatie zoals "TURN 7", "PIT LANE" (of null) |
| `reason` | string | Reden zoals "AANRIJDING VEROORZAKEN", "DE BAAN VERLATEN EN VOORDEEL BEHALEN" (of null) |
| `after_race` | boolean | Of het onderzoek na de race plaatsvindt (alleen in `under_investigation`) |

Elke vermelding in `no_further_action` bevat dezelfde velden plus:

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `nfi_utc` | string | ISO-8601-tijdstempel wanneer NFI werd bepaald (gebruikt voor automatische vervaldatum) |

### `penalties` vermeldingen {/* #penalties-entries */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `driver` | string | Driver TLA die de straf ontving |
| `racing_number` | string | Autonummer |
| `penalty` | string | Straftype (bijv. "5 SECOND TIME PENALTY", "DRIVE THROUGH PENALTY") |
| `reason` | string | Reden voor de straf |
| `utc` | string | ISO-8601-tijdstempel wanneer de straf werd uitgevaardigd |
| `lap` | number | Rondenummer wanneer de straf werd uitgevaardigd |

## Voorbeelden {/* #examples */}

<details>
<summary>Voorbeeld van JSON-structuur</summary>

```json
{
  "noted": [
    {
      "utc": "2025-12-07T13:30:57Z",
      "lap": 19,
      "drivers": ["LEC", "RUS"],
      "racing_numbers": ["16", "63"],
      "location": "TURN 9",
      "reason": "MOVING UNDER BRAKING"
    }
  ],
  "under_investigation": [
    {
      "utc": "2025-12-07T13:40:46Z",
      "lap": 25,
      "drivers": ["NOR", "TSU"],
      "racing_numbers": ["4", "22"],
      "location": "TURN 5",
      "reason": "FORCING ANOTHER DRIVER OFF THE TRACK",
      "after_race": false
    }
  ],
  "no_further_action": [
    {
      "utc": "2025-12-07T13:06:50Z",
      "lap": 3,
      "drivers": ["ALB", "HAM"],
      "racing_numbers": ["23", "44"],
      "location": "TURN 7",
      "reason": "LEAVING THE TRACK AND GAINING AN ADVANTAGE",
      "nfi_utc": "2025-12-07T13:12:53Z"
    }
  ],
  "penalties": [
    {
      "driver": "TSU",
      "racing_number": "22",
      "penalty": "5 SECOND TIME PENALTY",
      "reason": "MORE THAN ONE CHANGE OF DIRECTION",
      "utc": "2025-12-07T13:46:38Z",
      "lap": 29
    },
    {
      "driver": "ALB",
      "racing_number": "23",
      "penalty": "5 SECOND TIME PENALTY",
      "reason": "SPEEDING IN THE PIT LANE",
      "utc": "2025-12-07T14:00:05Z",
      "lap": 38
    }
  ],
  "last_update": "2025-12-07T14:00:05Z"
}
```

</details>

<details>
<summary>Voorbeelden van Jinja2-sjablonen</summary>

**Controleer of een coureur onder onderzoek staat:**
```jinja2
{% set investigations = state_attr('sensor.f1_investigations', 'under_investigation') or [] %}
{% set ver_involved = investigations | selectattr('drivers', 'contains', 'VER') | list %}
{% if ver_involved | length > 0 %}
  VER is under investigation!
{% endif %}
```

**Toon alle openstaande straffen:**
```jinja2
{% set penalties = state_attr('sensor.f1_investigations', 'penalties') or [] %}
{% for p in penalties %}
  {{ p.driver }}: {{ p.penalty }} ({{ p.reason }})
{% endfor %}
```

**Tel actieve onderzoeken:**
```jinja2
{% set noted = (state_attr('sensor.f1_investigations', 'noted') or []) | length %}
{% set investigating = (state_attr('sensor.f1_investigations', 'under_investigation') or []) | length %}
Noted: {{ noted }}, Under Investigation: {{ investigating }}
```

**Toon onderzoeken na de race:**
```jinja2
{% set investigations = state_attr('sensor.f1_investigations', 'under_investigation') or [] %}
{% for inv in investigations if inv.after_race %}
  {{ inv.drivers | join(' vs ') }} - {{ inv.reason }} (after race)
{% endfor %}
```

**Toon recente NFI-beslissingen:**
```jinja2
{% set nfi = state_attr('sensor.f1_investigations', 'no_further_action') or [] %}
{% for item in nfi %}
  {{ item.drivers | join('/') }}: No Further Action ({{ item.reason }})
{% endfor %}
```

**Maak een samenvatting van het onderzoek:**
```jinja2
{% set sensor = 'sensor.f1_investigations' %}
{% set total = states(sensor) | int(none) %}
{% if total is none %}
  Investigation data is unavailable
{% elif total > 0 %}
  {{ total }} active matter{{ 's' if total > 1 else '' }}:
  {% set penalties = state_attr(sensor, 'penalties') or [] %}
  {% for p in penalties %}
    - {{ p.driver }}: {{ p.penalty }}
  {% endfor %}
{% else %}
  No active investigations
{% endif %}
```

</details>
:::info[Incidentlevenscyclus]
- **GENOTEERD** → Blijft bestaan totdat het wordt opgewaardeerd naar ONDER ONDERZOEK, opgelost als NFI, of bestraft
- **ONDER ONDERZOEK** → Blijft bestaan totdat het is opgelost als NFI of een straf is uitgevaardigd
- **GEEN VERDERE ACTIE** → Verloopt automatisch na 5 minuten sessietijd
- **PENALTY** → Blijft staan totdat het bericht PENALTY SERVED is ontvangen
:::

## Gerelateerde referenties {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="investigations" />
