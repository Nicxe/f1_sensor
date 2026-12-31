---
id: developer-mode
title: Developer mode
description: Återskapa en inspelad livetimingsekvens för utveckling och felsökning med en lokal replaydump.
---

Developer mode spelar upp en lokal inspelning av livetimingdata genom F1 Sensor. Använd det för att återskapa och testa integrationens beteende med en känd datasekvens, inte för att titta på en historisk session tillsammans med en sändning.

:::warning[Endast avancerad testning]
Developer mode är avsett för underhållare och bidragsgivare. Reglagen är dolda om inte den installerade versionen uttryckligen aktiverar utvecklargränssnittet.

De flesta användare bör använda [Replay Mode](/features/replay-mode) i stället.
:::

:::info[Namn i Home Assistant]
Den här guiden kallar funktionen **Developer mode**. I fältet **Operation mode** väljer du värdet **Development**.
:::

## När Developer mode ska användas {/* #when-to-use-developer-mode */}

Använd Developer mode när du behöver:

- Återskapa ett fel från en viss inspelad livesession
- Testa dashboards, entiteter, händelser eller automationer utan att vänta på en live-F1-session
- Upprepa samma timingsekvens när du validerar en rättning
- Testa ovanliga eller kortvariga dataändringar som bevarats i en replaydump
- Arbeta med en dump som underhållaren tillhandahåller för ett specifikt test

Använd inte Developer mode bara för att du vill titta på en avslutad tävling senare. Replay Mode är utformat för det arbetsflödet och har sessionsval, laddning, uppspelningsreglage och sökning i tiden.

## Fördelar för utveckling {/* #benefits-for-development */}

Developer mode använder den lokala dumpen som källa för livetiming. Det ger utvecklingstester flera fördelar:

- **Upprepningsbara indata** – Varje körning använder samma inspelade meddelanden i samma ordning.
- **Bevarad timing** – Fördröjningar mellan inspelade meddelanden spelas upp, vilket hjälper till att upptäcka tidsberoende beteende.
- **Ingen aktiv session krävs** – Du kan testa liveentiteter när som helst.
- **Riktade regressionstester** – En dump som innehåller ett känt problem kan återanvändas efter en rättning.
- **Lokala källdata** – Livetimingtestet är inte beroende av att Formel 1 just då publicerar en aktiv session.

Resten av integrationen kan fortfarande använda nätverksbaserade schema- och statiska data. Developer mode ersätter bara livetiminganslutningen.

## Developer mode jämfört med Replay Mode {/* #developer-mode-vs-replay-mode */}

| Fråga | Replay Mode | Developer mode |
| --- | --- | --- |
| Vem bör använda det? | Alla som tittar på en avslutad session | Underhållare och bidragsgivare som testar integrationen |
| Varifrån kommer data? | Formel 1:s autentiserade arkiv för avslutade sessioner | En lokal replaydumpfil |
| Hur startar det? | Du väljer, laddar och spelar upp en session | Det startar när integrationen laddas i Developer mode |
| Kan man pausa eller söka i tiden? | Ja, med replayreglage och replaymediaspelaren | Inga uppspelningsreglage för Developer mode |
| Följer det en TV-repris? | Ja, det är avsedd användning | Nej, det ska återskapa inspelade indata |
| Bevaras inspelad timing? | Kontrollerad uppspelning byggs från arkiverade sessionsströmmar | Ja, timingen i dumpen används |
| Upprepas det automatiskt? | Nej, uppspelningen slutar vid slutet av vald session | Ja, den lokala dumpen börjar om så länge Developer mode är aktivt |
| Finns det i vanliga releaser? | Ja | Dolt om inte utvecklargränssnittet är aktiverat |

:::info[Replayreglagen är separata]
Modulen **Replay** och `media_player.f1_replay_player` styr vanligt Replay Mode. De pausar, söker eller stoppar inte en lokal Developer mode-dump.
:::

## Krav på replaydumpen {/* #replay-dump-requirements */}

Replaydumpen måste vara en inspelad livetimingfil som F1 Sensor kan läsa.

- Använd en dump som skapats under lokal utveckling eller tillhandahållits av underhållaren.
- Lagra filen där Home Assistant-processen kan läsa den.
- Ange en absolut sökväg inklusive filnamnet.
- Om Home Assistant körs i en container måste sökvägen finnas inuti containern.
- Lägg inte känsliga eller privata data i testdumpar som versionshanteras.

En fullständig inspelning kan ta flera timmar att spela upp eftersom Developer mode bevarar den inspelade fördröjningen mellan meddelanden. Dumpen börjar ofta med sessionsfasen `pre` innan sessionen ändras till `live`.

## Aktivera Developer mode {/* #enable-developer-mode */}

### Steg 1 – Kontrollera att reglagen är tillgängliga {/* #step-1---confirm-the-controls-are-available */}

1. Installera utvecklingsversionen eller det lokala bygge som underhållaren anger.
2. Öppna **Inställningar**.
3. Gå till **Enheter och tjänster**.
4. Öppna **F1 Sensor**.
5. Välj **Konfigurera**.
6. Kontrollera att **Operation mode** och **Replay dump path** visas.

Om fälten inte visas exponerar den installerade versionen inte Developer mode.

### Steg 2 – Välj replaydump {/* #step-2---select-the-replay-dump */}

1. Sätt **Operation mode** till **Development**.
2. Ange den absoluta sökvägen i **Replay dump path**.
3. Skicka formuläret.

Home Assistant kontrollerar att sökvägen pekar på en fil innan konfigurationen sparas. Integrationen laddas sedan om och börjar läsa dumpen automatiskt.

![Konfiguration av Developer mode](/img/dev_mode.png)

### Steg 3 – Kontrollera datakällan {/* #step-3---verify-the-data-source */}

Leta i Home Assistant-loggarna efter:

```text
Starting F1 Sensor in development replay mode
```

Du kan också ladda ned integrationsdiagnostik och kontrollera att `operation_mode` är `development`.

:::warning[Livetiming ersätts]
När Developer mode är aktivt använder F1 Sensor inte den vanliga publika eller F1TV-autentiserade livetiminganslutningen. Återställ **Operation mode** till **Live** när du är klar med testningen.
:::

## Återgå till Live mode {/* #return-to-live-mode */}

1. Öppna **Inställningar → Enheter och tjänster → F1 Sensor → Konfigurera**.
2. Sätt **Operation mode** till **Live**.
3. Skicka formuläret.

Integrationen laddas om, rensar den konfigurerade dumpsökvägen och återgår till normal hantering av livesessioner.

## Begränsningar {/* #limitations */}

- Developer mode är dolt i versioner som inte aktiverar utvecklargränssnittet.
- Uppspelningen startar automatiskt och saknar paus, tidssökning och sessionsval.
- Dumpen upprepas så länge Developer mode är aktivt.
- Tillgängliga entiteter och data beror på vilka strömmar dumpen innehåller.
- F1TV Auth används inte för livetiming medan Developer mode är aktivt.
- En tidigare konfigurerad dump som flyttas eller raderas kan göra att starten återgår till normal livetiming.
- Automationer och aviseringar kan köras varje gång matchande händelser upprepas.

## Relaterade sidor {/* #related-pages */}

- [Replay Mode](/features/replay-mode)
- [Betatestning](/help/beta-tester)
- [Felsökningsloggning och loggar](/help/debug-logging)
- [Releasekanaler](/getting-started/release-channels)
