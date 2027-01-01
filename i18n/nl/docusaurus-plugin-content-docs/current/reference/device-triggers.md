---
id: device-triggers
title: "Apparaattriggers"
description: "Kies F1 Sensor-apparaattriggers voor racestatus, vlaggen, incidenten, teamradio en je favoriete coureur."
---

Met apparaattriggers kun je automatiseringen in Home Assistant maken zonder handmatig entiteit-ID's in te voeren. Kies het F1 Sensor-apparaat dat de gegevens bezit en selecteer vervolgens de gebeurtenis of statuswijziging die je wilt.

## Kies een apparaat {/* #choose-a-device */}

Open **Instellingen → Apparaten & diensten → Apparaten**, kies een F1 Sensor-apparaat en selecteer vervolgens **Automatiseringen → Trigger toevoegen**. Alleen triggers met een ingeschakelde onderliggende entiteit worden getoond.

Kies bijvoorbeeld **Session** voor een gele vlag. Home Assistant slaat de apparaat- en entiteitsverwijzingen voor je op. [Bekijk de automatiseringsvoorbeelden](/automation#yaml-examples) voor een YAML-alternatief.

## Raceapparaat {/* #race-device */}

| Trigger | Triggertype | Wordt geactiveerd wanneer |
| --- | --- | --- |
| Raceweek gestart | `race_week_started` | De indicator voor raceweek gaat aan |
| Raceweek beëindigd | `race_week_ended` | De indicator voor raceweek gaat uit |

## Sessieapparaat {/* #session-device */}

| Trigger | Triggertype | Wordt geactiveerd wanneer |
| --- | --- | --- |
| Safety car ingezet | `safety_car_deployed` | Safety car of Virtual Safety Car wordt actief |
| Safety car opgeheven | `safety_car_cleared` | Safety car of Virtual Safety Car wordt opgeheven |
| Formatiestart gereed | `formation_start_ready` | Formatiestartprocedure is gereed |
| Inhaalmode ingeschakeld | `overtake_mode_enabled` | Inhaalmode voor het hele circuit is ingeschakeld (reglement 2026) |
| Inhaalmode uitgeschakeld | `overtake_mode_disabled` | Trackbrede inhaalmodus is uitgeschakeld (reglement 2026) |
| Sessie live | `session_live` | Sessiestatus verandert naar `live` |
| Baanstatus: CLEAR | `track_status_clear` | Baanstatus wordt CLEAR |
| Baanstatus: YELLOW | `track_status_yellow` | Baanstatus wordt YELLOW |
| Baanstatus: Safety Car | `track_status_safety_car` | Baanstatus wordt SC |
| Baanstatus: VSC | `track_status_vsc` | Baanstatus wordt VSC |
| Baanstatus: Red Flag | `track_status_red_flag` | Baanstatus wordt RED |
| Mogelijk incident op de baan gedetecteerd | `possible_on_track_incident_detected` | Een incidentgebeurtenis heeft fase `candidate` of `confirmed` voor deze F1 Sensor-vermelding |
| Mogelijk incident op de baan opgeheven | `possible_on_track_incident_cleared` | Er blijft geen mogelijk incident actief |
| Incident op de baan gedetecteerd | `on_track_incident_detected` | Een incidentgebeurtenis heeft fase `confirmed` voor deze F1 Sensor-vermelding |
| Incident op de baan opgeheven | `on_track_incident_cleared` | Er blijft geen bevestigd incident actief |

## Officiële apparaat {/* #officials-device */}

| Trigger | Triggertype | Wordt geactiveerd wanneer |
| --- | --- | --- |
| Nieuw racecontrolbericht | `new_race_control_message` | Een nieuw racecontrolbericht wordt ontvangen |
| Nieuw FIA-document | `new_fia_document` | Een nieuw FIA-document wordt gepubliceerd |
| Onderzoek gewijzigd | `investigation_changed` | Een onderzoek- of strafstatus verandert |

## Bestuurdersapparaat {/* #drivers-device */}

| Trigger | Triggertype | Wordt geactiveerd wanneer |
| --- | --- | --- |
| Nieuw teamradiobericht | `new_team_radio` | Een nieuwe Team Radio-clip wordt gepubliceerd |
| Favoriete coureur heeft een positie gewonnen | `favorite_driver_position_gained` | Het positienummer van de geselecteerde coureur daalt |
| Favoriete coureur heeft een positie verloren | `favorite_driver_position_lost` | Het positienummer van de geselecteerde coureur stijgt |
| Favoriete coureur reed de pits in | `favorite_driver_entered_pits` | De geselecteerde coureur verandert van buiten de pitstraat naar in de pits |
| Favoriete coureur reed de pits uit | `favorite_driver_exited_pits` | De geselecteerde coureur verandert van in de pits naar buiten de pitstraat |
| Favoriete coureur viel uit | `favorite_driver_retired` | De geselecteerde coureur verandert naar uitgevallen |

Kies een coureur met `select.f1_favorite_driver` en schakel **Favoriete coureur** in de integratie-opties in voordat je deze vijf triggers gebruikt. Ze volgen wijzigingen in de timinggegevens van de geselecteerde coureur; een positiewijziging bewijst op zichzelf geen inhaalactie op de baan. Zie de [referentie voor Favoriete coureur](/entities/favorite-driver).

## Systeemapparaat {/* #system-device */}

| Trigger | Triggertype | Wordt geactiveerd wanneer |
| --- | --- | --- |
| Live timing online | `live_timing_online` | De live-timing connectiviteitsentiteit verandert naar `on`, ook tijdens terugspoelen |
| Live timing offline | `live_timing_offline` | De live-timing connectiviteitsentiteit verandert naar `off` |

---

## Incidenttriggers en gebeurtenispayloads {/* #incident-triggers-and-event-payloads */}

De twee **gedetecteerde** incidenttriggers reageren op overeenkomende incidentgebeurtenissen, beperkt tot het geselecteerde F1 Sensor-item. Ze kunnen afgaan bij een ander incident terwijl al een binaire incidentsensor aan staat. **Gewist**-triggers volgen dat de bijbehorende binaire sensor uitschakelt wanneer er geen overeenkomend incident meer actief is.

Gebruik de [`f1_sensor_incident` gebeurtenis](/entities/events#on-track-incident) rechtstreeks wanneer je `updated`gebeurtenissen, betrouwbaarheid of sessietype wilt filteren. Apparaattriggers voor Favoriete coureur volgen ook gebeurtenissen voor de geselecteerde entry. Deze op gebeurtenissen gebaseerde triggers bieden geen **Voor**-duur; gewone toestandsgebaseerde apparaattriggers kunnen dat wel.

## Timing en terugspoelen {/* #timing-and-replay */}

[Live Delay](/features/live-delay) synchroniseert live-updates met de uitzending. Terugspoelen kan historische statuswijzigingen herhalen wanneer je terugspoelt, dus automatiseringen die door terugspoelen worden aangestuurd, kunnen opnieuw worden uitgevoerd. Test meldingen en lichtgedrag met dit in gedachten.

## Volgende stappen {/* #next-steps */}

- [Bouw je eerste automatisering](/automation)
- [Blader door statussen en entiteitsattributen](/reference/overview)
- [Gebruik gebeurtenispayloads](/entities/events)
