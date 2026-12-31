---
id: championship-prediction-drivers
title: "Mästerskapsprognos (förare)"
description: "Se hur förarställningen kan förändras om den aktuella ordningen består."
keywords: ["sensor.f1_championship_prediction_drivers"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Se hur förarställningen kan förändras om den aktuella ordningen består.

<EntityMeta id="championship-prediction-drivers" />

<span id="state-and-attributes"></span>

:::info[Replay Mode eller livetidtagning med F1TV Auth]
Denna entitet förblir registrerad i Home Assistant. Den uppdateras i [Replay Mode](/features/replay-mode) och kan uppdateras under livesessioner när [F1TV Auth](/features/f1tv-auth) har en giltig token och prognosdata finns i realtid.

Prognoser visas bara för ett identifierat lopp eller sprintlopp. Träning, kval, Sprint Qualifying, Sprint Shootout och tester publicerar inga prognoser. Om sessionsmetadata saknas förblir värdet okänt tills både sessionen och en ny prognos har tagits emot. Äldre prognoser återanvänds inte efter sessionsbyte eller återanslutning.
:::

Förväntad vinnare i förarmästerskapet och poängtabell.

## Tillstånd {/* #state */}

- TLA för föraren som förväntas bli etta, eller `unknown` när den inte är tillgänglig.

**Exempel**
```text
VER
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `predicted_driver_p1` | objekt | Föraren som för närvarande förväntas leda mästerskapet |
| `drivers` | objekt | Mappning av alla förare med startnummer som nyckel |
| `last_update` | sträng | ISO-8601-tidsstämpel för den senaste prognosuppdateringen |
| `session_key` | sträng eller null | Sessionsidentitet från tidtagningsmetadata |
| `session_type` | sträng eller null | `race`, `sprint`, `other` eller null när okänt |
| `prediction_status` | sträng | `waiting_for_session`, `waiting_for_prediction`, `not_applicable` eller `ready`; separat från autentisering och källans tillgänglighet |

### Objektet `predicted_driver_p1` {/* #predicted_driver_p1-object */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `racing_number` | sträng | Bilnummer |
| `tla` | sträng | Förkortning med tre bokstäver |
| `points` | tal | Förväntad slutlig poängsumma |
| `entry` | objekt | Fullständig post från flödet |

### Poster i `drivers` (med startnummer som nyckel) {/* #drivers-entries-keyed-by-racing-number */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| RacingNumber | sträng | Bilnummer |
| CurrentPosition | tal | Aktuell mästerskapsposition |
| PredictedPosition | tal | Förväntad slutposition |
| CurrentPoints | tal | Aktuell totalpoäng |
| PredictedPoints | tal | Förväntad slutlig poängsumma |

## Exempel {/* #examples */}

<details>
<summary>Exempel på JSON-struktur</summary>

```json
{
  "predicted_driver_p1": {
    "racing_number": "1",
    "tla": "VER",
    "points": 450,
    "entry": {
      "RacingNumber": "1",
      "CurrentPosition": 1,
      "PredictedPosition": 1,
      "CurrentPoints": 350,
      "PredictedPoints": 450
    }
  },
  "drivers": {
    "1": {
      "RacingNumber": "1",
      "CurrentPosition": 1,
      "PredictedPosition": 1,
      "CurrentPoints": 350,
      "PredictedPoints": 450
    },
    "44": {
      "RacingNumber": "44",
      "CurrentPosition": 2,
      "PredictedPosition": 2,
      "CurrentPoints": 280,
      "PredictedPoints": 380
    },
    "4": {
      "RacingNumber": "4",
      "CurrentPosition": 3,
      "PredictedPosition": 3,
      "CurrentPoints": 260,
      "PredictedPoints": 350
    }
  },
  "last_update": "2025-06-15T14:32:45Z"
}
```

</details>

<details>
<summary>Exempel på Jinja2-mallar</summary>

**Hämta förväntad mästare:**
```jinja2
{% set p1 = state_attr('sensor.f1_championship_prediction_drivers', 'predicted_driver_p1') or {} %}
{% if p1 %}
  Predicted champion: {{ p1.tla }} with {{ p1.points }} points
{% endif %}
```

**Visa förväntad poängökning för en förare:**
```jinja2
{% set drivers = state_attr('sensor.f1_championship_prediction_drivers', 'drivers') or {} %}
{% set ver = drivers.get('1') %}
{% if ver %}
  {% set gain = ver.PredictedPoints - ver.CurrentPoints %}
  VER: {{ ver.CurrentPoints }} -> {{ ver.PredictedPoints }} (+{{ gain }})
{% endif %}
```

**Lista förare som förväntas vinna positioner:**
```jinja2
{% set drivers = state_attr('sensor.f1_championship_prediction_drivers', 'drivers') or {} %}
{% for num, d in drivers.items() if d.PredictedPosition < d.CurrentPosition %}
  #{{ num }}: P{{ d.CurrentPosition }} -> P{{ d.PredictedPosition }}
{% endfor %}
```

**Beräkna förväntat avstånd till ledaren:**
```jinja2
{% set p1 = state_attr('sensor.f1_championship_prediction_drivers', 'predicted_driver_p1') or {} %}
{% set drivers = state_attr('sensor.f1_championship_prediction_drivers', 'drivers') or {} %}
{% set ham = drivers.get('44') %}
{% if p1 and ham %}
  Gap to leader: {{ p1.points - ham.PredictedPoints }} points
{% endif %}
```

</details>

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="championship-prediction-drivers" />
