---
id: shared-options
title: Konfigurera F1 Sensor-kortet
sidebar_label: Gemensamma inställningar
description: Förstå installationsval, layout, fokus, sessioner, utseende och sparat kortbeteende.
---

Använd den visuella redigeraren för att konfigurera **F1 Sensor**-kortet. Redigeraren skriver en `custom:f1-sensor-card`-konfiguration med kortets moduler, gemensamma kontext och utseende.

## Välj en F1 Sensor-installation {/* #select-an-f1-sensor-installation */}

Med en integrationspost hittar kortet installationen och dess entiteter automatiskt. Med flera poster väljer du avsedd installation överst i redigeraren.

Det sparade `f1_entry_id` identifierar en integrationsinstallation, inte en entitet. Klistra inte in ett sensorentitets-ID i fältet.

```yaml
type: custom:f1-sensor-card
f1_entry_id: 01JEXAMPLEENTRYID
```

Kortet hittar omdöpta entitets-ID:n och postsuffix automatiskt. Modulerna använder sedan matchande entiteter från vald installation.

## Välj layout och gemensamt fokus {/* #choose-layout-and-shared-focus */}

Välj **Stack** för att visa moduler efter varandra, **Tabs** för en modul åt gången eller **Columns** för att placera moduler sida vid sida. Se [modullayout och kortbredd](/cards/layout) för storlek och tangentbordskontroller. Kortet kan också ha gemensamt förar- eller teamfokus så att relaterade moduler följer samma val.

Förarfokusmenyn visar kompakta förarkoder med tre bokstäver. Avmarkera **Show driver focus menu** för att dölja den på kortet. Menyn visas som standard. Att dölja den tar inte bort en sparad standardförare eller en moduls eget förarval.

För flera kort i samma dashboardvy kan du ange samma kontextgrupp för att dela tillfälligt fokus. Du kan också dela tillfälligt sessionsval. Grupptillståndet är lokalt för dashboardvyn, webbläsaranslutningen och F1 Sensor-installationen. Det ändrar inte integrationens Favorite Driver-väljare, Replay Mode, Live Delay eller automationer.

Låsta kort och självständigt konfigurerade moduler behåller sina egna val i stället för att följa gruppen. Gruppen kan inte styra replay, Live Delay eller automationer. Tillfälliga gruppval är inte personliga inställningar som synkroniseras mellan enheter.

## Följ eller lås en session {/* #follow-or-pin-a-session */}

Öppna **Layout and shared focus** för att välja om kortet följer automatisk källa, livesessionen eller laddad replay. När integrationen exponerar en fullständig stabil identitet erbjuder redigeraren även **Pin current live session** eller **Pin loaded replay**. En Archive-modul kan låsa tävling och session som valts från dess historiska katalog.

| Källa | Beteende |
| --- | --- |
| **Automatic source** | Använder mest relevant aktuell källa |
| **Follow live session** | Följer aktiv livesession |
| **Follow loaded replay** | Följer sessionen som är laddad i Replay Mode |
| Låst live-, replay- eller arkividentitet | Behåller vald session i stället för att byta till en annan utan besked |

En modul kan ärva kortet, följa en källa självständigt eller behålla en egen låst session. Modulval går före kortlåsning. Ett låst kort går före ett tillfälligt gruppval. Om en sparad identitet saknas behåller kortet den och förklarar avvikelsen. Det visar aldrig den aktuella sessionen i stället utan besked. Att låsa replay laddar eller startar den inte, och att låsa livedata startar ingen annan livekälla. Låsning ändrar visningskontext utan att ändra gemensamt Replay Mode.

Använd **Show in session phases** under **Module options** för att välja **Before**, **Active or interrupted**, **Finished** och **Unknown**. En modul som döljs av aktuell fas finns kvar sparad i redigeraren. Rödflagg och andra icke-slutliga avbrott räknas som aktiva. Bara ett uttryckligt sluttillstånd räknas som avslutat.

## Hantera otillgängliga data {/* #control-unavailable-data */}

<span id="times-and-saved-data" />

Klocktider följer din Home Assistant-profils **Time format**: 12-timmarsformat, 24-timmarsformat, språk eller systemets regionala inställning. Det gäller scheman, Race Control-meddelanden, dokumentpubliceringstider, kartobservationer, kalibrering och frysta vyer. Profilen styr också tidszonen om du inte uttryckligen väljer bantid för ett schema.

Korten håller fokus på det valda Formel 1-innehållet. De visar inte automatiska uppdateringstidsstämplar, förfluten tid sedan uppdatering eller leverantörsrader. Händelse- och sessionstider finns kvar som innehållsfält.

Välj **When data is unavailable** under **Module options**:

| Val | Beteende |
| --- | --- |
| Show explanation | Ersätter otillgängligt innehåll med en förklaring och behåller den sparade konfigurationen. |
| Keep saved data | Behåller tillgängligt sparat innehåll med en notis när uppdateringar avbryts. |
| Hide module | Döljer otillgängligt innehåll tills det kan visas igen. Modulen stannar i konfigurationen. |

När webbläsaren tappar Home Assistant-anslutningen visar kortet en tydlig frånkopplingsnotis. Behållna värden är läsögonblicksbilder, inte bevis på aktuellt livetillstånd. Kontroller för replay, arkiv och telemetri visar eget anslutningstillstånd. Spoilerskydd går fortfarande före behållet eller fryst innehåll.

Statusförklaringar skiljer mellan väntan på en bekräftad kommande session, väntan på observationer, misslyckad källuppdatering och en funktion som inte stöds. En inaktiv källa fastställer inte ensam att sessionen avslutats. Ett tyst Race Control-flöde markeras inte som föråldrat bara för att ingen ny incident inträffat.

Kolumner för mästerskapsprognos förklarar om sessionsidentitet eller prognosdata fortfarande saknas, eller om sessionen inte är Race eller Sprint. Publicerad ställning hålls separat. Track Map skiljer även ett autentiseringsproblem från en accepterad token utan observerade bilpositioner. En giltig token bekräftar inte ensam positionsåtkomst eller täckning.

Replay rapporterar motstridig arkividentitet separat från en cache som behöver byggas om med aktuellt timingformat. Följ vägledningen för laddning eller sessionsval som visas. När en laddad inspelning har otillräckliga identitetsmetadata förklarar statusdetaljerna att identiteten inte kunde verifieras.

Entitetsbaserade moduler kan behålla sitt senast fångade innehåll när en källa blir otillgänglig, även om attributen försvinner. Filter fortsätter gälla för sparat innehåll. Byte av installation, session, replayposition, Live Delay eller spoilerstatus rensar ögonblicksbilderna. De frigörs också när kortet tas bort eller sidan laddas om. Ett tillgängligt tomt resultat ersätter det sparade resultatet i stället för att återuppliva äldre rader.

**Freeze view** fångar en läsögonblicksbild i detta kort. Värdena ligger kvar vid fångstpunkten och identifieras av notisen om läsögonblicksbild. **Resume** återgår till aktuella data. Frysning pausar inte backendens replay, ändrar inte Live Delay och ändrar inte automationer. Knappen visas som standard. Avmarkera **Show Freeze view button** under **Layout and shared focus** om du inte vill ha den på kortet.

## Visa moduler villkorligt {/* #show-modules-conditionally */}

Öppna modulens **Visibility conditions** för att visa den bara när aktuellt Home Assistant-tillstånd matchar dina val. Du kan lägga till villkor för entitetstillstånd, numeriskt värde, skärmstorlek, användare, plats eller tid. Du kan också gruppera villkor med **All conditions (AND)**, **Any condition (OR)** eller **Invert conditions (NOT)**.

Varje villkor på översta nivån måste matcha. Villkoren kombineras med modulens valda sessionsfaser. Redigeraren visar **Visible now**, **Hidden now** eller **Always visible**, medan den sparade modulen förblir tillgänglig för redigering. Dolda moduler tas bort från staplat innehåll, kolumnlayouter och kortets fliklista.

Nya **NOT**-grupper i redigeraren inverterar **Any condition (OR)**. Modulen visas bara när inget av de underordnade villkoren matchar. I YAML använder du `match: any` tillsammans med `condition: not` för detta beteende.

Befintliga **NOT**-grupper med flera villkor och utan `match`-inställning behåller ursprungligt beteende. De inverterar **All conditions (AND)**, så modulen visas om minst ett villkor är falskt. Du kan växla mellan alternativen i redigeraren. Ett enda underordnat villkor ger samma resultat oavsett alternativ.

Ett numeriskt villkor misslyckas när värdet saknas, är tomt eller bara består av blanksteg. Ett värde på noll räknas fortfarande som ett tal.

Du kan exempelvis visa Timing bara när en hjälpare är på och dashboarden är öppen på surfplatta eller dator:

```yaml
type: custom:f1-sensor-card
version: 3
modules:
  - type: timing
    visibility:
      - condition: state
        entity: input_boolean.show_f1_timing
        state: "on"
      - condition: screen
        media_query: "(min-width: 768px)"
```

Använd Home Assistants **Visibility**-flik på kortnivå när du vill dölja hela F1 Sensor-kortet. Modulsynlighet styr bara innehållet inuti kortet. Om alla moduler är dolda kan en Sections-dashboard fortfarande reservera kortets konfigurerade rutnätsyta.

:::info
Synlighet ändrar presentation, inte behörigheter. En användare som har åtkomst till en entitet i Home Assistant kan fortfarande nå den även när en modul är dold.
:::

## Välj utseende {/* #choose-appearance */}

Öppna **Appearance** för att välja stil först och anpassa sedan kontrollerna. Redigerarens aktuella engelska etiketter är:

| Inställning | Alternativ |
| --- | --- |
| **Style** | F1, Home Assistant, Minimal |
| **Theme** | Automatic, Light, Dark |
| **Density** | Compact, Normal, Spacious |
| **Heading font** | Follow style, F1 inspired, Home Assistant |
| **Numerals** | Aligned timing numerals, Home Assistant |
| **Surface** | Follow style, Defined frame, Soft corners and alternating rows, Flat, without a frame |
| **Decorative accent** | Follow style, Neutral, F1, Favorite team, Custom color |
| **Logo variant** | Automatic, Color, Monochrome, White |
| **Logo size** | Small, Normal, Large |
| **Tyre appearance** | Colored ring and letter, Tyre image and letter, Compound name, Tyre image and name |

Stilarna använder samma innehåll och filter. För ett enkelt kort, välj ett förval och anpassa bara stil och täthet. De ytterligare grupperna styr titlar, ytor, accenter, logotyper, flaggor, teamfärger, typografi och däckpresentation. En neutral accent eller teamaccent ändrar dekorationen. Timingstatus har egna färginställningar.

Öppna **Custom CSS (advanced)** när vanliga utseendekontroller inte täcker din layout. CSS gäller bara det kortet och har direkt förhandsvisning. Använd dokumenterade variabler och publika delar i [egen CSS-styling](/cards/modular-styling) i stället för att förlita dig på privata klassnamn.

Modultitlar och tabellhuvuden har separata synlighetsalternativ under **Module appearance**. Dolda rubriker och kolumnetiketter förblir tillgängliga för hjälpmedel. Diagrammens datatabeller behåller sina etiketter.

Förarmenyn på kortnivå använder förarkoder med tre bokstäver för att vara kompakt. Öppna **Layout and shared focus** och avmarkera **Show driver focus menu** om du inte vill ha menyn på kortet. En sparad standardförare eller ett förarval på modulnivå gäller fortfarande när menyn är dold.

:::tip[Placera viktiga fält först]
Placera föraren och den tid eller status du följer mest nära tabellens början. Ett litet antal användbara kolumner är lättare att läsa på telefon än ett helt timingblad.
:::

### Modulspecifik presentation {/* #module-specific-presentation */}

Weather, Battles, Strategy och Replay telemetry visar ett hopfällbart **About**-avsnitt som standard. För att ta bort det från en modul, öppna modulens **Module options** och avmarkera **Show About section**. Varningar, fel och kontroller förblir synliga.

Season progression använder varje förares eller teams etablerade Formel 1-färg när **Team accents** är aktiverat. Välj ett namn i teckenförklaringen eller dess linje i diagrammet för att dölja serien. Välj det överstrukna namnet för att visa den igen. Datatabellen följer synliga serier. Filtret är tillfälligt och ändrar inte sparad kortkonfiguration. När teckenförklaringen döljs visas alla serier igen.

## Håll timingens betydelse synlig {/* #keep-timing-meaning-visible */}

Timingstatus kombinerar färg med form eller textsignal. Lila med romb betyder snabbast totalt, grönt med cirkel betyder personbästa och gult med kvadrat betyder registrerad tid. Varvdifferenser och positionsförändringar använder separata pilar och referenser.

Ställ **Recent lap columns** i en Timing-modul på 1–30 för att visa så många av de senaste slutförda varven som märkta jämförelsekolumner. Behåll 0 för att dölja extrakolumnerna.

Timing- och Minisectors-moduler kan var och en visa remsor med enbart status eller befintliga S1-, S2- och S3-tider tillsammans med remsorna. Varje modul behåller egna fält, ordning, förar- eller teamfokus, sessionskälla och synlighetsvillkor. Minisektorblock innehåller bara leverantörsstatus. De innehåller eller uppskattar ingen tid.

Använd **Accessibility and timing colors** för att ändra paletten, aktivera hög kontrast, minska rörelse och välja form, text eller båda. Se [kortets tillgänglighet](/cards/modular-accessibility) för fullständig vägledning.

Track Map interpolerar efterföljande förarpositioner för mjukare rörelse live och i replay. Minskad rörelse, föråldrade positioner, sessionsbyten och ovanligt stora hopp visas utan animation.

## Använd spoilerskydd, Live Delay och replaykontroller {/* #use-spoilers-live-delay-and-replay-controls */}

Aktivera **Show Live Delay and global spoiler controls** under **Layout and shared focus** för att lägga till den valfria panelen **Viewing settings**.

- Manuella Live Delay-ändringar kräver **Apply live delay**. De påverkar vald installations liveleverans och automationer.
- **Calibrate with TV** vägleder dig genom referensval, väntan och uttrycklig matchning av ögonblicket på TV. Avbryt behåller befintlig fördröjning. Se [Live Delay](/features/live-delay).
- Globalt spoilerskydd påverkar alla F1 Sensor-installationer. Avstängning inkluderar en granskning. Lokal döljning kan inte åsidosätta det.
- Arkivval hämtar historik. De laddar eller startar inte replay.
- Replayåtgärder styr vald installations gemensamma replay. Separata kort är inte oberoende replayspelare.

Demoförhandsvisningar kan inte utföra integrationsåtgärder. Ett sparat korts lokala förarfokus och läsögonblicksbild lämnar också integrationsinställningar oförändrade.

## Exportera eller återanvänd konfiguration {/* #export-or-reuse-a-configuration */}

**Export and import** överför hela kortkonfigurationen som JSON. Import ersätter redigerarutkastet och kan ångras före sparning.

### Återanvänd din egen mall {/* #reuse-your-own-template */}

Öppna **Reusable templates** i den visuella redigeraren, ange ett namn och exportera mallens JSON. På en annan dashboard eller enhet klistrar du in JSON eller öppnar den sparade JSON-filen och väljer **Review template**. Redigeraren visar aktuellt och inkommande innehåll innan något ändras.

Om mallen refererar till en F1 Sensor-installation som inte finns i det aktuella Home Assistant-systemet måste du uttryckligen välja ersättningsinstallationen. Att tillämpa en mall sparar inte dashboarden automatiskt och kan ångras under redigeringssessionen.

Du kan lägga till kortet flera gånger på samma dashboard. Home Assistant styr kortens placering. F1 Sensor-redigeraren styr innehållet inuti varje kort.


Vid direkt YAML-redigering, behåll korttyp och konfigurationsversion:

```yaml
type: custom:f1-sensor-card
version: 3
title: Race weekend
layout: stack
modules:
  - type: overview
    id: overview-1
  - type: calendar
    id: calendar-1
```

Använd helst den visuella redigeraren för modulfält och alternativ eftersom den validerar tillgängliga val.

### Spara och migrera {/* #save-and-migrate */}

Spara permanenta val i Home Assistants kortredigerare.

För dashboards med utfasade kort för en enda funktion, se [Byt till F1 Sensor-kortet](/cards/modular-migration).

## Relaterat {/* #related */}

- [Bygg kortet](/cards/modular)
- [Byt från ett utfasat kort](/cards/modular-migration)
- [Kortinstallation och laddningskontroller](/cards/installation)
