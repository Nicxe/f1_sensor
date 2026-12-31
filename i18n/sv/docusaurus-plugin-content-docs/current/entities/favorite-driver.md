---
id: favorite-driver
title: "Favoritförare"
description: "Välj en förare och följ tider, position och status i Home Assistant."
keywords: ["sensor.f1_favorite_driver", "select.f1_favorite_driver", "favourite driver"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Välj en förare och följ tider, position och status i Home Assistant.

<EntityMeta id="favorite-driver" />

<span id="state-and-attributes"></span>

Med `select.f1_favorite_driver` väljer du en förare via förkortningen med tre bokstäver. Valet sparas för denna F1 Sensor-konfigurationspost och återställs efter omstart av Home Assistant.

Aktivera först **Favorite driver** i integrationsalternativen. Funktionen är inaktiverad som standard för både nya och befintliga konfigurationer.

`sensor.f1_favorite_driver` visar förarens aktuella position som tillstånd. Attributen omfattar förarnamn, stallfärg i hex- och RGB-format, startnummer, startposition, avstånd, tidsavstånd, varvtider, depåstatus, status för brutet lopp och däckinformation. RGB-värdet kan skickas direkt till kompatibla lampor i Home Assistant.

Enheten Drivers tillhandahåller också utlösare för när den valda föraren vinner eller förlorar en position, kör in i eller ut ur depån samt bryter. Utlösarna följer integrationens konfigurerade [Live Delay](/features/live-delay).

## Tillstånd {/* #state */}

`sensor.f1_favorite_driver` har den valda förarens position som numeriskt tillstånd, eller inget värde om tillgänglig tidtagning saknar position. Under ett bekräftat schemalagt uppehåll visar den `unknown` och behåller den valda föraren. Ett fungerande liveflöde kan också rapportera `unknown` medan det väntar på förarens position. Om ett förväntat tidtagningsflöde slutar svara blir sensorn `unavailable`.

```text
4
```

## Attribut {/* #attributes */}

Fält från tidtagningen kan vara null när källdata är ofullständiga. Booleska fält för depå och brutet lopp beskriver senast normaliserade tidtagningsdata.

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `selected` | sträng | Sparad förarförkortning med tre bokstäver, eller null |
| `racing_number` | sträng | Förarens startnummer |
| `tla` | sträng | Förarförkortning med tre bokstäver |
| `name` | sträng | Förarens namn |
| `team` | sträng | Stallnamn |
| `team_color` | sträng | Hexfärg inklusive `#`, när tillgänglig |
| `team_color_rgb` | lista | Värden för rött, grönt och blått när en giltig hexfärg finns |
| `position` | tal | Aktuell position |
| `grid_position` | tal | Startposition från varvhistoriken, när tillgänglig |
| `gap_to_leader` | sträng | Avstånd till ledaren från tidtagningsdata |
| `interval_to_position_ahead` | sträng | Tidsavstånd till föraren framför |
| `last_lap` | sträng | Senaste varvtid |
| `best_lap` | sträng | Bästa varvtid |
| `in_pit` | booleskt värde | Om föraren befinner sig i depågatan |
| `pit_out` | booleskt värde | Om tidtagningen markerar att föraren lämnar depån |
| `pit_stops` | tal | Antal depåstopp |
| `retired` | booleskt värde | Om tidtagningen markerar att föraren har brutit |
| `stopped` | booleskt värde | Om tidtagningen markerar bilen som stillastående |
| `status_code` | tal eller sträng | Statusvärde från tidtagningsdata |
| `compound` | sträng | Aktuell däckblandning |
| `stint_laps` | tal eller sträng | Varv på aktuell däckstint; numeriska strängar konverteras när det går |
| `new_tyres` | booleskt värde | Om däcken var nya vid stintens början |

## Välj en förare {/* #select-a-driver */}

`select.f1_favorite_driver` erbjuder tillgängliga förkortningar med tre bokstäver och **No driver** för att rensa valet. Den valda förkortningen sparas mellan omstarter och kan finnas kvar i listan medan föraren saknar aktuella tidtagningsdata.

```yaml
action: select.select_option
target:
  entity_id: select.f1_favorite_driver
data:
  option: NOR
```

## Automationshändelser {/* #automation-events */}

[Enheten Drivers](/reference/device-triggers#drivers-device) erbjuder fem utlösare för vunna/förlorade positioner, depåin-/utfart och brutet lopp. Avancerade automationer kan använda [händelsedata för favoritförare](/entities/events#favorite-driver). En positionsförändring bevisar inte att en omkörning har skett på banan.

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="favorite-driver" />
