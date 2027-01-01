---
id: shared-options
title: "Configureer de F1 Sensor-kaart"
sidebar_label: "Gedeelde instellingen"
description: "Begrijp de selectie van installaties, indeling, focus, sessies, uiterlijk en het gedrag van opgeslagen kaarten."
---

Gebruik de visuele editor om de kaart van **F1 Sensor** te configureren. De editor schrijft één `custom:f1-sensor-card`configuratie met de modules, gedeelde context en het uiterlijk van de kaart.

## Selecteer een F1 Sensor-installatie {/* #select-an-f1-sensor-installation */}

Met één integratie-item ontdekt de kaart die installatie en de bijbehorende entiteiten automatisch. Met meerdere items selecteer je bovenaan in de editor de bedoelde installatie.

De opgeslagen `f1_entry_id` identificeert een integratieconfiguratie, niet een entiteit. Plak geen sensor-entiteits-ID in dit veld.

```yaml
type: custom:f1-sensor-card
f1_entry_id: 01JEXAMPLEENTRYID
```

De kaart lost hernoemde entiteits-ID's en invoegsuffixen automatisch op. Modules gebruiken vervolgens de overeenkomende entiteiten uit de geselecteerde installatie.

## Kies lay-out en gedeelde focus {/* #choose-layout-and-shared-focus */}

Kies **Stack** om modules achter elkaar te tonen, **Tabs** voor één module tegelijk, of **Columns** om modules naast elkaar te plaatsen. Zie [module-indeling en kaartbreedte](/cards/layout) voor grootte en toetsenbordbediening. De kaart kan ook een gedeelde stuurprogramma- of teamfocus behouden, zodat gerelateerde modules dezelfde selectie volgen.

Het menu voor stuurprogrammafocus toont compacte drieletterige stuurprogrammacodes. Wis **Toon menu met stuurprogrammafocus** om het uit de kaart te verbergen. Het menu wordt standaard weergegeven, en verbergen verwijdert geen opgeslagen standaardstuurprogramma of de eigen stuurprogrammakeuze van een module.

Voor meerdere kaarten in dezelfde dashboardweergave kun je dezelfde contextgroep toewijzen om tijdelijke focus te delen. Je kunt ook tijdelijke sessieselectie delen. De groepsstatus is lokaal voor die dashboardweergave, de browserverbinding en de F1 Sensor-installatie; het verandert niets aan de Favoriete stuurprogramma-selector, Replay Mode, Live Delay of automatiseringen van de integratie.

Vastgezette kaarten en onafhankelijk geconfigureerde modules behouden hun eigen selectie in plaats van de groep te volgen. De groep kan replay, Live Delay of automatiseringen niet aansturen. Tijdelijke groepskeuzes zijn geen gesynchroniseerde persoonlijke voorkeuren tussen apparaten.

## Een sessie volgen of vastzetten {/* #follow-or-pin-a-session */}

Open **Lay-out en gedeelde focus** om te kiezen of de kaart de automatische bron, de live sessie of de geladen replay volgt. Wanneer de integratie een volledige stabiele identiteit blootstelt, biedt de editor ook **Huidige live sessie vastzetten** of **Geladen replay vastzetten** aan. Een Archief-module kan het evenement en de sessie vastzetten die uit de historische catalogus zijn geselecteerd.

| Bron | Gedrag |
| --- | --- |
| **Automatische bron** | Gebruikt de meest relevante huidige bron |
| **Live sessie volgen** | Volgt de actieve live sessie |
| **Geladen replay volgen** | Volgt de sessie die momenteel in de Replay Mode is geladen |
| Een vastgezette live-, replay- of archiefidentiteit | Behoudt de geselecteerde sessie in plaats van stilzwijgend een andere te volgen |

Een module kan de kaart erven, een bron onafhankelijk volgen of zijn eigen vastgezette sessie behouden. Moduleselectie heeft voorrang op een kaartvergrendeling; een vergrendelde kaart heeft voorrang op een tijdelijke groepsselectie. Als een opgeslagen identiteit niet beschikbaar is, behoudt de kaart die en legt de mismatch uit. De kaart toont nooit stilzwijgend de huidige sessie. Het vastzetten van een replay laadt of start deze niet, en het vastzetten van live gegevens start geen andere live bron. Vastzetten verandert de weergavecontext zonder de gedeelde Replay Mode te wijzigen.

Onder **Module-opties** gebruik je **Toon in sessiefasen** om **Voor**, **Actief of onderbroken**, **Voltooid** en **Onbekend** te kiezen. Een module die door de huidige fase verborgen is, blijft opgeslagen in de editor. Roodvlag- en andere niet-eindafbrekingen tellen als actief; alleen een expliciete eindtoestand telt als voltooid.

## Onbeschikbare gegevens beheren {/* #control-unavailable-data */}

<span id="times-and-saved-data" />

Kloktijden volgen het **Tijdnotatie**-profiel van je Home Assistant-profiel: 12-uurs, 24-uurs, taal of systeemlandinstelling. Dit geldt voor schema's, Race Control-berichten, publicatietijden van documenten, kaartwaarnemingen, kalibratie en bevroren weergaven. Je profiel bepaalt ook de tijdzone, tenzij je expliciet circuittijd kiest voor een schema.

Kaarten houden de focus op de geselecteerde Formula 1-inhoud. Ze tonen geen automatische tijdstempels van updates, verstreken updateleeftijden of credits van aanbieders. Evenement- en sessietijden blijven beschikbaar als inhoudsvelden.

Onder **Module-opties** kies je **Wanneer gegevens niet beschikbaar zijn**:

| Keuze | Gedrag |
| --- | --- |
| Toelichting tonen | Vervang onbeschikbare inhoud door een toelichting en behoud de opgeslagen configuratie. |
| Opgeslagen gegevens behouden | Behoud beschikbare opgeslagen inhoud met een melding wanneer updates worden onderbroken. |
| Module verbergen | Verberg onbeschikbare inhoud totdat deze opnieuw kan worden weergegeven. De module blijft in je configuratie. |

Wanneer de browser de verbinding met Home Assistant verliest, toont de kaart een duidelijke melding dat de verbinding is verbroken. Behouden waarden zijn leesmomentopnamen, geen bewijs van een huidige live toestand. Replay-, archief- en telemetriebediening tonen hun eigen verbindingsstatus. Spoilerbeveiliging heeft nog steeds voorrang op behouden of bevroren inhoud.

Statusverklaringen maken onderscheid tussen wachten op een bevestigde komende sessie, wachten op waarnemingen, een mislukte bronupdate en een niet-ondersteunde functie. Een alleenstaande inactieve bron bewijst niet dat de sessie is beëindigd. Een stille Race Control-feed wordt niet als verouderd gemarkeerd alleen omdat er geen nieuw incident is geweest.

Kolommen voor kampioenschapsprojectie leggen uit of de sessie-identiteit of voorspellingsgegevens nog ontbreken, of dat de sessie geen Race of Sprint is. Gepubliceerde standen blijven apart. Track Map maakt ook onderscheid tussen een authenticatieprobleem en een geaccepteerd token zonder waargenomen autoposities; tokenvaliditeit alleen bevestigt geen toegang tot posities of dekking.

Replay meldt een conflicterende archiefidentiteit afzonderlijk van een cache die opnieuw opgebouwd moet worden met de huidige tijdnotatie. Volg de weergegeven laad- of sessieselectiebegeleiding. Wanneer een geladen opname onvoldoende identiteitsmetadata heeft, leggen de statusdetails uit dat de identiteit niet kon worden geverifieerd.

Op entiteit gebaseerde modules kunnen hun laatst vastgelegde inhoud behouden wanneer een bron niet beschikbaar wordt, zelfs als de attributen verdwijnen. Filters blijven op die opgeslagen inhoud van toepassing. Een andere installatie, sessie, replay-sprong, Live Delay of spoilerstatus wist deze momentopnamen; ze worden ook vrijgegeven wanneer de kaart wordt verwijderd of de pagina opnieuw wordt geladen. Een beschikbaar leeg resultaat vervangt het opgeslagen resultaat in plaats van oudere rijen nieuw leven in te blazen.

**Freeze view** legt een leesmomentopname vast in deze kaart. De waarden blijven op het vastlegpunt staan, aangeduid door de melding over de leesmomentopname. **Hervatten** keert terug naar actuele gegevens. Bevriezen pauzeert de backend-replay niet, verandert Live Delay niet en wijzigt geen automatiseringen. De knop wordt standaard weergegeven; wis **Toon knop Freeze view** onder **Lay-out en gedeelde focus** als je deze niet op een kaart wilt.

## Modules conditioneel weergeven {/* #show-modules-conditionally */}

Open de **Zichtbaarheidsvoorwaarden** van een module om deze alleen te tonen wanneer de huidige Home
Assistant-status overeenkomt met je keuzes. Je kunt voorwaarden toevoegen voor een entiteitsstatus,
een numerieke waarde, schermgrootte, gebruiker, locatie of tijd. Je kunt ook voorwaarden
groeperen met **Alle voorwaarden (AND)**, **Elke voorwaarde (OR)** of **Omkeren
voorwaarden (NOT)**.

Elke voorwaarde op het hoogste niveau moet overeenkomen. Deze voorwaarden worden gecombineerd met
de geselecteerde sessiefasen van de module. De editor toont **Nu zichtbaar**, **Nu
verborgen** of **Altijd zichtbaar**, terwijl de opgeslagen module beschikbaar blijft om te bewerken.
Verborgen modules worden verwijderd uit gestapelde inhoud, kolomindelingen en de tablijst van de kaart.

Nieuwe **NOT**-groepen in de editor keren **Elke voorwaarde (OR)** om. De module
wordt alleen weergegeven wanneer geen van de geneste voorwaarden overeenkomt. Gebruik in YAML
`match: any` samen met `condition: not` voor dit gedrag.

Bestaande **NOT**-groepen met meerdere voorwaarden en geen `match`-instelling behouden
hun oorspronkelijke gedrag. Ze keren **Alle voorwaarden (AND)** om, zodat de module
wordt weergegeven als ten minste één voorwaarde onwaar is. Je kunt schakelen tussen de twee
in de editor. Eén enkele geneste voorwaarde geeft in beide gevallen hetzelfde resultaat.

Een numerieke voorwaarde mislukt wanneer de meting ontbreekt, leeg is of alleen uit spaties bestaat.
Een meting van nul telt nog steeds als een getal.

Je kunt bijvoorbeeld Timing alleen tonen wanneer een helper aan staat en het dashboard
open is op een tablet of desktop:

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

Gebruik het tabblad **Zichtbaarheid** op kaartniveau van Home Assistant wanneer je de
hele F1 Sensor-kaart wilt verbergen. Zichtbaarheidsinstellingen voor modules regelen alleen de inhoud binnen de
kaart. Als elke module verborgen is, kan een Sections-dashboard nog steeds de
ingestelde rasterruimte van de kaart reserveren.

:::info
Zichtbaarheid verandert de weergave, niet de rechten. Een gebruiker die toegang heeft tot een
entiteit in Home Assistant kan er nog steeds toegang toe hebben, zelfs wanneer een module verborgen is.
:::

## Kies weergave {/* #choose-appearance */}

Open **Weergave** om eerst de stijl te kiezen en pas daarna deze instellingen aan. De huidige Engelse editorlabels zijn:

| Instelling | Opties |
| --- | --- |
| **Stijl** | F1, Home Assistant, Minimal |
| **Thema** | Automatisch, Licht, Donker |
| **Dichtheid** | Compact, Normaal, Ruim |
| **Koplettertype** | Volg stijl, geïnspireerd op F1, Home Assistant |
| **Cijfers** | Uitgelijnde timingcijfers, Home Assistant |
| **Oppervlak** | Volg stijl, Gedefinieerd frame, Zachte hoeken en afwisselende rijen, Vlak, zonder frame |
| **Decoratief accent** | Volg stijl, Neutraal, F1, Favoriet team, Aangepaste kleur |
| **Logovariant** | Automatisch, Kleur, Monochroom, Wit |
| **Logogrootte** | Klein, Normaal, Groot |
| **Bandweergave** | Gekleurde ring en letter, Bandafbeelding en letter, Samenstellingsnaam, Bandafbeelding en naam |

Deze stijlen gebruiken dezelfde inhoud en filters. Kies voor een eenvoudige kaart een preset en pas alleen stijl en dichtheid aan. De extra groepen regelen titels, oppervlakken, accenten, logo's, vlaggen, teamkleuren, typografie en bandweergave. Een neutraal of teamaccent verandert de decoratie; de status van de timing heeft zijn eigen kleurinstellingen.

Open **Aangepaste CSS (geavanceerd)** wanneer de normale weergave-instellingen
je lay-out niet dekken. De CSS geldt alleen voor die kaart en heeft een live voorbeeld. Gebruik de
gedocumenteerde variabelen en openbare onderdelen in [aangepaste CSS-styling](/cards/modular-styling)
in plaats van te vertrouwen op private classnamen.

Moduletitels en tabelkoppen hebben aparte zichtbaarheidsopties onder **Moduleweergave**. Verborgen koppen en kolomlabels blijven beschikbaar voor ondersteunende technologie. Gegevenstabellen van grafieken behouden hun labels.

Het chauffeursmenu op kaartniveau gebruikt codes van drie letters om compact te blijven. Open **Lay-out en gedeelde focus** en verwijder **Chauffeursfocusmenu tonen** als je het menu niet op die kaart wilt. Een opgeslagen standaardchauffeur of een chauffeurselectie op moduleniveau blijft van toepassing wanneer het menu is verborgen.

:::tip[Zet de belangrijke velden vooraan]
Zet de coureur en de tijd of status die je het meest volgt dicht bij het begin van een tabel. Een klein aantal nuttige kolommen is makkelijker te lezen op een telefoon dan een volledig tijdenoverzicht.
:::

### Moduelspecifieke weergave {/* #module-specific-presentation */}

Weer-, Battles-, Strategy- en Replay-telemetrie tonen standaard een inklapbare sectie **Over**. Om die uit één module te verwijderen, open je de **Moduleopties** van die module en schakel je **Sectie Over tonen** uit. Waarschuwingen, fouten en bedieningselementen blijven zichtbaar.

Seizoensvoortgang gebruikt de gevestigde Formule 1-kleur van elke coureur of elk team wanneer **Teamaccenten** is ingeschakeld. Selecteer een naam in de legenda of selecteer de lijn in de grafiek om die reeks te verbergen; selecteer de doorgestreepte legendednaam om die opnieuw te tonen. De gegevenstabel volgt de zichtbare reeksen. Deze filter is tijdelijk en wijzigt de opgeslagen kaartconfiguratie niet; door de legenda te verbergen verschijnen alle reeksen opnieuw.

## Houd de betekenis van timing zichtbaar {/* #keep-timing-meaning-visible */}

Timingstatussen combineren kleur met een vorm- of tekstsignaal. Paars met een ruit betekent snelste in het algemeen, groen met een cirkel betekent persoonlijk record, en geel met een vierkant betekent een geregistreerde tijd. Rondeverschillen en positiewijzigingen gebruiken aparte pijlen en verwijzingen.

Stel in een Timing-module **Kolommen met recente ronden** in op een waarde van 1 tot 30 om zoveel laatste voltooide ronden als gelabelde vergelijkingskolommen te tonen. Laat dit op 0 staan om de extra kolommen te verbergen.

Timing- en Minisectors-modules kunnen elk alleen-statusbalken of de bestaande
S1-, S2- en S3-tijden tonen, gecombineerd met hun balken. Elke module behoudt zijn eigen velden,
volgorde, focus op coureur of team, sessiebron en zichtbaarheidsvoorwaarden. Minisector
blokken bevatten alleen de status van de provider; ze bevatten of schatten geen tijd.

Gebruik **Toegankelijkheid en timingkleuren** om het palet te wijzigen, hoog contrast in te schakelen, beweging te verminderen en vorm, tekst of beide te kiezen. Zie [kaarttoegankelijkheid](/cards/modular-accessibility) voor de volledige richtlijnen.

Track Map interpoleert opeenvolgende coureurposities voor vloeiendere live- en replaybeweging. Verminderde beweging, verouderde posities, sessiewijzigingen en ongewoon grote sprongen worden zonder animatie weergegeven.

## Gebruik spoilers, Live Delay en replaybediening {/* #use-spoilers-live-delay-and-replay-controls */}

Schakel onder **Lay-out en gedeelde focus** **Live Delay en algemene spoilerbediening tonen** in om het optionele paneel **Weergave-instellingen** toe te voegen.

- Handmatige wijzigingen van Live Delay vereisen **Live Delay toepassen**. Ze beïnvloeden de live levering en automatiseringen van de geselecteerde installatie.
- **Kalibreren met tv** begeleidt je bij het kiezen van een referentie, wachten en het expliciet afstemmen op het moment op tv. Annuleren behoudt de bestaande vertraging. Zie [Live Delay](/features/live-delay).
- Algemene spoilerbescherming geldt voor alle F1 Sensor-installaties. Uitschakelen ervan bevat een controle. Lokale verberging kan dit niet overschrijven.
- Archiefselecties halen geschiedenis op. Ze laden of starten geen replay.
- Replay-acties regelen de gedeelde replay van de geselecteerde installatie. Afzonderlijke kaarten zijn geen onafhankelijke replayspelers.

Demo-voorbeelden kunnen geen integratie-acties uitvoeren. Een lokale driverfocus en leessnapshot van een opgeslagen kaart laten ook de integratie-instellingen onveranderd.

## Exporteer of hergebruik een configuratie {/* #export-or-reuse-a-configuration */}

**Exporteren en importeren** zet de volledige kaartconfiguratie om naar JSON. Importeren vervangt de editorconceptversie en kan vóór het opslaan ongedaan worden gemaakt.

### Hergebruik je eigen sjabloon {/* #reuse-your-own-template */}

Open **Reusable templates** in de visuele editor, voer een naam in en exporteer de sjabloon-JSON. Plak op een ander dashboard of apparaat de JSON of open het opgeslagen JSON-bestand en kies **Review template**. De editor toont de huidige en binnenkomende inhoud voordat er iets verandert.

Als de sjabloon verwijst naar een F1 Sensor-installatie die niet bestaat in het huidige Home Assistant-systeem, moet je expliciet de vervangende installatie kiezen. Het toepassen van een sjabloon slaat het dashboard niet automatisch op en kan tijdens de bewerkingssessie ongedaan worden gemaakt.

Je kunt deze kaart meerdere keren aan één dashboard toevoegen. Home Assistant bepaalt waar de kaarten staan; de F1 Sensor-editor bepaalt de inhoud binnen elke kaart.


Voor directe YAML-bewerking moet je het kaarttype en de configuratieversie behouden:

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

Gebruik bij voorkeur de visuele editor voor modulevelden en opties, omdat deze de beschikbare keuzes valideert.

### Opslaan en migreren {/* #save-and-migrate */}

Sla permanente keuzes op in de Home Assistant-kaarteditor.

Voor dashboards met verouderde kaarten voor één doel, zie [Overstappen op de F1 Sensor-kaart](/cards/modular-migration).

## Gerelateerd {/* #related */}

- [Bouw de kaart](/cards/modular)
- [Verplaatsen vanaf een verouderde kaart](/cards/modular-migration)
- [Installatie en laadcontroles van de kaart](/cards/installation)
