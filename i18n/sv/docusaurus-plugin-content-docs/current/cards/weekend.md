---
id: weekend
title: Schema och väder
description: Planera helgen med nedräkning, sessionstider, prognoser och nederbördsradar.
---

import {Figure} from '@site/src/components/Docs';

Planera helgen med nedräkning, sessionstider, prognoser och nederbördsradar. Använd **Race weekend** för att börja med Overview, Schedule och två Weather-vyer. Du kan kontrollera schemat även när ingen session pågår.

Redigera ett **F1 Sensor**-kort, välj **Add module** och välj modulen nedan. Kontrollera förhandsvisningen och spara kortet när du är klar.

## Översiktsmodulen {/* #overview-module */}

Lägg till **Overview** och börja med fälten för tävling, bana och nedräkning. Valfri sessionsstatus, banstatus, varvprogression och sessionsklockor använder de data som finns för kortets valda installation och session.

Välj **Session rain risk** för att visa procentvärdet som Race Control publicerat tillsammans med sessionsetiketten, till exempel **30 % · Practice 3**. Fältet döljs när ingen giltig bedömning finns. Ett uttryckligt **0 %** förblir synligt. Öppna värdet för att läsa originalmeddelandet och dess tidsstämpel. Det kräver varken en Race Control-modul eller en aktiverad sensorentitet. Se [Session Rain Risk](/entities/session-rain-risk).

Använd [Next Race](/entities/next-race) för schemafält, [Current Session](/entities/current-session) för sessionsetiketten och [klockjämförelsen](/reference/overview#which-session-clock) för att välja lämplig klocka.

<Figure src="/img/cards/f1-sensor-race-weekend.png" width={355} height={480} alt="Overview-modulen visar Azerbajdzjans Grand Prix, Baku City Circuit och en nedräkning ovanför träningsschemat" caption="Förvalet Race weekend placerar nedräkningen ovanför Schedule. Datumet som visas är ett exempel." />

### Nästa lopp mellan sessionerna {/* #next-race-between-sessions */}

Öppna **Overview > Module options > Overview mode** och välj **Next race**. **Standard** förblir standardvalet. Dina sparade fält och din layout ligger kvar för livesessioner, röda flaggor, kvalpauser och replay. Välj **Standard** för att alltid använda dessa fält.

<details>
<summary>Se vyn mellan sessionerna för Bahrain</summary>

<Figure src="/img/cards/examples/next-race.png" width={552} height={720} alt="Next race-vyn visar Sakhir, nedräkning, bankontur och flikar för vinnare, snabbaste varv, bana och schema." caption="Exemplet använder den preliminära säsongspremiären 2027. Öppna Schedule för sessionstider i stället för listan med tidigare vinnare." />

</details>

```yaml
type: custom:f1-sensor-card
modules:
  - type: overview
    options:
      overview_mode: next_race
```

Mellan helgerna räknar huvudnedräkningen ned till Grand Prix-loppet. Från 24 timmar före första sessionen följer den nästa publicerade start och håller lopptiden synlig. Datum utan bekräftad tid förblir datum. En passerad starttid kan inte ensam bekräfta att en session är live.

- **Winners** visar upp till fem tidigare besök, inklusive vinnarens startposition när den finns. Ett faktum väljs varje dag. Använd **Next circuit fact** för att läsa ett annat. Ett påstående om alla fem starter kräver fem giltiga startpositioner. Startgriden kan skilja sig från kvalresultatet.
- **Fastest laps** listar det snabbaste loppvarvet vid varje besök med verifierad tid, förare och varvnummer. Detta är enskilda loppresultat, inte ett banrekord.
- **Circuit** innehåller första mästerskapsloppet, antal besök, planerade varv, segermarginal och ledande förare och konstruktörer efter antal segrar när det finns. En marginal kräver två förare i mål på samma varv och en publicerad tidsskillnad. Helgschemat identifierar vanliga helger och sprinthelger. Sprintvarv visas separat när de finns.
- För loppen 2027 i [Sakhir](https://www.formula1.com/en/racing/2027/bahrain) och [Monza](https://www.formula1.com/en/racing/2027/italy) visar **Circuit** också banlängd och loppvarvrekord. Distansen märks med sitt referenslopp, [Bahrain 2025](https://www.formula1.com/en/racing/2025/bahrain) eller [Italien 2026](https://www.formula1.com/en/racing/2026/italy).
- **Schedule** följer helgformatet och visar publicerade tider i kortets tidszon. **Compact** håller nedräkning och dagens fakta synliga. Fäll ut **Details** för övrig information.

När nästa session är sprint eller Grand Prix kan **Next race** visa de två första startpositionerna upp till 48 timmar före start. Rubriken anger om griden är preliminär eller bekräftad. En bekräftad grid kan också visa varje förares kvalposition. Logga in på Formula 1 i integrationen så att kortet kan verifiera bana, session och planerad start mot Live Timing-schemat. Om livekällan är otillgänglig, fördröjd eller dold av spoilerskydd kan du fortfarande använda schemat.

Kortet återanvänder de loppresultat som redan hämtats för banhistoriken. Integrationen skickar extrauppgifterna direkt till kortet och lämnar Next Race-sensorns attribut oförändrade. Ofullständiga resultat begränsar tillgängliga fakta. Om spoilerskydd är aktivt eller historiska data inte är tillförlitliga behåller kortet kalendern och utelämnar resultaten.

Under vinteruppehållet 2026–27 visar den preliminära [premiären i Bahrain](https://www.formula1.com/en/racing/2027/bahrain) kalenderdagar på banan. **Schedule** visar de fem starttiderna från Formula 1 i kortets tidszon. Den vanliga kalendern ersätter tiderna så snart den tar över. Kortet innehåller en liten uppsättning [Sakhir-resultat till och med 2025](https://api.jolpi.ca/ergast/f1/circuits/bahrain/results/1.json?limit=100), anpassade från [Jolpica F1](https://github.com/jolpica/jolpica-f1/blob/main/TERMS.md). Reservdatan gäller bara den planerade premiären i Sakhir den 14 mars 2027. Den publicerade kalendern har företräde.

## Schemamodulen {/* #calendar-module */}

Lägg till **Schedule**. Välj helg eller hela säsongen, inkluderade sessionstyper och Home Assistant-, ban- eller UTC-tid under **Module options**. Du kan tona ned eller dölja passerade starter, markera nästa session och visa bantid.

<Figure src="/img/cards/examples/schedule.png" width={632} height={220} alt="Bahrains loppstart visas som 15.00 UTC och 18.00 på banan, med en etikett för preliminär starttid." caption="Välj UTC och aktivera Also show circuit time för att jämföra samma start i två tidszoner. Datumet och tiden som visas här var preliminära." />

Dashboardmodulen använder data för [nästa lopp](/entities/next-race) och [säsongsschema](/entities/current-season). Den inbyggda [Season Calendar-entiteten](/entities/season-calendar) är ett separat sätt att visa sessioner och bygga kalenderautomationer.

## Vädermodulen {/* #weather-module */}

Lägg till **Weather** och välj innehåll under **Module options**: aktuella förhållanden, prognos vid loppstart, banförhållanden eller översikt/automatisk vy. Välj mätvärden eller en kompakt lista och välj sedan önskade fält.

<Figure src="/img/cards/examples/replay-weather.png" width={630} height={252} alt="Inspelat replayväder med lufttemperatur, luftfuktighet, vindhastighet och sessionens regnrisk." caption="Etiketten Recorded replay identifierar väder från den arkiverade sessionen. Exemplet visar lufttemperatur på banan." />

Prognoser och sessionsmätningar har olika källor och tillgänglighet. Se [väderjämförelsen](/reference/overview#which-weather-entity) och [Track Weather](/entities/track-weather) innan du tolkar ett saknat värde som aktuella förhållanden.

Det valfria fältet **Session rain risk** använder [Race Controls bedömning](/entities/session-rain-risk) för den identifierade sessionen. Det hålls separat från **Rain probability** i väderleverantörens prognos och **Rain detected** i banobservationerna. När fältet är valt döljs det vid saknade data, medan ett publicerat **0 %** visas.

## Nederbördsradarmodulen (beta) {/* #radar-module */}

Lägg till **Precipitation radar (beta)** för att se närliggande nederbörd i förhållande till banans geografiska kontur. Kartan följer inledningsvis nästa lopp från vald F1 Sensor-installation. När nästa bana ändras följer kartan med. Om nästa bana är okänd väljs ingen bana automatiskt.

Radarn använder en gemenskapsdriven vädertjänst. Markradartäckningen varierar mellan banor, och kartan ger en ungefärlig bild av annalkande regn. Kontrollera bildtid och information om datakvalitet när du tolkar kartan.

Ställ in **Default map zoom** från 5 till 14 under **Module options**. Standard är 13. Du kan också dölja banväljaren med **Show circuit selector**, som är aktiverat som standard. När väljaren syns kan du tillfälligt visa en annan bana från säsongskalendern. Om du döljer den återgår kartan till nästa lopp. Zoomknapparna ändrar aktuell vy, och skalstrecket hjälper dig bedöma avståndet mellan banan och annalkande regn.

Stäng av **Show explanations** för en kompaktare karta. Det döljer allmän text under kartan och förklaringen till tidslinjen. Bildtider, uppspelningskontroller, färgskala, datakvalitetsinformation, källangivelser och aktuell status eller varning om banlayout finns kvar.

Tidslinjen fokuserar på de 30 minuterna före och efter den senaste tillgängliga nederbördsbilden. Använd **Play**, **Pause** eller tidslinjen för att jämföra bilderna och **Latest** för att återgå till senaste aktuella bild. Varje bild visar sin tid och om det är aktuella data eller prognos. Kartan visar också den senaste bildens ålder och tillgängligt tidssteg. LibreWXR levererar för närvarande tiominuterssteg. Kortet hittar inte på mellanliggande bilder och beräknar inte en exakt ankomsttid för regn.

Använd färgskalan för att jämföra nederbördsintensitet. De märkta färgrutorna är referensfärger. Deras dBZ-värden beskriver leverantörens bildintensitet, inte uppmätt nederbörd i mm/h. Samma skala gäller all nederbörd, inklusive snö. Kartutjämning och genomskinlighet kan dämpa färgerna du ser. Fäll ut **Image intensity · dBZ** för förklaringen.

Bankonturerna kommer från [F1 Circuits](https://github.com/bacinger/f1-circuits/tree/8094e957b8d6aa8b9f4510c93968556cccd30e02), en gemenskapsdriven datamängd. De geografiska linjerna hjälper dig hitta banan men är inte inmätta gränser eller en garanti för layouten under en viss tävlingshelg. Madrids kartkontur visas streckad eftersom den kan skilja sig från aktuell banlayout. Om ingen kontur finns behåller kartan kalenderns platsmarkör och förklarar att konturen saknas.

LibreWXR kombinerar markradar, satellitbaserade nederbördsuppskattningar och vädermodeller på en OpenStreetMap-baskarta. Inzoomning förstorar tillgängliga väderdata utan att förbättra upplösningen. Satellituppskattningar kan täcka flera kilometer per datacell. Se [LibreWXR:s täckningsdokumentation](https://github.com/JoshuaKimsey/LibreWXR/blob/c917725f5cabf62aaeb8e87978498f8be9719761/docs/coverage.md) för skillnaderna mellan källorna.

Datakvalitetsinformationen är synlig även i kompakt läge. **Local coverage unverified** betyder att tjänsten inte identifierar faktisk källa och ursprunglig observationstid vid banan. Det gäller även när bilderna laddas, bland annat i Baku, Shanghai, Melbourne, Lusail och Yas Marina. Visad ålder gäller bilden och verifierar inte åldern på lokala observationer. En karta utan nederbördsekon bekräftar inte torrt väder. Fäll ut kvalitetsinformationen för fler detaljer.

**Bara aktuellt väder:** Modulen visar leverantörens aktuella vädertidslinje. Den återskapar inte vädret från en inspelad F1-session och följer inte Live Delay. Välj **Show current weather** under replay eller fördröjd visning för att visa den. Detta åsidosätter inte Global No Spoiler eller en fryst vy. Ändrad replay- eller fördröjningskontext kan kräva ny bekräftelse.

<details>
<summary>Se varför radarn väntar under replay</summary>

<Figure src="/img/cards/examples/radar-during-replay.png" width={540} height={720} alt="Radarn är pausad bakom en Show current weather-knapp med Bahrain valt." caption="Radarn kan visa en annan bana än replay. Kontrollera banan innan du väljer Show current weather." />

</details>

Begäranden och uppspelning stoppas när modulen döljs, lämnar det synliga området, tas bort eller blockeras av kortets visningskontroller. När du återgår till modulen laddas kartan utan att animationen automatiskt startas om. Välj **Play** för att fortsätta. Att pausa animationen behåller den synliga kartans regelbundna uppdateringar.

Om en kartbegäran misslyckas eller överskrider sin tidsgräns på 15 sekunder rensar kortet bilden och erbjuder **Try again**. Använd det när anslutningen är tillbaka och välj sedan **Play** vid behov. Modulen försöker inte upprepade gånger igen i bakgrunden efter ett misslyckat anrop. Den publika vädertjänsten tillhandahålls utan leveransgaranti. Nederbördsnoggrannhet och tillförlitlighet under tävlingshelger har inte validerats.

Din webbläsare hämtar väderbilder direkt från LibreWXR och baskarterutor från OpenStreetMap. Ingen väder-API-nyckel krävs. Begärandena använder banområdet, inte din enhets position, och innehåller inte din Home Assistant-inloggning eller F1 TV-uppgifter. Tjänsterna får din nätverksadress. OpenStreetMap får också din Home Assistant-webbplats ursprung som webbläsarens referer. Behåll synliga källangivelser. Se [LibreWXR:s villkor](https://librewxr.net/terms.html) och [OpenStreetMaps integritetspolicy](https://osmfoundation.org/wiki/Privacy_Policy) för leverantörernas policyer.

För en kompakt karta som alltid följer nästa lopp:

```yaml
type: custom:f1-sensor-card
modules:
  - type: radar
    options:
      zoom: 13
      show_circuit_selector: false
      show_explanation: false
```

## Relaterade guider {/* #related-guides */}

[Hitta en annan modul](/cards/cards-overview#find-a-module) · [Ändra layouten](/cards/layout) · [Kontrollera saknade data](/help/overview#no-live-updates)
