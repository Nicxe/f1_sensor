---
id: weekend-analysis
title: Analysera en Formula 1-session
sidebar_label: Sessionsanalys
description: Använd moduler för tidslinje, strategi, dueller och repristelemetri för att förstå en live- eller inspelad session.
---

import {Figure, FlowSteps} from '@site/src/components/Docs';

Kombinera analysmoduler i [F1 Sensor-kortet](/cards/cards-overview) för att gå från en sessionsöversikt till händelserna, tempot och duellerna bakom den. Modulerna kan dela samma fokus på session, förare och team.

<FlowSteps label="Arbetsflöde för sessionsanalys" steps={[
  {title: 'Anslut', description: 'Följ en livesession eller ladda en arkiverad repris.'},
  {title: 'Fokusera', description: 'Välj förare, team eller referens för tidsavstånd.'},
  {title: 'Utforska', description: 'Läs tidslinjen, strategin, duellerna eller inspelad telemetri.'},
  {title: 'Verifiera', description: 'Använd Race Control och publicerade resultat för officiella utfall.'}
]} />

## Bygg ett analyskort {/* #build-an-analysis-card */}

1. Lägg till ett **F1 Sensor**-kort med **Build your own** eller redigera ett befintligt kort.
2. Lägg till **Overview** för sessions- och banstatus. Använd [Timing-guiden](/cards/timing) när du också vill ha livesektorer, snabba varv eller förardetaljer.
3. Lägg till analysmodulerna som besvarar dina frågor: **Session timeline**, **Strategy analysis**, **Battles and position changes**, **Lap history chart**, **Track map** eller **Replay telemetry**.
4. Lägg till **Race Control** för officiella meddelanden och **Results** för publicerade resultatlistor.
5. Välj källa och valfritt en förare eller ett team under **Layout and shared focus**.

För liveanvändning aktiverar du relevanta tidtagningsfunktioner i F1 Sensor-integrationen. För inspelat material lägger du till **Replay**, laddar en session och startar uppspelningen så att analysen kan ta emot dess tidtagning.

Offentlig tidtagning ger sessionskontext. Valfri [F1TV Auth](/features/f1tv-auth) kan lägga till liveströmmar, medan repriser beror på data som publicerats i sessionens arkiv. Replay telemetry behöver en laddad repris med användbara mätvärden för de valda varven.

## Läs sessionens tidslinje {/* #read-the-session-timeline */}

**Session timeline** kombinerar observerade händelser för session, banstatus, Race Control, utredningar, varv, depå, väder, radio, positioner, dueller och resultat. Filtrera kategorier, sök text, välj ordning och begränsa antalet händelser.

<Figure src="/img/cards/examples/replay-timeline.png" width={680} height={331} alt="Fyra depåhändelser med tider, förarkoder, varvnummer och repriskälla." caption="Med depåhändelser sorterade med nyast först står PIA:s stopp på varv 34 överst. Använd förare och varv för att hitta samma stopp i Pit stops." />

Öppna [Pit stops](/cards/pit-stops) för att kontrollera stillastående tid och tid i depågatan när inspelningen innehåller dem.

Händelsetider följer tidszonen och 12-/24-timmarsformatet i din Home Assistant-profil. Tidslinjen och detaljerna för vald händelse visar samma lokala tid som **Race Control** för samma meddelande. Sorteringen använder den underliggande händelsetiden, så att ändra visningens tidszon ändrar inte ordningen.

En händelse utan verifierad tid visar inget klockvärde. Det gäller även äldre data vars tidszon inte kan fastställas. Händelser utan tid visas efter tidsatta händelser; använd kategorifilter eller **Show all** för att hitta dem när radgränsen döljer dem.

En analyshändelse är en tolkning av observerad tidtagning. Dess evidenspoäng är inte samma sak som ett officiellt Race Control-beslut. Saknade radio-, depå- eller väderdata innebär att dessa händelser kan saknas.

## Förstå strategiuppskattningar {/* #understand-strategy-estimates */}

**Strategy analysis** kan visa registrerade stinter, jämförelser av däckblandningar, teamkamraters tempo, uppskattade brytpunkter mellan däckblandningar och observerade utfall av depåcykler. Modulen skiljer registrerade värden från uppskattningar och visar evidens eller antal mätvärden där det finns.

Matchade jämförelser kräver varv som är lämpliga för tempoanalys. Depåvarv, strukna tider, ofullständig eller inkonsekvent tidtagning, okänd banstatus och identifierade avbrott kvalificerar sig inte. Ingen korrigering görs för bränslemängd eller trafik. En jämförelse kan därför vänta på användbara avslutade varv även efter att tidtagningen börjat.

Öppna **Method and supporting laps** för att se metoden, använda varv och uteslutningar. Filtren för innehåll, däckblandning, evidenspoäng och rena varv styr vilka rader som visas; ett förarfilter ändrar inte de sessionsövergripande sammanställningarna av däckblandningar.

<details>
<summary>Se hur ett litet underlag påverkar en stintuppskattning</summary>

<Figure src="/img/cards/examples/replay-stints.png" width={768} height={644} alt="Fyra stinter med mediantempo, ett rent varv och en evidenspoäng på 20 % på varje rad." caption="Varje rad i den här reprisen har bara ett rent varv. Kontrollera antalet mätvärden innan du drar slutsatser om tempot." />

</details>

### Jämför matchade varv mellan teamkamrater {/* #compare-matched-teammate-laps */}

**Paired pace difference** använder medianen av enskilda varvtidsskillnader, med den först listade föraren minus den andra. Förare ordnas efter tävlingsnummer så att sortering eller fokus inte vänder tecknet. Negativa värden betyder att den första föraren registrerade kortare tider i det matchade underlaget; exakt noll är oavgjort. Det krävs minst tre par med samma varvnummer, däckblandning och observerade grönflaggfas. Däckens registrerade ålder i början av varje varv får skilja högst två varv.

Till exempel ger tiderna `[90, 91, 100]` sekunder mot `[91, 99, 101]` skillnaderna `[-1, -8, -1]` och en median på **−1 sekund**. Att subtrahera de två separata medianerna skulle ge **−8 sekunder**, vilket besvarar en annan fråga.

Den visade **Spread (Q1–Q3)** beskriver dessa parade skillnader. Kvartiler använder linjär interpolering vid index `(n − 1) × p`, där `p` är 0,25 eller 0,75. Detta är en beskrivning av underlaget, inte ett konfidensintervall. Möjliga par räknar varje varvnummer som observerats för någon av förarna. En saknad observation eller en misslyckad matchningsregel utesluter det varvet en gång, med en huvudsaklig orsak. Möjliga par är därför lika med använda par plus uteslutna par; färre än tre användbara par ger ingen jämförelse eller vinnare.

Beskrivande mediantempo per förare och sammanställningar av däckblandningar är fortfarande tillgängliga. De kan omfatta olika körperioder och fastställer inte vilken däckblandning som i grunden är snabbast. Äldre integrationsdata utan matchningsmetadata förblir beskrivande och ger ingen vinnare i en parvis jämförelse.

### Läs trender och uppskattningar vid stintbyte {/* #read-trends-and-stint-change-estimates */}

**Observed lap-time trend** anpassar en rät linje till varvtiden mot känd däckålder i början av varje varv. Den använder den senast observerade grönflaggfasen inom en registrerad stint, med minst fem lämpliga varv som spänner över minst fyra varv av däckålder. Om den senaste fasen har otillräckligt underlag ersätts den inte med en äldre fas trend. Ett värde på `+0.2 s/lap` beskriver ökande registrerade varvtider; det är inte ett mått på fysiskt däckslitage. Okänd däckålder förblir okänd, även när inspelningen börjar mitt i en stint.

**Estimated stint-change loss** subtraherar den föregående stintens median för lämpliga varv från det observerade övergångsvarvets tid. Baslinjen använder alla lämpliga varv i stintens senast observerade grönflaggfas. Det kräver ett observerat fysiskt däckbyte, övergångsvarvet med konsekvent tidtagning och minst tre lämpliga baslinjevarv. Stöddetaljerna listar övergångs- och baslinjevarven. Noll och negativa uppskattningar är giltiga aritmetiska resultat och visas som registrerade.

Den här uppskattningen är separat från stillastående stopptid, depågatetid och **Estimated lap loss** i **Pit stops**, som har sin egen referensvarvsmetod. En första ögonblicksbild efter ett däckbyte bevisar inte var bytet skedde. Ofullständiga belägg gör den nya uppskattningen otillgänglig. Befintlig kortkonfiguration fortsätter fungera; äldre trend- och förlustfält från backend ersätter inte dessa striktare värden.

## Förstå dueller och positionsändringar {/* #understand-battles-and-position-changes */}

**Battles and position changes** visar aktuella dueller, duellhistorik eller upptäckta positionsbyten. Använd förar- eller teamfokus för att begränsa vyn och filtrera efter evidenspoäng.

<details>
<summary>Se avstånden bakom tre duelluppskattningar</summary>

<Figure src="/img/cards/examples/replay-battles.png" width={690} height={474} alt="Current battles visar tre förarpar och deras observerade tidsavstånd, vart och ett märkt som en härledd uppskattning." caption="I den här reprisen är avståndet mellan SAI och ALB 0,154 sekunder. Öppna Active battle estimate för att granska de stödjande observationerna." />

</details>

En ändring av tidtagningsposition bevisar inte ensam en omkörning på banan. Depåstopp, straff, varvningar och banstatus kan också ändra ordningen. Läs de stödjande signalerna och använd **Race Control** eller **Results** innan du behandlar en viktig incident eller klassificering som officiell.

## Jämför reprisvarv {/* #compare-replay-laps */}

**Replay telemetry** jämför upp till fyra valda par av förare och varv från den laddade reprisen. Den kan visa registrerade hastighetskurvor och en datatabell för samma mätvärden.

Använd först reprisens sessionsväljare och välj sedan bara varv som finns i telemetrikatalogen. Jämförelse av livetelemetri och härledda kurvannoteringar finns inte. En resultatlista i arkivet innebär inte att telemetri eller fullständiga sektordata finns.

<Figure src="/img/cards/examples/replay-telemetry.png" width={710} height={521} alt="Replay telemetry med Hamilton och Piastri valda för varv 20 och knappen Compare selected laps aktiverad." caption="Välj en förare och ett registrerat varv och tryck sedan på Add lap. Upprepa för den andra föraren och välj Compare selected laps för att kontrollera täckningen." />

Det här är efterhandsanalys av hela den laddade inspelningen, så du kan välja varv efter den aktuella uppspelningspositionen. No Spoiler Mode skyddar fortfarande åtkomsten till vyn.

Varvfönster använder de registrerade observationerna av varje förares antal avslutade varv. De är ungefärliga tidtagningsfönster, inte verifierade tidpunkter för mållinjepassering. En senare varvtids- eller sektoruppdatering flyttar inte en tidigare observation. En inspelning som börjar sent kan inte tillhandahålla en saknad föregående varvgräns; det första varvet kräver också en registrerad sessionsstart. Safety Car-perioder och rödflaggspauser förblir i det observerade fönstret utan påhittad tidsjustering. Luckor i telemetrin förblir luckor, och avståndsuppskattningar hålls tillbaka när den registrerade täckningen är otillräcklig.

## Välj rätt modul efter en session {/* #choose-the-right-module-after-a-session */}

| Fråga | Modul |
| --- | --- |
| Vad var det publicerade resultatet? | Results eller Historical archive |
| Hur ändrades positioner eller varvtider? | Lap history chart eller Historical archive |
| Hur har mästerskapet utvecklats? | Season progression |
| Vad hände under en inspelad session? | Replay med Session timeline, Strategy analysis eller Battles and position changes |
| Vad publicerade funktionärerna? | Race Control eller FIA documents |

Resultatlistor, varvutveckling, analys och telemetri har separat täckning. Ett publicerat resultat garanterar inte ett varvdiagram eller repristelemetri.

## Spoilers och tomma moduler {/* #spoilers-and-empty-modules */}

Behåll [No Spoiler Mode](/features/no-spoiler-mode) aktivt tills du vill visa resultat. Kortets lokala spoilerval kan dölja mer men kan inte åsidosätta integrationens övergripande skydd.

En tom modul kan betyda att inga händelser matchar fokus, att det finns för få rena varv, att reprisen saknar nödvändiga mätvärden eller att källan inte har publicerat data. Använd modulens förklaring för att välja nästa kontroll. Vid ett anslutningsfel verifierar du vald integration och resurs med [kontrollerna för kortladdning](/cards/installation#card-loading-checks).
