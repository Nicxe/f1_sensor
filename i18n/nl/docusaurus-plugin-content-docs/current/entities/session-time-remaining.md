---
id: session-time-remaining
title: "Resterende Sessietijd"
description: "Controleer hoeveel tijd er nog op de sessieklok staat."
keywords: ["sensor.f1_session_time_remaining"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Controleer hoeveel tijd er nog op de sessieklok staat.

<EntityMeta id="session-time-remaining" />

<span id="state-and-attributes"></span>

:::warning[Sessieklok]
Tijdens rode vlaggen, onderbrekingen en pauzes in de kwalificatie, controleer de klokfase en de lopende status voordat je vertrouwt op de weergegeven tijd.
:::

Hoeveel geplande sessietijd er nog over is, op basis van de F1 ExtrapolatedClock-feed. Net als de elapsed sensor volgt deze waarde de beschikbare klokgegevens en de running-vlag. Controleer `clock_running` en `clock_phase` in plaats van ervan uit te gaan dat elke onderbreking de klok pauzeert.

## Status {/* #state */}

- Resterende tijd in `H:MM:SS`-formaat (bijvoorbeeld `0:36:15`). Een geplande onderbreking toont `unknown`.

**Voorbeeld**
```text
0:36:15
```

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `session_type` | string | Sessietype (bijv. "Training", "Kwalificatie", "Race") |
| `session_name` | string | Sessienaam (bijv. "Training 1", "Race") |
| `session_part` | number | Onderdeel van de sessie, bijvoorbeeld het kwalificatiegedeelte (Q1/Q2/Q3) |
| `session_status` | string | Huidige sessiestatus uit de feed |
| `clock_phase` | string | Klokstatus: `idle`, `running`, `paused`, `overtime`, of `finished` |
| `clock_running` | boolean | Of de klok actief aftelt |
| `source_quality` | string | Gegevensbronbetrouwbaarheid; zie [bronkwaliteit](/entities/session-time-elapsed#source-quality) |
| `session_start_utc` | string | ISO‑8601-tijdstempel van het begin van de sessie |
| `reference_utc` | string | ISO‑8601-tijdstempel gebruikt als referentiepunt voor de klok |
| `last_server_utc` | string | ISO‑8601-tijdstempel van de laatste serverheartbeat |
| `value_seconds` | number | Resterende tijd in hele seconden |
| `formatted_hms` | string | Resterende tijd opgemaakt als `H:MM:SS` |
| `clock_total_s` | number | Totale geplande sessieduur in seconden, indien bekend |
:::info[Gedrag van de sessieklok]
De sessieklok telt af vanaf de geplande duur van de sessie. De klok houdt geen rekening met race-ronden — in een race eindigt de sessie wanneer de leider het vereiste aantal ronden heeft voltooid, wat vóór of (zelden) na het verstrijken van de geplande tijd kan gebeuren. Gebruik `sensor.f1_race_lap_count` voor voortgang op basis van ronden.
:::

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="session-time-remaining" />
