---
id: championship-prediction-drivers
title: "Kampioenschapsvoorspelling (coureurs)"
description: "Zie hoe de stand van de coureurs kan veranderen als de huidige rangorde behouden blijft."
keywords: ["sensor.f1_championship_prediction_drivers"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Zie hoe de stand van de coureurs kan veranderen als de huidige rangorde behouden blijft.

<EntityMeta id="championship-prediction-drivers" />

<span id="state-and-attributes"></span>

:::info[Replay Mode of live timing met F1TV-authenticatie]
Deze entiteit blijft geregistreerd in Home Assistant. Ze wordt bijgewerkt in [Replay Mode](/features/replay-mode) en kan worden bijgewerkt tijdens live sessies wanneer [F1TV Auth](/features/f1tv-auth) is gekoppeld aan een geldig token en voorspellingsgegevens beschikbaar zijn.

Voorspellingen worden alleen weergegeven voor een geïdentificeerde Race of Sprint. Training, kwalificatie, Sprint Qualifying, Sprint Shootout en tests publiceren geen voorspellingen. Als sessiemetadata ontbreken, blijft de waarde onbekend totdat zowel de sessie als een nieuwe voorspelling zijn ontvangen. Eerdere voorspellingen worden na een sessiewijziging of herverbinding niet opnieuw gebruikt.
:::

Voorspelde winnaar van het constructeurskampioenschap en puntenstand.

## Status {/* #state */}

- Voorspelde TLA van de coureur op P1, of `unknown` wanneer niet beschikbaar.

**Voorbeeld**
```text
VER
```

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `predicted_driver_p1` | object | De coureur die momenteel wordt voorspeld om het kampioenschap te leiden |
| `drivers` | object | Kaart van alle coureurs, gesorteerd op startnummer |
| `last_update` | string | ISO-8601-tijdstempel van de laatste voorspellingsupdate |
| `session_key` | string of null | Door timing-metadata opgegeven sessie-identiteit |
| `session_type` | string of null | `race`, `sprint`, `other`, of null wanneer onbekend |
| `prediction_status` | string | `waiting_for_session`, `waiting_for_prediction`, `not_applicable`, of `ready`; los van authenticatie en bronbeschikbaarheid |

### `predicted_driver_p1` object {/* #predicted_driver_p1-object */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `racing_number` | string | Autonummer |
| `tla` | string | Drieletterafkorting |
| `points` | number | Verwachte eindpunten |
| `entry` | object | Volledige invoergegevens uit de feed |

### `drivers` entries (gesorteerd op racenummer) {/* #drivers-entries-keyed-by-racing-number */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| RacingNumber | string | Autonummer |
| CurrentPosition | number | Huidige kampioenschapspositie |
| PredictedPosition | number | Verwachte eindpositie |
| CurrentPoints | number | Huidig puntentotaal |
| PredictedPoints | number | Verwachte eindpunten |

## Voorbeelden {/* #examples */}

<details>
<summary>JSON-structuurvoorbeeld</summary>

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
<summary>Voorbeelden van Jinja2-sjablonen</summary>

**Voorspelde kampioen ophalen:**
```jinja2
{% set p1 = state_attr('sensor.f1_championship_prediction_drivers', 'predicted_driver_p1') or {} %}
{% if p1 %}
  Predicted champion: {{ p1.tla }} with {{ p1.points }} points
{% endif %}
```

**Voorspelde puntentoename voor een coureur tonen:**
```jinja2
{% set drivers = state_attr('sensor.f1_championship_prediction_drivers', 'drivers') or {} %}
{% set ver = drivers.get('1') %}
{% if ver %}
  {% set gain = ver.PredictedPoints - ver.CurrentPoints %}
  VER: {{ ver.CurrentPoints }} -> {{ ver.PredictedPoints }} (+{{ gain }})
{% endif %}
```

**Coureurs weergeven waarvan wordt voorspeld dat ze posities winnen:**
```jinja2
{% set drivers = state_attr('sensor.f1_championship_prediction_drivers', 'drivers') or {} %}
{% for num, d in drivers.items() if d.PredictedPosition < d.CurrentPosition %}
  #{{ num }}: P{{ d.CurrentPosition }} -> P{{ d.PredictedPosition }}
{% endfor %}
```

**Voorspeld gat tot de leider berekenen:**
```jinja2
{% set p1 = state_attr('sensor.f1_championship_prediction_drivers', 'predicted_driver_p1') or {} %}
{% set drivers = state_attr('sensor.f1_championship_prediction_drivers', 'drivers') or {} %}
{% set ham = drivers.get('44') %}
{% if p1 and ham %}
  Gap to leader: {{ p1.points - ham.PredictedPoints }} points
{% endif %}
```

</details>

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="championship-prediction-drivers" />
