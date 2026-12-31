---
id: top-three
title: "Topp tre"
description: "Följ förarna på första, andra och tredje plats med tre separata sensorer."
keywords: ["sensor.f1_top_three_p1", "sensor.f1_top_three_p2", "sensor.f1_top_three_p3"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Följ förarna på första, andra och tredje plats med tre separata sensorer.

<EntityMeta id="top-three" />

<span id="state-and-attributes"></span>

Tre särskilda sensorer för de aktuella placeringarna P1, P2 och P3: `sensor.f1_top_three_p1`, `sensor.f1_top_three_p2`, och `sensor.f1_top_three_p3`.

## Tillstånd {/* #state */}

- Förarens trebokstavskod (t.ex. "VER", "HAM", "NOR"), eller `unknown` när data hålls tillbaka eller saknas.

**Exempel**
```text
VER
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `withheld` | booleskt värde | Om placeringen för tillfället hålls tillbaka enligt sändningsregler |
| `position` | tal | Placering i ställningen (1, 2 eller 3) |
| `racing_number` | sträng | Bilnummer |
| `tla` | sträng | Trebokstavsförkortning (förarkod) |
| `broadcast_name` | sträng | Namn som visas i sändningen |
| `full_name` | sträng | Förarens fullständiga namn |
| `first_name` | sträng | Förarens förnamn |
| `last_name` | sträng | Förarens efternamn |
| `team` | sträng | Stallnamn |
| `team_color` | sträng | Stallets färg som hexkod (t.ex. "#3671C6") |
| `team_color_rgb` | lista | Stallets färg som RGB-värden (t.ex. `[54, 113, 198]`) |
| `lap_time` | sträng | Aktuell varvtid när den finns |
| `overall_fastest` | booleskt värde | Om detta är det snabbaste varvet totalt |
| `personal_fastest` | booleskt värde | Om detta är förarens personbästa |
| `last_update_ts` | sträng | Tidsstämpel enligt ISO‑8601 för den senaste uppdateringen |
:::info[INFO]
Tillgängligt under kval-, sprint- och racesessioner. När sändningen håller tillbaka positionsdata (vanligt vid sessionsstart) är attributet `withheld` satt till `true` och tillståndet är `unknown`.
:::

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="top-three" />
