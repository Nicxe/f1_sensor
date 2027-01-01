---
id: weekend
title: "Schema en weer"
description: "Plan het weekend met een aftelling, sessietijden, voorspellingen en neerslagradar."
---

import {Figure} from '@site/src/components/Docs';

Plan het weekend met een aftelling, sessietijden, voorspellingen en neerslagradar. Gebruik **Race weekend** om te beginnen met Overzicht, Schema en twee Weergaven voor weer. Je kunt het schema bekijken, zelfs wanneer er geen sessie bezig is.

Bewerk een kaart van **F1 Sensor**, kies **Module toevoegen** en selecteer hieronder de module. Controleer de voorbeeldweergave en sla de kaart op wanneer je klaar bent.

## Overzichtsmodule {/* #overview-module */}

Voeg **Overzicht** toe en begin met de velden meeting, circuit en aftelling. Optionele sessiestatus, trackstatus, rondetempo en sessieklokken gebruiken de gegevens die beschikbaar zijn voor de geselecteerde installatie en sessie van de kaart.

Selecteer **Sessieregenrisico** om het percentage te tonen dat door Race Control is gepubliceerd, met het sessielabel, bijvoorbeeld **30 % · Oefening 3**. Het veld wordt verborgen wanneer er geen geldige beoordeling beschikbaar is; een expliciete **0 %** blijft zichtbaar. Open de waarde om het oorspronkelijke bericht en de tijdstempel te lezen. Hiervoor is geen Race Control-module of ingeschakelde sensorentiteit vereist. Zie [Session Rain Risk](/entities/session-rain-risk).

Gebruik [Volgende race](/entities/next-race) voor schema-velden, [Huidige sessie](/entities/current-session) voor het sessielabel en de [klokvergelijking](/reference/overview#which-session-clock) om de juiste timer te kiezen.

<Figure src="/img/cards/f1-sensor-race-weekend.png" width={355} height={480} alt="De module Overview toont de Grand Prix van Azerbeidzjan, het Baku City Circuit en een aftelklok boven het trainingsschema." caption="De voorinstelling Race weekend zet de aftelklok boven Schedule. De getoonde datum is een voorbeeld." />

### Volgende race tussen sessies {/* #next-race-between-sessions */}

Open **Overzicht > Module-opties > Overzichtsmodus** en kies **Volgende race**. **Standaard** blijft de standaard. Je opgeslagen velden en lay-out blijven behouden voor live sessies, rode vlaggen, kwalificatiepauzes en replays. Kies **Standaard** om deze velden altijd te gebruiken.

<details>
<summary>Zie de tussen-sessieweergave voor Bahrein</summary>

<Figure src="/img/cards/examples/next-race.png" width={552} height={720} alt="De weergave Next race toont Sakhir, een aftelklok, de omtrek van het circuit en tabbladen voor winnaars, snelste rondes, circuit en tijdschema." caption="Dit voorbeeld gebruikt de voorlopige openingsrace van 2027. Open Schedule om de sessietijden te zien in plaats van de lijst met eerdere winnaars." />

</details>

```yaml
type: custom:f1-sensor-card
modules:
  - type: overview
    options:
      overview_mode: next_race
```

Tussen weekends wijst de hoofd-aftelling naar de Grand Prix. Vanaf 24 uur voor de eerste sessie volgt deze de eerstvolgende gepubliceerde starttijd en blijft de racetijd zichtbaar. Datums zonder bevestigde tijd blijven datums. Een gepasseerde starttijd alleen kan niet bevestigen dat een sessie live is.

- **Winnaars** toont tot vijf recente bezoeken, inclusief de startpositie van de winnaar wanneer beschikbaar. Elke dag wordt één feit geselecteerd. Gebruik **Volgende circuitfeit** om nog een feit te lezen. Een uitspraak over alle vijf starts vereist vijf geldige startgridposities. De startgrid kan afwijken van het kwalificatieresultaat.
- **Snelste ronden** vermeldt bij elk bezoek de snelste race-ronde met een geverifieerde tijd, coureur en rondenummer. Dit zijn individuele race-resultaten, geen circuitrecord.
- **Circuit** bevat de eerste kampioenschapsrace, aantal bezoeken, geplande ronden, winnende marge en, waar beschikbaar, de leidende coureurs en constructeurs qua overwinningen. Een marge vereist twee finishers in dezelfde ronde en een gepubliceerde tijdsverschil. Het weekendoverzicht identificeert standaard- en sprintraceweekenden. Sprint-ronden verschijnen apart wanneer beschikbaar.
- Voor de races van 2027 in [Sakhir](https://www.formula1.com/en/racing/2027/bahrain) en [Monza](https://www.formula1.com/en/racing/2027/italy) toont **Circuit** ook de lengte van het circuit en het race-ronderecord. De afstand wordt gelabeld met de bijbehorende referentierace, [Bahrein 2025](https://www.formula1.com/en/racing/2025/bahrain) of [Italië 2026](https://www.formula1.com/en/racing/2026/italy).
- **Schema** volgt de weekendindeling en toont gepubliceerde tijden in de tijdzone van de kaart. **Compact** houdt de aftelling en het dagelijkse feit zichtbaar. Vouw **Details** uit voor de andere informatie.

Wanneer de volgende sessie een sprint of Grand Prix is, kan **Volgende race** tot 48 uur voor de start de eerste twee startposities tonen. De kop geeft een voorlopige of bevestigde grid aan. Een bevestigde grid kan ook tonen waar elke coureur is geëindigd in de kwalificatie. Meld je aan bij Formula 1 in de integratie zodat de kaart het circuit, de sessie en de geplande start kan verifiëren aan de hand van het Live Timing-schema. Als de live bron niet beschikbaar is, vertraagd is of verborgen wordt door spoilerbescherming, kun je nog steeds het schema gebruiken.

De kaart hergebruikt de race-resultaten die al zijn opgehaald voor de circuitgeschiedenis. De integratie stuurt de extra details rechtstreeks naar de kaart en laat de kenmerken van de Next Race-sensor ongewijzigd. Onvolledige resultaten beperken de beschikbare feiten. Als spoilerbescherming actief is of historische gegevens niet betrouwbaar zijn, houdt de kaart de kalender zichtbaar en laat de resultaten weg.

Tijdens de winterstop van 2026–27 toont de voorlopige [Bahrain-opener](https://www.formula1.com/en/racing/2027/bahrain) kalenderdagen bij het circuit. **Schema** toont de vijf starttijden van Formula 1 in de tijdzone van de kaart. De normale kalender vervangt deze tijden zodra die het overneemt. De kaart bevat een kleine set [Sakhir-resultaten tot en met 2025](https://api.jolpi.ca/ergast/f1/circuits/bahrain/results/1.json?limit=100), aangepast van [Jolpica F1](https://github.com/jolpica/jolpica-f1/blob/main/TERMS.md). Deze fallback geldt alleen voor de geplande opener in Sakhir op 14 maart 2027. De gepubliceerde kalender heeft voorrang.

## Schemamodule {/* #calendar-module */}

Voeg **Schema** toe. Kies onder **Module-opties** het weekend of het hele seizoen, de opgenomen sessietypen en de tijd van Home Assistant, circuit of UTC. Je kunt verstreken starts dimmen of verbergen, de volgende sessie markeren en de circuittijd tonen.

<Figure src="/img/cards/examples/schedule.png" width={632} height={220} alt="De start van de race in Bahrein staat vermeld als 15.00 uur UTC en 18.00 uur op het circuit. De starttijd is als voorlopig gemarkeerd." caption="Selecteer UTC en schakel Also show circuit time in om dezelfde start in twee tijdzones te vergelijken. De getoonde datum en tijd waren voorlopig." />

De dashboardmodule gebruikt gegevens van [de volgende race](/entities/next-race) en [het seizoensschema](/entities/current-season). De native [Season Calendar-entiteit](/entities/season-calendar) is een afzonderlijke manier om sessies weer te geven en kalenderautomatiseringen te bouwen.

## Weermodule {/* #weather-module */}

Voeg **Weer** toe en kies de inhoud onder **Module-opties**: huidige omstandigheden, voorspelling voor de race-start, baancondities of een overzichts-/automatische weergave. Kies metrieken of een compacte lijst en selecteer daarna de gewenste velden.

<Figure src="/img/cards/examples/replay-weather.png" width={630} height={252} alt="Opgenomen weergegevens uit de replay met luchttemperatuur, luchtvochtigheid, windsnelheid en kans op regen tijdens de sessie." caption="Het label Recorded replay geeft aan dat de weergegevens uit de gearchiveerde sessie komen. Dit voorbeeld toont de luchttemperatuur op het circuit." />

Voorspellingen en sessiemetingen hebben verschillende bronnen en beschikbaarheid. Zie de [weervergelijking](/reference/overview#which-weather-entity) en [Track Weather](/entities/track-weather) voordat je een ontbrekende waarde interpreteert als huidige omstandigheden.

Het optionele veld **Sessieregenrisico** gebruikt [de beoordeling van Race Control](/entities/session-rain-risk) voor de geïdentificeerde sessie. Het blijft gescheiden van **Regenkans** in de voorspelling van de weerprovider en **Regen gedetecteerd** in baanobservaties. Wanneer het veld is geselecteerd, verbergt ontbrekende data het, terwijl een gepubliceerde **0 %** wordt getoond.

## Neerslagradarmodule (bèta) {/* #radar-module */}

Voeg **Neerslagradar (bèta)** toe om neerslag in de buurt te zien in relatie tot de geografische omtrek van het circuit. De kaart volgt in eerste instantie de volgende race van de geselecteerde F1 Sensor-installatie. Wanneer het volgende circuit verandert, volgt de kaart dat. Als het volgende circuit onbekend is, wordt niet automatisch een circuit geselecteerd.

De radar gebruikt een weerdienst uit de community. De dekking van grondradar verschilt per circuit, en de kaart geeft een benaderend beeld van naderende regen. Controleer de tijd van de afbeelding en de melding over datakwaliteit wanneer je de kaart interpreteert.

Onder **Module-opties** stel je **Standaard kaartzoom** in op een waarde tussen 5 en 14. De standaardwaarde is 13. Je kunt ook de circuitkiezer verbergen met **Circuitkiezer tonen**, die standaard is ingeschakeld. Wanneer de kiezer zichtbaar is, kun je tijdelijk een ander circuit uit de seizoenskalender bekijken. Als je deze verbergt, keert de kaart terug naar de volgende race. De zoomknoppen passen de huidige weergave aan, en de schaalbalk helpt je de afstand tussen het circuit en de naderende regen in te schatten.

Schakel **Uitleg tonen** uit voor een compactere kaart. Hiermee wordt de algemene tekst onder de kaart en de tijdlijnuitleg verborgen. Afbeeldingstijden, afspeelknoppen, de kleurschaal, informatie over gegevenskwaliteit, bronvermeldingen en eventuele huidige status of waarschuwing voor de circuitindeling blijven zichtbaar.

De tijdlijn richt zich op de 30 minuten vóór en na de laatst beschikbare neerslagafbeelding. Gebruik **Afspelen**, **Pauzeren** of de tijdlijn om die afbeeldingen te vergelijken, en **Laatste** om terug te keren naar de nieuwste recente afbeelding. Elke afbeelding toont het tijdstip en of het recente gegevens of een voorspelling is; de kaart toont ook de leeftijd van de laatste afbeelding en de beschikbare tijdstap. LibreWXR levert momenteel stappen van tien minuten. De kaart verzint geen tussenliggende afbeeldingen en berekent geen precieze aankomsttijd van de regen.

Gebruik de kleurschaal om de intensiteit van neerslag te vergelijken. De gelabelde kleurvakken zijn referentiekleuren; hun dBZ-waarden beschrijven de beeldintensiteit van de provider, niet de gemeten neerslag in mm/u. Dezelfde schaal geldt voor alle neerslag, inclusief sneeuw. Kaartsmoothing en transparantie kunnen de kleuren die je ziet verzachten. Vouw **Beeldintensiteit · dBZ** uit voor de uitleg.

Circuitcontouren komen van [F1 Circuits](https://github.com/bacinger/f1-circuits/tree/8094e957b8d6aa8b9f4510c93968556cccd30e02), een communitydataset. Deze geografische lijnen helpen het circuit te lokaliseren, maar zijn geen opgemeten grenzen of garantie voor de lay-out die voor een bepaald raceweekend is gebruikt. De gemapte contour van Madrid wordt gestippeld weergegeven omdat deze kan afwijken van de huidige circuitindeling. Als er geen contour beschikbaar is, behoudt de kaart de locatie-markering van de kalender en wordt de ontbrekende contour uitgelegd.

LibreWXR combineert grondradar, satellietschattingen voor neerslag en weermodellen bovenop een OpenStreetMap-basiskaart. Verder inzoomen vergroot de beschikbare weergegevens; het verbetert niet de resolutie. Satellietschattingen kunnen meerdere kilometers per datacel beslaan. Zie [de documentatie van de dekking van LibreWXR](https://github.com/JoshuaKimsey/LibreWXR/blob/c917725f5cabf62aaeb8e87978498f8be9719761/docs/coverage.md) voor de verschillen tussen de bronnen.

De informatie over gegevenskwaliteit blijft zichtbaar in compacte modus. **Lokale dekking niet geverifieerd** betekent dat de service de werkelijke bron en oorspronkelijke waarnemingstijd op het circuit niet identificeert. Dit geldt zelfs wanneer de afbeeldingen succesvol laden, waaronder bij Baku, Shanghai, Melbourne, Lusail en Yas Marina. De weergegeven leeftijd is de leeftijd van de afbeelding; deze verifieert niet de leeftijd van lokale waarnemingen. Een duidelijke kaart bevestigt geen droog weer. Vouw de kwaliteitsmelding uit voor meer details.

**Alleen huidige weersituatie:** De module toont de actuele weertijdlijn van de provider. Deze geeft niet het weer uit een opgenomen F1-sessie weer en volgt geen Live Delay. Tijdens terugkijken of vertraagd bekijken selecteer je **Huidig weer tonen** om dit te bekijken. Dit heft Global No Spoiler of een bevroren weergave niet op. Het wijzigen van de context voor terugkijken of vertraging kan opnieuw bevestiging vereisen.

<details>
<summary>Zie waarom de radar wacht tijdens terugkijken</summary>

<Figure src="/img/cards/examples/radar-during-replay.png" width={540} height={720} alt="De radar is gepauzeerd. Bahrein is geselecteerd en de knop Show current weather is zichtbaar." caption="De radar kan een ander circuit tonen dan de replay. Controleer het circuit voordat je Show current weather kiest." />

</details>

Verzoeken en afspelen stoppen wanneer de module verborgen is, het zichtbare gebied verlaat, wordt verwijderd of wordt geblokkeerd door de kijkbediening van de kaart. Terugkeren naar de module laadt de kaart zonder de animatie automatisch opnieuw te starten; selecteer **Afspelen** om te hervatten. Het pauzeren van de animatie houdt de periodieke updates van de zichtbare kaart actief.

Als een kaartverzoek mislukt of de timeout van 15 seconden overschrijdt, wist de kaart de afbeelding en biedt **Opnieuw proberen** aan. Gebruik dit zodra de verbinding weer beschikbaar is en selecteer daarna zo nodig **Afspelen**. De module probeert een mislukt verzoek niet herhaaldelijk opnieuw op de achtergrond. De openbare weerdienst wordt geleverd op basis van best effort; de nauwkeurigheid van neerslag en de betrouwbaarheid tijdens raceweekenden zijn niet gevalideerd.

Je browser haalt weerafbeeldingen rechtstreeks op bij LibreWXR en basiskaarttegels bij OpenStreetMap. Er is geen weer-API-sleutel vereist. De verzoeken gebruiken het circuitgebied, niet de locatie van je apparaat, en bevatten niet je Home Assistant-login of F1 TV-inloggegevens. De services ontvangen je netwerkadres; OpenStreetMap ontvangt ook de oorsprong van je Home Assistant-site als browserreferer. Houd de zichtbare bronvermeldingen zichtbaar. Zie [de voorwaarden van LibreWXR](https://librewxr.net/terms.html) en [het privacybeleid van OpenStreetMap](https://osmfoundation.org/wiki/Privacy_Policy) voor het beleid van de providers.

Voor een compacte kaart die altijd de volgende race volgt:

```yaml
type: custom:f1-sensor-card
modules:
  - type: radar
    options:
      zoom: 13
      show_circuit_selector: false
      show_explanation: false
```

## Gerelateerde handleidingen {/* #related-guides */}

[Zoek een andere module](/cards/cards-overview#find-a-module) · [Wijzig de indeling](/cards/layout) · [Controleer ontbrekende gegevens](/help/overview#no-live-updates)
