---
id: automation
title: Automatisera din racehelg
description: Börja med en färdig F1-blueprint, välj en enhetsutlösare eller kopiera ett avgränsat automationsexempel för Home Assistant.
---

Välj en blueprint för en färdig automation. Om du vill välja egna åtgärder börjar du med en [enhetsutlösare](#build-a-device-automation).

Behåll de entiteter som automationen läser valda i F1 Sensor. [Automatiska kortdata](/features/card-data-and-sensors) kan förse en dashboard med data även när en entitet saknas. Vid uppgradering behålls befintliga sensorval, uppdateringar och händelseleverans.

## Välj utgångspunkt {/* #choose-your-starting-point */}

- [Ändra belysningen med banflaggorna](/blueprints/track-status-light)
- [Få officiella meddelanden från tävlingsledningen](/blueprints/race-control-notifications)
- [Få aviseringar om bilar som sannolikt har stannat](/blueprints/incident-notifications)
- [Pausa och återuppta återspelningen med din TV](/blueprints/replay-sync)

## Skapa en enhetsautomation {/* #build-a-device-automation */}

1. Öppna **Inställningar > Enheter och tjänster > Enheter** i Home Assistant.
2. Välj den F1 Sensor-enhet som innehåller de data du behöver, till exempel **Session** för flaggor eller **Drivers** för din favoritförare.
3. Skapa en automation och lägg till rätt enhetsutlösare.
4. Lägg till eventuella villkor, till exempel att den bara ska köras när du är hemma eller tittar på TV.
5. Lägg till åtgärden, spara och kontrollera automationsspårningen efter motsvarande händelse.

Endast utlösare som har en bakomliggande entitet visas. Om en utlösare saknas kontrollerar du de aktiverade funktionerna i [Konfiguration](/getting-started/add-integration).

:::tip[Anpassa till din sändning]
Konfigurera [Live Delay](/features/live-delay) innan du förlitar dig på liveaviseringar eller belysning. Använd [Replay Mode](/features/replay-mode) när du tittar på en inspelning. Om du spolar tillbaka kan historiska aviseringar utlösas igen.
:::

## Vilken enhet har utlösaren? {/* #device-automation-triggers */}

- <span id="race-device" />[Race](/reference/device-triggers#race-device) markerar början och slutet på raceveckan.
- <span id="session-device" />[Session](/reference/device-triggers#session-device) omfattar flaggor, säkerhetsbil, formationsstart, incidenter och omkörningsläge. **Session live** utlöses när passets status ändras till `live`.
- <span id="officials-device" />[Officials](/reference/device-triggers#officials-device) omfattar tävlingsledning, FIA-dokument och utredningar.
- <span id="drivers-device" />[Drivers](/reference/device-triggers#drivers-device) erbjuder teamradiomeddelanden och fem utlösare för favoritföraren.
- <span id="system-device" />[System](/reference/device-triggers#system-device) följer anslutningen till livetidtagningen.

Se [F1 Sensor-åtgärder](/reference/actions) för att rensa loggar och begära en radiotranskribering.

## YAML-exempel {/* #yaml-examples */}

Öppna automationens YAML-redigerare för att använda exemplen nedan. Ersätt `notify.mobile_app_your_phone`, scennamn och entitets-ID:n med dem från din installation. Befintliga entitets-ID:n kan skilja sig från standard-ID:na i den här dokumentationen.

| Exempel | Utlösare |
| --- | --- |
| [Påminnelse om racevecka](#notify-when-race-week-begins) | Raceveckan blir aktiv |
| [Påminnelse om pass](#reminder-before-a-session-starts) | Kalenderhändelsen börjar om 30 minuter |
| [Grand Prix-pallen](#grand-prix-podium-notification) | Jolpica publicerar de tre främsta i aktuellt GP |
| [Passet är live](#session-goes-live) | Passets status blir `live` |
| [Formationsstart](#race-about-to-start--formation-lap) | Formationsstarten blir redo |
| [Säkerhetsbil](#safety-car-deployed) | Säkerhetsbil eller VSC blir aktiv |
| [Tävlingsledningens meddelanden](#race-control-event-notifications) | En Race Control-händelse tas emot |
| [Bekräftade incidenter](#possible-on-track-incident-notification) | En bekräftad incident uppfyller filtren för tillförlitlighet och pass |
| [Möjliga incidenter](#optional-candidate-incident-notification) | En tidigare, mindre säker incidentsignal tas emot |
| [Incidentindikator på dashboarden](#dashboard-trigger-for-active-incidents) | Minst en bekräftad incident är aktiv |

### Avisering om Grand Prix-pallen {/* #grand-prix-podium-notification */}

Aktivera [Resultat från senaste racet](/entities/last-race-results). Den här automationen skickar en telefonavisering med de tre pallplacerade förarna. Den fungerar även när samma förare vinner två race i följd. Om du har flera F1 Sensor-poster lägger du till ett `event_data`-filter för valt `entry_id`. Se [pallhändelsens fält](/entities/events#grand-prix-podium).

```yaml
alias: F1 - Grand Prix podium
triggers:
  - trigger: event
    event_type: f1_sensor_race_summary
actions:
  - action: notify.mobile_app_your_phone
    data:
      title: "{{ trigger.event.data.race_name }}"
      message: >-
        P1 {{ trigger.event.data.winner.driver_name }},
        P2 {{ trigger.event.data.podium[1].driver_name }},
        P3 {{ trigger.event.data.podium[2].driver_name }}.
```

### Avisera när raceveckan börjar {/* #notify-when-race-week-begins */}

Använder [raceveckosensorn](/entities/race-week) för att skicka en avisering så fort raceveckan börjar. Praktiskt för att starta veckorutiner – byta dashboardvy, aktivera närvarolägen eller bara få en påminnelse.

<details>
<summary>YAML: Avisera när raceveckan börjar</summary>

```yaml
alias: F1 - Race week started
description: Notify when race week begins
trigger:
  - platform: state
    entity_id: binary_sensor.f1_race_week
    to: "on"
condition: []
action:
  - service: notify.mobile_app_your_phone
    data:
      title: "Formula 1"
      message: >
        Race week is here! Next up: {{ state_attr('sensor.f1_next_race', 'race_name') }}
        at {{ state_attr('sensor.f1_next_race', 'circuit_name') }}.
mode: single
```

</details>

---

### Påminnelse innan ett pass börjar {/* #reminder-before-a-session-starts */}

Använder entiteten [säsongskalender](/entities/season-calendar) för att utlösa en avisering 30 minuter före ett pass – träning, kval, sprint eller race.

<details>
<summary>YAML: Påminnelse innan ett pass börjar</summary>

```yaml
alias: F1 - Session starting soon
description: Send a reminder 30 minutes before any F1 session
trigger:
  - platform: calendar
    event: start
    entity_id: calendar.f1_season_calendar
    offset: "-0:30:0"
condition: []
action:
  - service: notify.mobile_app_your_phone
    data:
      title: "F1 starting soon"
      message: "{{ trigger.calendar_event.summary }} starts in 30 minutes."
mode: single
```

</details>
:::tip
Ändra värdet för `offset` för att justera hur långt i förväg påminnelsen skickas. Använd `-1:00:0` för en timme eller `"-0:05:0"` för fem minuter.
:::

---

### Passet blir live {/* #session-goes-live */}

Utlöses så fort ett pass blir aktivt, när [sensorn för passets status](/entities/session-status) ändras till `live`. Använd detta för att slå på TV:n, växla till en F1-dashboard eller skicka en avisering.

<details>
<summary>YAML: Passet blir live</summary>

```yaml
alias: F1 - Session is live
description: Trigger when a session goes live
trigger:
  - platform: state
    entity_id: sensor.f1_session_status
    to: "live"
condition: []
action:
  - service: notify.mobile_app_your_phone
    data:
      title: "F1 is live"
      message: >
        {{ states('sensor.f1_current_session') }} at
        {{ state_attr('sensor.f1_session_status', 'meeting_name') }} has started.
mode: single
```

</details>

---

### Formationsstarten är redo {/* #race-about-to-start--formation-lap */}

[Sensorn för formationsstart](/entities/formation-start) aktiveras när proceduren för formationsstart är redo. Den behöver lämpliga återspelningsdata eller autentiserade livedata. Betrakta detta som en tidsmarkör, inte som en garanti för att sändningen har nått en viss bildruta eller att det återstår ett bestämt antal sekunder tills startljusen slocknar.

<details>
<summary>YAML: Formationsstarten är redo</summary>

```yaml
alias: F1 - Formation start ready
description: Notify when the formation start marker is ready
trigger:
  - platform: state
    entity_id: binary_sensor.f1_formation_start
    to: "on"
condition: []
action:
  - service: notify.mobile_app_your_phone
    data:
      title: "Formation start"
      message: "The F1 formation start marker is ready."
mode: single
```

</details>

---

### Säkerhetsbil på banan {/* #safety-car-deployed */}

Utlöses när [säkerhetsbilssensorn](/entities/safety-car) aktiveras. Kombinera med blueprinten för tävlingsledningens aviseringar för detaljerade meddelanden, eller använd detta som en enkel fristående utlösare.

<details>
<summary>YAML: Säkerhetsbil på banan</summary>

```yaml
alias: F1 - Safety car deployed
description: Notify when the safety car is deployed
trigger:
  - platform: state
    entity_id: binary_sensor.f1_safety_car
    to: "on"
condition: []
action:
  - service: notify.mobile_app_your_phone
    data:
      title: "Safety Car"
      message: "Safety car deployed — track status: {{ state_attr('binary_sensor.f1_safety_car', 'track_status') }}"
mode: single
```

</details>

---

### Aviseringar från tävlingsledningens händelser {/* #race-control-event-notifications */}

Använder [Race Control-händelser](/entities/events) som en utlösare med låg fördröjning för varje meddelande från tävlingsledningen – flaggändringar, incidentrapporter och domaranteckningar.

Du kan också använda [Race Control-sensorn](/entities/race-control) om du föredrar en utlösare baserad på sensortillstånd med åtkomst till attribut och historik.

<details>
<summary>YAML: Aviseringar från tävlingsledningens händelser</summary>

```yaml
alias: F1 - Race Control Notification
description: Sends Race Control messages as notifications in Home Assistant
trigger:
  - platform: event
    event_type: f1_sensor_race_control_event
condition: []
action:
  - action: persistent_notification.create
    data:
      title: "Race Control"
      message: "{{ trigger.event.data.message.Message }}"
mode: queued
max: 10
```

</details>

---

### Avisering om möjlig incident på banan {/* #possible-on-track-incident-notification */}

Använder [händelsen `f1_sensor_incident`](/entities/events#on-track-incident) för att bara avisera om bekräftade incidenter med medelhög eller hög tillförlitlighet under race, sprint eller kval. En färdig version finns i [blueprinten för incidentaviseringar](/blueprints/incident-notifications). Mer information om beteendet finns under [Incidentdetektering](/features/incident-detection).

:::tip[Synkronisera med din TV]
Incidenthändelser följer Live Delay. Ställ därför in [Live Delay](/features/live-delay) efter din sändning om du vill att aviseringarna ska stämma med bilderna.
:::

<details>
<summary>YAML: Avisering om möjlig incident på banan</summary>

```yaml
alias: F1 - Possible on-track incident
description: Notify for confirmed likely stopped cars or on-track incidents
trigger:
  - platform: event
    event_type: f1_sensor_incident
condition:
  - condition: template
    value_template: "{{ trigger.event.data.phase == 'confirmed' }}"
  - condition: template
    value_template: "{{ trigger.event.data.confidence in ['medium', 'high'] }}"
  - condition: template
    value_template: "{{ trigger.event.data.session.session_type in ['race', 'sprint', 'qualifying'] }}"
action:
  - service: notify.mobile_app_your_phone
    data:
      title: "Possible F1 incident"
      message: >
        {% set data = trigger.event.data %}
        {% set location = data.get('location') or {} %}
        {{ trigger.event.data.driver.tla }} may have stopped on track
        during {{ trigger.event.data.session.session_name }}.
        {% if location.get('description') and not location.get('stale', true) %}
        Location: {{ location.get('description') }}
        {% endif %}
mode: queued
max: 5
```

</details>

Formuleringen är avsiktligt neutral. F1 Sensor identifierar bilar som sannolikt har stannat och incidenter på banan, inte att en krasch säkert har inträffat. Exemplet tar bara med platstext när händelsen anger att informationen är aktuell.

---

### Valfri avisering om misstänkt incident {/* #optional-candidate-incident-notification */}

Misstänkta incidenter upptäcks tidigare och är mindre tillförlitliga än bekräftade incidenter. De kan bygga på offentlig information och även förbättras av valfria rörelsedata för bilar från F1TV Auth när dessa stämmer överens med flagg- eller säkerhetsbilsinformation.

:::warning[Avancerad användning]
Använd aviseringar om misstänkta incidenter endast om du accepterar fler falsklarm. Håll formuleringarna neutrala och överväg att begränsa automationen till race och sprint.
:::

<details>
<summary>YAML: Valfri avisering om misstänkt incident</summary>

```yaml
alias: F1 - Candidate on-track incident
description: Advanced alert for candidate incident events
trigger:
  - platform: event
    event_type: f1_sensor_incident
condition:
  - condition: template
    value_template: "{{ trigger.event.data.phase == 'candidate' }}"
  - condition: template
    value_template: "{{ trigger.event.data.confidence in ['medium', 'high'] }}"
  - condition: template
    value_template: "{{ trigger.event.data.session.session_type in ['race', 'sprint'] }}"
action:
  - service: notify.mobile_app_your_phone
    data:
      title: "Possible F1 incident candidate"
      message: >
        {% set data = trigger.event.data %}
        {% set location = data.get('location') or {} %}
        {{ data.driver.tla }} may be slow or stopped
        during {{ data.session.session_name }}.
        {% if location.get('description') and not location.get('stale', true) %}
        Location: {{ location.get('description') }}
        {% endif %}
mode: queued
max: 5
```

</details>

---

### Dashboardutlösare för aktiva incidenter {/* #dashboard-trigger-for-active-incidents */}

Använd [binärsensorn för incidenter på banan](/entities/on-track-incident) när du bara behöver veta om någon bekräftad incident är aktiv just nu.

<details>
<summary>YAML: Dashboardutlösare för aktiva incidenter</summary>

```yaml
alias: F1 - Incident indicator on
description: Turn on a scene while a confirmed incident is active
trigger:
  - platform: state
    entity_id: binary_sensor.f1_on_track_incident
    to: "on"
condition: []
action:
  - service: scene.turn_on
    target:
      entity_id: scene.f1_caution
mode: single
```

</details>
