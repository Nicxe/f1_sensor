---
id: race-week
title: "Tävlingsvecka"
description: "Visa kontroller för tävlingsveckan bara när nästa Grand Prix infaller under den inställda veckan."
keywords: ["binary_sensor.f1_race_week"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Visa kontroller för tävlingsveckan bara när nästa Grand Prix infaller under den inställda veckan.

<EntityMeta id="race-week" />

<span id="state-and-attributes"></span>

Välj **First day of race week** i integrationsinställningarna. Måndag är standard. Även lördag och söndag kan väljas.

## Tillstånd {/* #state */}

- `on` under veckor som innehåller datumet för nästa race; annars `off`.

**Exempel**
```text
on
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `days_until_next_race` | tal | Dagar från idag till datumet för nästa race |
| `next_race_name` | sträng | Grand Prix-namnet för nästa race |
| `schedule_source` | sträng eller null | `jolpica` för API-data, `official_calendar_fallback` för den tillfälliga uppgiften om säsongspremiären 2027, eller `null` när inget nästa race finns |
| `race_start_estimated` | booleskt värde | `true` för reservuppgiften eller när Jolpica inte har angett någon starttid; annars `false` |
| `schedule_source_url` | sträng eller null | Officiell kalenderkälla för reservuppgiften; annars `null` |

## Mellan säsonger {/* #between-seasons */}

Om den tillfälliga [reservuppgiften för säsongspremiären 2027](/entities/next-race#between-the-2026-and-2027-seasons) är aktiv räknar `days_until_next_race` ned till Bahrains Grand Prix den 14 mars 2027. Sensorn förblir `off` fram till loppets kalendervecka. Källattributen identifierar reservuppgiften och dess preliminära starttid; ett kommande race från Jolpica får företräde när en schemauppdatering tillhandahåller det.

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="race-week" />
