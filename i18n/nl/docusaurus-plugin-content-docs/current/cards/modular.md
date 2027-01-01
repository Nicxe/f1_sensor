---
id: modular
title: "Bouw je F1 Sensor-kaart"
sidebar_label: "Voorinstellingen en editor"
description: "Bouw één Formule 1-weergave op basis van voorinstellingen, configureerbare modules en toegankelijke visuele stijlen."
toc_max_heading_level: 2
---

Bouw een compact weekendoverzicht of een gedetailleerde sessieweergave met de **F1 Sensor**-kaart. Kies eerst je inhoud en pas daarna het uiterlijk aan in de visuele editor.

De kaart krijgt automatisch [gegevens voor zijn modules](/features/card-data-and-sensors). Houd sensoren ingeschakeld voor automatiseringen, sjablonen, standaardkaarten of oudere F1-kaarten; ze beperken de gegevens van modulaire kaarten niet. Live-activering, accounttoegang en beschikbaarheid van sessies blijven van toepassing.

Nieuwe kaarten beginnen met het lege sjabloon **Bouw je eigen**. De sjabloonkiezer staat open zodat je een voorinstelling kunt selecteren of je eerste module kunt toevoegen. Bestaande opgeslagen kaarten behouden hun modules.

## Begin met een voorinstelling {/* #start-with-a-preset */}

1. Bewerk je Home Assistant-dashboard en kies **Kaart toevoegen**.
2. Selecteer **F1 Sensor**. Als je meerdere F1 Sensor-installaties hebt, kies dan welke de kaart volgt.
3. Kies een voorinstelling uit de onderstaande tabel.
4. Bekijk de voorbeeldweergave en sla de kaart op.

| Voorinstelling | Initiële inhoud |
| --- | --- |
| Raceweekend | Overzicht, weekendplanning en weer. |
| Weer vergelijking | Huidige omstandigheden en voorspelling voor de race-start. |
| Volg de sessie | Sessioverzicht, timing en Race Control. |
| Mijn coureur | Sessioverzicht, coureurtiming met recente ronden en Race Control. Kies een coureur in de kaart of editor. |
| Resultaten en kampioenschap | Resultaten, kampioenschapsstanden en puntenverloop. |
| Bouw je eigen | Een lege kaart, klaar voor je eerste module. |

Een preset is een startpunt. Je kunt de modules ervan wijzigen nadat je hem hebt geselecteerd. Als je een andere preset selecteert, verschijnt er eerst een controle voordat de huidige inhoud wordt vervangen; als je de visuele stijl wijzigt, blijven je inhoudskeuzes behouden.

## Bekijk een voorbeeld van je kaart {/* #preview-your-card */}

Home Assistant biedt de enige preview van de kaart. Bovenaan staat **Preview data**
begint met **Actual data** uit je installatie. Kies **Sample data** om te proberen
oefenen, kwalificatie-, sprint-, race-, replay- of ontbrekende-gegevensscenario's, zelfs wanneer er geen
sessie actief is. Voorbeeldgegevens worden duidelijk gemarkeerd met **DEMO**.

Deze keuze beïnvloedt alleen de preview en blijft geselecteerd terwijl je de kaart bewerkt.
Het wordt nooit opgeslagen in je dashboardconfiguratie. Previewbedieningen kunnen niet
integratie-instellingen wijzigen of het afspelen van replay starten. Gebruik op kleine schermen de previewschakelaar van Home
Assistant om dezelfde preview te tonen.

## Gebruik je eigen sjabloon opnieuw {/* #reuse-your-own-template */}

[Breng een herbruikbaar sjabloon](/cards/shared-options#reuse-your-own-template) over als JSON. Bekijk het in de editor voordat je het dashboard opslaat.

## Kies de informatie die je wilt {/* #choose-the-information-you-want */}

Gebruik **Add module** om inhoud toe te voegen en selecteer vervolgens de module om deze te bewerken. Selecteer velden of kolommen, rangschik ze opnieuw met de verplaatsknoppen en open **Module options** voor relevante filters en weergavekeuzes. Modules kunnen worden verplaatst, gedupliceerd, uitgeschakeld of verwijderd.

[Zoek een module op naam of onderwerp](/cards/cards-overview#find-a-module) voor de instellingen en voorbeelden. Voor een eerste lay-out kun je [Schedule and Weather](/cards/weekend) combineren of [Timing](/cards/timing) koppelen aan [Race Control](/cards/session#race-control-module).

De beschikbaarheid van gegevens hangt af van de bron en sessie. Het toevoegen van een module creëert geen ontbrekende waarnemingen, schakelt geen integratiefuncties in en garandeert geen toegang tot elke live stream. Zie [F1TV-toegang en gegevensdekking](/features/f1tv-auth), [historische resultaten](/features/historical-results) en [weekendanalyse](/features/weekend-analysis).

Gebruik de onderstaande gerichte modulegidsen voor opties, voorbeelden, wachttoestanden en gegevensinterpretatie. Gedeelde kaartinstellingen hebben hun eigen [configuratiehandleiding](/cards/shared-options).

### Teamgenoten vergelijken {/* #compare-teammates */}

Voeg **Teammate duels** toe en open **Module options**. Stel **View** in op **Comparison** of **Table**. Kies onder **Open with** voor **Last selected pair** of **Preset driver pair**. Kies voor een preset het team en de coureurs onder **Driver pair**.

Selecteer op het dashboard de teamnaam om paren in beide weergaven te wisselen. Je geselecteerde velden en weergave blijven hetzelfde.

### Sessiedetails en uitleg verbergen {/* #hide-session-details-and-explanations */}

Selecteer een module en open **Module options**. Schakel **Show session and event details** uit om de sessie- of evenementregel boven de inhoud te verbergen. Elke module heeft zijn eigen instelling, zodat je de sessie één keer kunt tonen en herhaalde regels in de andere modules kunt verbergen.

Schakel **Show explanations** uit om helptekst onder timingtabellen en grafieken te verbergen. Analysemodules die al **Show About section** hebben, behouden die instelling voor hun uitleg. Aparte inhoudslegenda's, zoals de legenda voor bandencompound, behouden hun eigen bedieningselementen. Berichten over beschikbaarheid van gegevens en verbinding blijven zichtbaar.

Voor **Track map** schakel je **Show explanations** uit om de notities onder de kaart te verbergen, inclusief de notitie over de basislijn van het vorige seizoen en de uitklapbare lijst **Track markings**. **Show experimental notice** regelt de experimentele tekst afzonderlijk terwijl uitleg is ingeschakeld. Schakel **Show driver positions and status** uit om de uitklapbare coureurslijst te verbergen. Deze keuzes houden de geselecteerde markeringen en autoadvies op de kaart zichtbaar. **Show map status summary** regelt de eigen sessie- en statusregel van de kaart; rondevoortgang, baanstatus, aantal coureurs en de bronvoettekst hebben afzonderlijke keuzes.

Al deze opties staan standaard aan. Plaats ze in YAML onder de `options`:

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

### Kies een minimale Timing-weergave {/* #choose-a-minimal-timing-view */}

Stel in **Timing → Module appearance** **Module presentation** in op **Compact** voor gekleurde timingtekst, kleinere bandenmarkeringen en lichtere tabelopmaak. Kies **Follow card** om **Card presentation** te gebruiken uit **Appearance**. Dezelfde kaartinstelling ondersteunt elke module, inclusief resultaten, schema's, analyse, grafieken en kaarten. Bestaande kaarten behouden hun huidige presentatie en kolommen.

Schakel onder **Module options** **Overview rows with expandable details** in om de belangrijkste race- of kwalificatiewaarden in minder kolommen weer te geven en GAP/INT te combineren. Open een coureur voor de resterende geselecteerde velden en recente ronden. Overzichtsrijen gelden bij elke kaartbreedte. **Compact** verandert alleen de weergave en behoudt je gekozen kolommen.

Kies **Combined column** om INT en GAP samen weer te geven. Stel de primaire waarde in de editor in bij het opbouwen van de lay-out; gecombineerde kolommen en overzichtsrijen voegen geen GAP/INT-schakelaar toe aan de kaart. **Qualifying times to show** kan de huidige Q/SQ-deel volgen of een gekozen deel tonen terwijl je opgeslagen kolomkeuzes behouden blijven.

Kies onder **Content and columns** **Position** voor alleen de positie of **Position + change** voor de positie en de plaatsen die zijn gewonnen of verloren ten opzichte van de bevestigde startopstelling voor dezelfde sessie. De standaardinstelling is **Position**. Badges voor coureursstatus, grijs weergegeven afgevallen rijen en bandleeftijd naast de compound blijven aparte keuzes. Strafbadges volgen geregistreerde beslissingen; een pitbezoek alleen bewijst niet dat een straf is uitgezeten. Zie [opties voor compacte timing](/cards/modular-styling#choose-a-minimal-timing-presentation) voor de instellingen en standaardwaarden.

### Pushronden volgen {/* #follow-push-laps */}

[Volg pushronden](/cards/timing#follow-push-laps) om waarschijnlijke pogingen tijdens training en kwalificatie te groeperen of te filteren.

### Vergelijk een pushronde met de beste kwalificatieronde {/* #compare-a-push-lap-with-the-best-qualifying-lap */}

[Vergelijk met de beste kwalificatieronde](/cards/timing#compare-a-push-lap-with-the-best-qualifying-lap), met één echte referentieronde uit het huidige deel.

### Pitstops tonen {/* #show-pit-stops */}

[Configureer Pit stops](/cards/pit-stops) en houd gerapporteerde bezoeken gescheiden van getimede stopregistraties.

### Bandenhistorie tonen {/* #show-tyre-history */}

Voeg **Tyres** toe, open **Module options** en kies **History** onder **Tyre content**. Elke coureur krijgt een horizontale tijdlijn met één segment per bekende stint. Voltooide segmenten blijven zichtbaar na een bandenwissel. Alle coureurs delen dezelfde sessie-ronde-schaal; de balk van elke coureur groeit met hun eigen voltooide ronden.

Selecteer een coureur om al hun bekende stints direct onder de rij uit te vouwen. Selecteer dezelfde coureur opnieuw om de details te sluiten. De tabel toont de compound, race-rondebereik, gereden ronden in die stint, bandenleeftijd vóór montage en totale bandenleeftijd. Voor een voltooide stint is het totaal de leeftijd bij verwijdering; voor de huidige stint is het de laatst gerapporteerde leeftijd.

Een gebruikte band kan beginnen met eerder gereden kilometers. Bijvoorbeeld, **14** ronden in deze stint plus **3** vóór montage betekent **17** in totaal. Die eerdere drie ronden verlengen het segment op de sessie-rontijdlijn niet. Letters van compounds worden samen met de kleuren weergegeven, en gebruikte banden hebben ook een patroon.

**Toon rondevoortgang** bepaalt de tekst **Lap 44 / 71** boven de tijdlijn en staat standaard aan. Schakel het uit om die tekst te verbergen terwijl de rondeschaal en stintbalken behouden blijven.

**Toon compoundlegenda** bepaalt de uitleg onder de tijdlijn en staat standaard aan. Schakel het uit om de volledige legendaregel te verwijderen. Configureer deze keuzes in YAML als volgt:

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
De weergave toont bekende geschiedenis voor de geselecteerde sessie. Laat aansluiten, de integratie opnieuw starten of een onvolledige bronsnapshot ontvangen kan ertoe leiden dat eerdere stints of rondegrenzen niet beschikbaar zijn. Onbekende waarden worden weergegeven als **—**, niet als nul. **0** vóór het monteren betekent een bekende startleeftijd van nul ronden. Zie [Current Tyres](/entities/current-tyres) voor de onderliggende velden.
:::

Tijdens het afspelen herstelt zoeken de opgenomen geschiedenis tot aan de geselecteerde positie. Achteruit zoeken verwijdert latere stints uit de weergave. Wanneer een oudere replaycache wordt geladen, bouwt de integratie zijn geschiedenisindex opnieuw op uit de gecachte opname; alleen observaties die in die opname aanwezig zijn kunnen worden hersteld. Als **Freeze view** actief is, kies dan **Resume** na het zoeken om de geschiedenis voor de nieuwe positie weer te geven.

### Vergelijk rondetijden in de training {/* #compare-practice-lap-times */}

[Vergelijk de beste rondes in de training](/cards/timing#compare-practice-lap-times) met de snelste geldige sessiebeste ronde.

### Toon Team Radio (experimenteel) {/* #show-team-radio-experimental */}

[Stel Team Radio](/cards/team-radio) in voor experimenteel afspelen van clips, coureurfilters en optionele handmatige transcriptie. Audio en transcriptie starten nooit automatisch.

### Toon minisectoren {/* #show-minisectors */}

[Voeg de status van minisectoren](/cards/minisectors) toe naast sectorijden of in een afzonderlijke module. De bron levert geen tijd voor elke minisector.

### Toon regenrisico voor de sessie {/* #show-session-rain-risk */}

Selecteer **Session rain risk** in de velden van een module **Overview** of **Weather**. De waarde toont het door Race Control gepubliceerde percentage voor de geïdentificeerde sessie, zoals **30 % · Practice 3**. Het blijft verborgen wanneer geen overeenkomende beoordeling beschikbaar is en toont een gepubliceerde **0 %**.

Dit veld staat los van de voorspelde waarschijnlijkheid van de weerprovider en de regendetectie-indicator van het circuit. Open de details voor het originele bericht en de tijdstempel. Zie [Session Rain Risk](/entities/session-rain-risk) voor beschikbaarheid en sessiegedrag.

### Vergelijk coureurgegevens {/* #compare-driver-details */}

[Kies coureurgegevens en recente rondes](/cards/timing#compare-driver-details) zonder elk veld aan de timingtabel toe te voegen.

## Sleep modules op hun plaats {/* #drag-modules-into-place */}

[Verplaats en wijzig de grootte van modules](/cards/layout#drag-modules-into-place) met sleepgrepen, verplaatsknoppen of toetsenbordbediening.

## Rangschik modules in kolommen {/* #arrange-modules-in-columns */}

<span id="give-the-card-enough-space" />

[Rangschik kolommen en kaartbreedte](/cards/layout#arrange-modules-in-columns), inclusief [de kaart genoeg ruimte geven](/cards/layout#give-the-card-enough-space). Home Assistant bepaalt de buitenbreedte; modulekolommen passen daarbinnen.

## Stapel modules naast een hogere module {/* #stack-modules-beside-a-taller-module */}

Kies **Independent stacks** als de lay-out van de kaart om meerdere modules te plaatsen
onder elkaar naast een hogere module. Alle stapels horen bij dezelfde
**F1 Sensor**-kaart.

Geef bijvoorbeeld **Timing** drie van de vier kolommen en plaats **Tyre history**
en **Track map** in een stapel met de resterende kolom. Track map begint
direct onder Tyre history, zelfs terwijl Timing naast beide doorgaat. Een
**Overview**-stapel kan de volledige kaartbreedte erboven innemen.

Open **Modules → Arrange modules** om een module naar een stapel te verplaatsen, de modules daarin te herschikken
of de breedte van de stapel te wijzigen. Je kunt vanuit een greep van een module
naar de gemarkeerde positie in een stapel slepen, of de module selecteren en
**Move to stack** gebruiken. **Undo** draait een voltooide wijziging van de indeling terug.

Elke module behoudt zijn natuurlijke hoogte. Het uitbreiden van tyre history duwt de volgende
module omlaag binnen de eigen stapel. Stapelgroepen hebben geen zichtbare rand in de
voltooide kaart. Verborgen modules laten geen lege ruimte achter. Op smalle kaarten
bewegen stapels onder elkaar en behouden hun interne volgorde. Home Assistant blijft
de [ruimte bepalen die beschikbaar is voor de hele kaart](/cards/layout#give-the-card-enough-space).

<details>
  <summary>Optioneel YAML-voorbeeld</summary>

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

De `modules` lijst definieert de inhoud in één keer. Elke stapel verwijst naar die opgeslagen
module-id's in de weergavevolgorde. Stel `column_span` in op de stapel om de
breedte te kiezen; alle modules in die stapel gebruiken die breedte.

</details>

## Kies en vergrendel een sessie {/* #choose-and-lock-a-session */}

[Kies of pin een sessie](/cards/shared-options#follow-or-pin-a-session). Een pin behoudt een identiteit; hij laadt geen replay en start geen andere bron.

## Toon modules conditioneel {/* #show-modules-conditionally */}

[Stel zichtbaarheidvoorwaarden van modules](/cards/shared-options#show-modules-conditionally) in voor entiteiten, waarden, schermgrootte, gebruikers, locatie of tijd. Zichtbaarheid verandert de presentatie, niet de machtigingen.

## Maak de kaart helemaal van jou {/* #make-the-card-your-own */}

[Configureer de weergave](/cards/shared-options#choose-appearance), van stijlen en dichtheid tot koppen, focusmenu’s en [aangepaste CSS](/cards/modular-styling).

## Lees timingkleuren en symbolen {/* #read-timing-colors-and-symbols */}

[Lees de volledige timinglegenda](/cards/timing#read-timing-colors-and-symbols). Kleur wordt gecombineerd met vorm of tekst; een gele geregistreerde tijd betekent niet dat deze langzamer is dan de vorige ronde.

## Tijden en opgeslagen gegevens {/* #times-and-saved-data */}

[Begrijp kloktijden, ontbrekende gegevens en de Freeze-weergave](/cards/shared-options#control-unavailable-data). Een bevroren weergave pauzeert de replay niet en verandert automatiseringen niet.

## Live Delay, spoilers en replay {/* #live-delay-spoilers-and-replay */}

[Gebruik de weergavebediening](/cards/shared-options#use-spoilers-live-delay-and-replay-controls). Replay en Live Delay hebben invloed op de geselecteerde installatie; globale spoilerbescherming heeft invloed op alle items.

## Opslaan, hergebruiken en migreren {/* #save-reuse-and-migrate */}

[Sla de configuratie op, exporteer of hergebruik deze](/cards/shared-options#export-or-reuse-a-configuration). Gebruik de [migratiehandleiding](/cards/modular-migration) om afgeschafte dashboardkaarten te vervangen.
