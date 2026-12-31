---
id: values
title: "Tillståndsvärden och terminologi"
description: "Slå upp F1 Sensors banflaggor, sessionsfaser, gummiblandningar och timinglägen."
---

Använd dessa exakta värden i villkor och mallar. Home Assistant kan översätta etiketterna du ser i gränssnittet.

## Gummiblandningar {/* #tyre-compounds */}

| Värde | Kort | Färg | Beskrivning |
| --- | --- | --- | --- |
| `SOFT` | S | `#FF0000` (röd) | Mjuk blandning – snabbast, minst hållbar |
| `MEDIUM` | M | `#FFFF00` (gul) | Mediumblandning – balanserad prestanda |
| `HARD` | H | `#FFFFFF` (vit) | Hård blandning – långsammast, mest hållbar |
| `INTERMEDIATE` | I | `#00FF00` (grön) | Mellanvädersdäck – lätt regn |
| `WET` | W | `#0000FF` (blå) | Regndäck – kraftigt regn |


## Banstatus {/* #track-status */}

| Värde | Beskrivning |
| --- | --- |
| `CLEAR` | Normala tävlingsförhållanden, grön flagga |
| `YELLOW` | Gul flagga – försiktighet, fara på banan |
| `VSC` | Virtual Safety Car aktiverad |
| `SC` | Safety Car ute |
| `RED` | Röd flagga – sessionen stoppad |


## Sessionsstatus {/* #session-status */}

| Värde | Beskrivning |
| --- | --- |
| `pre` | Före sessionen, normalt 60–15 minuter före start |
| `live` | Sessionen är aktiv (släckta startljus för lopp) |
| `suspended` | Sessionen tillfälligt stoppad |
| `break` | Paus mellan sessionsdelar |
| `finished` | Sessionen är klar |
| `finalised` | Resultaten har fastställts |
| `ended` | Sessionen har avslutats |

**Typiskt övergångsförlopp:** `pre` → `live` → `suspended` ↔ `live` → `finished` → `finalised` → `ended`


## Aktuella sessionstyper {/* #current-session-types */}

| Värde | Beskrivning |
| --- | --- |
| `Practice 1` | Första träningspasset |
| `Practice 2` | Andra träningspasset |
| `Practice 3` | Tredje träningspasset |
| `Qualifying` | Kvalsession |
| `Sprint Qualifying` | Sprintkval/shootout |
| `Sprint` | Sprintlopp |
| `Race` | Huvudlopp |
| `unknown` | Sessionstypen är inte fastställd |


## Livetimingläge {/* #live-timing-mode */}

| Värde | Beskrivning |
| --- | --- |
| `idle` | Ingen aktiv session, anslutningen inaktiv |
| `live` | Ansluten till F1:s livetimingflöde |
| `replay` | Spelar upp inspelade sessionsdata |


## Förarstatus (i driver_positions) {/* #driver-status-in-driver_positions */}

| Värde | Beskrivning |
| --- | --- |
| `on_track` | Föraren är på banan |
| `pit_in` | Föraren är i depågatan |
| `pit_out` | Föraren har precis lämnat depån |
| `out` | Föraren har brutit eller stannat |


## Straight Mode (2026 års regler) {/* #straight-mode-2026-regulation */}

| Värde | Beskrivning |
| --- | --- |
| `normal_grip` | Normal aerodynamisk konfiguration tillåten på raksträckor |
| `low_grip` | Begränsad aerodynamisk konfiguration på raksträckor |
| `disabled` | Straight Mode är avstängt eller tävlingen saknar utsedda aktiveringszoner |
| `unavailable` | Aktuell session är avslutad eller tillåtelsen kan inte fastställas utifrån tillgängliga data |



## Relaterade referenser {/* #related-references */}

- [Livedataentiteter](/entities/live-data)
- [Enhetsutlösare](/reference/device-triggers)
