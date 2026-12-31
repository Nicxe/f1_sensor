---
id: driver-standings
title: "Förarställning"
description: "Slå upp mästerskapsledaren och varje förares publicerade poäng och segrar."
keywords: ["sensor.f1_driver_standings"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Slå upp mästerskapsledaren och varje förares publicerade poäng och segrar.

<EntityMeta id="driver-standings" />

<span id="state-and-attributes"></span>

Ögonblicksbild av förarställningen från Jolpicas Ergast-kompatibla API.

## Tillstånd {/* #state */}

- Heltal: antalet förare i ställningslistan.

**Exempel**
```text
20
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `season` | sträng | Säsongens år |
| `round` | sträng | Omgång för ställningens ögonblicksbild |
| `driver_standings` | lista | Ergasts array "DriverStandings" |

### Poster i `driver_standings` {/* #driver_standings-entries */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `position` | sträng | Mästerskapsposition |
| `positionText` | sträng | Position som visningstext |
| `points` | sträng | Totalpoäng |
| `wins` | sträng | Antal segrar |
| Driver | objekt | Förarinformation |
| Constructors | lista | Lista över konstruktörer som föraren har tävlat för |

### Objektet `Driver` {/* #driver-object */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `driverId` | sträng | Föraridentifierare (t.ex. "max_verstappen") |
| `permanentNumber` | sträng | Permanent startnummer |
| `code` | sträng | Förarkod med tre bokstäver (TLA) |
| `url` | sträng | Wikipedia-URL |
| `givenName` | sträng | Förnamn |
| `familyName` | sträng | Efternamn |
| `dateOfBirth` | sträng | Födelsedatum (ÅÅÅÅ-MM-DD) |
| `nationality` | sträng | Nationalitet |

### Poster i `Constructors` {/* #constructors-entries */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `constructorId` | sträng | Konstruktörsidentifierare |
| `url` | sträng | Wikipedia-URL |
| `name` | sträng | Stallnamn |
| `nationality` | sträng | Stallets nationalitet |

## Exempel {/* #examples */}

<details>
<summary>Exempel på JSON-struktur</summary>

```json
{
  "season": "2025",
  "round": "12",
  "driver_standings": [
    {
      "position": "1",
      "positionText": "1",
      "points": "255",
      "wins": "7",
      "Driver": {
        "driverId": "max_verstappen",
        "permanentNumber": "1",
        "code": "VER",
        "url": "http://en.wikipedia.org/wiki/Max_Verstappen",
        "givenName": "Max",
        "familyName": "Verstappen",
        "dateOfBirth": "1997-09-30",
        "nationality": "Dutch"
      },
      "Constructors": [
        {
          "constructorId": "red_bull",
          "url": "http://en.wikipedia.org/wiki/Red_Bull_Racing",
          "name": "Red Bull",
          "nationality": "Austrian"
        }
      ]
    },
    {
      "position": "2",
      "positionText": "2",
      "points": "180",
      "wins": "2",
      "Driver": {
        "driverId": "lewis_hamilton",
        "permanentNumber": "44",
        "code": "HAM",
        "url": "http://en.wikipedia.org/wiki/Lewis_Hamilton",
        "givenName": "Lewis",
        "familyName": "Hamilton",
        "dateOfBirth": "1985-01-07",
        "nationality": "British"
      },
      "Constructors": [
        {
          "constructorId": "ferrari",
          "url": "http://en.wikipedia.org/wiki/Scuderia_Ferrari",
          "name": "Ferrari",
          "nationality": "Italian"
        }
      ]
    }
  ]
}
```

</details>

<details>
<summary>Exempel på Jinja2-mallar</summary>

**Hämta mästerskapsledaren:**
```jinja2
{% set standings = state_attr('sensor.f1_driver_standings', 'driver_standings') or [] %}
{% if standings and standings | length > 0 %}
  {% set leader = standings[0] %}
  Leader: {{ leader.Driver.givenName }} {{ leader.Driver.familyName }} ({{ leader.points }} pts)
{% endif %}
```

**Hämta en viss förares position:**
```jinja2
{% set standings = state_attr('sensor.f1_driver_standings', 'driver_standings') or [] %}
{% set ver = standings | selectattr('Driver.code', 'eq', 'VER') | first | default(none) %}
{% if ver %}
  VER is P{{ ver.position }} with {{ ver.points }} points and {{ ver.wins }} wins
{% endif %}
```

**Beräkna poängavstånd till ledaren:**
```jinja2
{% set standings = state_attr('sensor.f1_driver_standings', 'driver_standings') or [] %}
{% if standings and standings | length > 1 %}
  {% set leader_pts = standings[0].points | int %}
  {% set second_pts = standings[1].points | int %}
  Gap: {{ leader_pts - second_pts }} points
{% endif %}
```

**Lista de fem bästa förarna:**
```jinja2
{% set standings = state_attr('sensor.f1_driver_standings', 'driver_standings') or [] %}
{% for d in standings[:5] %}
  P{{ d.position }}: {{ d.Driver.code }} - {{ d.points }} pts
{% endfor %}
```

**Hämta förare via startnummer:**
```jinja2
{% set standings = state_attr('sensor.f1_driver_standings', 'driver_standings') or [] %}
{% set driver = standings | selectattr('Driver.permanentNumber', 'eq', '44') | first | default(none) %}
{% if driver %}
  #44 {{ driver.Driver.familyName }} is P{{ driver.position }}
{% endif %}
```

</details>

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="driver-standings" />
