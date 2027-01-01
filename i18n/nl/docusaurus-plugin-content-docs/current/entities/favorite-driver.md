---
id: favorite-driver
title: "Favoriete driver"
description: "Selecteer één driver en volg hun timing, positie en status in Home Assistant."
keywords: ["sensor.f1_favorite_driver", "select.f1_favorite_driver", "favourite driver"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Selecteer één driver en volg hun timing, positie en status in Home Assistant.

<EntityMeta id="favorite-driver" />

<span id="state-and-attributes"></span>

`select.f1_favorite_driver` Hiermee kun je een driver kiezen op basis van hun afkorting van drie letters. De selectie wordt opgeslagen voor deze F1 Sensor-configuratie en wordt hersteld nadat Home Assistant opnieuw opstart.

Schakel **Favoriete driver** eerst in bij de integratieopties. Dit is standaard uitgeschakeld voor zowel nieuwe als bestaande configuraties.

`sensor.f1_favorite_driver` toont de huidige positie van die driver als status. De attributen omvatten de naam van de driver, de teamkleur in hex- en RGB-indeling, het racenummer, de gridpositie, het verschil, het interval, rondetijden, pitstatus, uitvalstatus en bandeninformatie. De RGB-waarde kan rechtstreeks worden doorgegeven aan compatibele Home Assistant-lichten.

De Drivers-apparaat biedt ook triggers voor het winnen of verliezen van een positie door de geselecteerde driver, het in- of uitrijden van de pits en het uitvallen. Deze triggers houden rekening met de geconfigureerde [Live Delay](/features/live-delay) van de integratie.

## Status {/* #state */}

`sensor.f1_favorite_driver` heeft de positie van de geselecteerde driver als numerieke status, of geen waarde als de beschikbare timing geen positie heeft. Tijdens een bevestigde geplande onderbreking toont het `unknown` en behoudt het de geselecteerde driver. Een gezonde livefeed kan ook `unknown` rapporteren terwijl wordt gewacht op de positie van die driver. Een verwachte timingfeed die niet meer reageert maakt de sensor `unavailable`.

```text
4
```

## Attributen {/* #attributes */}

Velden die uit timing zijn overgenomen kunnen null zijn wanneer de upstreamgegevens onvolledig zijn. Booleaanse pit- en uitvalvelden beschrijven de meest recente genormaliseerde timinggegevens.

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `selected` | string | Opgeslagen afkorting van drie letters van de driver, of null |
| `racing_number` | string | Racenummer van de driver |
| `tla` | string | Afkorting van de driver met drie letters |
| `name` | string | Naam van de driver |
| `team` | string | Teamnaam |
| `team_color` | string | Hexkleur inclusief `#`, indien beschikbaar |
| `team_color_rgb` | lijst | Rode, groene en blauwe waarden, wanneer een geldige hexkleur beschikbaar is |
| `position` | getal | Huidige positie |
| `grid_position` | nummer | Gridpositie uit de rondehistorie, indien beschikbaar |
| `gap_to_leader` | string | Achterstand op de leider op basis van timinggegevens |
| `interval_to_position_ahead` | string | Interval tot de coureur voor hem/haar |
| `last_lap` | string | Laatste rondetijd |
| `best_lap` | string | Beste rondetijd |
| `in_pit` | boolean | Of de coureur zich in de pitstraat bevindt |
| `pit_out` | boolean | Of timing aangeeft dat de coureur de pits verlaat |
| `pit_stops` | nummer | Aantal pitstops |
| `retired` | boolean | Of timing de coureur als uitgevallen markeert |
| `stopped` | boolean | Of timing de auto als stilstaand markeert |
| `status_code` | nummer of string | Statuswaarde geleverd door timinggegevens |
| `compound` | string | Huidige bandensamenstelling |
| `stint_laps` | nummer of string | Ronden in huidige bandenstint; numerieke strings worden waar mogelijk geconverteerd |
| `new_tyres` | boolean | Of de banden nieuw waren aan het begin van de stint |

## Selecteer een coureur {/* #select-a-driver */}

`select.f1_favorite_driver` biedt de beschikbare afkortingen van drie letters en **Geen coureur** om de selectie te wissen. De geselecteerde afkorting blijft opgeslagen tussen herstarts en kan in de lijst blijven staan terwijl die coureur geen actuele timinggegevens heeft.

```yaml
action: select.select_option
target:
  entity_id: select.f1_favorite_driver
data:
  option: NOR
```

## Automatiseringsgebeurtenissen {/* #automation-events */}

De [Drivers-apparaat](/reference/device-triggers#drivers-device) biedt vijf triggers voor positiewinst/-verlies, pitin-/uitgang en uitval. Geavanceerde automatiseringen kunnen de [Favorite Driver-gebeurtenispayload](/entities/events#favorite-driver) gebruiken. Een verandering in positie bewijst niet dat er op de baan een inhaalactie heeft plaatsgevonden.

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="favorite-driver" />
