---
id: no-spoiler-mode
title: No Spoiler Mode
description: "Bevries spoilergevoelige informatie vóór een sessie, kijk met Replay Mode en kies wanneer je de resultaten wilt onthullen."
---

Schakel No Spoiler Mode **in voordat de sessie begint** als je later wilt kijken. De schakelaar geldt voor **alle F1 Sensor-installaties** in Home Assistant. Schema's blijven zichtbaar.

## De volledige workflow {/* #the-complete-workflow */}

1. Schakel op het F1 Sensor **Systeem**-apparaat **No Spoiler Mode** in (`switch.f1_no_spoiler_mode`). Controleer of de schakelaar ingeschakeld blijft.
2. **Tijdens de live sessie** pauzeert F1 Sensor spoilergevoelige updates en verbreekt de liveverbinding. De sessie wordt niet opgenomen.
3. **Wanneer je er klaar voor bent**, laad je de voltooide sessie in [Replay Mode](/features/replay-mode). Gearchiveerde gegevens kunnen je dashboard en automatiseringen aansturen terwijl je kijkt.
4. **Na het kijken**, schakel je No Spoiler Mode uit wanneer je klaar bent voor actuele resultaten en standen.

## Wat je kunt verwachten {/* #what-to-expect */}

De instelling blijft behouden na herstarts van Home Assistant. Ze voorkomt nieuwe spoilergevoelige updates; ze wist niet wat je al hebt gezien of verbergt resultaten in andere apps en integraties niet.

Als je het uitschakelt, wordt nieuwe data opgevraagd. Beschikbaarheid en de tijd tot bijwerken hangen af van de bron; niet elk bericht dat tijdens de live sessie gemist is, kan worden hersteld. De live verbinding kan worden hervat als een sessie nog actief is.

## Wat wordt geblokkeerd {/* #what-is-blocked */}

| Gegevens | Terwijl de Spoiler-vrije modus aan staat |
| --- | --- |
| Volgende race, seizoensschema en kalender | Blijft schema-informatie geven |
| Weer voor het raceweekend | Blijft beschikbaar |
| Live sessietiming en activiteit | Live levering wordt gestopt |
| Resultaten, klassementen en kampioenschapsvoorspellingen | Nieuwe spoilergevoelige informatie wordt vastgehouden |
| FIA-documenten en Race Control | Nieuwe spoilergevoelige informatie wordt vastgehouden |
| Live incidentmeldingen | Nieuwe meldingen worden geblokkeerd en worden later niet opnieuw afgespeeld als gemiste live meldingen |

Gebruik Replay Mode voor historische timing en incidentmeldingen. De dekking hangt af van wat beschikbaar is in het archief.

## De schakelaar-entiteit {/* #the-switch-entity */}

| Entiteit | Doel |
| --- | --- |
| `switch.f1_no_spoiler_mode` | Spoilerbescherming in- of uitschakelen |

Je vindt het onder het apparaat F1 **System**. Het is een globale instelling: als je meerdere F1 Sensor-invoer hebt, bedient dezelfde schakelaar ze allemaal.

## Replay Mode gebruiken terwijl de blokkering actief is {/* #using-replay-mode-while-blocked */}

Replay kan gearchiveerde timing leveren terwijl de Spoiler-vrije modus aan blijft. Zo kun je de geladen sessie volgen zonder live data opnieuw te openen. Het stoppen van een replay schakelt de spoilerbescherming niet uit.

Sommige resultaatkaarten houden een spoilerlaag aan totdat je resultaten expliciet toestaat. Gebruik de replay-bediening en live timingkaarten om de sessie te volgen; laat de schakelaar aan totdat je klaar bent om de huidige resultaten te onthullen.

## Voorbeeld: automatisch activeren op sessietijd {/* #example-activate-automatically-at-session-time */}

Plan de bescherming **vóór** het moment waarop je verwacht dat de sessie begint. Een automatisering die wacht op Sessie live kan pas lopen nadat de eerste spoilergevoelige update al is binnengekomen.

Dit voorbeeld schakelt de bescherming in op een tijdstip dat je kiest. Vervang `12:00:00` door een tijdstip vóór de sessie in je Home Assistant-tijdzone, en schakel de automatisering alleen in voor het gewenste kijkrooster.

```yaml
alias: Protect F1 results before watching later
triggers:
  - trigger: time
    at: "12:00:00"
actions:
  - action: switch.turn_on
    target:
      entity_id: switch.f1_no_spoiler_mode
mode: single
```

Dit voorbeeld draait dagelijks terwijl het is ingeschakeld. Controleer de schakelaar vóór de sessie en zet hem na het kijken handmatig uit.

## Beperkingen {/* #limitations */}

- Bescherming is globaal, niet per invoer of per entiteit.
- Het is geen opnamedienst en garandeert geen volledige inhaalbeurt.
- Replay-gegevens zijn afhankelijk van het sessiearchief.
- Terugspoelen in een replay kan historische automatiseringen en meldingen opnieuw activeren.

Gebruik het optionele [kaartweergavepaneel](/cards/shared-options#use-spoilers-live-delay-and-replay-controls) voor dezelfde globale spoilerbediening. Ga verder met [Replay Mode](/features/replay-mode), [zoeken in replay](/features/replay-seeking) of [probleemoplossing](/help/overview).
