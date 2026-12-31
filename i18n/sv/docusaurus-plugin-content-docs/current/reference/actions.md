---
id: actions
title: F1 Sensor-åtgärder
description: Välj åtgärd för att rensa sparade Race Control-meddelanden eller begära en Team Radio-transkription.
keywords: [services, service call, clear race control log, transcribe team radio]
---

F1 Sensor lägger till två åtgärder i Home Assistant. Öppna **Utvecklarverktyg → Åtgärder** för att hitta dem eller välj åtgärden i en automation. Använd ID:n från din installation.

## Rensa Race Control-loggen {/* #clear-the-race-control-log */}

`f1_sensor.clear_race_control_log` rensar sparade meddelanden för aktuell session på en F1 Sensor-installation. Kör den bara om du vill kasta bort meddelandena.

Ange **ett** av dessa fält.

| Fält | Värde |
| --- | --- |
| `entity_id` | Din [Race Control-sensor](/entities/race-control), till exempel `sensor.f1_race_control` |
| `entry_id` | F1 Sensors konfigurationspost om du använder kortet utan att exponera sensorn |

Om loggen är otillgänglig, kontrollera vald installation och sensor-ID.

## Transkribera Team Radio {/* #transcribe-team-radio */}

`f1_sensor.transcribe_team_radio` skickar det senast publicerade klippet till vald AI Task-leverantör. Den experimentella åtgärden kan medföra kostnader. Behåll Team Radio-sensorn aktiverad för åtgärden även om du redan ser klipp i en modul.

| Fält | Värde |
| --- | --- |
| `entity_id` | Din [Team Radio-sensor](/entities/team-radio) |
| `ai_task_entity_id` | En Google Gemini AI Task-entitet. Andra leverantörer har inte validerats för MP3-transkription. |
| `force` | Valfritt. Standard är `false`. Värdet `true` begär en ny transkription även om en finns i cache. |

[Ställ in transkription och kontrollera resultatet](/features/team-radio-transcription) innan du lägger till åtgärden i en automation.

## Styr uppspelning eller fördröjning {/* #control-playback-or-delay */}

Använd [replayknappar och mediespelare](/reference/replay-controls) för att styra en inspelning. Använd [Live Delay-värde och kalibreringshjälpare](/reference/live-delay-controls) för att synka med en livesändning.
