---
id: race-three-hour-limit
title: "Drie-uurs limiet voor de race"
description: "Volg de resterende tijd tot drie uur na de geregistreerde race-start."
keywords: ["sensor.f1_race_time_to_three_hour_limit"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Volg de resterende tijd tot drie uur na de geregistreerde race-start.

<EntityMeta id="race-three-hour-limit" />

<span id="state-and-attributes"></span>

:::warning[Starttijd van de race]
Controleer de geregistreerde starttijd voordat je op de aftelling vertrouwt. Een correctie van de starttijd verandert de drie-uurs limiet.
:::

Resterende tijd totdat de FIA-grens van drie uur racetijd is bereikt. Deze sensor is alleen beschikbaar tijdens de hoofd racesessie (niet bij sprint races).

Deze sensor telt af naar drie uur na de geregistreerde race-start, los van de sessieklok. Het is een hulpmiddel voor de timing en voorspelt niet de laatste ronde of een officiële beslissing over wanneer de race eindigt.

## Status {/* #state */}

- Resterende tijd in `H:MM:SS`-formaat (bijvoorbeeld `2:14:30`). Een geplande onderbreking toont `unknown`.

**Voorbeeld**
```text
2:14:30
```

## Kenmerken {/* #attributes */}

| Kenmerk | Type | Beschrijving |
| --- | --- | --- |
| `session_type` | string | Sessie-type (bijv. "Race") |
| `session_name` | string | Sessie-naam (bijv. "Race") |
| `session_part` | nummer | Sessiedeel, indien beschikbaar |
| `session_status` | string | Huidige sessiestatus uit de feed |
| `clock_phase` | string | Klokstatus: `idle`, `running`, `paused`, `overtime`, of `finished` |
| `clock_running` | boolean | Of de klok actief aftelt |
| `source_quality` | string | Betrouwbaarheid van de gegevensbron; zie [ bronkwaliteit](/entities/session-time-elapsed#source-quality) |
| `session_start_utc` | string | ISO‑8601-tijdstempel van de sessiestart |
| `reference_utc` | string | ISO‑8601-tijdstempel dat als referentiepunt voor de klok wordt gebruikt |
| `last_server_utc` | string | ISO‑8601-tijdstempel van de laatste server-heartbeat |
| `value_seconds` | nummer | Resterende tijd tot de limiet van drie uur in hele seconden |
| `formatted_hms` | string | Resterende tijd opgemaakt als `H:MM:SS` |
| `race_start_utc` | string | ISO‑8601-tijdstempel van de racestart |
| `race_three_hour_cap_utc` | string | ISO‑8601-tijdstempel van de deadline van drie uur |
:::info[Info]
Alleen de hoofdwedstrijd heeft een deadline van drie uur. Tijdens andere sessies heeft een gezonde live feed geen aftelling om te melden.
:::

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="race-three-hour-limit" />
