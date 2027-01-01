---
id: driver-standings
title: "Ranglijst coureurs"
description: "Zoek de kampioenschapsleider en de gepubliceerde punten en overwinningen van elke coureur op."
keywords: ["sensor.f1_driver_standings"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Zoek de kampioenschapsleider en de gepubliceerde punten en overwinningen van elke coureur op.

<EntityMeta id="driver-standings" />

<span id="state-and-attributes"></span>

Momentopname van de coureursranglijst uit de Ergast-compatibele API van Jolpica.

## Status {/* #state */}

- Geheel getal: aantal coureurs in de ranglijst.

**Voorbeeld**
```text
20
```

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `season` | string | Seizoenjaar |
| `round` | string | Ronde van de ranglijstmomentopname |
| `driver_standings` | lijst | Ergast "DriverStandings"-array |

### `driver_standings` items {/* #driver_standings-entries */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `position` | string | Kampioenschapspositie |
| `positionText` | string | Positie als weergavetekst |
| `points` | string | Totaal aantal punten |
| `wins` | string | Aantal overwinningen |
| Coureur | object | Coureurinformatie |
| Constructeurs | lijst | Lijst van constructeur(s) waarvoor de coureur heeft gereden |

### `Driver` object {/* #driver-object */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `driverId` | string | Coureur-ID (bijv. "max_verstappen") |
| `permanentNumber` | string | Permanent startnummer |
| `code` | string | Coureurscode van drie letters (TLA) |
| `url` | string | Wikipedia-URL |
| `givenName` | string | Voornaam |
| `familyName` | string | Achternaam |
| `dateOfBirth` | string | Geboortedatum (JJJJ-MM-DD) |
| `nationality` | string | Nationaliteit |

### `Constructors` Invoervelden {/* #constructors-entries */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `constructorId` | string | Constructor-id |
| `url` | string | Wikipedia-URL |
| `name` | string | Teamnaam |
| `nationality` | string | Nationaliteit van het team |

## Voorbeelden {/* #examples */}

<details>
<summary>Voorbeeld van JSON-structuur</summary>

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
<summary>Voorbeelden van Jinja2-sjablonen</summary>

**Kampioenschapsleider ophalen:**
```jinja2
{% set standings = state_attr('sensor.f1_driver_standings', 'driver_standings') or [] %}
{% if standings and standings | length > 0 %}
  {% set leader = standings[0] %}
  Leader: {{ leader.Driver.givenName }} {{ leader.Driver.familyName }} ({{ leader.points }} pts)
{% endif %}
```

**De positie van een specifieke coureur ophalen:**
```jinja2
{% set standings = state_attr('sensor.f1_driver_standings', 'driver_standings') or [] %}
{% set ver = standings | selectattr('Driver.code', 'eq', 'VER') | first | default(none) %}
{% if ver %}
  VER is P{{ ver.position }} with {{ ver.points }} points and {{ ver.wins }} wins
{% endif %}
```

**Puntenverschil met de leider berekenen:**
```jinja2
{% set standings = state_attr('sensor.f1_driver_standings', 'driver_standings') or [] %}
{% if standings and standings | length > 1 %}
  {% set leader_pts = standings[0].points | int %}
  {% set second_pts = standings[1].points | int %}
  Gap: {{ leader_pts - second_pts }} points
{% endif %}
```

**Top 5 coureurs weergeven:**
```jinja2
{% set standings = state_attr('sensor.f1_driver_standings', 'driver_standings') or [] %}
{% for d in standings[:5] %}
  P{{ d.position }}: {{ d.Driver.code }} - {{ d.points }} pts
{% endfor %}
```

**Coureur op basis van startnummer ophalen:**
```jinja2
{% set standings = state_attr('sensor.f1_driver_standings', 'driver_standings') or [] %}
{% set driver = standings | selectattr('Driver.permanentNumber', 'eq', '44') | first | default(none) %}
{% if driver %}
  #44 {{ driver.Driver.familyName }} is P{{ driver.position }}
{% endif %}
```

</details>

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="driver-standings" />
