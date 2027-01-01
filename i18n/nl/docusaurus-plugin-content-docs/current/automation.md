---
id: automation
title: "Automatiseer je raceweekend"
description: "Begin met een kant-en-klare F1-blueprint, kies een apparaattrigger of kopieer een gerichte Home Assistant-automatiseringsrecept."
---

Kies een blueprint voor een kant-en-klare automatisering. Om je eigen acties te kiezen, begin je met een [apparaattrigger](#build-a-device-automation).

Laat de entiteiten die je automatisering leest geselecteerd in F1 Sensor. [Automatische kaartgegevens](/features/card-data-and-sensors) kunnen een dashboard voeden, zelfs wanneer een entiteit ontbreekt. Upgraden behoudt bestaande sensorkeuzes, updates en gebeurtenislevering.

## Kies je startpunt {/* #choose-your-starting-point */}

- [Verander lichten met baanvlaggen](/blueprints/track-status-light)
- [Ontvang officiële Race Control-berichten](/blueprints/race-control-notifications)
- [Ontvang waarschuwingen voor waarschijnlijk stilgevallen auto's](/blueprints/incident-notifications)
- [Pauzeer en hervat replay met je tv](/blueprints/replay-sync)

## Bouw een apparaatautomatisering {/* #build-a-device-automation */}

1. Open **Instellingen > Apparaten en services > Apparaten** in Home Assistant.
2. Selecteer het F1 Sensor-apparaat dat de gegevens bevat die je nodig hebt, zoals **Session** voor vlaggen of **Drivers** voor je favoriete coureur.
3. Maak een automatisering en voeg de relevante apparaattrigger toe.
4. Voeg eventuele voorwaarden toe, zoals alleen uitvoeren wanneer je thuis bent of tv kijkt.
5. Voeg je actie toe, sla op en controleer de automatiseringsspoor na de overeenkomende gebeurtenis.

Alleen triggers met een onderliggende entiteit verschijnen. Als een trigger ontbreekt, controleer dan de ingeschakelde functies in [Configuratie](/getting-started/add-integration).

:::tip[Laat je uitzending overeenkomen]
Configureer [Live Delay](/features/live-delay) voordat je vertrouwt op live meldingen of lichten. Gebruik [Replay Mode](/features/replay-mode) wanneer je een opname bekijkt. Terugspoelen kan historische meldingen opnieuw activeren.
:::

## Welk apparaat heeft de trigger? {/* #device-automation-triggers */}

- <span id="race-device" />[Race](/reference/device-triggers#race-device) markeert het begin en einde van de raceweek.
- <span id="session-device" />[Session](/reference/device-triggers#session-device) behandelt vlaggen, Safety Car, formatiestart, incidenten en inhaalmode. **Session live** wordt geactiveerd wanneer de sessiestatus verandert naar `live`.
- <span id="officials-device" />[Officials](/reference/device-triggers#officials-device) behandelt Race Control, FIA-documenten en onderzoeken.
- <span id="drivers-device" />[Drivers](/reference/device-triggers#drivers-device) biedt Team Radio-berichten en vijf triggers voor favoriete coureurs.
- <span id="system-device" />[System](/reference/device-triggers#system-device) volgt de connectiviteit van live timing.

Zie [F1 Sensor-acties](/reference/actions) voor het wissen van logs en het opvragen van een radiotranscript.

## YAML-voorbeelden {/* #yaml-examples */}

Open de YAML-editor van een automatisering om de onderstaande voorbeelden te gebruiken. Vervang `notify.mobile_app_your_phone`, scènenamen en entiteits-ID's door die van jouw installatie. Bestaande entiteits-ID's kunnen afwijken van de standaard-ID's in deze documentatie.

| Recept | Trigger |
| --- | --- |
| [Herinnering voor raceweek](#notify-when-race-week-begins) | Raceweek begint |
| [Sessieverinnering](#reminder-before-a-session-starts) | Kalenderevenement begint over 30 minuten |
| [Grand Prix-podium](#grand-prix-podium-notification) | Jolpica publiceert de eerste drie finishers van de huidige GP |
| [Sessie is live](#session-goes-live) | Sessie-status wordt `live` |
| [Formatiestart](#race-about-to-start--formation-lap) | Formatiestart wordt gereed |
| [Safety Car](#safety-car-deployed) | Safety Car of VSC wordt actief |
| [Race Control-berichten](#race-control-event-notifications) | Er komt een Race Control-gebeurtenis binnen |
| [Bevestigde incidenten](#possible-on-track-incident-notification) | Een bevestigd incident voldoet aan de confidence- en sessiefilters |
| [Kandidaat-incidenten](#optional-candidate-incident-notification) | Een eerder, minder zeker incident-signaal komt binnen |
| [Indicator incidenten-dashboard](#dashboard-trigger-for-active-incidents) | Er is ten minste één bevestigd incident actief |

### Melding voor Grand Prix-podium {/* #grand-prix-podium-notification */}

Schakel [Last Race Results](/entities/last-race-results) in. Deze automatisering stuurt een telefoonmelding met de drie podiumfinishers. Het werkt ook wanneer dezelfde coureur twee races achter elkaar wint. Als je meerdere F1 Sensor-items hebt, voeg dan een `event_data` filter toe voor je gekozen `entry_id`. Zie de [podiumgebeurtenisvelden](/entities/events#grand-prix-podium).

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

### Melden wanneer de raceweek begint {/* #notify-when-race-week-begins */}

Gebruikt de [Race Week-sensor](/entities/race-week) om een melding te sturen op het moment dat de raceweek begint. Handig om wekelijkse routines te starten — dashboardweergaven wijzigen, aanwezigheidsmodi inschakelen of gewoon een seintje geven.

<details>
<summary>YAML: Melden wanneer de raceweek begint</summary>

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

### Herinnering vóór een sessie begint {/* #reminder-before-a-session-starts */}

Gebruikt de entiteit [Season Calendar](/entities/season-calendar) om 30 minuten vóór elke sessie een melding te activeren — training, kwalificatie, sprint of race.

<details>
<summary>YAML: Herinnering vóór een sessie begint</summary>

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
Wijzig de waarde `offset` om aan te passen hoe ver van tevoren de herinnering wordt geactiveerd. Gebruik `-1:00:0` voor één uur, of `"-0:05:0"` voor vijf minuten.
:::

---

### Sessie gaat live {/* #session-goes-live */}

Activeert op het moment dat een sessie actief wordt, wanneer de [Session Status-sensor](/entities/session-status) verandert naar `live`. Gebruik dit om de tv aan te zetten, over te schakelen naar een F1-dashboard of een melding te sturen.

<details>
<summary>YAML: Sessie gaat live</summary>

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

### Formatiestart gereed {/* #race-about-to-start--formation-lap */}

De [Formation Start-sensor](/entities/formation-start) wordt ingeschakeld wanneer de formatiestartprocedure gereed is. Hiervoor zijn geschikte replay- of geauthenticeerde livegegevens nodig. Beschouw dit als een timingmarkering, niet als een garantie dat de uitzending een bepaald frame heeft bereikt of dat lights out nog een vast aantal seconden verwijderd is.

<details>
<summary>YAML: Formatiestart gereed</summary>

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

### Safety Car ingezet {/* #safety-car-deployed */}

Activeert wanneer de [Safety Car-sensor](/entities/safety-car) wordt ingeschakeld. Combineer met de Race Control Notifications-blueprint voor gedetailleerde berichten, of gebruik dit als snelle zelfstandige trigger.

<details>
<summary>YAML: Safety Car ingezet</summary>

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

### Meldingen voor Race Control-gebeurtenissen {/* #race-control-event-notifications */}

Gebruikt [Race Control-gebeurtenissen](/entities/events) voor een trigger met lage latentie op elk Race Control-bericht — vlagwisselingen, incidentmeldingen en stewardnotities.

Je kunt ook de [Race Control-sensor](/entities/race-control) gebruiken als je liever een trigger op sensorstatus hebt met toegang tot attributen en historie.

<details>
<summary>YAML: Meldingen voor Race Control-gebeurtenissen</summary>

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

### Melding voor mogelijk incident op de baan {/* #possible-on-track-incident-notification */}

Gebruikt het [`f1_sensor_incident`-gebeurtenis](/entities/events#on-track-incident) om alleen te melden bij bevestigde incidenten met middelhoge of hoge betrouwbaarheid tijdens race-, sprint- of kwalificatiesessies. Voor een kant-en-klare versie zie de [blueprint Incidentmeldingen](/blueprints/incident-notifications). Zie voor gedragsdetails [Incident Detection](/features/incident-detection).

:::tip[Synchroniseer met je tv]
Incidentmeldingen houden rekening met Live Delay, dus stel [Live Delay](/features/live-delay) in zodat deze overeenkomt met je uitzending als je wilt dat meldingen synchroon lopen met het beeld.
:::

<details>
<summary>YAML: Mogelijke incidentmelding op de baan</summary>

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

De formulering is bewust neutraal. F1 Sensor detecteert waarschijnlijk stilstaande auto's en incidenten op de baan, niet gegarandeerde crashes. Het voorbeeld bevat locatie-informatie alleen wanneer de gebeurtenis die context als nieuw markeert.

---

### Optionele incidentmelding voor kandidaten {/* #optional-candidate-incident-notification */}

Kandidaat-incidenten zijn eerder en minder zeker dan bevestigde incidenten. Ze kunnen uit openbare context komen en kunnen ook worden verbeterd met optionele F1TV Auth-gegevens over autobewegingen wanneer die correleren met vlag- of Safety Car-context.

:::warning[Geavanceerd gebruik]
Gebruik kandidaatmeldingen alleen als je meer fout-positieven acceptabel vindt. Houd de formulering neutraal en overweeg deze automatisering te beperken tot races en sprints.
:::

<details>
<summary>YAML: Optionele incidentmelding voor kandidaten</summary>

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

### Dashboard-trigger voor actieve incidenten {/* #dashboard-trigger-for-active-incidents */}

Gebruik de [On-track Incident-binaire sensor](/entities/on-track-incident) als je alleen wilt weten of er momenteel een bevestigd incident actief is.

<details>
<summary>YAML: Dashboard-trigger voor actieve incidenten</summary>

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
