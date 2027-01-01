---
id: track-limits
title: "Tracklimieten"
description: "Controleer per coureur verwijderde rondetijden, waarschuwingen en straffen."
keywords: ["sensor.f1_track_limits"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Controleer per coureur verwijderde rondetijden, waarschuwingen en straffen.

<EntityMeta id="track-limits" />

<span id="state-and-attributes"></span>

Geaggregeerde tracklimietovertredingen per coureur, inclusief verwijderde rondetijden, waarschuwingen met de zwart-witte vlag en straffen.

## Status {/* #state */}

- Het aantal tracklimietovertredingen dat tot een verwijdering leidde, plus het aantal coureurs dat in deze sessie is gewaarschuwd.
- `unknown` tijdens een geplande pauze of terwijl wordt gewacht op het eerste livebericht van Race Control.

Race Control kan twee overtredingen op dezelfde ronde melden, bijvoorbeeld bij een bocht en bij de pitentry. Beide tellen mee. Een `NEXT LAP`- of `NEXT LAP PIT`-melding betekent dat dezelfde overtreding de coureur ook de volgende rondetijd heeft gekost. Het telt niet als extra overtreding.

**Voorbeeld**

```text
12
```

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `by_driver` | object | Map van driver-TLA's naar hun overtredingsgegevens |
| `total_deletions` | number | Overtredingen die leidden tot het verwijderen van een rondetijd over alle coureurs |
| `total_warnings` | number | Coureurs die een ZWART-WITTE vlag voor tracklimieten kregen |
| `total_penalties` | number | Coureurs die een track limits-straf hebben gekregen |
| `last_update` | string | ISO-8601-tijdstempel van de laatste update |
| `session_key` | string | Race Control-sessie-ID die wordt gebruikt om de huidige sessie te herstellen na een herstart, of `null` voordat deze bekend is |

### `by_driver` items (gesorteerd op driver TLA) {/* #by_driver-entries-keyed-by-driver-tla */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `racing_number` | string | Autonummer |
| `deletions` | number | Overtredingen die hebben geleid tot verwijdering van een rondetijd voor deze coureur |
| `warning` | boolean | Of er een ZWART-WITTE vlag is getoond |
| `penalty` | string | Tekst van de straf indien opgelegd (bijv. "5 SECOND TIME PENALTY"), of null |
| `violations` | lijst | Gedetailleerde lijst van alle overtredingen |

### `violations` items {/* #violations-entries */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `utc` | string | ISO-8601-tijdstempel van de overtreding |
| `lap` | number | Rondenummer waarop de overtreding plaatsvond |
| `turn` | number | Bochtnummer voor een verwijdering, of `null` bij pit-in en voor waarschuwingen of straffen |
| `type` | string | Type overtreding: `time_deleted`, `warning`, of `penalty` |
| `penalty` | string | Tekst van de straf (alleen aanwezig wanneer type `penalty` is) |

## Voorbeelden {/* #examples */}

<details>
<summary>Voorbeeld van JSON-structuur</summary>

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
<summary>Voorbeelden van Jinja2-sjablonen</summary>

**Tel het aantal track limits van een coureur op:**
```jinja2
{% set by_driver = state_attr('sensor.f1_track_limits', 'by_driver') or {} %}
{% set ham = by_driver.get('HAM') %}
{% if ham %}
  HAM: {{ ham.deletions }} deletions{% if ham.warning %}, WARNING{% endif %}
{% endif %}
```

**Lijst van coureurs met waarschuwingen:**
```jinja2
{% set by_driver = state_attr('sensor.f1_track_limits', 'by_driver') or {} %}
{% for tla, data in by_driver.items() if data.warning %}
  {{ tla }} (#{{ data.racing_number }}) - {{ data.deletions }} deletions
{% endfor %}
```

**Vind coureurs die risico lopen (3+ verwijderingen, nog geen waarschuwing):**
```jinja2
{% set by_driver = state_attr('sensor.f1_track_limits', 'by_driver') or {} %}
{% for tla, data in by_driver.items() if data.deletions >= 3 and not data.warning %}
  {{ tla }}: {{ data.deletions }} deletions - at risk!
{% endfor %}
```

**Bekijk het totale aantal track limits van de sessie:**
```jinja2
{% set deletions = state_attr('sensor.f1_track_limits', 'total_deletions') or [] %}
{% set warnings = state_attr('sensor.f1_track_limits', 'total_warnings') or [] %}
{% set penalties = state_attr('sensor.f1_track_limits', 'total_penalties') or [] %}
Deletions: {{ deletions }}, Warnings: {{ warnings }}, Penalties: {{ penalties }}
```

**Lijst coureurs met straffen:**
```jinja2
{% set by_driver = state_attr('sensor.f1_track_limits', 'by_driver') or {} %}
{% for tla, data in by_driver.items() if data.penalty %}
  {{ tla }}: {{ data.penalty }}
{% endfor %}
```

</details>
:::tip[Voortgang van track limits]
De gebruikelijke voortgang bij track limits is: 3 verwijderde rondetijden → waarschuwing met ZWART-WIT-vlag → straf bij de volgende overtreding. Gebruik de `deletions` telling en de `warning` vlag om coureurs te identificeren die risico lopen.
:::

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="track-limits" />
