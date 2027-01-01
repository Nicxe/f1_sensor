---
id: top-three
title: "Top drie"
description: "Volg de coureurs op de eerste, tweede en derde plaats met drie afzonderlijke sensoren."
keywords: ["sensor.f1_top_three_p1", "sensor.f1_top_three_p2", "sensor.f1_top_three_p3"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Volg de coureurs op de eerste, tweede en derde plaats met drie afzonderlijke sensoren.

<EntityMeta id="top-three" />

<span id="state-and-attributes"></span>

Drie speciale sensoren voor de huidige P1-, P2- en P3-posities: `sensor.f1_top_three_p1`, `sensor.f1_top_three_p2` en `sensor.f1_top_three_p3`.

## Status {/* #state */}

- Drieletterige coureurcode (bijv. "VER", "HAM", "NOR"), of `unknown` wanneer gegevens worden achtergehouden of niet beschikbaar zijn.

**Voorbeeld**
```text
VER
```

## Kenmerken {/* #attributes */}

| Kenmerk | Type | Beschrijving |
| --- | --- | --- |
| `withheld` | boolean | Of de positie momenteel wordt achtergehouden door uitzendregels |
| `position` | nummer | Positie in het klassement (1, 2 of 3) |
| `racing_number` | string | Autonummer |
| `tla` | string | Drieletterige afkorting (coureurcode) |
| `broadcast_name` | string | Naam zoals getoond op de uitzending |
| `full_name` | string | Volledige naam van de coureur |
| `first_name` | string | Voornaam van de coureur |
| `last_name` | string | Achternaam van de coureur |
| `team` | string | Teamnaam |
| `team_color` | string | Teamkleur als hexcode (bijv. "#3671C6") |
| `team_color_rgb` | lijst | Teamkleur als RGB-waarden (bijv. `[54, 113, 198]`) |
| `lap_time` | string | Huidige rondetijd wanneer beschikbaar |
| `overall_fastest` | boolean | Of dit de snelste ronde ooit is |
| `personal_fastest` | boolean | Of dit de persoonlijke beste tijd van de coureur is |
| `last_update_ts` | string | ISO-8601-tijdstempel van de laatste update |
:::info[INFO]
Beschikbaar tijdens kwalificatie-, sprintrace- en racesessies. Wanneer de uitzending positiedata achterhoudt (vaak aan het begin van de sessie), is het attribuut `withheld` `true` en is de status `unknown`.
:::

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="top-three" />
