---
id: events
title: Händelser
description: Använd händelser för Grand Prix-podium, tävlingsledning, incidenter och favoritförare i Home Assistant-automationer.
---

Använd en händelseutlösare för att reagera på enskilda uppdateringar även när två meddelanden har samma text. Välj en [enhetsutlösare](/reference/device-triggers) om du föredrar den visuella redigeraren.

Behåll entiteterna som dina automationer använder valda. Att lägga till en Race Control-modul i kortet aktiverar inte offentlig händelseleverans. [Se hur kortdata och sensorer samverkar](/features/card-data-and-sensors).

## Home Assistant-händelser {/* #home-assistant-events */}

| Du behöver | Använd |
| --- | --- |
| Vinnaren och podiet från ett publicerat Grand Prix-resultat | `f1_sensor_race_summary` |
| Varje officiellt meddelande från tävlingsledningen | `f1_sensor_race_control_event` |
| En incidents fas, tillförlitlighet eller uppdatering | `f1_sensor_incident` |
| Den valda förarens positions-, depå- eller brytningsförändringar | `f1_sensor_favorite_driver_event` |
| Ett enkelt aktivt/inaktivt villkor | Motsvarande [entitet](/reference/overview) |
| En utlösare som väljs i den visuella redigeraren | [Enhetsutlösare](/reference/device-triggers) |

Detta är händelsetyper på händelsebussen, inte entitets-ID:n av typen `event.*`. Lyssna på en händelsetyp i **Utvecklarverktyg > Händelser** under en lämplig live- eller återuppspelningssession för att granska data från din installation.

:::info[Tidpunkt och upprepade händelser]
Livehändelser följer konfigurerad [Live Delay](/features/live-delay). Tillbakaspolning i [Replay Mode](/features/replay-mode) kan upprepa tidtagningshändelser som meddelanden från tävlingsledningen. För händelsetyper med `entry_id`, filtrera på fältet om du använder flera F1 Sensor-poster.
:::

## Händelseflöden {/* #event-streams */}

### Grand Prix-podium {/* #grand-prix-podium */}

Aktivera [Last Race Results](/entities/last-race-results) för att få `f1_sensor_race_summary` en gång per Grand Prix för integrationsposten. F1 Sensor använder sensorns vanliga uppdateringar och väntar på att Jolpica publicerar alla tre pallplatser för aktuellt lopp. [Live Delay](/features/live-delay) börjar när F1 Sensor först tar emot det fullständiga podiet. Väntetid för att en aktiv säsongskalender ska bekräfta loppet räknas in i fördröjningen. Jolpica kan ta längre tid på sig att publicera resultatet än den fördröjning du anger.

Om du aktiverar sensorn efter att ett podium publicerats börjar aviseringarna med nästa GP. Det gäller också när du aktiverar sensorn igen efter ett uppehåll. Uppdateringar, återanslutningar och omstarter av Home Assistant upprepar inte ett levererat podium. [No Spoiler Mode](/features/no-spoiler-mode) och återuppspelning undertrycker podiumaviseringar, även sådana som väntar på Live Delay. Ett undertryckt podium förblir tyst när du återgår till livetidtagning. Att bläddra i historikarkivet utlöser ingen avisering.

| Fält | Betydelse |
| --- | --- |
| `entry_id` | F1 Sensor-integrationspost som publicerade händelsen |
| `race_id`, `season`, `round` | Stabil loppidentifierare som `2027-1`, samt säsong och omgång som tal |
| `race_name` | Publicerat Grand Prix-namn |
| `winner` | Föraren på första plats |
| `podium` | Tre förare i målordning, P1 till P3 |

Varje förare har numerisk `position`, `driver_id` och `driver_name`. Fälten `driver_code` och `constructor_name` kan vara tomma. Se [Grand Prix-podiumavisering](/automation#grand-prix-podium-notification) för en fungerande automation.

### Incident på banan {/* #on-track-incident */}

F1 Sensor publicerar förändringar för sannolikt stillastående bilar och incidenter på banan under händelsetypen `f1_sensor_incident`.
Använd händelsen för aviseringar och automationer som följer enskilda förändringar i incidenters livscykel.

Se [Incidentdetektering](/features/incident-detection) för det fullständiga användarbeteendet.

:::warning[Inte kraschdetektering]
Händelsen beskriver en sannolikt stillastående bil eller incident på banan. Den garanterar inte att en krasch har inträffat. Håll aviseringstexten neutral om inte tävlingsledningen uttryckligen säger mer.
:::

När F1TV Auth är konfigurerat och extra bildata finns i realtid kan F1 Sensor också publicera tidigare `candidate`-händelser från bilrörelser i låg hastighet som kopplas till gulflagg, Virtual Safety Car, Safety Car eller rödflagg. Kandidaterna är användbara för avancerade automationer, men är inte bekräftade incidenter förrän offentlig tidtagning eller tävlingsledningen ger starkare belägg.

När Track Map-data finns kan händelsen innehålla användbart `location`-sammanhang som positionsstatus och sektor. Platsfält kan vara `null` när färskt sammanhang saknas.

**Faser**

| Fas | Betydelse |
| --- | --- |
| `candidate` | Tidig möjlig incident. Vanligen användbar för avancerade automationer, inte vanliga pushaviseringar |
| `confirmed` | Tillräckligt starka belägg för en incidentavisering |
| `updated` | Ny information för samma `incident_id`, till exempel högre tillförlitlighet |
| `cleared` | Incidenten verkar vara över |

**Tillförlitlighet**

| Tillförlitlighet | Betydelse |
| --- | --- |
| `low` | Svag eller tidig signal, normalt inte användarsynlig |
| `medium` | Rimlig incidentkandidat, till exempel en stillastående bil utanför depågatan eller en autentiseringsbaserad låghastighetskandidat med flaggsammanhang |
| `high` | Starkt sammanhang, till exempel tidtagningsdata om stillastående bil kombinerat med gulflagg, Safety Car, rödflagg eller tävlingsledningsinformation |

#### Händelsefält {/* #event-fields */}

| Fält | Typ | Användning |
| --- | --- | --- |
| `entry_id` | sträng | Begränsa en automation till en F1 Sensor-post |
| `incident_id` | sträng | Koppla ihop uppdateringar för samma incident |
| `phase` | sträng | Filtrera candidate-, confirmed-, updated- eller cleared-händelser |
| `confidence` | sträng | Filtrera tillförlitligheten low, medium eller high |
| `driver` | objekt | Förarnummer, förkortning, namn och stall |
| `session` | objekt | Evenemang, sessionsnamn och sessionstyp med gemener |
| `location` | objekt | Valfritt positionssammanhang; fält kan vara null eller inaktuella |

#### Exempel på händelsedata {/* #example-payload */}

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

Använd `phase`, `confidence`, `session.session_type` och `driver.tla` som huvudsakliga automationsfält. `session.session_type` använder gemena värden som `race`, `sprint`, `qualifying`, `practice`, `testing` eller `unknown`. Händelsedata använder neutrala namn så att de kan representera stillastående bilar, snurrningar, tekniska fel och andra sannolika banincidenter utan att kalla dem krascher.

Objektet `location` är valfritt sammanhang. Dess fält kan vara `null` när Track Map-sammanhang saknas. Behandla `location.stale: true` eller `location.confidence: low` endast som information.

### Händelse eller sensor {/* #event-vs-sensor */}

Använd `f1_sensor_incident` när du vill ha en avisering per incidentuppdatering. Använd [`binary_sensor.f1_on_track_incident`](/entities/on-track-incident) när du vill ha en dashboardindikator eller en enkel tillståndsutlösare medan någon bekräftad incident är aktiv.

### Tävlingsledning {/* #race-control */}

Tävlingsledningens meddelanden finns både som **sensor** och som **händelser** i Home Assistant.
Händelser publiceras under händelsetypen `f1_sensor_race_control_event` och kompletterar Race Control-sensorn i realtid.

De omfattar flaggor, domarnoteringar, incidentrapporter och annan kommunikation från tävlingsledningen i realtid.

#### Exempel på händelsedata {/* #example-payloads */}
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
Race Control exponeras nu både som [sensor](/entities/race-control) (för dashboards och historik) och som händelser (för automationer och utlösare i realtid).
Händelser finns kvar som en kompletterande utlösarkälla med låg fördröjning vid sidan av sensorn.

Se sidan [Automation](/automation) för exempel på automationer med dessa händelser.
:::

### Tävlingslednings- och incidenthändelser {/* #race-control-vs-incident-events */}

Tävlingsledningshändelser vidarebefordrar officiella meddelanden när de kommer. Incidenthändelser kombinerar stillastående bilar och bansammanhang till en neutral aviseringslivscykel med faser och tillförlitlighet.

### Favoritförare {/* #favorite-driver */}

`f1_sensor_favorite_driver_event` följer föraren vald i `select.f1_favorite_driver`. Aktivera **Favorite driver** i integrationsalternativen och välj en förare innan du använder händelserna. De är begränsade till F1 Sensor-konfigurationsposten.

| Värde för `event_type` | Betydelse |
| --- | --- |
| `position_gained` | Förarens positionsnummer minskar |
| `position_lost` | Förarens positionsnummer ökar |
| `entered_pits` | Föraren övergår till att vara i depågatan |
| `exited_pits` | Föraren övergår till att vara utanför depågatan |
| `retired` | Föraren övergår till bruten |

En positionsförändring kan bero på tidtagningskorrigeringar eller depåaktivitet; den fastställer inte en omkörning på banan. Att välja en annan förare skickar inte i sig dessa förändringshändelser.

| Datafält | Typ | Beskrivning |
| --- | --- | --- |
| `entry_id` | sträng | F1 Sensor-konfigurationspost |
| `event_type` | sträng | En av förändringstyperna ovan |
| `driver` | objekt | Aktuella normaliserade förardata |
| `previous` | objekt | Förardata före ändringen |
| `current` | objekt | Förardata efter ändringen, exponeras även som `driver` |

Förarobjekten använder fälten i [referensen för favoritförare](/entities/favorite-driver#attributes), utan sensorns separata `selected`-fält. Använd [enhetsutlösarna för Drivers](/reference/device-triggers#drivers-device) om du inte behöver granska rådata.

## Andra händelsetyper {/* #future-event-streams */}

De dokumenterade händelsetyperna ovan är de stödda utgångspunkterna för dessa automationer. Använd exakta namn och fält; härled inte en ny händelsetyp från ett entitetsnamn.
