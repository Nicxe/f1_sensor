---
id: driver-positions
title: "Förarpositioner"
description: "Jämför positioner, avstånd, varvtider och sektortider i hela fältet."
keywords: ["sensor.f1_driver_positions", "leaderboard lap times live timing"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Jämför positioner, avstånd, varvtider och sektortider i hela fältet.

<EntityMeta id="driver-positions" />

<span id="state-and-attributes"></span>

## Tillstånd {/* #state */}

- Heltal: aktuellt varvnummer (ledarens varv), eller `unknown` när det inte är tillgängligt.

**Exempel**
```text
45
```

## Attribut {/* #attributes */}

Läs `drivers` för enskilda positioner. Entitetens tillstånd är ledarens varvnummer.

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `drivers` | lista | Lista över förare, sorterad efter position när tillgänglig |
| `total_laps` | tal | Total loppdistans i varv när känd |
| `fastest_lap` | objekt | Detaljer för snabbaste varvet under lopp och sprint; `null` i andra sessionstyper |
| `current_qualifying_part` | tal | Aktivt kvalsegment (1, 2 eller 3); `null` utanför kvalsessioner |

### Poster i `drivers` {/* #drivers-entries */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `racing_number` | sträng | Bilnummer |
| `tla` | sträng | Förkortning med tre bokstäver (förarkod) |
| `name` | sträng | Förarens fullständiga namn |
| `team` | sträng | Stallnamn |
| `team_color` | sträng | Stallfärg som hexkod (t.ex. "#3671C6") |
| `team_color_rgb` | lista | Stallfärg som RGB-värden (t.ex. `[54, 113, 198]`) |

### Positioner och varvhistorik {/* #positions-and-lap-history */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `grid_position` | sträng | Startposition |
| `current_position` | sträng | Aktuell position i sessionen |
| `laps` | objekt | Mappning av varvnummer till varvtider (t.ex. `{"1": "1:32.456", "2": "1:31.789"}`) |
| `completed_laps` | tal | Antal varv som denna förare har slutfört |
| `best_lap_time` | sträng | Förarens personbästa varvtid; `null` när okänd eller borttagen av tidtagningskällan |
| `best_lap_time_secs` | tal | Personbästa varvtid i sekunder; `null` när ingen giltig bästa tid finns |
| `best_lap_time_source` | sträng | `official` när livetidtagningen tillhandahåller den, `observed` när den härleds från mottagna varv eller `null` när otillgänglig |
| `best_lap_lap` | tal | Varvnummer för personbästa; `null` när källan inte anger det |
| `best_lap_gap` | tal | Avstånd i sekunder till träningens snabbaste bästa varv, från livetidtagningen; `null` utanför träning eller när inget giltigt avstånd finns från källan |

### Ban- och depåstatus {/* #track-and-pit-status */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `status` | sträng | Förarstatus: `on_track`, `pit_in`, `pit_out` eller `out` |
| `gap_to_leader` | sträng | Avstånd till sessionsledaren från offentlig livetidtagning när tillgängligt |
| `interval_to_position_ahead` | sträng | Tidsavstånd till bilen direkt framför från offentlig livetidtagning när tillgängligt |
| `in_pit` | booleskt värde | Om föraren för närvarande är i depågatan |
| `pit_out` | booleskt värde | Om föraren just lämnat depån |
| `retired` | booleskt värde | Om föraren har brutit sessionen |
| `stopped` | booleskt värde | Om föraren har stannat på banan |

### Sessionens snabbaste varv {/* #session-fastest-lap */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `fastest_lap` | booleskt värde | Sant om föraren för närvarande har sessionens snabbaste varv (endast lopp/sprint) |
| `fastest_lap_time` | sträng | Sessionens snabbaste varvtid för nuvarande innehavare; `null` för andra förare och utanför lopp/sprint |
| `fastest_lap_time_secs` | tal | Sessionens snabbaste varvtid i sekunder för nuvarande innehavare; annars `null` |
| `fastest_lap_lap` | tal | Varvnummer för sessionens snabbaste varv för nuvarande innehavare; annars `null` |

### Aktuella sektorer {/* #current-sectors */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `sector_1` | tal | Aktuell tid för sektor 1 i sekunder; `null` medan sektorn ännu inte slutförts detta varv |
| `sector_2` | tal | Aktuell tid för sektor 2 i sekunder; `null` medan den ännu inte slutförts |
| `sector_3` | tal | Aktuell tid för sektor 3 i sekunder; `null` medan den ännu inte slutförts |
| `sector_1_lap` | tal | Varvnummer för aktuellt värde för sektor 1 |
| `sector_2_lap` | tal | Varvnummer för aktuellt värde för sektor 2 |
| `sector_3_lap` | tal | Varvnummer för aktuellt värde för sektor 3 |
| `sector_1_source` | sträng | Källa för aktuellt värde för sektor 1 |
| `sector_2_source` | sträng | Källa för aktuellt värde för sektor 2 |
| `sector_3_source` | sträng | Källa för aktuellt värde för sektor 3 |
| `sector_1_overall_fastest` | booleskt värde | Sant om aktuell tid för sektor 1 är snabbast av alla förare denna session |
| `sector_1_personal_fastest` | booleskt värde | Sant om aktuell tid för sektor 1 är förarens personbästa |
| `sector_2_overall_fastest` | booleskt värde | Sant om aktuell tid för sektor 2 är snabbast totalt |
| `sector_2_personal_fastest` | booleskt värde | Sant om aktuell tid för sektor 2 är förarens personbästa |
| `sector_3_overall_fastest` | booleskt värde | Sant om aktuell tid för sektor 3 är snabbast totalt |
| `sector_3_personal_fastest` | booleskt värde | Sant om aktuell tid för sektor 3 är förarens personbästa |

### Personbästa sektorer {/* #personal-best-sectors */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `best_sector_1` | tal | Förarens personbästa tid för sektor 1 denna session (eller detta segment under kval) |
| `best_sector_2` | tal | Förarens personbästa tid för sektor 2 denna session (eller detta segment under kval) |
| `best_sector_3` | tal | Förarens personbästa tid för sektor 3 denna session (eller detta segment under kval) |
| `best_sector_1_lap` | tal | Varvnummer för förarens personbästa i sektor 1 |
| `best_sector_2_lap` | tal | Varvnummer för förarens personbästa i sektor 2 |
| `best_sector_3_lap` | tal | Varvnummer för förarens personbästa i sektor 3 |
| `best_sector_1_session_part` | sträng | Kvalsegment/sessionsdel för bästa värdet i sektor 1 |
| `best_sector_2_session_part` | sträng | Kvalsegment/sessionsdel för bästa värdet i sektor 2 |
| `best_sector_3_session_part` | sträng | Kvalsegment/sessionsdel för bästa värdet i sektor 3 |

### Sammanhang för sektoruppföljning {/* #sector-tracking-context */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `sector_state` | sträng | Aktuellt sektoruppföljningstillstånd för föraren |
| `sector_current_lap` | tal | Varv som för närvarande följs för sektortidtagning |
| `last_completed_sector` | tal | Senast slutförda sektornummer |
| `sectors` | objekt | Strukturerade sektordetaljer med sektorobjekten `current` och `personal_best` |

### Kvalresultat {/* #qualifying-results */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `q1_time` | sträng | Bästa varvtid i Q1; `null` om ingen tid sattes eller utanför kval |
| `q1_knocked_out` | booleskt värde | Sant om föraren inte gick vidare från Q1; `null` utanför kval |
| `q1_position` | tal | Slutplacering i Q1 utifrån bästa varvtid; `null` om ingen tid sattes |
| `q2_time` | sträng | Bästa varvtid i Q2; `null` om föraren inte deltog eller ingen tid sattes |
| `q2_knocked_out` | booleskt värde | Sant om föraren inte gick vidare från Q2; `null` utanför kval |
| `q2_position` | tal | Slutplacering i Q2; `null` om ingen tid sattes |
| `q3_time` | sträng | Bästa varvtid i Q3; `null` om föraren inte deltog |
| `q3_knocked_out` | booleskt värde | Alltid `false` (Q3 är sista segmentet); `null` utanför kval |
| `q3_position` | tal | Slutplacering i Q3; `null` om ingen tid sattes |

### Personbästa och sessionens snabbaste varv {/* #personal-best-and-session-fastest-lap */}

Använd `best_lap_time` för varje förares **BEST**-tid under träning, kval, lopp och sprint. Den följer tidtagningskällans personbästa även när tidigare varv saknas i `laps`, till exempel efter sen anslutning till en session. Innan källan ger ett personbästa använder integrationen det bästa varv den har observerat, när det finns.

Källkorrigeringar ersätter personbästa även när den korrigerade tiden är långsammare. Om källan tar bort värdet blir personbästafälten `null` tills ett giltigt värde kommer; ett äldre observerat varv återställs inte. `best_lap_lap` kan också vara `null` när en tid finns men dess varvnummer är okänt. De separata `fastest_lap`-fälten fortsätter identifiera den snabbaste föraren totalt under lopp och sprint.

## Exempel {/* #examples */}

<details>
<summary>Exempel på JSON-struktur — lopp</summary>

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
<summary>Exempel på JSON-struktur — kval</summary>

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
<summary>Exempel på Jinja2-mallar</summary>

**Hämta loppledaren:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_positions', 'drivers') or [] %}
{% if drivers %}
  {% set leader = drivers | selectattr('current_position', 'eq', '1') | first | default(none) %}
  {% if leader %}
    Leader: {{ leader.tla }} ({{ leader.name }})
  {% endif %}
{% endif %}
```

**Hämta en viss förare via nummer:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_positions', 'drivers') or [] %}
{% set driver = drivers | selectattr('racing_number', 'eq', '44') | first | default(none) %}
{% if driver %}
  {{ driver.name }} is in P{{ driver.current_position }}
{% endif %}
```

**Hämta förarens senaste varvtid:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_positions', 'drivers') or [] %}
{% set driver = drivers | selectattr('racing_number', 'eq', '1') | first | default(none) %}
{% if driver and driver.laps %}
  {% set last_lap = driver.completed_laps | string %}
  Last lap: {{ driver.laps.get(last_lap, 'N/A') }}
{% endif %}
```

**Lista alla förare i depågatan:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_positions', 'drivers') or [] %}
{% for d in drivers if d.status == 'pit_in' %}
  {{ d.tla }} is in the pits
{% endfor %}
```

**Visa loppets förlopp:**
```jinja2
{% set current = states('sensor.f1_driver_positions') %}
{% set total = state_attr('sensor.f1_driver_positions', 'total_laps') or [] %}
{% if current not in ['unknown', 'unavailable'] and total is not none %}
  Lap {{ current }} of {{ total }}
{% endif %}
```

**Hämta positionsförändringar från startgriden:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_positions', 'drivers') or [] %}
{% for d in drivers %}
  {% set change = d.grid_position | int - d.current_position | int %}
  {{ d.tla }}: {% if change > 0 %}+{% endif %}{{ change }}
{% endfor %}
```

**Hämta Q3-resultat sorterade efter position:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_positions', 'drivers') or [] %}
{% set q3 = drivers | selectattr('q3_time', 'ne', None) | sort(attribute='q3_position') %}
{% for d in q3 %}
  P{{ d.q3_position }}: {{ d.tla }} — {{ d.q3_time }}
{% endfor %}
```

**Lista förare utslagna i Q1:**
```jinja2
{% set drivers = state_attr('sensor.f1_driver_positions', 'drivers') or [] %}
{% for d in drivers if d.q1_knocked_out %}
  {{ d.tla }} eliminated in Q1 ({{ d.q1_time or 'no time' }})
{% endfor %}
```

**Visa aktivt kvalsegment:**
```jinja2
{% set part = state_attr('sensor.f1_driver_positions', 'current_qualifying_part') or [] %}
{% if part %}
  Q{{ part }} in progress
{% endif %}
```

</details>
:::info
Detaljer om snabbaste varvet exponeras bara under lopp och sprint. Under träning och kval är `fastest_lap` lika med `null` och varje förare har `fastest_lap: false`.
:::
:::info
Sektortider (`sector_1`, `sector_2`, `sector_3`) uppdateras i realtid när förare slutför varje sektor under ett varv. Tillhörande fält `sector_*_lap` och `sector_*_source` identifierar vilket varv och vilken tidtagningskälla som gav värdet. Objektet `sectors` exponerar samma data i strukturerad form med `current.sector_1`, `current.sector_2`, `current.sector_3` och motsvarande `personal_best`-sektorobjekt.
:::
:::info
Avståndsdata (`gap_to_leader` och `interval_to_position_ahead`) kommer från offentlig livetidtagning när tillgängliga. Fälten kan vara `null` eller tomma utanför pågående lopp/sprint, vid sessionens början eller när sändningsflödet inte visar tidsavstånd.
:::
:::info
Kvalsegmentsdata (`q1_time`, `q2_time`, `q3_time` och tillhörande `_knocked_out`- och `_position`-fält) fylls bara under kval- och sprint shootout-sessioner. I alla andra sessionstyper är fälten `null`. Förarrader inkluderar deltagare även när de inte har satt någon kvaltid; använd mottagen förarlista i stället för att anta en fast storlek på startfältet. `q1_knocked_out: true` betyder att föraren inte gick vidare till Q2, och `q2_knocked_out: true` betyder att föraren inte nådde Q3.
:::

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="driver-positions" />
