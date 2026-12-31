---
id: investigations
title: "Utredningar"
description: "Kontrollera vilka incidenter domarna utreder och vilka straff som återstår att avtjäna."
keywords: ["sensor.f1_investigations"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Kontrollera vilka incidenter domarna utreder och vilka straff som återstår att avtjäna.

<EntityMeta id="investigations" />

<span id="state-and-attributes"></span>

Aktiva domarutredningar och straff som återstår att avtjäna. Visar bara aktuell information med automatisk livscykelhantering.

## Tillstånd {/* #state */}

- Heltal: antal aktuella ärenden (noterade incidenter + pågående utredningar + ej avtjänade straff).
- `unknown` under ett schemalagt uppehåll eller i väntan på det första livemeddelandet från tävlingsledningen.

**Exempel**
```text
3
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `noted` | lista | Noterade incidenter som ännu inte utreds |
| `under_investigation` | lista | Aktiva domarutredningar |
| `no_further_action` | lista | Senaste NFI-beslut (tas bort automatiskt efter 5 minuter) |
| `penalties` | lista | Utdelade men ännu inte avtjänade straff |
| `last_update` | sträng | ISO-8601-tidsstämpel för senaste uppdatering |

Varje post i `noted` och `under_investigation` innehåller:

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `utc` | sträng | ISO-8601-tidsstämpel när incidenten noterades |
| `lap` | tal | Varvnummer när incidenten inträffade |
| `drivers` | lista | Inblandade förares TLA (alfabetiskt sorterade) |
| `racing_numbers` | lista | Inblandade startnummer |
| `location` | sträng | Plats, till exempel "TURN 7", "PIT LANE" (eller null) |
| `reason` | sträng | Orsak, till exempel "CAUSING A COLLISION", "LEAVING THE TRACK AND GAINING AN ADVANTAGE" (eller null) |
| `after_race` | booleskt värde | Om utredningen sker efter loppet (endast i `under_investigation`) |

Varje post i `no_further_action` innehåller samma fält samt:

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `nfi_utc` | sträng | ISO-8601-tidsstämpel för NFI-beslutet (används för automatisk borttagning) |

### Poster i `penalties` {/* #penalties-entries */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `driver` | sträng | TLA för föraren som fick straffet |
| `racing_number` | sträng | Bilnummer |
| `penalty` | sträng | Strafftyp (t.ex. "5 SECOND TIME PENALTY", "DRIVE THROUGH PENALTY") |
| `reason` | sträng | Orsak till straffet |
| `utc` | sträng | ISO-8601-tidsstämpel när straffet utdelades |
| `lap` | tal | Varvnummer när straffet utdelades |

## Exempel {/* #examples */}

<details>
<summary>Exempel på JSON-struktur</summary>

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
<summary>Exempel på Jinja2-mallar</summary>

**Kontrollera om en förare utreds:**
```jinja2
{% set investigations = state_attr('sensor.f1_investigations', 'under_investigation') or [] %}
{% set ver_involved = investigations | selectattr('drivers', 'contains', 'VER') | list %}
{% if ver_involved | length > 0 %}
  VER is under investigation!
{% endif %}
```

**Lista alla ej avtjänade straff:**
```jinja2
{% set penalties = state_attr('sensor.f1_investigations', 'penalties') or [] %}
{% for p in penalties %}
  {{ p.driver }}: {{ p.penalty }} ({{ p.reason }})
{% endfor %}
```

**Räkna aktiva utredningar:**
```jinja2
{% set noted = (state_attr('sensor.f1_investigations', 'noted') or []) | length %}
{% set investigating = (state_attr('sensor.f1_investigations', 'under_investigation') or []) | length %}
Noted: {{ noted }}, Under Investigation: {{ investigating }}
```

**Hämta utredningar efter loppet:**
```jinja2
{% set investigations = state_attr('sensor.f1_investigations', 'under_investigation') or [] %}
{% for inv in investigations if inv.after_race %}
  {{ inv.drivers | join(' vs ') }} - {{ inv.reason }} (after race)
{% endfor %}
```

**Visa senaste NFI-beslut:**
```jinja2
{% set nfi = state_attr('sensor.f1_investigations', 'no_further_action') or [] %}
{% for item in nfi %}
  {{ item.drivers | join('/') }}: No Further Action ({{ item.reason }})
{% endfor %}
```

**Skapa en sammanfattning av utredningar:**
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
:::info[Incidentens livscykel]
- **NOTED** → Kvarstår tills ärendet eskaleras till UNDER INVESTIGATION, avslutas som NFI eller leder till straff
- **UNDER INVESTIGATION** → Kvarstår tills ärendet avslutas som NFI eller straff utdelas
- **NO FURTHER ACTION** → Tas bort automatiskt efter 5 minuters sessionstid
- **PENALTY** → Kvarstår tills meddelandet PENALTY SERVED tas emot
:::

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="investigations" />
