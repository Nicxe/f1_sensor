---
id: starting-grid
title: "Startgrid"
description: "Controleer of de startvolgorde voor de volgende sprint of Grand Prix voorlopig of bevestigd is."
keywords: ["sensor.f1_starting_grid", "grid order pole position"]
---

import {EntityMeta, RelatedReferences, FlowSteps} from '@site/src/components/Docs';

Controleer of de startvolgorde voor de volgende sprint of Grand Prix voorlopig of bevestigd is.

<EntityMeta id="starting-grid" />

<span id="state-and-attributes"></span>

Huidige startgrid voor het komende relevante sprint- of raceweekend. De sensor voorkomt dat oude gridgegevens van vorige weekenden als actuele gegevens worden weergegeven, en wist de grid wanneer de betreffende start niet langer relevant is.

Tijdens een normaal raceweekend bouwt de sensor een racegrid op uit de kwalificatie. Tijdens een sprintweekend bouwt hij eerst een sprintgrid op uit de sprinkwalificatie, waarna die grid na de sprint wordt gewist en de racegrid uit de kwalificatie wordt opgebouwd.

## Status {/* #state */}

De mogelijke waarden zijn `waiting_for_sprint_qualifying`, `waiting_for_qualifying`, `collecting`, `provisional`, `confirmed`, `unavailable`, `completed`.

| Waarde | Beschrijving |
| --- | --- |
| `waiting_for_sprint_qualifying` | Een sprintweekend is actief of waarschijnlijk, en de sensor wacht op de sprinkwalificatie voordat hij een sprintgrid kan opbouwen. `grid` is leeg. |
| `waiting_for_qualifying` | De sensor wacht op de kwalificatie voordat hij een racegrid kan opbouwen. Dit wordt gebruikt tijdens normale weekenden vóór de kwalificatie, en tijdens sprintweekenden nadat de sprint is afgelopen. `grid` is leeg. |
| `collecting` | Sprinkwalificatie, kwalificatie, sprint of race is actief en de sensor verzamelt timing- of gridpositiedata. `grid` kan nog steeds leeg zijn totdat er genoeg gegevens zijn binnengekomen. |
| `provisional` | Er is een voorlopige grid opgebouwd op basis van kwalificatietijdgegevens. Deze volgt de kwalificatievolgorde en kan nog veranderen door gridstraffen, starts vanuit de pitstraat of andere officiële updates. |
| `confirmed` | De grid is bevestigd op basis van de live timing-gridpositiedata voor de sprint of race. Dit is de beste beschikbare bron en kan verplaatsingen ten opzichte van de oorspronkelijke kwalificatievolgorde tonen. |
| `unavailable` | De live feed kent dezelfde gridpositie toe aan meerdere coureurs, en hun startvolgorde kan nog niet worden geverifieerd. `grid` is leeg in plaats van een misleidende bevestigde volgorde weer te geven. |
| `completed` | De race is beëindigd of afgerond, en er wordt geen actieve startgrid weergegeven. `grid` is leeg. Tijdens sprintweekenden zet het voltooien van de sprint de sensor terug naar `waiting_for_qualifying` in plaats van `completed`, omdat de racegrid nog in afwachting is. |

**Voorbeeld**
```text
confirmed
```

### Gridcontext en bron {/* #grid-context-and-source */}

`grid_context` legt uit op welke start de grid van toepassing is:

| Waarde | Beschrijving |
| --- | --- |
| `sprint` | De actieve startopstelling geldt voor de Sprint |
| `race` | De actieve startopstelling geldt voor de Race |
| `none` | Er mag geen actieve startopstelling worden getoond |

`source` legt uit waar de huidige startopstelling vandaan komt:

| Waarde | Beschrijving |
| --- | --- |
| `live_timing_qualifying` | Een voorlopige startopstelling opgebouwd uit live kwalificatietijdgegevens |
| `live_timing_archive` | Een voorlopige startopstelling hersteld uit Formula 1's statische live timing-archief na de Kwalificatie of Sprintkwalificatie |
| `live_timing_gridpos` | Een bevestigde startopstelling opgebouwd uit live timinggegevens over startposities vóór de Sprint of Race |
| `null` | Er is momenteel geen actieve startopstelling beschikbaar |

:::info
Archiefgegevens worden alleen gebruikt zolang er nog een relevante aankomende Sprint of Race is. Nadat de Race is afgelopen, blijft de sensor `completed` en herstelt hij geen historische startopstellingsgegevens voor dat weekend.
:::

### Weekendverloop {/* #weekend-flow */}

Deze stappen illustreren de gebruikelijke volgorde. De statustabel hierboven bevat wacht-, verzamel- en niet-beschikbare statussen; die blijft de volledige referentie voor het interpreteren van de entiteit.

<FlowSteps label="Overzicht van een regulier raceweekend" steps={[
  {title: "Kwalificatie", description: "Wacht op de kwalificatie en verzamel vervolgens de tijdgegevens."},
  {title: "Voorlopige startopstelling", description: "Bepaal de startopstelling voor de race aan de hand van de kwalificatievolgorde."},
  {title: "Bevestigde startopstelling", description: "Gebruik de startposities uit de racesessie zodra die beschikbaar en eenduidig zijn."},
  {title: "Race afgelopen", description: "Wis de actieve startopstelling na afloop van de race."},
]} />

Op een normaal weekend is het verwachte verloop `waiting_for_qualifying` → `collecting` → `provisional` → `confirmed` → `completed`.

Op een sprintweekend is het verwachte verloop `waiting_for_sprint_qualifying` → `collecting` → `provisional` → `confirmed` voor de Sprint. Nadat de Sprint is afgelopen, wordt de Sprint-startopstelling gewist en gaat de sensor naar `waiting_for_qualifying` voor de Race-startopstelling. Nadat de Race is afgelopen, gaat de sensor naar `completed`.

Wanneer een nieuw raceweekend wordt gedetecteerd, wist de sensor de vorige startopstelling, zet de coureursrijen opnieuw, en begint te wachten op de relevante kwalificatiesessie. Replay Mode vervangt of wist de live Starting Grid-sensor niet, dus het afspelen van een oudere sessie zal de huidige of aankomende weekendstartopstelling niet overschrijven.

Als Home Assistant voor het eerst verbinding maakt nadat een Sprint of Race is begonnen en de live feed dubbele startposities bevat, controleert de sensor één keer de pre-start tijdgeschiedenis van de sessie. Hij keert alleen terug naar `confirmed` wanneer die geschiedenis de duplicaat oplost. Als de geschiedenis niet beschikbaar of niet eenduidig is, blijft de sensor op `unavailable` totdat de live feed een ondubbelzinnige startopstelling levert.

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `status` | string | Dezelfde waarde als de sensortoestand |
| `grid_context` | string | `sprint`, `race`, of `none`, afhankelijk van de start waarop de startopstelling van toepassing is |
| `weekend_key` | string | Weekendidentificatie gebruikt om herstelde gegevens te beperken tot het huidige raceweekend |
| `weekend_format` | string | `normal`, `sprint`, of `unknown` |
| `meeting_name` | string | Naam van het raceweekend |
| `session_key` | string | Bronsessie-identificatie indien beschikbaar |
| `source_session_name` | string | Sessie gebruikt om de huidige startopstelling op te bouwen, zoals `Sprint Qualifying`, `Qualifying`, `Sprint`, of `Race` |
| `target_session_name` | string | Sessie waarop de startopstelling van toepassing is, zoals `Sprint` of `Race` |
| `source` | string | `live_timing_qualifying`, `live_timing_archive`, `live_timing_gridpos`, of `null` |
| `source_updated_at` | string | ISO-8601-tijdstempel voor de laatste bronupdate |
| `cleared_at` | string | ISO-8601-tijdstempel waarop de startopstelling werd gewist |
| `cleared_reason` | string | Reden waarom de startopstelling werd gewist, zoals `new_weekend`, `sprint_completed`, `race_completed`, of `ambiguous_grid_position` |
| `grid_count` | number | Aantal coureurs in de startopstelling |
| `grid` | list | Geordende rijen van de startopstelling |

### `grid` items {/* #grid-entries */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `grid_position` | number | Positie in de startopstelling |
| `qualifying_position` | number | Oorspronkelijke kwalificatiepositie |
| `racing_number` | string | Autonummer |
| `tla` | string | Driver TLA |
| `driver_name` | string | Rijdersnaam |
| `team_name` | string | Teamnaam |
| `team_color` | string | Teamkleur |
| `qualifying_time` | string | Beste kwalificatietijd gebruikt voor de rij op de startopstelling |
| `qualifying_time_secs` | number | Beste kwalificatietijd in seconden |
| `qualifying_segment` | string | Q/SQ-segment, zoals `Q3` of `SQ3` |
| `qualifying_lap` | number | Rondenummer voor de kwalificatietijd |
| `segment_times` | list | Segmenttijdgegevens gebruikt om de rij af te leiden |
| `grid_delta` | number | Verschil tussen startpositie en kwalificatiepositie |
| `changed_from_qualifying` | boolean | True wanneer straffen of gridwijzigingen de coureur hebben verplaatst |
| `source` | string | Bron gebruikt voor deze startrij |
| `grid_context` | string | `sprint` of `race` |

:::info
De startopstelling is voorlopig wanneer deze is opgebouwd uit kwalificatietijden en bevestigd wanneer de definitieve startgridgegevens beschikbaar komen. Het `grid`-attribuut wordt gemarkeerd als niet-opgeslagen om te voorkomen dat grote raceweekendgegevens in de Home Assistant-recorder worden opgeslagen.
:::

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="starting-grid" />
