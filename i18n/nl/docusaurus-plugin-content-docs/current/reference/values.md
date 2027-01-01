---
id: values
title: "Statuswaarden en terminologie"
description: "Raadpleeg F1 Sensor-baanvlaggen, sessiefasen, bandensamenstellingen en timingmodi."
---

Gebruik deze exacte waarden in voorwaarden en sjablonen. Home Assistant kan de labels vertalen die je in de interface ziet.

## Bandensamenstellingen {/* #tyre-compounds */}

| Waarde | Kort | Kleur | Beschrijving |
| --- | --- | --- | --- |
| `SOFT` | S | `#FF0000` (rood) | Zachte compound - snelst, minst duurzaam |
| `MEDIUM` | M | `#FFFF00` (geel) | Medium compound - uitgebalanceerde prestaties |
| `HARD` | H | `#FFFFFF` (wit) | Harde compound - langzaamst, meest duurzaam |
| `INTERMEDIATE` | I | `#00FF00` (groen) | Intermediate - lichte regencondities |
| `WET` | W | `#0000FF` (blauw) | Volledig nat - zware regencondities |


## Baanstatus {/* #track-status */}

| Waarde | Beschrijving |
| --- | --- |
| `CLEAR` | Normale racecondities, groene vlag |
| `YELLOW` | Gele vlag - voorzichtigheid, gevaar op de baan |
| `VSC` | Virtual Safety Car ingezet |
| `SC` | Safety Car ingezet |
| `RED` | Rode vlag - sessie stilgelegd |


## Sessiestatus {/* #session-status */}

| Waarde | Beschrijving |
| --- | --- |
| `pre` | Voor de sessie, doorgaans 60-15 minuten voor de start |
| `live` | Sessie is actief (lichten uit voor de race) |
| `suspended` | Sessie tijdelijk onderbroken |
| `break` | Pauze tussen sessiedelen |
| `finished` | Sessie is voltooid |
| `finalised` | Resultaten zijn definitief vastgesteld |
| `ended` | Sessie is beëindigd |

**Typische overgangsvolgorde:** `pre` → `live` → `suspended` ↔ `live` → `finished` → `finalised` → `ended`


## Huidige sessietypes {/* #current-session-types */}

| Waarde | Beschrijving |
| --- | --- |
| `Practice 1` | Eerste oefensessie |
| `Practice 2` | Tweede oefensessie |
| `Practice 3` | Derde oefensessie |
| `Qualifying` | Kwalificatiesessie |
| `Sprint Qualifying` | Sprintkwalificatie/shootout |
| `Sprint` | Sprintrace |
| `Race` | Hoofdrace |
| `unknown` | Sessietype niet bepaald |


## Live Timing-modus {/* #live-timing-mode */}

| Waarde | Beschrijving |
| --- | --- |
| `idle` | Geen actieve sessie, verbinding inactief |
| `live` | Verbonden met de live F1-timingfeed |
| `replay` | Afspelen van opgenomen sessiegegevens |


## Rijderstatus (in driver_positions) {/* #driver-status-in-driver_positions */}

| Waarde | Beschrijving |
| --- | --- |
| `on_track` | Rijder bevindt zich momenteel op de baan |
| `pit_in` | Rijder bevindt zich in de pitstraat |
| `pit_out` | Rijder heeft zojuist de pits verlaten |
| `out` | Rijder is opgegeven of gestopt |


## Rechtdoor-modus (reglement 2026) {/* #straight-mode-2026-regulation */}

| Waarde | Beschrijving |
| --- | --- |
| `normal_grip` | Normale aerodynamische configuratie toegestaan op rechte stukken |
| `low_grip` | Beperkte aerodynamische configuratie op rechte stukken |
| `disabled` | Rechtdoor-modus is uitgeschakeld of het evenement heeft geen aangewezen activatiezones |
| `unavailable` | De huidige sessie is beëindigd of toestemming kan niet worden vastgesteld op basis van de beschikbare gegevens |



## Gerelateerde verwijzingen {/* #related-references */}

- [Live data-entiteiten](/entities/live-data)
- [Apparaattriggers](/reference/device-triggers)
