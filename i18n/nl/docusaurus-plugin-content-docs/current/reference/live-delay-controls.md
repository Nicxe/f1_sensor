---
id: live-delay-controls
title: "Bedieningselementen voor Live Delay"
description: "Zoek de Live Delay-waarde, kalibratieschakelaar, referentieselector, matchknop en hun attributen op."
---

Deze bedieningselementen synchroniseren de live timing met je uitzending. Gebruik voor de stapsgewijze workflow [Live Delay](/features/live-delay). Terugspoelen volgt zijn eigen afspeelbediening en wacht niet op deze vertraging.

## Bediening in één oogopslag {/* #controls-at-a-glance */}

| Entiteit | Doel |
| --- | --- |
| `number.f1_live_delay` | Live-updates met een aantal seconden vertragen |
| `switch.f1_delay_calibration` | Kalibratie inschakelen of annuleren |
| `select.f1_live_delay_reference` | Kies **Sessie live** of **Rondesynchronisatie (race/sprint)** |
| `button.f1_delay_calibration_match` | Sla de gemeten vertraging op wanneer je tv het referentiepunt bereikt |

Gebruik je bestaande entiteits-ID's als die afwijken van deze standaard-ID's.

## Live Delay-waarde {/* #live-delay-number */}

Het instellen van `number.f1_live_delay` verandert de vertraging die wordt gebruikt voor live-updates.

**Status**

Een vertraging van **0–300 seconden**, in stappen van **1 seconde**.

**Voorbeeld**

```yaml
action: number.set_value
target:
  entity_id: number.f1_live_delay
data:
  value: 30
```

**Kalibratie-attributen**

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| calibration_mode | string | Kalibratiemodus zoals `idle`, `waiting` of `running` (beste poging) |
| calibration_idle_reason | string of null | Waarom de kalibratie terugkeerde naar inactief; zie de uitkomsten hieronder. Null vóór de eerste poging en terwijl wordt gewacht of gemeten. |
| calibration_reference | string | Geselecteerde referentie gebruikt voor kalibratie (beste poging) |
| calibration_waiting_since | string | ISO‑8601-tijdstempel wanneer het wachten voor kalibratie begon (beste poging) |
| calibration_started_at | string | ISO‑8601-tijdstempel wanneer de timer begon (beste poging) |
| calibration_elapsed | number | Verstreken seconden sinds de start (beste poging) |
| calibration_timeout_at | string | ISO‑8601-tijdstempel wanneer de kalibratie time-out bereikt (beste poging) |
| calibration_last_result | object or null | Meest recent opgeslagen kalibratie, met `seconds`, `completed_at` en `source`. Een ouder resultaat blijft beschikbaar na annulering of time-out. |
| calibration_message | string | Menselijk leesbaar statusbericht (beste poging) |

## Kalibratieschakelaar {/* #calibration-switch */}

Door `switch.f1_delay_calibration` in te schakelen, wordt de geselecteerde referentie geactiveerd. Uitschakelen annuleert de kalibratie. Gebruik de status om het moment te identificeren dat op de tv moet worden gematcht.

**Status**

- `on`: kalibratie wacht op zijn referentie of meet de vertraging.
- `off`: kalibratie is inactief.

**Attributen**

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| mode | string | Kalibratiemodus zoals `idle`, `waiting` of `running` (beste poging) |
| idle_reason | string of null | Waarom de kalibratie terugkeerde naar inactief; zie de uitkomsten hieronder. Null vóór de eerste poging en terwijl wordt gewacht of gemeten. |
| last_result | object or null | Meest recent opgeslagen kalibratie: `seconds`, `completed_at` en `source`. Deze komt samen met de modus en uitkomst van de schakelaar in dezelfde update binnen. |
| reference | string | Geselecteerde referentie gebruikt voor kalibratie (voor zover mogelijk) |
| bericht | string | Menselijk leesbaar statusbericht (voor zover mogelijk) |
| waiting_since | string | ISO‑8601-tijdstempel wanneer de kalibratie begon te wachten (voor zover mogelijk) |
| started_at | string | ISO‑8601-tijdstempel wanneer de timer is gestart (voor zover mogelijk) |
| verstreken | nummer | Verstreken seconden sinds de start (voor zover mogelijk) |
| timeout_at | string | ISO‑8601-tijdstempel wanneer de kalibratie verloopt (voor zover mogelijk) |
| recorded_lap | nummer | Rondenummer vastgelegd voor rondesynchronisatiekalibratie, of null indien niet van toepassing (voor zover mogelijk) |

### Kalibratieresultaten {/* #calibration-outcomes */}

Gebruik `idle_reason` samen met `mode`. Een eerder opgeslagen resultaat betekent niet dat de laatste poging is geslaagd.

| Reden voor inactiviteit | Betekenis |
| --- | --- |
| `completed` | De gemeten vertraging is opgeslagen. |
| `cancelled` | Kalibratie is geannuleerd zonder een nieuwe vertraging op te slaan. |
| `timeout` | Het afstemmingsvenster is verlopen zonder een nieuwe vertraging op te slaan. |
| `session_ended` | De sessie eindigde tijdens de meting; de kalibratie is gestopt zonder op te slaan. |
| `replay` | Het selecteren of gebruiken van replay heeft de kalibratie gestopt zonder op te slaan. |
| `unsupported_session` | Rondesynchronisatie kon niet starten omdat de sessie geen race of sprint was. |
| `null` | Nog geen resultaat, of de kalibratie wacht of meet. |

De number-entity geeft hetzelfde resultaat weer als `calibration_idle_reason`. Zowel de `calibration_last_result` als de `last_result` van de schakelaar hebben deze vorm wanneer een kalibratie is opgeslagen:

```json
{
  "seconds": 32,
  "completed_at": "2026-09-14T13:00:32+00:00",
  "source": "button"
}
```

## Referentieselector en overeenkomstknop {/* #reference-selector-and-match-button */}

Kies **Sessiestart live** voor het begin van een sessie, of **Rondesynchronisatie (race/sprint)** voor de volgende voltooide ronde. Druk op `button.f1_delay_calibration_match` wanneer je uitzending het vastgelegde referentiepunt bereikt.

Een voltooide ronde en het starten van de volgende ronde beschrijven dezelfde grens: `Lap 52 completed` komt meestal overeen met de tv-teller die overschakelt naar ronde 53. Als je het hebt gemist, annuleer dan en schakel de kalibratie opnieuw in.

- [Volg de kalibratiegids](/features/live-delay#option-2---guided-calibration)
- [Replaybediening](/reference/replay-controls)
