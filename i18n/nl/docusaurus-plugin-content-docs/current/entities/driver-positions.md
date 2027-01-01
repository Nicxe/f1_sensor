---
id: driver-positions
title: "Posities van coureurs"
description: "Vergelijk posities, achterstanden, rondetijden en sector tijden over het hele veld."
keywords: ["sensor.f1_driver_positions", "leaderboard lap times live timing"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Vergelijk posities, achterstanden, rondetijden en sector tijden over het hele veld.

<EntityMeta id="driver-positions" />

<span id="state-and-attributes"></span>

## Status {/* #state */}

- Integer: huidig rondennummer (ronde van de leider), of `unknown` wanneer niet beschikbaar.

**Voorbeeld**
```text
45
```

## Attributen {/* #attributes */}

Lees voor individuele posities `drivers`. De status van de entiteit is het rondennummer van de leider.

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `drivers` | lijst | Lijst met coureurs, gesorteerd op positie indien beschikbaar |
| `total_laps` | nummer | Totale raceafstand in ronden, indien bekend |
| `fastest_lap` | object | Snelste rondegegevens tijdens races en sprints; `null` in andere sessietypen |
| `current_qualifying_part` | nummer | Actief kwalificatieonderdeel (1, 2 of 3); `null` buiten kwalificatiesessies |

### `drivers` items {/* #drivers-entries */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `racing_number` | string | Autonummer |
| `tla` | string | Drieletterige afkorting (coureurcode) |
| `name` | string | Volledige naam van de coureur |
| `team` | string | Teamnaam |
| `team_color` | string | Teamkleur als hexadecimale code (bijv. "#3671C6") |
| `team_color_rgb` | lijst | Teamkleur als RGB-waarden (bijv. `[54, 113, 198]`) |

### Posities en rondegeschiedenis {/* #positions-and-lap-history */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `grid_position` | string | Startgridpositie |
| `current_position` | string | Huidige positie in de sessie |
| `laps` | object | Kaart van rondenummers naar rondetijden (bijv. `{"1": "1:32.456", "2": "1:31.789"}`) |
| `completed_laps` | nummer | Aantal ronden voltooid door deze coureur |
| `best_lap_time` | string | Persoonlijke snelste rondetijd van de coureur; `null` wanneer onbekend of verwijderd door de tijdwaarnemingsbron |
| `best_lap_time_secs` | nummer | Persoonlijke snelste rondetijd in seconden; `null` wanneer geen geldige beste tijd beschikbaar is |
| `best_lap_time_source` | string | `official` wanneer aangeleverd door live timing, `observed` wanneer afgeleid van ontvangen ronden, of `null` wanneer niet beschikbaar |
| `best_lap_lap` | getal | Rondenummer voor de persoonlijke beste tijd; `null` wanneer de bron dit niet biedt |
| `best_lap_gap` | getal | Achterstand in seconden op de snelste beste ronde in de training, aangeleverd door live timing; `null` buiten de training of wanneer er geen geldige bronachterstand beschikbaar is |

### Baan- en pitstatus {/* #track-and-pit-status */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `status` | tekenreeks | Statuut van de coureur: `on_track`, `pit_in`, `pit_out`, of `out` |
| `gap_to_leader` | tekenreeks | Publieke live-timingachterstand op de sessieleider, indien beschikbaar |
| `interval_to_position_ahead` | tekenreeks | Publiek live-timinginterval tot de auto direct voor hem, indien beschikbaar |
| `in_pit` | boolean | Of de coureur zich momenteel in de pitstraat bevindt |
| `pit_out` | boolean | Of de coureur net uit de pits is gekomen |
| `retired` | boolean | Of de coureur de sessie heeft verlaten |
| `stopped` | boolean | Of de coureur op de baan stilstaat |

### Snelste ronde van de sessie {/* #session-fastest-lap */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `fastest_lap` | boolean | Waar als deze coureur momenteel de snelste ronde van de sessie heeft (alleen race/sprint) |
| `fastest_lap_time` | tekenreeks | Snelste rondetijd van de sessie voor de huidige houder; `null` voor andere coureurs en buiten races/sprints |
| `fastest_lap_time_secs` | getal | Snelste rondetijd van de sessie in seconden voor de huidige houder; anders `null` |
| `fastest_lap_lap` | getal | Rondenummer van de snelste ronde van de sessie voor de huidige houder; anders `null` |

### Huidige sectoren {/* #current-sectors */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `sector_1` | getal | Huidige sector 1-tijd in seconden; `null` zolang de sector deze ronde nog niet is voltooid |
| `sector_2` | nummer | Huidige sectortijd 2 in seconden; `null` zolang nog niet voltooid |
| `sector_3` | nummer | Huidige sectortijd 3 in seconden; `null` zolang nog niet voltooid |
| `sector_1_lap` | nummer | Rondenummer gekoppeld aan de huidige sectorwaarde 1 |
| `sector_2_lap` | nummer | Rondenummer gekoppeld aan de huidige sectorwaarde 2 |
| `sector_3_lap` | nummer | Rondenummer gekoppeld aan de huidige sectorwaarde 3 |
| `sector_1_source` | string | Bron gebruikt voor de huidige sectorwaarde 1 |
| `sector_2_source` | string | Bron gebruikt voor de huidige sectorwaarde 2 |
| `sector_3_source` | string | Bron gebruikt voor de huidige sectorwaarde 3 |
| `sector_1_overall_fastest` | boolean | Waar als de huidige sectortijd 1 de snelste is van elke coureur in deze sessie |
| `sector_1_personal_fastest` | boolean | Waar als de huidige sectortijd 1 de persoonlijke beste tijd van deze coureur is |
| `sector_2_overall_fastest` | boolean | Waar als de huidige sectortijd 2 de snelste overall is |
| `sector_2_personal_fastest` | boolean | Waar als de huidige sectortijd 2 de persoonlijke beste tijd van deze coureur is |
| `sector_3_overall_fastest` | boolean | Waar als de huidige sectortijd 3 de snelste overall is |
| `sector_3_personal_fastest` | boolean | Waar als de huidige sectortijd 3 de persoonlijke beste tijd van deze coureur is |

### Persoonlijke beste sectoren {/* #personal-best-sectors */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `best_sector_1` | nummer | Persoonlijke beste sectortijd 1 van de coureur in deze sessie (of segment, in kwalificatie) |
| `best_sector_2` | nummer | Persoonlijke beste sectortijd 2 van de coureur in deze sessie (of segment, in kwalificatie) |
| `best_sector_3` | nummer | Persoonlijke beste sectortijd 3 van de coureur in deze sessie (of segment, in kwalificatie) |
| `best_sector_1_lap` | nummer | Rondenummer voor de persoonlijke beste sectortijd 1 van de coureur |
| `best_sector_2_lap` | nummer | Rondenummer voor de persoonlijke beste sector 2 van de coureur |
| `best_sector_3_lap` | nummer | Rondenummer voor de persoonlijke beste sector 3 van de coureur |
| `best_sector_1_session_part` | string | Kwalificatiesegment/-sessiedeel voor de beste sector 1-waarde |
| `best_sector_2_session_part` | string | Kwalificatiesegment/-sessiedeel voor de beste sector 2-waarde |
| `best_sector_3_session_part` | string | Kwalificatiesegment/-sessiedeel voor de beste sector 3-waarde |

### Context voor sectorregistratie {/* #sector-tracking-context */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `sector_state` | string | Huidige status van sectorregistratie voor de coureur |
| `sector_current_lap` | nummer | Ronde die momenteel wordt gevolgd voor sector-timing |
| `last_completed_sector` | nummer | Laatste voltooide sectornummer |
| `sectors` | object | Gestructureerde sectordetails met `current`- en `personal_best`-sectorobjecten |

### Kwalificatieresultaten {/* #qualifying-results */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `q1_time` | string | Beste rondetijd gezet in Q1; `null` als er geen tijd is gezet of buiten de kwalificatie |
| `q1_knocked_out` | boolean | Waar als de coureur niet voorbij Q1 is gekomen; `null` buiten de kwalificatie |
| `q1_position` | nummer | Eindklassering in Q1 op basis van de beste rondetijd; `null` als er geen tijd is gezet |
| `q2_time` | string | Beste rondetijd gezet in Q2; `null` als niet deelgenomen of er geen tijd is gezet |
| `q2_knocked_out` | boolean | Waar als de coureur niet voorbij Q2 is gekomen; `null` buiten de kwalificatie |
| `q2_position` | nummer | Eindklassering in Q2; `null` als er geen tijd is gezet |
| `q3_time` | string | Beste rondetijd gezet in Q3; `null` als niet deelgenomen |
| `q3_knocked_out` | boolean | Altijd `false` (Q3 is het laatste segment); `null` buiten de kwalificatie |
| `q3_position` | number | Eindpositie in Q3; `null` als er geen tijd is neergezet |

### Persoonlijk record en snelste ronde van de sessie {/* #personal-best-and-session-fastest-lap */}

Gebruik `best_lap_time` voor ieders **BEST**-tijd in trainingen, kwalificaties, races en sprints. Deze volgt het persoonlijk record van de timingbron, zelfs wanneer eerdere ronden ontbreken uit `laps`, bijvoorbeeld na laat aansluiten bij een sessie. Voordat de bron een persoonlijk recordwaarde aanlevert, gebruikt de integratie de beste ronde die is waargenomen, indien beschikbaar.

Broncorrecties vervangen het persoonlijk record, zelfs wanneer de gecorrigeerde tijd langzamer is. Als de bron de waarde verwijdert, worden de velden voor persoonlijk record `null` totdat er een geldige waarde binnenkomt; een oudere waargenomen ronde wordt niet hersteld. `best_lap_lap` kan ook `null` zijn wanneer er een tijd beschikbaar is maar het rondenummer onbekend is. De afzonderlijke `fastest_lap`-velden blijven de snelste rijder in het algemeen tijdens races en sprints identificeren.

## Voorbeelden {/* #examples */}

<details>
<summary>JSON-structuurvoorbeeld — Race</summary>

```json
{
  "drivers": [
    {
      "racing_number": "1",
      "tla": "VER",
      "name": "Max Verstappen",
      "team": "Red Bull Racing",
      "team_color": "#3671C6",
      "team_color_rgb": [54, 113, 198],
      "grid_position": "1",
      "current_position": "1",
      "laps": {
        "1": "1:32.456",
        "2": "1:31.789",
        "3": "1:31.234"
      },
      "completed_laps": 45,
      "best_lap_time": "1:29.123",
      "best_lap_time_secs": 89.123,
      "best_lap_lap": 42,
      "status": "on_track",
      "in_pit": false,
      "pit_out": false,
      "retired": false,
      "stopped": false,
      "fastest_lap": true,
      "fastest_lap_time": "1:29.123",
      "fastest_lap_time_secs": 89.123,
      "fastest_lap_lap": 42,
      "sector_1": 28.123,
      "sector_2": null,
      "sector_3": null,
      "sector_1_overall_fastest": true,
      "sector_1_personal_fastest": true,
      "sector_2_overall_fastest": null,
      "sector_2_personal_fastest": null,
      "sector_3_overall_fastest": null,
      "sector_3_personal_fastest": null,
      "best_sector_1": 27.891,
      "best_sector_2": 31.456,
      "best_sector_3": 29.776,
      "q1_time": null,
      "q1_knocked_out": null,
      "q1_position": null,
      "q2_time": null,
      "q2_knocked_out": null,
      "q2_position": null,
      "q3_time": null,
      "q3_knocked_out": null,
      "q3_position": null
    }
  ],
  "total_laps": 70,
  "fastest_lap": {
    "racing_number": "1",
    "tla": "VER",
    "name": "Max Verstappen",
    "team": "Red Bull Racing",
    "team_color": "#3671C6",
    "team_color_rgb": [54, 113, 198],
    "lap": 42,
    "time": "1:29.123",
    "time_secs": 89.123
  },
  "current_qualifying_part": null
}
```

</details>

<details>
<summary>JSON-structuurvoorbeeld — Kwalificatie</summary>

```json
{
  "drivers": [
    {
      "racing_number": "1",
      "tla": "VER",
      "name": "Max Verstappen",
      "team": "Red Bull Racing",
      "team_color": "#3671C6",
      "team_color_rgb": [54, 113, 198],
      "grid_position": "1",
      "current_position": "1",
      "laps": {},
      "completed_laps": 6,
      "best_lap_time": "1:21.987",
      "best_lap_time_secs": 81.987,
      "best_lap_lap": null,
      "status": "on_track",
      "in_pit": false,
      "pit_out": false,
      "retired": false,
      "stopped": false,
      "fastest_lap": false,
      "fastest_lap_time": null,
      "fastest_lap_time_secs": null,
      "fastest_lap_lap": null,
      "sector_1": 16.911,
      "sector_2": null,
      "sector_3": null,
      "sector_1_overall_fastest": true,
      "sector_1_personal_fastest": true,
      "sector_2_overall_fastest": null,
      "sector_2_personal_fastest": null,
      "sector_3_overall_fastest": null,
      "sector_3_personal_fastest": null,
      "best_sector_1": 16.802,
      "best_sector_2": 44.213,
      "best_sector_3": 22.087,
      "q1_time": "1:23.100",
      "q1_knocked_out": false,
      "q1_position": 3,
      "q2_time": "1:22.500",
      "q2_knocked_out": false,
      "q2_position": 2,
      "q3_time": "1:21.987",
      "q3_knocked_out": false,
      "q3_position": 1
    },
    {
      "racing_number": "10",
      "tla": "GAS",
      "name": "Pierre Gasly",
      "team": "Alpine",
      "team_color": "#FF87BC",
      "grid_position": "16",
      "current_position": "16",
      "laps": {},
      "completed_laps": 4,
      "best_lap_time": "1:24.892",
      "best_lap_time_secs": 84.892,
      "best_lap_lap": null,
      "status": "on_track",
      "in_pit": false,
      "pit_out": false,
      "retired": false,
      "stopped": false,
      "fastest_lap": false,
      "fastest_lap_time": null,
      "fastest_lap_time_secs": null,
      "fastest_lap_lap": null,
      "sector_1": null,
      "sector_2": null,
      "sector_3": null,
      "sector_1_overall_fastest": null,
      "sector_1_personal_fastest": null,
      "sector_2_overall_fastest": null,
      "sector_2_personal_fastest": null,
      "sector_3_overall_fastest": null,
      "sector_3_personal_fastest": null,
      "best_sector_1": null,
      "best_sector_2": null,
      "best_sector_3": null,
      "q1_time": "1:24.892",
      "q1_knocked_out": true,
      "q1_position": 16,
      "q2_time": null,
      "q2_knocked_out": false,
      "q2_position": null,
      "q3_time": null,
      "q3_knocked_out": false,
      "q3_position": null
    }
  ],
  "total_laps": null,
  "fastest_lap": null,
  "current_qualifying_part": 3
}
```

</details>

<details>
<summary>Jinja2-sjabloonvoorbeelden</summary>

**Haal de raceleider op:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_positions', 'drivers') or [] %}
{% if drivers %}
  {% set leader = drivers | selectattr('current_position', 'eq', '1') | first | default(none) %}
  {% if leader %}
    Leader: {{ leader.tla }} ({{ leader.name }})
  {% endif %}
{% endif %}
```

**Haal een specifieke coureur op via nummer:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_positions', 'drivers') or [] %}
{% set driver = drivers | selectattr('racing_number', 'eq', '44') | first | default(none) %}
{% if driver %}
  {{ driver.name }} is in P{{ driver.current_position }}
{% endif %}
```

**Haal de laatste rondetijd van de coureur op:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_positions', 'drivers') or [] %}
{% set driver = drivers | selectattr('racing_number', 'eq', '1') | first | default(none) %}
{% if driver and driver.laps %}
  {% set last_lap = driver.completed_laps | string %}
  Last lap: {{ driver.laps.get(last_lap, 'N/A') }}
{% endif %}
```

**Toon alle coureurs in de pitstraat:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_positions', 'drivers') or [] %}
{% for d in drivers if d.status == 'pit_in' %}
  {{ d.tla }} is in the pits
{% endfor %}
```

**Toon de voortgang van de race:**
```jinja2
{% set current = states('sensor.f1_driver_positions') %}
{% set total = state_attr('sensor.f1_driver_positions', 'total_laps') or [] %}
{% if current not in ['unknown', 'unavailable'] and total is not none %}
  Lap {{ current }} of {{ total }}
{% endif %}
```

**Toon positiewijzigingen vanaf de grid:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_positions', 'drivers') or [] %}
{% for d in drivers %}
  {% set change = d.grid_position | int - d.current_position | int %}
  {{ d.tla }}: {% if change > 0 %}+{% endif %}{{ change }}
{% endfor %}
```

**Haal de Q3-kwalificatieresultaten op, gesorteerd op positie:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_positions', 'drivers') or [] %}
{% set q3 = drivers | selectattr('q3_time', 'ne', None) | sort(attribute='q3_position') %}
{% for d in q3 %}
  P{{ d.q3_position }}: {{ d.tla }} — {{ d.q3_time }}
{% endfor %}
```

**Toon de coureurs die in Q1 zijn uitgeschakeld:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_positions', 'drivers') or [] %}
{% for d in drivers if d.q1_knocked_out %}
  {{ d.tla }} eliminated in Q1 ({{ d.q1_time or 'no time' }})
{% endfor %}
```

**Toon het actieve kwalificatiesegment:**
```jinja2
{% set part = state_attr('sensor.f1_driver_positions', 'current_qualifying_part') or [] %}
{% if part %}
  Q{{ part }} in progress
{% endif %}
```

</details>
:::info
Gegevens over de snelste ronde worden alleen beschikbaar gesteld tijdens races en sprints. In trainingen en kwalificaties is `fastest_lap` `null` en heeft elke coureur `fastest_lap: false`.
:::
:::info
Sectortijden (`sector_1`, `sector_2`, `sector_3`) worden live bijgewerkt terwijl coureurs elke sector tijdens een ronde voltooien. De bijbehorende `sector_*_lap`- en `sector_*_source`-velden geven aan welke ronde en timingbron de waarde hebben geproduceerd. Het `sectors`-object toont dezelfde gegevens in een gestructureerde vorm met `current.sector_1`, `current.sector_2`, `current.sector_3` en overeenkomende `personal_best`-sectorobjecten.
:::
:::info
Gegevens over het verschil (`gap_to_leader` en `interval_to_position_ahead`) komen uit openbare live timing wanneer beschikbaar. Deze velden kunnen `null` of leeg zijn buiten race-/sprintritten, aan het begin van een sessie, of wanneer de uitzendfeed intervallen achterhoudt.
:::
:::info
Gegevens over kwalificatiesegmenten (`q1_time`, `q2_time`, `q3_time` en de bijbehorende `_knocked_out`- en `_position`-velden) worden alleen gevuld tijdens kwalificatie- en sprint shootout-sessies. In alle andere sessietypen zijn deze velden `null`. Coureur-rijen bevatten ook deelnemers wanneer zij geen kwalificatietijd hebben neergezet; gebruik de ontvangen coureurslijst in plaats van uit te gaan van een vaste gridgrootte. `q1_knocked_out: true` betekent dat de coureur niet doorging naar Q2, en `q2_knocked_out: true` betekent dat de coureur Q3 niet bereikte.
:::

## Gerelateerde referenties {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="driver-positions" />
