---
id: live-delay-controls
title: Live Delay-kontroller
description: Slå upp Live Delay-värde, kalibreringsbrytare, referensväljare, matchningsknapp och deras attribut.
---

Kontrollerna synkar livetiming med din sändning. För stegvis vägledning, använd [Live Delay](/features/live-delay). Replay följer egna uppspelningskontroller och väntar inte på denna fördröjning.

## Kontroller i korthet {/* #controls-at-a-glance */}

| Entitet | Syfte |
| --- | --- |
| `number.f1_live_delay` | Fördröj liveuppdateringar med ett antal sekunder |
| `switch.f1_delay_calibration` | Armera eller avbryt kalibrering |
| `select.f1_live_delay_reference` | Välj **Session live** eller **Lap sync (race/sprint)** |
| `button.f1_delay_calibration_match` | Spara uppmätt fördröjning när din TV når referensen |

Använd dina befintliga entitets-ID:n om de skiljer sig från dessa standard-ID:n.

## Live Delay-värde {/* #live-delay-number */}

Att ställa in `number.f1_live_delay` ändrar fördröjningen för liveuppdateringar.

**Tillstånd**

En fördröjning på **0–300 sekunder**, i steg om **1 sekund**.

**Exempel**

```yaml
action: number.set_value
target:
  entity_id: number.f1_live_delay
data:
  value: 30
```

**Kalibreringsattribut**

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| calibration_mode | string | Kalibreringsläge som `idle`, `waiting` eller `running` (så långt det går att fastställa) |
| calibration_idle_reason | string or null | Varför kalibreringen återgick till vila. Se utfallen nedan. Null före första försöket och under väntan eller mätning. |
| calibration_reference | string | Vald referens för kalibreringen (så långt det går att fastställa) |
| calibration_waiting_since | string | ISO‑8601-tidsstämpel när kalibreringen började vänta (så långt det går att fastställa) |
| calibration_started_at | string | ISO‑8601-tidsstämpel när tidtagningen startade (så långt det går att fastställa) |
| calibration_elapsed | number | Förflutna sekunder sedan start (så långt det går att fastställa) |
| calibration_timeout_at | string | ISO‑8601-tidsstämpel när kalibreringens tidsgräns löper ut (så långt det går att fastställa) |
| calibration_last_result | object or null | Senast sparade kalibrering med `seconds`, `completed_at` och `source`. Ett äldre resultat finns kvar efter avbrott eller tidsgräns. |
| calibration_message | string | Läsbart statusmeddelande (så långt det går att fastställa) |

## Kalibreringsbrytare {/* #calibration-switch */}

Att slå på `switch.f1_delay_calibration` armerar vald referens. Att slå av den avbryter kalibreringen. Använd statusen för att identifiera ögonblicket som ska matchas på TV.

**Tillstånd**

- `on`: kalibreringen väntar på referensen eller mäter fördröjningen.
- `off`: kalibreringen är i vila.

**Attribut**

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| mode | string | Kalibreringsläge som `idle`, `waiting` eller `running` (så långt det går att fastställa) |
| idle_reason | string or null | Varför kalibreringen återgick till vila. Se utfallen nedan. Null före första försöket och under väntan eller mätning. |
| last_result | object or null | Senast sparade kalibrering: `seconds`, `completed_at` och `source`. Kommer tillsammans med brytarens läge och utfall i samma uppdatering. |
| reference | string | Vald referens för kalibreringen (så långt det går att fastställa) |
| message | string | Läsbart statusmeddelande (så långt det går att fastställa) |
| waiting_since | string | ISO‑8601-tidsstämpel när kalibreringen började vänta (så långt det går att fastställa) |
| started_at | string | ISO‑8601-tidsstämpel när tidtagningen startade (så långt det går att fastställa) |
| elapsed | number | Förflutna sekunder sedan start (så långt det går att fastställa) |
| timeout_at | string | ISO‑8601-tidsstämpel när kalibreringens tidsgräns löper ut (så långt det går att fastställa) |
| recorded_lap | number | Varvnummer registrerat för varvsynkkalibrering, eller null om inte tillämpligt (så långt det går att fastställa) |

### Kalibreringsutfall {/* #calibration-outcomes */}

Använd `idle_reason` tillsammans med `mode`. Ett tidigare sparat resultat betyder inte att det senaste försöket lyckades.

| Orsak till vila | Betydelse |
| --- | --- |
| `completed` | Den uppmätta fördröjningen sparades. |
| `cancelled` | Kalibreringen avbröts utan att spara ny fördröjning. |
| `timeout` | Matchningsfönstret löpte ut utan att spara ny fördröjning. |
| `session_ended` | Sessionen avslutades under mätningen. Kalibreringen stoppades utan att spara. |
| `replay` | Val eller användning av replay stoppade kalibreringen utan att spara. |
| `unsupported_session` | Varvsynk kunde inte starta eftersom sessionen inte var lopp eller sprint. |
| `null` | Inget utfall ännu, eller kalibreringen väntar eller mäter. |

Nummerentiteten exponerar samma utfall som `calibration_idle_reason`. Både dess `calibration_last_result` och brytarens `last_result` har följande form när en kalibrering sparats:

```json
{
  "seconds": 32,
  "completed_at": "2026-09-14T13:00:32+00:00",
  "source": "button"
}
```

## Referensväljare och matchningsknapp {/* #reference-selector-and-match-button */}

Välj **Session live** för en sessionsstart eller **Lap sync (race/sprint)** för nästa slutförda varv. Tryck på `button.f1_delay_calibration_match` när din sändning når den registrerade referenspunkten.

Ett slutfört varv och starten på nästa varv beskriver samma gräns: `Lap 52 completed` matchar vanligen att TV-räknaren ändras till varv 53. Om du missade det, avbryt och armera kalibreringen igen.

- [Följ kalibreringsguiden](/features/live-delay#option-2---guided-calibration)
- [Replaykontroller](/reference/replay-controls)
