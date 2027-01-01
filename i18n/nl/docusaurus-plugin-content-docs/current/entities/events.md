---
id: events
title: "Evenementen"
description: "Gebruik Grand Prix-podium-, Race Control-, incident- en favoriete-coureurgebeurtenissen in Home Assistant-automatiseringen."
---

Gebruik een gebeurtenistrigger om te reageren op afzonderlijke updates, zelfs wanneer twee berichten dezelfde tekst hebben. Kies een [apparaattrigger](/reference/device-triggers) als je de visuele editor verkiest.

Houd de entiteiten geselecteerd die door je automatiseringen worden gebruikt. Het toevoegen van een Race Control-module aan de kaart schakelt openbare gebeurtenislevering niet in. [Bekijk hoe kaartgegevens en sensoren samenwerken](/features/card-data-and-sensors).

## Home Assistant-gebeurtenissen {/* #home-assistant-events */}

| Je hebt nodig | Gebruik |
| --- | --- |
| De winnaar en het podium van een gepubliceerd Grand Prix-resultaat | `f1_sensor_race_summary` |
| Elk officieel Race Control-bericht | `f1_sensor_race_control_event` |
| De fase, betrouwbaarheid of update van een incident | `f1_sensor_incident` |
| De positie, pitstop of uitvalwijzigingen van de geselecteerde coureur | `f1_sensor_favorite_driver_event` |
| Een eenvoudige actieve/inactieve voorwaarde | De bijbehorende [entiteit](/reference/overview) |
| Een trigger geselecteerd in de visuele editor | [Apparaattriggers](/reference/device-triggers) |

Dit zijn gebeurtenistypen van de eventbus, geen `event.*` entiteits-ID's. Luister in **Ontwikkelaarstools > Gebeurtenissen** naar een gebeurtenistype tijdens een geschikte live- of replay-sessie om de payload van je installatie te bekijken.

:::info[Timing en herhaalde gebeurtenissen]
Live gebeurtenissen volgen de geconfigureerde [Live Delay](/features/live-delay). Terugspoelen in [Replay Mode](/features/replay-mode) kan timinggebeurtenissen zoals Race Control-berichten herhalen. Voor gebeurtenistypen met een `entry_id`, filter dat veld als je meerdere F1 Sensor-invoeren gebruikt.
:::

## Gebeurtenisstromen {/* #event-streams */}

### Grand Prix-podium {/* #grand-prix-podium */}

Schakel [Last Race Results](/entities/last-race-results) in om `f1_sensor_race_summary` eenmaal per Grand Prix voor die integratie-invoer te ontvangen. F1 Sensor gebruikt de normale updates van de sensor en wacht tot Jolpica alle drie de podiumplaatsen voor de huidige race publiceert. [Live Delay](/features/live-delay) start wanneer F1 Sensor het volledige podium voor het eerst ontvangt. De tijd die wordt gewacht op een actief seizoensschema om de race te bevestigen, telt mee voor die vertraging. Het kan bij Jolpica langer duren om het resultaat te publiceren dan de door jou ingestelde vertraging.

Als je de sensor inschakelt nadat een podium al is gepubliceerd, beginnen meldingen pas bij de volgende GP. Dit geldt ook wanneer je de sensor na een onderbreking weer inschakelt. Vernieuwen, opnieuw verbinden en herstarts van Home Assistant herhalen een afgeleverd podium niet. [No Spoiler Mode](/features/no-spoiler-mode) en Replay onderdrukken podiummeldingen, inclusief alles wat nog wacht op Live Delay. Een onderdrukt podium blijft stil wanneer je terugkeert naar live timing. Door het historische archief te bladeren activeert geen melding.

| Veld | Betekenis |
| --- | --- |
| `entry_id` | F1 Sensor-integratie-invoer die het evenement heeft gepubliceerd |
| `race_id`, `season`, `round` | Stabiele race-id zoals `2027-1`, plus het seizoen en de ronde als getallen |
| `race_name` | Gepubliceerde Grand Prix-naam |
| `winner` | De coureur op de eerste plaats |
| `podium` | Drie coureurs in volgorde van finish, van P1 tot en met P3 |

Elke coureur heeft een numerieke `position`, een `driver_id` en een `driver_name`. De velden `driver_code` en `constructor_name` kunnen leeg zijn. Zie [Grand Prix-podiummelding](/automation#grand-prix-podium-notification) voor een werkende automatisering.

### Incident op het circuit {/* #on-track-incident */}

F1 Sensor publiceert waarschijnlijke stilstaande-auto- en incidentwijzigingen op het circuit onder het evenementtype `f1_sensor_incident`.
Gebruik dit evenement voor meldingen en automatiseringen die afzonderlijke wijzigingen in de incidentlevenscyclus volgen.

Zie [Incident Detection](/features/incident-detection) voor het volledige gedrag voor de gebruiker.

:::warning[Geen crashdetectie]
Het evenement beschrijft een waarschijnlijk stilstaande auto of een incident op het circuit. Het garandeert niet dat er een crash is gebeurd. Houd de meldingstekst neutraal, tenzij Race Control expliciet meer zegt.
:::

Wanneer F1TV Auth is geconfigureerd en extra live-autogegevens beschikbaar zijn, kan F1 Sensor ook eerdere `candidate`-evenementen publiceren op basis van beweging van de auto bij lage snelheid, gecorreleerd met een gele vlag, Virtual Safety Car, Safety Car of rode vlag-context. Deze kandidaten zijn nuttig voor geavanceerde automatiseringen, maar ze zijn geen bevestigde incidenten totdat openbare timing of Race Control sterker bewijs levert.

Wanneer Track Map-gegevens beschikbaar zijn, kan het evenement nuttige `location`-context bevatten, zoals positie-status en sector. Locatievelden kunnen `null` zijn wanneer er geen verse context beschikbaar is.

**Fasen**

| Fase | Betekenis |
| --- | --- |
| `candidate` | Vroege mogelijke incidentmelding. Normaal gesproken nuttig voor geavanceerde automatiseringen, niet voor standaard pushmeldingen |
| `confirmed` | Sterk genoeg bewijs voor een incidentmelding op het circuit |
| `updated` | Nieuwe informatie voor hetzelfde `incident_id`, zoals hogere zekerheid |
| `cleared` | Het incident lijkt voorbij te zijn |

**Zekerheid**

| Zekerheid | Betekenis |
| --- | --- |
| `low` | Zwak of vroeg signaal, normaal niet zichtbaar voor de gebruiker |
| `medium` | Redelijke kandidaat voor een incident, zoals een stilstaande auto die niet in de pitstraat staat of een op authenticatie gebaseerde kandidaat bij lage snelheid met vlagcontext |
| `high` | Sterke context, zoals stilstaande timinggegevens in combinatie met een gele vlag, Safety Car, rode vlag of Race Control-context |

#### Evenementvelden {/* #event-fields */}

| Veld | Type | Gebruik |
| --- | --- | --- |
| `entry_id` | string | Beperk een automatisering tot één F1 Sensor-invoer |
| `incident_id` | string | Updates voor hetzelfde incident correleren |
| `phase` | string | Filter op kandidaat-, bevestigde, bijgewerkte of opgeheven gebeurtenissen |
| `confidence` | string | Filter gebeurtenissen met lage, gemiddelde of hoge betrouwbaarheid |
| `driver` | object | Coureursnummer, afkorting, naam en team |
| `session` | object | Meeting, sessienaam en sessietype in kleine letters |
| `location` | object | Optionele positiecontext; velden kunnen null of verouderd zijn |

#### Voorbeeldpayload {/* #example-payload */}

```yaml
event_type: f1_sensor_incident
data:
  entry_id: "abc123"
  incident_id: "2026-miami-race-10-2026-05-03T20:14:22Z"
  phase: "confirmed"
  confidence: "high"
  reason: "timing_stopped_with_race_control"
  driver:
    racing_number: "10"
    tla: "GAS"
    name: "Pierre Gasly"
    team: "Alpine"
  session:
    meeting_name: "Miami Grand Prix"
    session_name: "Race"
    session_type: "race"
  track_status:
    status: "YELLOW"
    message: "Yellow"
  race_control:
    message: "DOUBLE YELLOW IN TURN 7"
    category: "Flag"
    flag: "DOUBLE YELLOW"
  location:
    status: "OnTrack"
    source: "live"
    stale: false
    confidence: "high"
    description: "on track, sector 2"
    sector: 2
    corner: null
    pit_lane: false
    track_segment: 42
    distance_to_track: 4.2
    updated_at: "2026-05-03T20:14:27Z"
  signals:
    - "timing_stopped"
    - "race_control_yellow"
    - "track_map_location"
  started_at: "2026-05-03T20:14:22Z"
  updated_at: "2026-05-03T20:14:28Z"
  data_quality: "live"
```

Gebruik `phase`, `confidence`, `session.session_type` en `driver.tla` als de belangrijkste automatiseringsvelden. `session.session_type` gebruikt waarden in kleine letters zoals `race`, `sprint`, `qualifying`, `practice`, `testing` of `unknown`. De payload gebruikt neutrale namen, zodat deze stilgevallen auto's, spins, technische defecten en andere waarschijnlijke incidenten op de baan kan weergeven zonder ze botsingen te noemen.

Het object `location` is optionele context. De velden kunnen `null` zijn wanneer Track Map-context niet beschikbaar is. Beschouw `location.stale: true` of `location.confidence: low` alleen als informatief.

### Gebeurtenis versus sensor {/* #event-vs-sensor */}

Gebruik `f1_sensor_incident` wanneer je één melding per incidentupdate wilt. Gebruik [`binary_sensor.f1_on_track_incident`](/entities/on-track-incident) wanneer je een dashboardindicator of een eenvoudige statustrigger wilt zolang er een bevestigd incident actief is.

### Race Control {/* #race-control */}

Race Control-berichten zijn beschikbaar zowel als een **sensor** als als **events** in Home Assistant.
Gebeurtenissen worden gepubliceerd onder het gebeurtenistype `f1_sensor_race_control_event` en dienen als een realtime aanvulling op de Race Control-sensor.

Ze bevatten vlaggen, stewardsnotities, incidentrapporten en andere live communicatie van Race Control.

#### Voorbeeldpayloads {/* #example-payloads */}
```yaml
event_type: f1_sensor_race_control_event
data:
  message:
    Utc: "2025-09-19T12:40:18"
    Category: Flag
    Flag: CLEAR
    Scope: Sector
    Sector: 6
    Message: CLEAR IN TRACK SECTOR 6
  received_at: "2025-09-19T12:40:44+00:00"
origin: LOCAL
time_fired: "2025-09-19T12:40:44.106956+00:00"

event_type: f1_sensor_race_control_event
data:
  message:
    Utc: "2025-09-19T12:40:07"
    Category: Flag
    Flag: YELLOW
    Scope: Sector
    Sector: 6
    Message: YELLOW IN TRACK SECTOR 6
  received_at: "2025-09-19T12:40:44+00:00"

event_type: f1_sensor_race_control_event
data:
  message:
    Utc: "2025-09-19T12:40:06"
    Category: Other
    Message: INCIDENT INVOLVING CAR 81 (PIA) NOTED - YELLOW FLAG INFRINGEMENT
  received_at: "2025-09-19T12:40:44+00:00"
```
:::info
Race Control wordt nu zowel beschikbaar gesteld als een [sensor](/entities/race-control) (voor dashboards en geschiedenis) als als gebeurtenissen (voor realtime automatiseringen en triggers).
Gebeurtenissen blijven beschikbaar als aanvullende triggerbron met lage latentie naast de sensor.

Zie de pagina [Automatisering](/automation) voor voorbeelden van automatiseringen die deze gebeurtenissen gebruiken.
:::

### Race Control versus incidentgebeurtenissen {/* #race-control-vs-incident-events */}

Race Control-gebeurtenissen sturen officiële berichten door zodra ze binnenkomen. Incidentgebeurtenissen combineren stilgevallen-auto- en trackcontext tot een neutrale waarschuwingslevenscyclus met fasen en betrouwbaarheid.

### Favoriete coureur {/* #favorite-driver */}

`f1_sensor_favorite_driver_event` volgt de coureur die is geselecteerd in `select.f1_favorite_driver`. Schakel **Favoriete coureur** in bij de integratieopties en selecteer een coureur voordat je deze gebeurtenissen gebruikt. Ze gelden alleen voor de configuratie-entry van F1 Sensor.

| `event_type` waarde | Betekenis |
| --- | --- |
| `position_gained` | Het positienummer van de coureur daalt |
| `position_lost` | Het positienummer van de coureur stijgt |
| `entered_pits` | De coureur bevindt zich nu in de pitstraat |
| `exited_pits` | De coureur bevindt zich nu buiten de pitstraat |
| `retired` | De coureur wordt als opgegeven gemarkeerd |

Een positiewijziging kan het gevolg zijn van timingcorrecties of pitactiviteit; dit betekent niet dat er op de baan is ingehaald. Het selecteren van een andere coureur genereert deze wijzigingsgebeurtenissen zelf niet.

| payloadveld | Type | Beschrijving |
| --- | --- | --- |
| `entry_id` | string | F1 Sensor-configuratie-entry |
| `event_type` | string | Een van de hierboven genoemde wijzigingstypen |
| `driver` | object | Huidige genormaliseerde drivergegevens |
| `previous` | object | Drivergegevens vóór de wijziging |
| `current` | object | Drivergegevens na de wijziging, ook beschikbaar als `driver` |

De driverobjecten gebruiken de velden in de [Favorite Driver-referentie](/entities/favorite-driver#attributes), zonder het aparte `selected`-veld van de sensor. Gebruik de [Drivers-apparaattriggers](/reference/device-triggers#drivers-device) als je de ruwe payload niet hoeft te inspecteren.

## Andere evenementtypen {/* #future-event-streams */}

De hierboven gedocumenteerde evenementtypen zijn de ondersteunde startpunten voor deze automatiseringen. Gebruik hun exacte namen en velden; leid geen nieuw evenementtype af op basis van een entiteitsnaam.
