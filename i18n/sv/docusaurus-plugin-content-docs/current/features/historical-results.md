---
id: historical-results
title: Bläddra bland historiska resultat
sidebar_label: Historiskt arkiv
description: Använd modulen Historical archive för att granska tidigare resultatlistor och varvdiagram utan att starta Replay Mode.
---

import {Figure} from '@site/src/components/Docs';

Lägg till modulen **Historical archive** i [F1 Sensor-kortet](/cards/cards-overview) för att bläddra bland publicerade resultatlistor, varvtider och varvpositionshistorik från tidigare säsonger. Arkivförfrågningar är separata från Replay Mode.

## Innan du börjar {/* #before-you-start */}

Uppdatera F1 Sensor och ladda om kontrollpanelen. Du behöver en fungerande F1 Sensor-installation och åtkomst till leverantören av historiska resultat. F1TV Auth och en aktiv livesession krävs inte.

## Lägg till arkivmodulen {/* #add-the-archive-module */}

1. Redigera ett **F1 Sensor**-kort eller lägg till ett nytt med **Build your own**.
2. Välj **Add module > Historical archive**.
3. Välj år och arkivvy under **Module options**.
4. Spara kortet.
5. För resultatlistor och varvdiagram väljer du ett Grand Prix och en tillgänglig session. För depåstoppsstatistik väljer du en säsong.

<details>
<summary>Visa resultaten från Australiens Grand Prix 2025</summary>

<Figure src="/img/cards/examples/archive-classification.png" width={780} height={577} alt="Historiskt arkiv med 2025, Australiens Grand Prix och Race valda ovanför de första fem klassificerade förarna." caption="Använd de tre väljarna för att ändra år, Grand Prix eller session. Show all utökar resultatlistan utan att starta en repris." />

</details>

| Arkivvy | Vad den visar |
| --- | --- |
| **Classification** | Publicerade resultat från lopp, sprint, kval, träning och sprintkval |
| **Lap time** | Registrerad varvtidshistorik för valda förare |
| **Lap position** | Registrerad position per varv för valda förare |
| **Pit stops by team** | Stillastående tider för varje team under den valda säsongen |

Resultatlistor för lopp och sprint kan innehålla startposition, varv, slutstatus och poäng. Kval kan innehålla position och Q1–Q3-tider. Vissa sessioner eller äldre säsonger har ofullständig information; ett tomt fält betyder inte att värdet var noll.

För ett Grand Prix lägger du till **Best lap** under modulens anpassade kolumner för att visa varje förares publicerade personbästa. **Race fastest lap** markerar posten som Jolpica rankar först. Öppna detaljerna på förarens rad för att se det publicerade varvnumret för bästa varvet. Varje fält kan saknas oberoende av de andra, även i äldre resultat.

Information om bästa varv kommer från samma resultatförfrågan. Att lägga till kolumnen använder arkivets befintliga cache och delade förfrågningar.

Arkivdata begärs vid behov. Att välja en tävling laddar inte alla säsonger i bakgrunden och startar inte en repris.

Automatiskt val använder publicerade starttider. När en session bara har ett datum blir den valbar automatiskt efter att dagen passerat i banans tidszon, eller i alla tidszoner om banans tidszon är okänd. Om två sessioner inte kan ordnas tillförlitligt väljer du en i sessionsväljaren. Du kan också välja en session utan tid manuellt; ett passerat datum garanterar inte att resultatlistan har publicerats.

Om sessionsväljaren är dold och det automatiska valet inte kan avgöra sessionen öppnar **Choose a recorded session** den tillfälligt. Detta ändrar inte dina sparade kortinställningar. Uttryckligen inställda sessioner undantas från automatiskt val, men du kan fortfarande välja dem manuellt för att granska tillgängliga uppgifter.

Publicerade resultatlistor kan korrigeras senare. Att uppdatera arkivet kan hämta dessa korrigeringar; ett tomt svar är inget bevis på ett slutgiltigt resultat.

### Depåstopp per team {/* #pit-stops-by-team */}

Välj **Pit stops by team** under **Archive view** för att jämföra hur länge bilarna stod stilla under service. Varje teams median omfattar alla publicerade tidtagna stopp för teamet, även stopp som ger noll poäng i utmärkelsen. Det snabbaste stoppet är den kortaste enskilda tiden. Körning genom depågatan är utesluten.

Kontrollera antalet stopp och representerade Grand Prix bredvid varje team. En saknad tid räknas inte som noll. Expandera **Stops by duration** för att jämföra antal och andelar under tre sekunder respektive minst fem sekunder.

Vyn hämtar den valda säsongen från [DHL InMotion](https://inmotion.dhl/en/formula-1/fastest-pit-stop-award/overview) vid behov, med början i 2018 års arkiv. Den första begäran kan ta en stund eftersom Home Assistant läser en tabell per lopp. Korten delar den lokala cachen mellan besök på kontrollpanelen och omstarter. Arkivet och båda jämförelserna kan visa publicerade tider från den schemalagda tävlingsdagen i UTC. De hoppar över framtida datum.

Varje säsongsbegäran har en gräns på en minut, inklusive väntetid på andra säsonger. Om gränsen nås visar kortet tillgängliga resultat. Synliga kort fortsätter automatiskt från den delade cachen. De kontrollerar en nyligen tom lopptabell igen efter 15 minuter under tävlingsveckan. En dold flik fortsätter när du återvänder. Du kan också använda **Check for updated results** eller **Retry archive**. Återuppta ett fryst kort innan du söker efter uppdateringar.

Kortet räknar lopp som väntar på publicering separat från misslyckade förfrågningar, även när inga tider finns. Tidsgrupperna använder de publicerade tiderna. En median kan innehålla en halv millisekund när två mittersta tider medelvärdesbildas.

Kortet behåller de senast verifierade resultaten och markerar dem som sparade om tabellen hoppar över en position, saknar en tid i topplistan eller anger motstridiga tider för samma förare på ett varv. Om en i övrigt giltig tabell har färre stopp väntar integrationen på ett matchande svar vid en senare kontroll innan ändringen accepteras.

Arkiverade lopp och lopp med publicerade tider finns kvar i jämförelsen. Om ett passerat lopp utan resultat försvinner ur den aktuella kalendern måste en andra matchande kontroll bekräfta ändringen. Framtida lopp kan flyttas eller tas bort direkt.

Efter en anropsbegränsning, ett nätverksfel eller tre ogiltiga lopptabeller i följd pausar Home Assistant förfrågningar i minst 15 minuter. Räknaren omfattar flera säsonger och återställs efter en giltig lopptabell eller en paus på grund av tre ogiltiga tabeller. Upprepade fel för samma lopp fördubblar dess väntetid upp till sex timmar så att andra lopp kan uppdateras. Om ett tävlingsdatum skiljer sig från helgens början kräver en ändring till ett annat rimligt stoppdatum två matchande svar. En längre väntetid som leverantören begär gäller även efter omstart. Om den sista F1 Sensor-posten laddas ur avbryts aktiva förfrågningar. Om den tas bort rensas även den delade depåstoppscachen.

```yaml
type: custom:f1-sensor-card
version: 3
modules:
  - type: archive
    options:
      content: pit_stop_statistics
      year: 2026
```

Stillastående tider kommer från DHL InMotion. Copyright © DHL International GmbH. Alla rättigheter förbehållna. Se [DHL:s användarvillkor](https://inmotion.dhl/en/terms-of-use).

### Träning och sprintkval {/* #practice-and-sprint-qualifying */}

I **Classification** väljer du **Practice 1**, **Practice 2**, **Practice 3** eller **Sprint qualifying**. Du kan också låsa modulen till en av dessa sessioner. Träning visar publicerad position, förare, team, bästa varv och antal körda varv. Sprintkval visar position, förare, team och publicerade SQ1–SQ3-tider. En resultatrad kan ha tomma tidsfält.

Arkivet behöver en publicerad starttid och banans tidszon för att kontrollera dessa sessioner. Det kontrollerar först en vald session från dagen efter dess schemalagda datum vid banan. Jolpicas publiceringstidpunkt och historiska täckning varierar. Om en kontroll misslyckas efter att arkivet tidigare hämtat en tabell kan kortet visa de sparade resultaten med hämtningstid. Använd **Check for updated results** när kortet visar att en ny kontroll är tillgänglig. Se [Jolpicas experimentella resultat-API](https://github.com/jolpica/jolpica-f1/discussions/319) och [Jolpicas datavillkor](https://github.com/jolpica/jolpica-f1/blob/main/TERMS.md).

## Öppna arkivet först {/* #open-the-archive-first */}

Använd den visuella redigeraren för vanlig konfiguration. Den här YAML-koden skapar ett kort som bara innehåller Historical archive-modulen och börjar med 2024 valt:

```yaml
type: custom:f1-sensor-card
version: 3
title: Historical results
modules:
  - type: archive
    id: archive-1
    options:
      year: 2024
      content: classification
      show_session_selector: true
```

Om du har flera F1 Sensor-installationer väljer du rätt installation i redigeraren. Ett integrationspost-ID är inte samma sak som ett sensorentitets-ID.

## Arkiv eller Replay? {/* #archive-or-replay */}

| Välj | Vad som händer |
| --- | --- |
| **Historical archive** | Hämtar en resultatlista, varvserie eller jämförelse av säsongens depåstopp. Andra moduler behåller sin konfigurerade källa. |
| **Replay > Load** | Laddar arkiverad tidtagning för uppspelning genom stödda F1-entiteter, moduler och automationer. |
| **Replay telemetry** | Jämför valda varv från reprisen som redan laddats i integrationen. |

För att analysera tidtagningen i en arkiverad session laddar du den sessionen i [Replay Mode](/features/replay-mode) och använder [analysmodulerna](/features/weekend-analysis). Att bara välja den i Historical archive startar inte uppspelning.

För en sparad sessionsidentitet, se [följa eller låsa en session](/cards/shared-options#follow-or-pin-a-session). En låsning behåller kontexten; den startar inte uppspelning.

## När data saknas {/* #when-data-is-missing */}

- **Inga tävlingar eller sessioner:** kontrollera året och prova en annan publicerad session. Historisk tillgänglighet varierar mellan säsonger och sessionstyper.
- **Ett fel med Try again:** försök igen efter att ha kontrollerat anslutningen. Att installera om kortet kan inte få en otillgänglig leverantör att svara.
- **Resultatlista utan varvhistorik:** resultatlistor, varvutveckling och telemetri har separat täckning.
- **Dolda resultat:** kontrollera [No Spoiler Mode](/features/no-spoiler-mode) och visa data först när du är redo.
- **Modulen är otillgänglig:** bekräfta att rätt F1 Sensor-installation är vald och använd [kontrollerna för kortladdning](/cards/installation#card-loading-checks).

Om du fortfarande använder ett utfasat Results-, Session Archive- eller Lap Position Progression-kort följer du [Byt till F1 Sensor-kortet](/cards/modular-migration).
