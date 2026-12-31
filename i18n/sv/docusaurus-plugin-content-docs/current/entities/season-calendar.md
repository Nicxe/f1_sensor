---
id: season-calendar
title: "Säsongskalender"
description: "Visa sessioner med publicerade starttider i Home Assistants kalender."
keywords: ["calendar.f1_season_calendar"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Visa sessioner med publicerade starttider i Home Assistants kalender.

<EntityMeta id="season-calendar" />

<span id="state-and-attributes"></span>

Kalendern visas i Home Assistants kalenderpanel och visar varje session som en separat händelse: Practice 1, Practice 2, Practice 3, Qualifying, Sprint Qualifying, Sprint och Race. Vilka sessioner som visas beror på helgens format.

Sessioner visas när deras starttid publicerats. Om bara datumet är känt skapar integrationen varken en midnattshändelse eller en heldagshändelse i kalendern. Du kan fortfarande se datumet i kortets schema med **Start time not published**. Det hindrar kalenderautomationer från att starta vid en påhittad tid. En uttryckligen publicerad midnattstid stöds.

När en tid publiceras eller ändras uppdaterar den vanliga kalenderhämtningen händelsen med samma sessionsidentitet. Den specifika preliminära säsongspremiären 2027 som visas av [Nästa race](/entities/next-race) lägger inte till någon preliminär kalenderhändelse.

## Tillstånd {/* #state */}

- `on` när en session pågår; annars `off`.

## Attribut {/* #attributes */}

Varje kalenderhändelse innehåller följande fält.

| Fält | Beskrivning |
| --- | --- |
| summary | Sessionsnamn, t.ex. "Monaco Grand Prix - Qualifying" |
| description | Omgångsinformation, t.ex. "Round 7 of the 2025 Formula 1 Season" |
| location | Bannamn, stad och land |
| start | Sessionens starttid (UTC) |
| end | Uppskattad sluttid för sessionen (UTC) |

**Uppskattade sessionslängder**

| Session | Längd |
| --- | --- |
| Practice 1 | 60 min |
| Practice 2 | 60 min |
| Practice 3 | 60 min |
| Qualifying | 60 min |
| Sprint Qualifying | 45 min |
| Sprint | 35 min |
| Race | 120 min |
:::info
Sessionernas sluttider uppskattas utifrån normala sessionslängder. De faktiska sessionerna kan vara kortare eller längre på grund av rödflagg eller förseningar.
:::

**Automationsexempel**

Växla till YAML i automationsredigeraren och använd exemplet för att skicka en påminnelse 30 minuter före varje session.

```yaml
alias: F1 - Session Starting Soon
description: "Show sessions with published start times in the Home Assistant calendar."
trigger:
  - platform: calendar
    event: start
    entity_id: calendar.f1_season_calendar
    offset: "-00:30:00"
action:
  - action: persistent_notification.create
    data:
      title: "F1 Session Starting Soon"
      message: "{{ trigger.calendar_event.summary }} starts in 30 minutes"
mode: single
```
:::tip
Kalenderentiteten kompletterar `sensor.f1_current_season`. Använd sensorn när du behöver racedata i mallar och attribut. Använd kalendern för ett visuellt schema eller kalenderbaserade automationer.
:::

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="season-calendar" />
