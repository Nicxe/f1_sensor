---
id: championship-prediction-teams
title: "Mästerskapsprognos (stall)"
description: "Jämför förväntade konstruktörspoäng med den publicerade ställningen under ett lopp."
keywords: ["sensor.f1_championship_prediction_teams"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Jämför förväntade konstruktörspoäng med den publicerade ställningen under ett lopp.

<EntityMeta id="championship-prediction-teams" />

<span id="state-and-attributes"></span>

:::info[Replay Mode eller livetidtagning med F1TV Auth]
Denna entitet förblir registrerad i Home Assistant. Den uppdateras i [Replay Mode](/features/replay-mode) och kan uppdateras under livesessioner när [F1TV Auth](/features/f1tv-auth) har en giltig token och prognosdata finns i realtid.

Prognoser visas bara för ett identifierat lopp eller sprintlopp. Träning, kval, Sprint Qualifying, Sprint Shootout och tester publicerar inga prognoser. Om sessionsmetadata saknas förblir värdet okänt tills både sessionen och en ny prognos har tagits emot. Äldre prognoser återanvänds inte efter sessionsbyte eller återanslutning.
:::

Förväntad vinnare i konstruktörsmästerskapet och poängtabell.

## Tillstånd {/* #state */}

- Namnet på stallet som förväntas bli etta, eller `unknown` när det inte är tillgängligt.

**Exempel**
```text
Red Bull Racing
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `predicted_team_p1` | objekt | Stallet som för närvarande förväntas leda konstruktörsmästerskapet |
| `teams` | objekt | Mappning av alla stall med stallnyckel som nyckel |
| `last_update` | sträng | ISO-8601-tidsstämpel för den senaste prognosuppdateringen |
| `session_key` | sträng eller null | Sessionsidentitet från tidtagningsmetadata |
| `session_type` | sträng eller null | `race`, `sprint`, `other` eller null när okänt |
| `prediction_status` | sträng | `waiting_for_session`, `waiting_for_prediction`, `not_applicable` eller `ready`; separat från autentisering och källans tillgänglighet |

### Objektet `predicted_team_p1` {/* #predicted_team_p1-object */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `team_key` | sträng | Stallidentifierare |
| `team_name` | sträng | Stallets visningsnamn |
| `points` | tal | Förväntad slutlig poängsumma |
| `entry` | objekt | Fullständig post från flödet |

### Poster i `teams` (med stallnyckel som nyckel) {/* #teams-entries-keyed-by-team-key */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| TeamKey | sträng | Stallidentifierare |
| TeamName | sträng | Stallets visningsnamn |
| CurrentPosition | tal | Aktuell mästerskapsposition |
| PredictedPosition | tal | Förväntad slutposition |
| CurrentPoints | tal | Aktuell totalpoäng |
| PredictedPoints | tal | Förväntad slutlig poängsumma |

## Exempel {/* #examples */}

<details>
<summary>Exempel på JSON-struktur</summary>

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
<summary>Exempel på Jinja2-mallar</summary>

**Hämta förväntad konstruktörsmästare:**
```jinja2
{% set p1 = state_attr('sensor.f1_championship_prediction_teams', 'predicted_team_p1') or {} %}
{% if p1 %}
  Predicted constructors champion: {{ p1.team_name }}
{% endif %}
```

**Jämför två stall:**
```jinja2
{% set teams = state_attr('sensor.f1_championship_prediction_teams', 'teams') or {} %}
{% set rb = teams.get('red_bull') %}
{% set ferrari = teams.get('ferrari') %}
{% if rb and ferrari %}
  Gap: {{ rb.PredictedPoints - ferrari.PredictedPoints }} points
{% endif %}
```

**Lista stall efter förväntad slutplacering:**
```jinja2
{% set teams = state_attr('sensor.f1_championship_prediction_teams', 'teams') or {} %}
{% for key, t in teams.items() | sort(attribute='1.PredictedPosition') %}
  P{{ t.PredictedPosition }}: {{ t.TeamName }} ({{ t.PredictedPoints }} pts)
{% endfor %}
```

**Visa stall som förväntas byta position:**
```jinja2
{% set teams = state_attr('sensor.f1_championship_prediction_teams', 'teams') or {} %}
{% for key, t in teams.items() if t.PredictedPosition != t.CurrentPosition %}
  {{ t.TeamName }}: P{{ t.CurrentPosition }} -> P{{ t.PredictedPosition }}
{% endfor %}
```

</details>

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="championship-prediction-teams" />
