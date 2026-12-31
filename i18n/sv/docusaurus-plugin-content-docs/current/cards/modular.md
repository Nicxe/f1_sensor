---
id: modular
title: Bygg ditt F1 Sensor-kort
sidebar_label: Förval och redigerare
description: Bygg en Formel 1-vy med förval, anpassningsbara moduler och tillgängliga visuella stilar.
toc_max_heading_level: 2
---

Bygg en kompakt helgöversikt eller en detaljerad sessionsvy med **F1 Sensor**-kortet. Välj innehållet först och anpassa sedan utseendet i den visuella redigeraren.

Kortet får [data automatiskt för sina moduler](/features/card-data-and-sensors). Behåll sensorer aktiverade för automationer, mallar, standardkort eller äldre F1-kort. De begränsar inte modulkortets data. Liveaktivering, kontoåtkomst och sessionstillgänglighet gäller fortfarande.

Nya kort börjar med den tomma mallen **Build your own**. Mallväljaren är öppen så att du kan välja ett förval eller lägga till din första modul. Befintliga sparade kort behåller sina moduler.

## Börja med ett förval {/* #start-with-a-preset */}

1. Redigera din Home Assistant-dashboard och välj **Lägg till kort**.
2. Välj **F1 Sensor**. Om du har flera F1 Sensor-installationer väljer du vilken kortet ska följa.
3. Välj ett förval i tabellen nedan.
4. Granska förhandsvisningen och spara kortet.

| Förval | Ursprungligt innehåll |
| --- | --- |
| Race weekend | Översikt, helgschema och väder. |
| Weather comparison | Aktuella förhållanden och prognos vid loppstart. |
| Follow the session | Sessionsöversikt, timing och Race Control. |
| My driver | Sessionsöversikt, förartiming med senaste varv och Race Control. Välj förare i kortet eller redigeraren. |
| Results and championship | Resultat, mästerskapsställning och poängutveckling. |
| Build your own | Ett tomt kort redo för din första modul. |

Ett förval är en startpunkt. Du kan ändra dess moduler efter att du valt det. Val av ett annat förval visar en granskning innan aktuellt innehåll ersätts. Byte av visuell stil behåller dina innehållsval.

## Förhandsgranska kortet {/* #preview-your-card */}

Home Assistant tillhandahåller kortets enda förhandsvisning. Överst börjar **Preview data** med **Actual data** från din installation. Välj **Sample data** för att prova träning, kval, sprint, lopp, replay eller situationer med saknade data, även när ingen session pågår. Exempeldata märks tydligt med **DEMO**.

Valet påverkar bara förhandsvisningen och ligger kvar medan du redigerar kortet. Det sparas aldrig i dashboardkonfigurationen. Förhandsvisningens kontroller kan inte ändra integrationsinställningar eller starta replay. På små skärmar använder du Home Assistants förhandsvisningsknapp för att visa samma förhandsvisning.

## Återanvänd din egen mall {/* #reuse-your-own-template */}

[Överför en återanvändbar mall](/cards/shared-options#reuse-your-own-template) som JSON. Granska den i redigeraren innan du sparar dashboarden.

## Välj informationen du vill ha {/* #choose-the-information-you-want */}

Använd **Add module** för att lägga till innehåll och välj sedan modulen för att redigera den. Välj fält eller kolumner, ändra ordningen med flyttknapparna och öppna **Module options** för relevanta filter och presentationsval. Moduler kan flyttas, dupliceras, stängas av eller tas bort.

[Hitta en modul efter namn eller ämne](/cards/cards-overview#find-a-module) för inställningar och exempel. För en första layout kan du kombinera [Schedule och Weather](/cards/weekend) eller para ihop [Timing](/cards/timing) med [Race Control](/cards/session#race-control-module).

Datatillgänglighet beror på källa och session. Att lägga till en modul skapar inte saknade observationer, aktiverar inte integrationsfunktioner och garanterar inte tillgång till varje liveflöde. Se [F1TV-åtkomst och datatäckning](/features/f1tv-auth), [historiska resultat](/features/historical-results) och [helganalys](/features/weekend-analysis).

Använd de särskilda modulguiderna nedan för alternativ, exempel, väntetillstånd och datatolkning. Gemensamma kortinställningar har en egen [konfigurationsreferens](/cards/shared-options).

### Jämför teamkamrater {/* #compare-teammates */}

Lägg till **Teammate duels** och öppna **Module options**. Ställ **View** på **Comparison** eller **Table**. Välj **Last selected pair** eller **Preset driver pair** under **Open with**. För ett förval väljer du team och förare under **Driver pair**.

Välj teamnamnet på dashboarden för att byta par i någon av vyerna. Dina valda fält och din vy förblir desamma.

### Dölj sessionsdetaljer och förklaringar {/* #hide-session-details-and-explanations */}

Välj en modul och öppna **Module options**. Stäng av **Show session and event details** för att dölja sessions- eller händelseraden ovanför innehållet. Varje modul har en egen inställning så att du kan visa sessionen en gång och dölja upprepade rader i övriga moduler.

Stäng av **Show explanations** för att dölja hjälptext under timingtabeller och diagram. Analysmoduler som redan har **Show About section** behåller den inställningen för sina förklaringar. Separata innehållsförklaringar, som för däckblandningar, behåller sina egna kontroller. Meddelanden om datatillgänglighet och anslutning förblir synliga.

För **Track map** döljer **Show explanations** avstängt anteckningarna under kartan, inklusive notisen om föregående säsongs referens och den expanderbara listan **Track markings**. **Show experimental notice** styr experimenttexten separat när förklaringar är aktiverade. Stäng av **Show driver positions and status** för att dölja den expanderbara förarlistan. Valen behåller valda banmarkeringar och bilmarkörer på kartan. **Show map status summary** styr kartans egen sessions- och statusrad. Varvprogression, banstatus, förarantal och källsidfot har separata val.

Alla alternativen är aktiverade som standard. I YAML placeras de under modulens `options`:

```yaml
type: custom:f1-sensor-card
modules:
  - id: compact-timing
    type: timing
    options:
      show_context: false
      show_explanation: false
  - id: track-map
    type: map
    options:
      show_context: false
      show_explanation: false
      show_experimental_notice: false
      show_driver_list: false
```

### Välj en minimal Timing-vy {/* #choose-a-minimal-timing-view */}

Ställ **Module presentation** på **Compact** under **Timing → Module appearance** för färgad timingtext, mindre däckmarkeringar och lättare tabelldekoration. Välj **Follow card** för att använda **Card presentation** från **Appearance**. Samma kortinställning stöder varje modul, inklusive resultat, scheman, analys, diagram och kartor. Befintliga kort behåller sin aktuella presentation och sina kolumner.

Aktivera **Overview rows with expandable details** under **Module options** för att visa huvudsakliga lopp- eller kvalvärden i färre kolumner och kombinera GAP/INT. Öppna en förare för resterande valda fält och senaste varv. Översiktsrader gäller vid alla kortbredder. **Compact** ändrar bara presentationen och behåller valda kolumner.

Välj **Combined column** för att visa INT och GAP tillsammans. Ange primärvärdet i redigeraren när du bygger layouten. Kombinerade kolumner och översiktsrader lägger inte till en GAP/INT-växlare på kortet. **Qualifying times to show** kan följa aktuell Q/SQ-del eller visa en vald del med bibehållna kolumnval.

Välj **Position** under **Content and columns** för enbart position eller **Position + change** för position samt vunna eller förlorade placeringar från bekräftad startgrid för samma session. Standard är **Position**. Förarstatusmärken, nedtonade rader för brutna lopp och däckålder bredvid gummiblandningen förblir separata val. Straffmärken följer registrerade beslut. Ett depåbesök bevisar inte ensamt att ett straff avtjänats. Se [kompakta Timing-alternativ](/cards/modular-styling#choose-a-minimal-timing-presentation) för inställningar och standardvärden.

### Följ snabba varvförsök {/* #follow-push-laps */}

[Följ snabba varvförsök](/cards/timing#follow-push-laps) för att gruppera eller filtrera sannolika försök under träning och kval.

### Jämför ett snabbt varvförsök med bästa kvalvarvet {/* #compare-a-push-lap-with-the-best-qualifying-lap */}

[Jämför med bästa kvalvarvet](/cards/timing#compare-a-push-lap-with-the-best-qualifying-lap) med ett verkligt referensvarv från aktuell del.

### Visa depåstopp {/* #show-pit-stops */}

[Konfigurera Pit stops](/cards/pit-stops) och håll rapporterade besök åtskilda från tidtagna stopposter.

### Visa däckhistorik {/* #show-tyre-history */}

Lägg till **Tyres**, öppna **Module options** och välj **History** under **Tyre content**. Varje förare får en vågrät tidslinje med ett segment per känd stint. Avslutade segment finns kvar efter däckbyte. Alla förare delar samma sessionsvarvskala. Varje förares stapel växer med dennes egna slutförda varv.

Välj en förare för att fälla ut alla kända stintar direkt under raden. Välj samma förare igen för att stänga detaljerna. Tabellen visar gummiblandning, loppvarvintervall, körda varv i stinten, däckålder före montering och total däckålder. För en avslutad stint är totalen åldern vid borttagning. För aktuell stint är det senast rapporterad ålder.

Ett använt däck kan börja med tidigare körsträcka. Till exempel innebär **14** varv i stinten plus **3** före montering **17** totalt. De tidigare tre varven förlänger inte segmentet på sessionsvarvens tidslinje. Gummiblandningens bokstav kompletterar färgerna, och använda däck har dessutom ett mönster.

**Show lap progress** styr texten **Lap 44 / 71** ovanför tidslinjen och är aktiverat som standard. Stäng av det för att dölja texten och behålla varvskalan och stintstaplarna.

**Show compound legend** styr förklaringen under tidslinjen och är aktiverat som standard. Stäng av det för att ta bort hela förklaringsraden. I YAML konfigurerar du valen så här:

```yaml
type: custom:f1-sensor-card
modules:
  - id: tyre-history
    type: tyres
    options:
      content: history
      show_lap_progress: false
      show_legend: true
```

:::info
Vyn visar känd historik för vald session. Sen anslutning, omstart av integrationen eller en ofullständig ögonblicksbild från källan kan göra tidigare stintar eller varvgränser otillgängliga. Okända värden visas som **—**, inte noll. **0** före montering betyder en känd startålder på noll varv. Se [Current Tyres](/entities/current-tyres) för underliggande fält.
:::

Under replay återställer förflyttning den registrerade historiken fram till vald position. Förflyttning bakåt tar bort senare stintar från vyn. När en äldre replaycache laddas bygger integrationen om historikindexet från den cachade inspelningen. Den kan bara återställa observationer som finns där. Om **Freeze view** är aktivt, välj **Resume** efter förflyttningen för att visa historiken för den nya positionen.

### Jämför träningsvarvtider {/* #compare-practice-lap-times */}

[Jämför bästa träningsvarv](/cards/timing#compare-practice-lap-times) mot sessionens snabbaste giltiga bästa tid.

### Visa Team Radio (experimentell) {/* #show-team-radio-experimental */}

[Ställ in Team Radio](/cards/team-radio) för experimentell klippuppspelning, förarfilter och valfri manuell transkription. Ljud och transkription startar aldrig automatiskt.

### Visa minisektorer {/* #show-minisectors */}

[Lägg till minisektorstatus](/cards/minisectors) bredvid sektortider eller i en separat modul. Källan tillhandahåller ingen tid för varje minisektor.

### Visa sessionens regnrisk {/* #show-session-rain-risk */}

Välj **Session rain risk** bland fälten i en **Overview**- eller **Weather**-modul. Värdet visar Race Controls publicerade procenttal för den identifierade sessionen, exempelvis **30 % · Practice 3**. Det döljs när ingen matchande bedömning finns och visar ett publicerat **0 %**.

Fältet är separat från väderleverantörens prognossannolikhet och banans regndetekteringsindikator. Öppna detaljerna för originalmeddelande och tidsstämpel. Se [Session Rain Risk](/entities/session-rain-risk) för tillgänglighet och sessionsbeteende.

### Jämför förardetaljer {/* #compare-driver-details */}

[Välj förardetaljer och senaste varv](/cards/timing#compare-driver-details) utan att lägga till varje fält i timingtabellen.

## Dra moduler på plats {/* #drag-modules-into-place */}

[Flytta och ändra storlek på moduler](/cards/layout#drag-modules-into-place) med draghandtag, flyttknappar eller tangentbordskontroller.

## Ordna moduler i kolumner {/* #arrange-modules-in-columns */}

<span id="give-the-card-enough-space" />

[Ordna kolumner och kortbredd](/cards/layout#arrange-modules-in-columns), inklusive att [ge kortet tillräckligt med utrymme](/cards/layout#give-the-card-enough-space). Home Assistant anger yttre bredd. Modulkolumnerna ryms inom den.

## Stapla moduler bredvid en högre modul {/* #stack-modules-beside-a-taller-module */}

Välj **Independent stacks** som kortlayout för att placera flera moduler under varandra bredvid en högre modul. Alla staplar tillhör samma **F1 Sensor**-kort.

Ge till exempel **Timing** tre av fyra kolumner och placera **Tyre history** och **Track map** i en stapel i återstående kolumn. Track map börjar direkt under Tyre history även medan Timing fortsätter bredvid båda. En **Overview**-stapel kan fylla hela kortbredden ovanför dem.

Öppna **Modules → Arrange modules** för att flytta en modul till en stapel, ändra modulordningen i stapeln eller ändra stapelns bredd. Du kan dra från modulens handtag till den markerade positionen i en stapel eller välja modulen och använda **Move to stack**. **Undo** ångrar en slutförd placeringsändring.

Varje modul behåller sin naturliga höjd. Utfälld däckhistorik skjuter nästa modul nedåt inom sin egen stapel. Stapelgrupper saknar synlig ram i det färdiga kortet. Dolda moduler lämnar inga tomma platser. På smala kort flyttas staplarna under varandra med bibehållen intern ordning. Home Assistant styr fortfarande [utrymmet för hela kortet](/cards/layout#give-the-card-enough-space).

<details>
  <summary>Valfritt YAML-exempel</summary>

```yaml
type: custom:f1-sensor-card
layout: stacks
columns: 4
modules:
  - id: overview
    type: overview
  - id: timing
    type: timing
  - id: tyres
    type: tyres
    options:
      content: history
  - id: track-map
    type: map
stacks:
  - id: overview-stack
    column_span: full
    modules:
      - overview
  - id: timing-stack
    column_span: 3
    modules:
      - timing
  - id: side-stack
    column_span: 1
    modules:
      - tyres
      - track-map
```

Listan `modules` definierar innehållet en gång. Varje stapel refererar till sparade modul-ID:n i sin visningsordning. Ange `column_span` på stapeln för att välja bredd. Alla moduler i stapeln använder den bredden.

</details>

## Välj och lås en session {/* #choose-and-lock-a-session */}

[Välj eller lås en session](/cards/shared-options#follow-or-pin-a-session). En låsning behåller en identitet. Den laddar inte replay och startar ingen annan källa.

## Visa moduler villkorligt {/* #show-modules-conditionally */}

[Ställ in modulernas synlighetsvillkor](/cards/shared-options#show-modules-conditionally) för entiteter, värden, skärmstorlek, användare, plats eller tid. Synlighet ändrar presentation, inte behörigheter.

## Gör kortet till ditt eget {/* #make-the-card-your-own */}

[Konfigurera utseendet](/cards/shared-options#choose-appearance), från stilar och täthet till rubriker, fokusmenyer och [egen CSS](/cards/modular-styling).

## Läs timingfärger och symboler {/* #read-timing-colors-and-symbols */}

[Läs den fullständiga timingförklaringen](/cards/timing#read-timing-colors-and-symbols). Färg kombineras med form eller text. En gul registrerad tid betyder inte långsammare än föregående varv.

## Tider och sparade data {/* #times-and-saved-data */}

[Förstå klocktider, saknade data och Freeze view](/cards/shared-options#control-unavailable-data). En fryst avläsning pausar inte replay och ändrar inte automationer.

## Live Delay, spoilers och replay {/* #live-delay-spoilers-and-replay */}

[Använd visningskontroller](/cards/shared-options#use-spoilers-live-delay-and-replay-controls). Replay och Live Delay påverkar vald installation. Globalt spoilerskydd påverkar alla poster.

## Spara, återanvänd och migrera {/* #save-reuse-and-migrate */}

[Spara, exportera eller återanvänd konfigurationen](/cards/shared-options#export-or-reuse-a-configuration). Använd [migreringsguiden](/cards/modular-migration) för att ersätta utfasade dashboardkort.
