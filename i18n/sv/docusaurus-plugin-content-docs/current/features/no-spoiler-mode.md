---
id: no-spoiler-mode
title: No Spoiler Mode
description: Frys spoilerkänslig information före en session, titta med Replay Mode och välj när resultaten ska visas.
---

Slå på No Spoiler Mode **innan sessionen börjar** när du planerar att titta senare. Brytaren gäller **alla F1 Sensor-installationer** i Home Assistant. Scheman förblir synliga.

## Hela arbetsflödet {/* #the-complete-workflow */}

1. Slå på **No Spoiler Mode** (`switch.f1_no_spoiler_mode`) på F1 Sensors **System**-enhet. Kontrollera att brytaren förblir på.
2. **Under livesessionen** pausar F1 Sensor spoilerkänsliga uppdateringar och stoppar liveanslutningen. Sessionen spelas inte in.
3. **När du är redo** laddar du den avslutade sessionen i [Replay Mode](/features/replay-mode). Arkiverade data kan styra kontrollpanelen och automationerna medan du tittar.
4. **När du har tittat klart** stänger du av No Spoiler Mode när du är redo för aktuella resultat och mästerskapsställningar.

## Vad du kan förvänta dig {/* #what-to-expect */}

Inställningen finns kvar efter omstart av Home Assistant. Den förhindrar nya spoilerkänsliga uppdateringar; den raderar inte information som du redan sett och döljer inte resultat i andra appar och integrationer.

När du stänger av den begärs nya data. Tillgänglighet och uppdateringstid beror på källan; alla meddelanden som missades under livesessionen kan inte återskapas. Liveanslutningen kan återupptas om en session fortfarande pågår.

## Vad som blockeras {/* #what-is-blocked */}

| Data | Medan No Spoiler Mode är på |
| --- | --- |
| Nästa lopp, säsongsschema och kalender | Fortsätter att ge schemainformation |
| Tävlingshelgens väder | Förblir tillgängligt |
| Livesessionens tidtagning och aktivitet | Liveleveransen stoppas |
| Resultat, mästerskapsställningar och mästerskapsprognoser | Ny spoilerkänslig information hålls tillbaka |
| FIA-dokument och Race Control | Ny spoilerkänslig information hålls tillbaka |
| Livevarningar om incidenter | Nya varningar blockeras och spelas inte upp senare som missade liveaviseringar |

Använd Replay Mode för historisk tidtagning och incidentvarningar. Täckningen beror på vad som finns i arkivet.

## Brytarentiteten {/* #the-switch-entity */}

| Entitet | Syfte |
| --- | --- |
| `switch.f1_no_spoiler_mode` | Aktivera eller inaktivera spoilerskydd |

Du hittar den under F1-enheten **System**. Det är en global inställning: om du har flera F1 Sensor-poster styr samma brytare dem alla.

## Använda Replay Mode medan data blockeras {/* #using-replay-mode-while-blocked */}

Replay kan leverera arkiverad tidtagning medan No Spoiler Mode är på. Det låter dig följa den laddade sessionen utan att öppna för livedata igen. Att stoppa en repris stänger inte av spoilerskyddet.

Vissa resultatkort behåller ett spoilerskyddande överlägg tills du uttryckligen tillåter resultat. Använd reprisreglagen och livetimingkorten för att följa sessionen; låt brytaren vara på tills du är redo att visa aktuella resultat.

## Exempel: Aktivera automatiskt vid sessionstid {/* #example-activate-automatically-at-session-time */}

Schemalägg skyddet **innan** du förväntar dig att sessionen ska börja. En automation som väntar på Session live kan köras efter att den första spoilerkänsliga uppdateringen redan kommit.

Det här exemplet slår på skyddet vid en tid du väljer. Ersätt `12:00:00` med en tid före sessionen i din Home Assistant-tidszon och aktivera bara automationen för det tittarschema du vill ha.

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

Det här exemplet körs dagligen medan det är aktiverat. Kontrollera brytaren före sessionen och stäng av den manuellt när du har tittat klart.

## Begränsningar {/* #limitations */}

- Skyddet är globalt, inte per post eller entitet.
- Det är ingen inspelningstjänst och garanterar inte fullständig återhämtning av missade data.
- Reprisdata beror på sessionsarkivet.
- Att spola tillbaka en repris kan utlösa historiska automationer och aviseringar igen.

Använd den valfria [visningspanelen i kortet](/cards/shared-options#use-spoilers-live-delay-and-replay-controls) för samma globala spoilerreglage. Fortsätt med [Replay Mode](/features/replay-mode), [sökning i repriser](/features/replay-seeking) eller [felsökning](/help/overview).
