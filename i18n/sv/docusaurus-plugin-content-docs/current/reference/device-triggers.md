---
id: device-triggers
title: Enhetsutlösare
description: Välj F1 Sensors enhetsutlösare för loppstatus, flaggor, incidenter, teamradio och din favoritförare.
---

Enhetsutlösare låter dig bygga automationer i Home Assistant utan att skriva entitets-ID:n manuellt. Välj F1 Sensor-enheten som äger datan och sedan den händelse eller tillståndsändring du vill ha.

## Välj en enhet {/* #choose-a-device */}

Öppna **Inställningar → Enheter och tjänster → Enheter**, välj en F1 Sensor-enhet och sedan **Automationer → Lägg till utlösare**. Bara utlösare med en aktiverad bakomliggande entitet visas.

Välj exempelvis **Session** för en gul flagga. Home Assistant sparar enhets- och entitetsreferenserna åt dig. [Se automationsexemplen](/automation#yaml-examples) för ett YAML-alternativ.

## Race-enheten {/* #race-device */}

| Utlösare | Utlösartyp | Utlöses när |
| --- | --- | --- |
| Tävlingsveckan börjar | `race_week_started` | Tävlingsveckoindikatorn slås på |
| Tävlingsveckan slutar | `race_week_ended` | Tävlingsveckoindikatorn slås av |

## Session-enheten {/* #session-device */}

| Utlösare | Utlösartyp | Utlöses när |
| --- | --- | --- |
| Säkerhetsbil aktiverad | `safety_car_deployed` | Safety Car eller Virtual Safety Car blir aktiv |
| Säkerhetsbil avslutad | `safety_car_cleared` | Safety Car eller Virtual Safety Car avslutas |
| Formationsstart redo | `formation_start_ready` | Formationsstartproceduren är redo |
| Overtake mode aktiverat | `overtake_mode_enabled` | Overtake mode aktiveras för hela banan (2026 års regler) |
| Overtake mode avaktiverat | `overtake_mode_disabled` | Overtake mode avaktiveras för hela banan (2026 års regler) |
| Session live | `session_live` | Sessionsstatus ändras till `live` |
| Banstatus CLEAR | `track_status_clear` | Banstatus blir CLEAR |
| Banstatus YELLOW | `track_status_yellow` | Banstatus blir YELLOW |
| Banstatus Safety Car | `track_status_safety_car` | Banstatus blir SC |
| Banstatus VSC | `track_status_vsc` | Banstatus blir VSC |
| Banstatus röd flagga | `track_status_red_flag` | Banstatus blir RED |
| Möjlig banincident upptäckt | `possible_on_track_incident_detected` | En incidenthändelse har fas `candidate` eller `confirmed` för denna F1 Sensor-post |
| Möjlig banincident avslutad | `possible_on_track_incident_cleared` | Ingen möjlig incident är längre aktiv |
| Banincident upptäckt | `on_track_incident_detected` | En incidenthändelse har fas `confirmed` för denna F1 Sensor-post |
| Banincident avslutad | `on_track_incident_cleared` | Ingen bekräftad incident är längre aktiv |

## Officials-enheten {/* #officials-device */}

| Utlösare | Utlösartyp | Utlöses när |
| --- | --- | --- |
| Nytt Race Control-meddelande | `new_race_control_message` | Ett nytt Race Control-meddelande tas emot |
| Nytt FIA-dokument | `new_fia_document` | Ett nytt FIA-dokument publiceras |
| Utredning ändrad | `investigation_changed` | En utrednings- eller straffstatus ändras |

## Drivers-enheten {/* #drivers-device */}

| Utlösare | Utlösartyp | Utlöses när |
| --- | --- | --- |
| Nytt teamradiomeddelande | `new_team_radio` | Ett nytt Team Radio-klipp publiceras |
| Favoritföraren vann en position | `favorite_driver_position_gained` | Vald förares positionsnummer minskar |
| Favoritföraren förlorade en position | `favorite_driver_position_lost` | Vald förares positionsnummer ökar |
| Favoritföraren gick i depå | `favorite_driver_entered_pits` | Vald förare går från utanför depågatan till inne i depån |
| Favoritföraren lämnade depån | `favorite_driver_exited_pits` | Vald förare går från inne i depån till utanför depågatan |
| Favoritföraren bröt | `favorite_driver_retired` | Vald förare ändras till bruten |

Välj en förare med `select.f1_favorite_driver` och aktivera **Favorite driver** i integrationsalternativen innan du använder de fem utlösarna. De följer ändringar i vald förares timingdata. En positionsändring bevisar inte i sig en omkörning på banan. Se [Favorite Driver-referensen](/entities/favorite-driver).

## System-enheten {/* #system-device */}

| Utlösare | Utlösartyp | Utlöses när |
| --- | --- | --- |
| Livetiming online | `live_timing_online` | Livetimingens anslutningsentitet ändras till `on`, även under replay |
| Livetiming offline | `live_timing_offline` | Livetimingens anslutningsentitet ändras till `off` |

---

## Incidentutlösare och händelsenyttolast {/* #incident-triggers-and-event-payloads */}

De två incidentutlösarna för **upptäckt** reagerar på matchande incidenthändelser, avgränsade till vald F1 Sensor-post. De kan utlösas för en annan incident medan en binär incidentsensor redan är på. Utlösare för **avslutad** följer motsvarande binära sensor när den slås av eftersom ingen matchande incident längre är aktiv.

Använd [`f1_sensor_incident`-händelsen](/entities/events#on-track-incident) direkt när du behöver filtrera `updated`-händelser, säkerhetsgrad eller sessionstyp. Favorite Driver-enhetsutlösare följer också händelser för vald post. Dessa händelsebaserade utlösare erbjuder ingen **For**-varaktighet. Vanliga tillståndsbaserade enhetsutlösare kan göra det.

## Timing och replay {/* #timing-and-replay */}

[Live Delay](/features/live-delay) synkar liveuppdateringar med sändningen. Replay kan upprepa historiska tillståndsändringar när du spolar tillbaka, så replaydrivna automationer kan köras igen. Testa notifierings- och belysningsbeteende med detta i åtanke.

## Nästa steg {/* #next-steps */}

- [Bygg din första automation](/automation)
- [Bläddra bland tillstånd och entitetsattribut](/reference/overview)
- [Använd händelsenyttolaster](/entities/events)
