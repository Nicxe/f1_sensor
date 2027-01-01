---
id: actions
title: "F1 Sensor-acties"
description: "Kies de actie om opgeslagen Race Control-berichten te wissen of een Team Radio-transcript op te vragen."
keywords: [services, service call, clear race control log, transcribe team radio]
---

F1 Sensor voegt twee acties toe aan Home Assistant. Open **Developer tools → Actions** om ze te vinden of selecteer de actie in een automatisering. Gebruik de ID’s van je installatie.

## Wis het Race Control-logboek {/* #clear-the-race-control-log */}

`f1_sensor.clear_race_control_log` wist de opgeslagen berichten voor de huidige sessie op één F1 Sensor-installatie. Voer dit alleen uit als je die berichten wilt verwijderen.

Geef **een** van deze velden op.

| Veld | Waarde |
| --- | --- |
| `entity_id` | Je [Race Control-sensor](/entities/race-control), bijvoorbeeld `sensor.f1_race_control` |
| `entry_id` | De F1 Sensor-configuratie-entry als je de kaart gebruikt zonder de sensor bloot te stellen |

Als het logboek niet beschikbaar is, controleer dan de geselecteerde installatie en de sensor-ID.

## Team Radio transcriberen {/* #transcribe-team-radio */}

`f1_sensor.transcribe_team_radio` stuurt de laatst gepubliceerde clip naar je geselecteerde AI Task-provider. Deze experimentele actie kan kosten met zich meebrengen. Houd de Team Radio-sensor ingeschakeld voor deze actie, zelfs als je clips al in een module ziet.

| Veld | Waarde |
| --- | --- |
| `entity_id` | Je [Team Radio-sensor](/entities/team-radio) |
| `ai_task_entity_id` | Een Google Gemini AI Task-entiteit. Andere providers zijn niet gevalideerd voor MP3-transcriptie. |
| `force` | Optioneel. De standaardwaarde is `false`. Door deze in te stellen op `true` vraag je een nieuw transcript op, zelfs als er al een cache is. |

[Stel transcriptie in en controleer het resultaat](/features/team-radio-transcription) voordat je de actie aan een automatisering toevoegt.

## Afspelen of vertraging regelen {/* #control-playback-or-delay */}

Gebruik de [Replay-knoppen en mediaspeler](/reference/replay-controls) om een opname te bedienen. Gebruik het [Live Delay-getal en de kalibratiehulpen](/reference/live-delay-controls) om een live-uitzending te synchroniseren.
