---
id: session-time-elapsed
title: "Verstreken sessietijd"
description: "Toon de tijd die op de sessieklok is verstreken."
keywords: ["sensor.f1_session_time_elapsed"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Toon de tijd die op de sessieklok is verstreken.

<EntityMeta id="session-time-elapsed" />

<span id="state-and-attributes"></span>

:::warning[Sessieklok]
Controleer tijdens rode vlaggen, onderbrekingen en pauzes in de kwalificatie de klokfase en de lopende status voordat je op de weergegeven tijd vertrouwt.
:::

Hoeveel van de geplande sessietijd is verstreken, gebaseerd op de F1 ExtrapolatedClock-feed. De waarde volgt de beschikbare sessieklok en de bijbehorende lopende-vlag. Een Safety Car op zichzelf betekent niet dat deze klok pauzeert; controleer `clock_running` en `clock_phase`.

## Status {/* #state */}

- Verstreken tijd in `H:MM:SS`-formaat (bijvoorbeeld `0:23:45`). Een geplande pauze toont `unknown`.

**Voorbeeld**
```text
0:23:45
```

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `session_type` | string | Sessie-type (bijv. "Practice", "Qualifying", "Race") |
| `session_name` | string | Sessienaam (bijv. "Practice 1", "Race") |
| `session_part` | number | Sessiedeel, bijvoorbeeld het kwalificatiegedeelte (Q1/Q2/Q3) |
| `session_status` | string | Huidige sessiestatus uit de feed |
| `clock_phase` | string | Klokstatus: `idle`, `running`, `paused`, `overtime`, of `finished` |
| `clock_running` | boolean | Of de klok actief telt |
| `source_quality` | string | Betrouwbaarheid van de gegevensbron (zie hieronder) |
| `session_start_utc` | string | ISO‑8601-tijdstempel van het begin van de sessie |
| `reference_utc` | string | ISO‑8601-tijdstempel dat als referentiepunt voor de klok wordt gebruikt |
| `last_server_utc` | string | ISO‑8601-tijdstempel van de laatste server-heartbeat |
| `value_seconds` | number | Verstreken tijd in hele seconden |
| `formatted_hms` | string | Verstreken tijd opgemaakt als `H:MM:SS` |
| `clock_total_s` | number | Totale geplande sessieduur in seconden, indien bekend |
| `clock_remaining_s` | number | Resterende tijd in seconden, indien bekend |

### Bronkwaliteit {/* #source-quality */}

| Waarde | Beschrijving |
| --- | --- |
| `official` | Klokgegevens van ExtrapolatedClock met bevestiging via serverhartslag |
| `official_no_heartbeat` | Klokgegevens van ExtrapolatedClock, maar nog geen hartslag ontvangen |
| `sessiondata_fallback` | Verstreken tijd geschat op basis van sessieplandata, niet op basis van de live klokfeed |
| `unavailable` | Geen bruikbare timinggegevens beschikbaar |

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="session-time-elapsed" />
