---
id: lap-history
title: Varvhistorik och händelsefokus
description: Rita varvtider eller Race Trace och granska sedan varvet bakom en sessionshändelse.
---

import {Figure} from '@site/src/components/Docs';

Rita varvtider eller Race Trace och granska sedan varvet bakom en sessionshändelse. Använd livetiming eller en laddad replay med registrerade varv. Lägg till **Session timeline** i samma kort för att granska händelser tillsammans med diagrammet.

Redigera ett **F1 Sensor**-kort, välj **Add module** och välj modulen nedan. Kontrollera förhandsvisningen och spara kortet när du är klar.

## Diagrammodulen för varvhistorik {/* #lap-chart-module */}

Lägg till **Lap history chart**. Välj varvtid, förändring mellan varv eller **Race Trace**, välj förare och ett varvintervall och använd diagram, tabell eller båda. Befintliga konfigurationer för varvtid och varvförändring behåller sitt beteende.

<Figure src="/img/cards/examples/replay-lap-times.png" width={754} height={605} alt="Varvtider för Hamilton, Piastri och Hadjar från varv 10 till 25, med toppar på varv 16 och 17." caption="I replay från Abu Dhabi stiger Hadjars tid på varv 16 och Hamiltons på varv 17. Välj Show data table för exakta tider." />

Modulen använder sessionens [observerade förartiming](/entities/driver-positions). Använd [Historical archive](/features/historical-results) för ett annat års publicerade resultat eller tillgängliga historiska varvdata. Klassificering och varvtäckning är separata saker.

**Race Trace** jämför ackumulerade registrerade varvtider i ett identifierat **Race** eller **Sprint**, live eller i replay. Det kräver ingen ytterligare F1 TV-åtkomst utöver de timingdata som kortet redan har tillgång till.

1. Välj **Race Trace** som mått.
2. Välj en fast **Reference driver** och upp till tre jämförelseförare. Referensen räknas in i gränsen på fyra förare. Om jämförelsevalet lämnas tomt visas bara referensen.
3. Lämna **Reset after lap** på `0` för att använda det tidigaste gemensamma slutförda varvet med bekräftad timingkoppling, eller välj ett uttryckligt varv. Kortet visar den faktiska förankringspunkten, även när inspelningen börjar sent.
4. Välj **Chart**, **Table** eller **Both**. Anpassa **First lap** och **Last lap** för att ändra det visade intervallet.

Varje jämförelse börjar på noll **efter** förankringsvarvet. Förankringsvarvets tid ingår inte i summan:

```text
Delta at lap n = sum of (driver lap time − reference lap time)
                for laps after the anchor through lap n
```

Positiva värden betyder att föraren har samlat mer registrerad varvtid än referensen sedan förankringspunkten. Negativa värden betyder mindre. Till exempel med förankring efter varv 1:

| Varv | Referens | Jämförelseförare | Ackumulerad differens |
| --- | --- | --- | --- |
| 1 | 90.0 s | 91.0 s | 0.0 s |
| 2 | 90.0 s | 89.5 s | −0.5 s |
| 3 | 91.0 s | 92.0 s | +0.5 s |
| 4 | 90.0 s | 110.0 s | +20.5 s |

Den automatiska förankringspunkten ligger fast för samma sessionskontext, referens och förarval. Ett äldre varv som kommer senare flyttar den inte. Ändrat visningsintervall återställer inte summan. Använd **Reset after lap** för det. Byte av referens eller jämförelseförare skapar en ny jämförelse. Gemensamt förarfokus ersätter inte referensen.

Ett saknat, ogiltigt eller osäkert varv bryter förarens linje och alla efterföljande ackumulerade värden. Ett saknat referensvarv påverkar varje jämförelse. Om luckan fylls eller en godkänd korrigering kommer räknas efterföljande värden om. Om den låsta förankringspunkten blir otillgänglig väntar vyn tills den återkommer eller tills du väljer en annan. Den börjar aldrig om från noll utan besked.

Race Trace jämför samma varvnummer, upp till 500 varv. Det mäter **inte** det samtidiga avståndet mellan bilar, avstånd till ledaren eller loppets faktiska klocktid. Korsande linjer bevisar ingen omkörning, och färre registrerade varv bevisar inte att en förare brutit eller blivit varvad. Registrerade depåvarv och neutraliserade varv ingår. Ingen rödflaggepaus läggs till eller dras bort. Att en officiell varvtid stryks tar inte i sig bort en registrerad varaktighet som annars är tillgänglig.

[Live Delay och No Spoiler](/cards/shared-options) gäller för diagram, tabell och händelsedetaljer. Äldre backendversioner utan det nödvändiga [kontraktet för varvhistorik](/reference/card-data-api#lap-history-for-race-trace) visar att Race Trace inte stöds medan befintliga varvtidsdiagram finns kvar. En backend som stöder funktionen väntar när sessionsidentitet eller bekräftade varvdata fortfarande saknas.

**Event markers** är valfria och avstängda från början. Välj **Pit stop**, **Safety Car**, **Virtual Safety Car** eller **Red flag** för att lägga till observerade händelser. I YAML är standardvärdet för `event_markers` `[]`, och de tillåtna värdena är `pit`, `sc`, `vsc` och `red_flag`.

Depåmarkörer använder en uttrycklig förare och ett varv. Globala flaggmarkörer använder referensförarens senast bekräftade slutförda varv vid händelseobservationen och märks **after observed reference lap**. Det placerar inte händelsen vid ett exakt ögonblick och betyder inte att den påverkade hela varvet. Händelser utan säker förankringspunkt finns kvar i tidslinjen i stället för att tilldelas ett gissat varv.

Start, besked om avslut och observerat avslut är separata punkter. **Ending announced** betyder inte att banan är fri. Saknade starter eller avslut fylls inte i, och inget skuggat intervall eller påhittad slutpunkt ritas. Markörer visas i en separat händelseremsa, även när varvets ackumulerade differens saknas. Använd **Inspect lap** med tangentbordet för att läsa detaljer. Tabellen innehåller samma händelser. Markörerna ändrar inte differensvärden eller förflyttar replay.

Markörhistoriken begränsas av den gemensamma tidslinjens 500 sparade händelser, inklusive slutförda varv för varje förare. Tidigare depåstopp och flaggor kan därför saknas mot slutet av ett lopp även när Race Trace fortfarande har hela den registrerade varvhistoriken. Markörerna är inte ett fullständigt arkiv över loppets händelser.

Grunddiagrammet finns kvar när markördata inte stöds eller väntar. Händelser väntar särskilt om analysen har gått längre än den timingobservation som diagrammet använder. Under ett avbrott, eller efter sista timinguppdateringen, kan de fortsätta vänta tills en ny timingobservation kommer. Äldre backendversioner med varvhistorikkontraktet kan därför visa diagrammet även när de inte kan leverera markörer.

Aktiverade markörer använder kortets gemensamma analysprenumeration och den befintliga F1-anslutningen. Depåmarkörer beror på det tillgängliga depåstoppsflödet, som behåller sitt befintliga krav på autentisering live. Valet låser inte upp detta flöde.

## Händelsefokus i sessionens tidslinje {/* #session-timeline-event-focus */}

Aktivera **Enable event focus** i **Session timeline** för att granska en händelse. När händelsen har verifierad tidsstämpel och sessionskontext visar **Inspect event** dess tillgängliga detaljer. Om ett Race Trace-diagram i samma kort innehåller händelsens bekräftade varv granskar diagrammet också det varvet. Referensförare och förankringspunkt ändras inte.

För att dela ett val mellan kort, lägg dem i samma kortkontrollgrupp och aktivera **Share event focus**. Andra grupper, dashboards, vyer och anslutningar förblir oberoende. Valet ändrar inte integrationens sensorer och startar ingen replaynavigering.

Händelsefokus väntar när källa, session, fördröjning eller No Spoiler-status inte kan verifieras. Ett Race Control- eller depåmeddelande utan verifierad händelsetid går inte att välja. En observerad banstatusmarkör kan i stället använda sitt verifierade källdatapaket utan att hitta på en händelsetidsstämpel. I replay är händelsefokus endast tillgängligt för ett verifierat banstatuspaket. Sammanslagna meddelanden och replaynavigering förblir otillgängliga tills ett enskilt meddelande kan kopplas till en verifierad position i den laddade inspelningen. Själva tidslinjen finns kvar enligt sina befintliga synlighetsregler.

## Relaterade guider {/* #related-guides */}

[Hitta en annan modul](/cards/cards-overview#find-a-module) · [Ändra layouten](/cards/layout) · [Kontrollera saknade data](/help/overview#no-live-updates)
