---
id: timing
title: Läs och konfigurera timing
sidebar_label: Timing
description: Välj timingkolumner, snabba varvförsök, kvaljämförelser och förardetaljer i F1 Sensor-kortet.
toc_max_heading_level: 3
---

import {Figure} from '@site/src/components/Docs';

Följ en förares varvtider under träning, kval eller lopp. [Aktivera livetiming](/features/live-timing) för en livesession eller [ladda en replay](/features/replay-mode) med timingdata.

## Lägg till Timing-modulen {/* #add-the-timing-module */}

1. Redigera ett **F1 Sensor**-kort och välj **Add module → Timing**. För ett nytt kort kan du också välja **Follow the session**.
2. Behåll sessionsprofilen för din första vy. Använd **Content and columns** för att ändra fälten.
3. Spara kortet. Förarrader visas när timing kommer. Mellan sessionerna kan du prova **Sample data** i redigeraren.

<Figure src="/img/cards/examples/replay-timing.png" width={782} height={618} alt="Varv 40 med sju förare, avstånd, senaste och bästa varvtider, gummiblandningar och däckålder." caption="Läs längs ANTs rad i denna replay. To leader visar ett avstånd på 4,774 sekunder. Ahead visar avståndet på 1,363 sekunder till PIA." />

Kortet begär timing automatiskt. Du behöver bara [entiteten Driver Positions](/entities/driver-positions) för användning som mallar eller automationer.

<details>
<summary>Varför ser jag Race Control men inga timingrader?</summary>

Modulerna tar emot olika data. Kontrollera sessionen och valda förare. Under replay kan du prova en punkt med tidtagna varv. Under en livesession, [kontrollera timingflödet](/help/overview#no-live-updates).

<Figure src="/img/cards/f1-sensor-replay-session.png" width={309} height={720} alt="Översikt för Practice 1 och Race Control-meddelanden med ett tomt Timing-avsnitt mellan dem" caption="Timing behåller dina inställningar medan det väntar på sessionsdata." />

</details>

## Välj kolumner {/* #choose-columns */}

Timing kan följa en sessionsprofil eller använda dina valda kolumner. När du väljer egna timingkolumner behålls de som ett anpassat urval. En modul som är låst till en förare behåller den föraren när kortets allmänna fokus ändras.

Välj **Position** under **Content and columns** för enbart positionen eller **Position + change** för att inkludera vunna eller förlorade placeringar från startgriden för samma lopp eller sprint. Om du väljer det ena ersätter det det andra på samma kolumnplats. **Position** är standard. Förändringsvärdet använder ▲ för vunna placeringar, ▼ för förlorade och ett streck för oförändrat. Även en saknad startpositionsreferens visas som ett streck. Beskrivningen förklarar då att referensen saknas. Samma kolumnval finns i **Driver details**.

Livejämförelser använder den bekräftade startgriden för samma lopp eller sprint. Replay använder uttryckliga startpositioner som registrerats för den sessionen, återskapade för aktuell uppspelningsposition. Om inspelningen saknar referensen förblir förändringen okänd.

## Följ snabba varvförsök {/* #follow-push-laps */}

Öppna **Module options** i en **Timing**-modul och välj **Push laps** för att följa förare som sannolikt gör ett snabbt försök under träning, kval eller sprintkval.

| Inställning | Det du ser |
| --- | --- |
| Off | Din vanliga timingtabell och sortering. Detta är standard. |
| Push laps first | Sannolika snabba varvförsök visas i en grupp ovanför övriga förare. Resterande rader behåller vald sortering. |
| Push laps only | Bara sannolika snabba varvförsök och deras kortvarigt kvarhållna resultat visas. Duplicera en Timing-modul för att skapa en separat kompakt panel. |

Snabba varvförsök ordnas efter hur långt föraren kommit på aktuellt varv, med föraren närmast nästa mållinjepassage först. Positionskolumnen visar fortfarande förarens klassificering. Timing och minisektorpassager ger en ungefärlig ordning på banan. Det är ingen exakt positionsmätning. Förar- och teamval gäller fortfarande, och varvförsöken väljs innan radgränsen tillämpas.

Kortet skiljer mellan ett möjligt snabbt varvförsök och en starkare tempobedömning. Markerade försök visar bara mottagna sektorer från det aktuella försöket. Tidigare varvtider fyller inte återstående sektorer. Efter att ett markerat varv avslutas ligger resultatet kvar en kort stund. En förare som saktar ned eller går i depå lämnar den aktiva gruppen. Om inga aktuella försök finns förklarar kortet det separat från saknade timingdata.

Bedömningen använder aktuell timingutveckling och jämförbart sektortempo från nyligen körda sektorer. Den kan inte fastställa förarens avsikt, bränslemängd eller träningsprogram. Tidiga försök, växlande väder och ofullständiga data kan göra bedömningen osäkrare. Ett snabbt varvförsök behöver inte ha en grön eller lila sektor.

Live Delay, No Spoiler och replay gäller för bedömningen och visad timing tillsammans. Efter förflyttning eller återanslutning kan bedömningen behöva nya varvobservationer innan en förare markeras. Push-inställningen ändrar inte sortering för lopp eller sprintlopp.

## Jämför ett snabbt varvförsök med bästa kvalvarvet {/* #compare-a-push-lap-with-the-best-qualifying-lap */}

Välj **Push laps first** eller **Push laps only** och aktivera sedan **Show difference to best lap** under **Push laps**. Inställningen är valfri, avstängd som standard och gäller bara kval och sprintkval.

Kolumnerna S1, S2 och S3 visar en differens med tecken under varje mottagen sektortid. S1 jämför första sektorn, S2 de två första sektorerna tillsammans och S3 hela varvet. Till exempel betyder **−0.008** efter S1 att föraren ligger 0,008 sekunder före referensen där. **+0.357** efter S2 betyder att föraren ligger 0,357 sekunder efter efter två sektorer. Differensen förblir oförändrad mellan sektorpassagerna.

Differenser använder neutral text med uttryckliga minus- eller plustecken. Sektortidernas färger behåller sin befintliga betydelse: personbästa, registrerad tid och snabbast totalt.

Referensen är det snabbaste giltiga slutförda varvet i den aktuella kvaldelen, exempelvis Q2 eller SQ2, bland alla förare. Förare och tid för referensen visas under push-etiketten. Varje försök behåller samma referens till målgång om referensen inte ogiltigförklaras. Nästa försök kan använda en förbättrad bästa tid. Detta använder sektorerna från ett faktiskt varv och kombinerar inte separata sektorrekord till ett teoretiskt varv. Förar- och teamfilter ändrar inte referensen.

Den slutliga differensen ligger kvar tillsammans med det kortvarigt visade avslutade försöket. Saknade referenssektorer, korrigerade eller strukna tider och ofullständiga data efter anslutning eller förflyttning visas som **—** i stället för en uppskattad differens. Alternativet fungerar också med **S1 with minisectors**, **S2 with minisectors** och **S3 with minisectors**. Differenser uppdateras endast vid sektorgränser.

## Jämför varvtider under träning {/* #compare-practice-lap-times */}

Lägg till **Gap to fastest lap** (`best_lap_gap`) bland valda kolumner i en **Timing**-modul. Under träning visar den varje förares bästa varv relativt sessionens snabbaste giltiga bästa varv, till exempel `+0.412`. Snabbaste tid visar `0.000`. Förare utan giltig bästa tid visar `—`.

Kortet använder i första hand avståndet från livetimingen. Om det saknas beräknar kortet differensen från timingkällans aktuella giltiga bästa tider. Val av en förare eller ett team jämför fortfarande mot hela sessionen. Strukna eller korrigerade bästa tider uppdaterar jämförelsen. Äldre observerade varv används inte för att återställa en borttagen tid.

Den valfria kolumnen finns för träning i livetiming och replay. Den ersätter inte loppavstånd eller kvalavstånd för aktuell del. Befintliga timingprofiler och sparade kolumner förblir oförändrade.

## Jämför förardetaljer {/* #compare-driver-details */}

Öppna **Driver details** i en Timing-modul för att välja information som visas när du väljer en förare. Dessa val är oberoende av **Content and columns**. De ursprungliga detaljfälten är Best lap, Tyre age och Status. Du kan välja andra Timing-fält, inklusive S1-, S2- och S3-minisektorer, utan att lägga till dem i tabellen. Minisektordata begärs bara medan en vald förare behöver dem.

Välj en förare för att fälla ut en detaljrad direkt under föraren i Timing-tabellen. Du kan öppna flera förare samtidigt, och detaljerna för varje förare stannar vid dennes rad när ordningen ändras. Välj föraren igen för att stänga raden, eller använd **Close all driver details** ovanför tabellen. Valet är tillfälligt och hör till denna Timing-modul. Det ändrar inte kortets förarfokus. Byte av session eller replaykontext rensar valet.

Fält som redan visas som tabellkolumner utelämnas från detaljpanelerna. **Recent laps in driver details** kan inkludera äldre slutförda varv utan att upprepa de varv som redan visas som tabellkolumner. Om valda detaljfält och varv inte tillför något utöver tabellen fungerar förarnamnen inte som öppningskontroller. Avmarkera **Show driver details** för att uttryckligen stänga av dem. Saknade värden förblir saknade. Kortet uppskattar inga minisektortider.

Använd **Show text below times** för att dölja varvnummer, kvaldel och annan stödtext under timingvärden. Använd **Show time status icon** för att dölja pil, punkt eller kvadrat i ett timingvärde. Valen gäller oberoende för Last lap, Best lap, sektortider, kombinerade sektor- och minisektorfält, kvaltider och varvjämförelser i denna Timing-modul.


## Kolumner för senaste varv {/* #recent-lap-columns */}

Ställ in **Recent lap columns** under Timing-modulens **Module options** för att jämföra de senaste 1–30 slutförda varven direkt i timingtabellen. Standardvärdet är 0, vilket håller kolumnerna dolda. Varje kolumn märks med sitt varvnummer. Ett streck betyder att ingen användbar tid finns för föraren och varvet.

## Läs timingfärger och symboler {/* #read-timing-colors-and-symbols */}

Öppna **Accessibility and timing colors** för att anpassa timingfärger och kompletterande signaler. Färg är bara en del av betydelsen.

| Signal | Betydelse |
| --- | --- |
| Lila och romb | Snabbast totalt. |
| Grön och cirkel | Personbästa. |
| Gul och kvadrat | En registrerad tid. Gult betyder inte långsammare än föregående varv. |
| Neutralt värde för tidigare varv | Värdet hör till det märkta tidigare varvet. |
| Nedåtriktad triangel med negativ varvdifferens | Ett snabbare varv än angivet referensvarv. |
| Uppåtriktad triangel med positiv varvdifferens | Ett långsammare varv än angivet referensvarv. |
| Positionspil | En positionsförändring mot angiven jämförelse, inte ändrad varvtid. |

Standardvyn för sektorer håller värden från samma varv tillsammans. Alternativet **Latest sectors, with lap labels** kan blanda de senast levererade sektorerna. De enskilda varvetiketterna är viktiga i den vyn. Ett teoretiskt varv är summan av personbästa sektorer och kan kombinera olika varv.

Samma lila romb, gröna cirkel och gula kvadrat används för minisektorstatus. Gult betyder att leverantören markerade segmentet som registrerat utan personbästa eller totalbästa status. Det bevisar inte att segmentet var långsammare än på förarens föregående varv. Återställda, särskilda, saknade och okända källstatusar förblir neutrala i stället för att ges en antagen betydelse. Aktivera Minisectors-modulens statusförklaring när du vill ha förklaringen bredvid datan.

Minisektorstatus är kortlivade dashboarddata som kan uppdateras flera gånger i sekunden över alla förare. Den levereras bara medan ett synligt modulkort behöver den och exponeras inte som sensortillstånd i Home Assistant. Det undviker att fylla Recorder eller skicka en komplett timingtabell för varje liten ändring. Det betyder också att minisektorstatus är avsedd för F1 Sensor-kortet snarare än entitetsbaserade automationer.

Egna färger kan hjälpa dig att skilja timingtillstånden åt. Behåll symboler eller text och kontrollera både ljust och mörkt tema. Hög kontrast, minskad rörelse och läsbara textalternativ ingår i kortets kontroller. Automatiska kontroller räcker inte ensamma för att fastställa kompatibilitet med varje skärmläsare eller enhet.

Track Map flyttar förarmarkörer mjukt mellan efterföljande live- eller replaypositioner. Den går direkt till den nya positionen när minskad rörelse är aktiverad, sessionen ändras, positionen är föråldrad eller det nya provet ligger för långt från det föregående för att vara en sammanhängande rörelse.

Se [kortets tillgänglighet](/cards/modular-accessibility) för särskild vägledning om tangentbord, kontrast och rörelse.

## Fortsätt {/* #continue */}

- [Lägg till minisektorstatus](/cards/minisectors)
- [Ordna en bredare timingvy](/cards/layout)
- [Slå upp attribut för förartiming](/entities/driver-positions)
- [Synka livetiming med din TV](/features/live-delay)
