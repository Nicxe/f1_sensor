---
id: track-limits
title: "Bangränser"
description: "Kontrollera strukna varvtider, varningar och straff för varje förare."
keywords: ["sensor.f1_track_limits"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Kontrollera strukna varvtider, varningar och straff för varje förare.

<EntityMeta id="track-limits" />

<span id="state-and-attributes"></span>

Sammanställda överträdelser av bangränser per förare, inklusive strukna varvtider, svartvita flaggvarningar och straff.

## Tillstånd {/* #state */}

- Antalet överträdelser av bangränser som ledde till en struken tid plus antalet varnade förare i denna session.
- `unknown` under ett schemalagt uppehåll eller i väntan på det första livemeddelandet från tävlingsledningen.

Tävlingsledningen kan rapportera två överträdelser på samma varv, till exempel i en kurva och vid depåinfarten. Båda räknas. Ett meddelande om `NEXT LAP` eller `NEXT LAP PIT` betyder att samma överträdelse även kostade föraren nästa varvtid. Det räknas inte som ytterligare en överträdelse.

**Exempel**

```text
12
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `by_driver` | objekt | Mappning av förarnas TLA till överträdelsedata |
| `total_deletions` | tal | Överträdelser som ledde till struken varvtid för alla förare |
| `total_warnings` | tal | Förare som visats BLACK AND WHITE-flagga för bangränser |
| `total_penalties` | tal | Förare som fått straff för bangränser |
| `last_update` | sträng | ISO-8601-tidsstämpel för senaste uppdatering |
| `session_key` | sträng | Tävlingsledningens sessionsidentifierare för att återställa aktuell session efter omstart, eller `null` innan den är känd |

### Poster i `by_driver` (med förarens TLA som nyckel) {/* #by_driver-entries-keyed-by-driver-tla */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `racing_number` | sträng | Bilnummer |
| `deletions` | tal | Överträdelser som ledde till struken varvtid för denna förare |
| `warning` | booleskt värde | Om BLACK AND WHITE-flagga har visats |
| `penalty` | sträng | Strafftext om straff utdelats (t.ex. "5 SECOND TIME PENALTY"), eller null |
| `violations` | lista | Detaljerad lista över alla överträdelser |

### Poster i `violations` {/* #violations-entries */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `utc` | sträng | ISO-8601-tidsstämpel för överträdelsen |
| `lap` | tal | Varvnummer när överträdelsen inträffade |
| `turn` | tal | Kurvnummer vid struken tid, eller `null` vid depåinfart och för varningar eller straff |
| `type` | sträng | Överträdelsens typ: `time_deleted`, `warning` eller `penalty` |
| `penalty` | sträng | Strafftext (finns endast när typen är `penalty`) |

## Exempel {/* #examples */}

<details>
<summary>Exempel på JSON-struktur</summary>

```json
{
  "by_driver": {
    "HAM": {
      "racing_number": "44",
      "deletions": 3,
      "warning": true,
      "penalty": null,
      "violations": [
        { "utc": "2025-12-07T13:09:47Z", "lap": 5, "turn": 1, "type": "time_deleted" },
        { "utc": "2025-12-07T13:40:05Z", "lap": 25, "turn": 1, "type": "time_deleted" },
        { "utc": "2025-12-07T13:43:05Z", "lap": 27, "turn": 1, "type": "time_deleted" },
        { "utc": "2025-12-07T13:48:58Z", "lap": 31, "turn": null, "type": "warning" }
      ]
    },
    "GAS": {
      "racing_number": "10",
      "deletions": 4,
      "warning": true,
      "penalty": "5 SECOND TIME PENALTY",
      "violations": [
        { "utc": "2025-12-07T13:11:44Z", "lap": 6, "turn": 6, "type": "time_deleted" },
        { "utc": "2025-12-07T13:38:57Z", "lap": 24, "turn": 4, "type": "time_deleted" },
        { "utc": "2025-12-07T13:49:07Z", "lap": 31, "turn": null, "type": "warning" },
        { "utc": "2025-12-07T14:09:18Z", "lap": 44, "turn": 4, "type": "time_deleted" },
        { "utc": "2025-12-07T14:11:25Z", "lap": 46, "turn": null, "type": "penalty", "penalty": "5 SECOND TIME PENALTY" }
      ]
    },
    "LAW": {
      "racing_number": "30",
      "deletions": 4,
      "warning": true,
      "penalty": null,
      "violations": [
        { "utc": "2025-12-07T13:10:33Z", "lap": 5, "turn": 1, "type": "time_deleted" },
        { "utc": "2025-12-07T13:14:11Z", "lap": 8, "turn": 1, "type": "time_deleted" },
        { "utc": "2025-12-07T13:34:40Z", "lap": 21, "turn": 7, "type": "time_deleted" },
        { "utc": "2025-12-07T13:37:38Z", "lap": 23, "turn": null, "type": "warning" }
      ]
    }
  },
  "total_deletions": 11,
  "total_warnings": 3,
  "total_penalties": 1,
  "last_update": "2025-12-07T14:11:25Z"
}
```

</details>

<details>
<summary>Exempel på Jinja2-mallar</summary>

**Hämta en förares antal bangränsöverträdelser:**
```jinja2
{% set by_driver = state_attr('sensor.f1_track_limits', 'by_driver') or {} %}
{% set ham = by_driver.get('HAM') %}
{% if ham %}
  HAM: {{ ham.deletions }} deletions{% if ham.warning %}, WARNING{% endif %}
{% endif %}
```

**Lista förare med varningar:**
```jinja2
{% set by_driver = state_attr('sensor.f1_track_limits', 'by_driver') or {} %}
{% for tla, data in by_driver.items() if data.warning %}
  {{ tla }} (#{{ data.racing_number }}) - {{ data.deletions }} deletions
{% endfor %}
```

**Hitta förare i riskzonen (3+ strukna tider, ännu ingen varning):**
```jinja2
{% set by_driver = state_attr('sensor.f1_track_limits', 'by_driver') or {} %}
{% for tla, data in by_driver.items() if data.deletions >= 3 and not data.warning %}
  {{ tla }}: {{ data.deletions }} deletions - at risk!
{% endfor %}
```

**Hämta sessionens totala bangränsöverträdelser:**
```jinja2
{% set deletions = state_attr('sensor.f1_track_limits', 'total_deletions') or [] %}
{% set warnings = state_attr('sensor.f1_track_limits', 'total_warnings') or [] %}
{% set penalties = state_attr('sensor.f1_track_limits', 'total_penalties') or [] %}
Deletions: {{ deletions }}, Warnings: {{ warnings }}, Penalties: {{ penalties }}
```

**Lista förare med straff:**
```jinja2
{% set by_driver = state_attr('sensor.f1_track_limits', 'by_driver') or {} %}
{% for tla, data in by_driver.items() if data.penalty %}
  {{ tla }}: {{ data.penalty }}
{% endfor %}
```

</details>
:::tip[Utveckling vid bangränsöverträdelser]
Den vanliga utvecklingen vid bangränsöverträdelser är: 3 strukna varvtider → BLACK AND WHITE-flaggvarning → straff vid nästa överträdelse. Använd räknaren `deletions` och flaggan `warning` för att identifiera förare i riskzonen.
:::

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="track-limits" />
