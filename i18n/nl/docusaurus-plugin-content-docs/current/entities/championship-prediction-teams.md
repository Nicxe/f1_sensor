---
id: championship-prediction-teams
title: "Kampioenschapsvoorspelling (Teams)"
description: "Vergelijk geprojecteerde constructeurspunten met de gepubliceerde stand tijdens een race."
keywords: ["sensor.f1_championship_prediction_teams"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Vergelijk geprojecteerde constructeurspunten met de gepubliceerde stand tijdens een race.

<EntityMeta id="championship-prediction-teams" />

<span id="state-and-attributes"></span>

:::info[Replay Mode of F1TV Auth live timing]
Deze entiteit blijft geregistreerd in Home Assistant. Ze wordt bijgewerkt in [Replay Mode](/features/replay-mode) en kan tijdens live sessies worden bijgewerkt wanneer [F1TV Auth](/features/f1tv-auth) is gekoppeld met een geldig token en live voorspellingsgegevens beschikbaar zijn.

Voorspellingen worden alleen getoond voor een geïdentificeerde Race of Sprint. Training, kwalificatie, Sprint Qualifying, Sprint Shootout en tests publiceren geen voorspellingen. Als sessiemetagegevens ontbreken, blijft de waarde onbekend totdat zowel de sessie als een nieuwe voorspelling zijn ontvangen. Eerdere voorspellingen worden niet opnieuw gebruikt na een sessiewijziging of herverbinding.
:::

Voorspelde winnaar van het Constructeurskampioenschap en puntenoverzicht.

## Status {/* #state */}

- Naam van het voorspelde team op P1, of `unknown` wanneer niet beschikbaar.

**Voorbeeld**
```text
Red Bull Racing
```

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `predicted_team_p1` | object | Het team dat momenteel wordt voorspeld om het constructeurskampioenschap te leiden |
| `teams` | object | Kaart van alle teams, gesorteerd op teamsleutel |
| `last_update` | string | ISO-8601-tijdstempel van de laatste voorspellingsupdate |
| `session_key` | string or null | Sessie-identiteit aangeleverd door timingmetadata |
| `session_type` | string or null | `race`, `sprint`, `other`, of null wanneer onbekend |
| `prediction_status` | string | `waiting_for_session`, `waiting_for_prediction`, `not_applicable`, of `ready`; apart van authenticatie en bronbeschikbaarheid |

### `predicted_team_p1` object {/* #predicted_team_p1-object */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `team_key` | string | Team-ID |
| `team_name` | string | Teamweergavenaam |
| `points` | nummer | Voorspelde eindpunten |
| `entry` | object | Volledige invoergegevens uit de feed |

### `teams` items (geordend op teamsleutel) {/* #teams-entries-keyed-by-team-key */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| TeamKey | string | Team-ID |
| TeamName | string | Teamweergavenaam |
| CurrentPosition | nummer | Huidige kampioenschapspositie |
| PredictedPosition | nummer | Voorspelde eindpositie |
| CurrentPoints | nummer | Huidig puntentotaal |
| PredictedPoints | nummer | Voorspelde eindpunten |

## Voorbeelden {/* #examples */}

<details>
<summary>Voorbeeld van JSON-structuur</summary>

```json
{
  "predicted_team_p1": {
    "team_key": "red_bull",
    "team_name": "Red Bull Racing",
    "points": 850,
    "entry": {
      "TeamKey": "red_bull",
      "TeamName": "Red Bull Racing",
      "CurrentPosition": 1,
      "PredictedPosition": 1,
      "CurrentPoints": 650,
      "PredictedPoints": 850
    }
  },
  "teams": {
    "red_bull": {
      "TeamKey": "red_bull",
      "TeamName": "Red Bull Racing",
      "CurrentPosition": 1,
      "PredictedPosition": 1,
      "CurrentPoints": 650,
      "PredictedPoints": 850
    },
    "ferrari": {
      "TeamKey": "ferrari",
      "TeamName": "Ferrari",
      "CurrentPosition": 2,
      "PredictedPosition": 2,
      "CurrentPoints": 520,
      "PredictedPoints": 700
    },
    "mclaren": {
      "TeamKey": "mclaren",
      "TeamName": "McLaren",
      "CurrentPosition": 3,
      "PredictedPosition": 3,
      "CurrentPoints": 480,
      "PredictedPoints": 650
    }
  },
  "last_update": "2025-06-15T14:32:45Z"
}
```

</details>

<details>
<summary>Voorbeelden van Jinja2-sjablonen</summary>

**Voorspelde constructeurkampioen ophalen:**
```jinja2
{% set p1 = state_attr('sensor.f1_championship_prediction_teams', 'predicted_team_p1') or {} %}
{% if p1 %}
  Predicted constructors champion: {{ p1.team_name }}
{% endif %}
```

**Vergelijk twee teams:**
```jinja2
{% set teams = state_attr('sensor.f1_championship_prediction_teams', 'teams') or {} %}
{% set rb = teams.get('red_bull') %}
{% set ferrari = teams.get('ferrari') %}
{% if rb and ferrari %}
  Gap: {{ rb.PredictedPoints - ferrari.PredictedPoints }} points
{% endif %}
```

**Teams opsommen op voorspelde eindpositie:**
```jinja2
{% set teams = state_attr('sensor.f1_championship_prediction_teams', 'teams') or {} %}
{% for key, t in teams.items() | sort(attribute='1.PredictedPosition') %}
  P{{ t.PredictedPosition }}: {{ t.TeamName }} ({{ t.PredictedPoints }} pts)
{% endfor %}
```

**Toon teams waarvan wordt voorspeld dat ze van positie veranderen:**
```jinja2
{% set teams = state_attr('sensor.f1_championship_prediction_teams', 'teams') or {} %}
{% for key, t in teams.items() if t.PredictedPosition != t.CurrentPosition %}
  {{ t.TeamName }}: P{{ t.CurrentPosition }} -> P{{ t.PredictedPosition }}
{% endfor %}
```

</details>

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="championship-prediction-teams" />
