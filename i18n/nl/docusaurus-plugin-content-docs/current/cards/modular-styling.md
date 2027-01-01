---
id: modular-styling
title: "Stijl de F1 Sensor-kaart met aangepaste CSS"
sidebar_label: "Weergave en CSS"
description: "Gebruik scoped CSS, stabiele F1-variabelen en openbare onderdelen om één F1 Sensor-kaart aan te passen."
toc_max_heading_level: 3
---

De F1 Sensor-kaart bevat instellingen voor de visuele weergave voor veelvoorkomende wijzigingen en
gescopede aangepaste CSS voor geavanceerde lay-outs. Aangepaste CSS beïnvloedt alleen de kaart waar
je deze toevoegt.

## Begin met de visuele editor {/* #start-with-the-visual-editor */}

Gebruik eerst de normale weergave-instellingen voordat je CSS toevoegt:

1. Bewerk de **F1 Sensor**-kaart.
2. Open **Weergave**.
3. Kies de stijl, het thema, de dichtheid, het oppervlak, de typografie en de kleuren die je wilt.
4. Open alleen **Aangepaste CSS (geavanceerd)** voor wijzigingen die de normale instellingen niet
   bieden.

De voorbeeldweergave gebruikt dezelfde CSS als de opgeslagen kaart. Sla het dashboard pas op nadat
je de smalle en brede lay-outs die je gebruikt hebt gecontroleerd.

Om Bandenhistorie en Kaart van het circuit onder elkaar te plaatsen naast een hogere Timing
module, kies [**Onafhankelijke stapels** in de lay-outinstellingen](/cards/modular#stack-modules-beside-a-taller-module).
Elke stapel regelt zijn eigen verticale stroom binnen dezelfde kaart, zonder vaste
modulehoogtes of aangepaste CSS. De `--f1-module-gap`-variabele regelt de ruimte
tussen stapels en tussen de modules binnen elke stapel.

## Kies een compacte weergave {/* #choose-a-compact-presentation */}

Stel onder **Weergave** **Kaartpresentatie** in op **Compact** om de
lichtere weergave in de hele modulaire kaart te gebruiken. **Huidig** blijft de
standaard. Elke module ondersteunt de gedeelde instelling en de eigen overschrijving.

Selecteer een module en open **Moduleweergave** om te kiezen voor **Volg kaart**,
**Huidige** of **Compact**. Hiermee kun je de compacte weergave uitproberen in één
module proberen of één module in de huidige weergave laten terwijl de rest
de kaart volgen. Een eerder opgeslagen keuze voor **Timing-weergave** blijft behouden als
een expliciete modulekeuze. Stel **Moduleweergave** in op **Volg kaart** als
je wilt dat die module in plaats daarvan de instelling van de kaart gebruikt.

De kaarttitel en de buitenste ruimte worden gedeeld door de hele kaart. Een module
**Huidige** override behoudt de inhoudsstyling van die module.

Compacte weergave gebruikt lichtere koppen, kleinere identiteits- en bandenmarkeringen,
en minder opvallende tabel- en berichtopmaak. Het behoudt de geselecteerde kolommen,
filters, bronkeuzes en moduleopties. De weersindeling, gecombineerd
INT/GAP-waarden, rijen met tijdsoverzicht en bandeninformatie blijven afzonderlijke keuzes.
Aanraakbediening houdt grotere aanraakvlakken, zelfs wanneer de omliggende inhoud compact is.
De tekst van de hoofdmodule blijft minstens 14 px en schaalt mee met grotere basislettertypen, zodat een
kleinere Home Assistant-letterinstelling de gegevens niet een tweede keer verkleint.

Grafieken, trackkaarten en telemetrie behouden hun leesgebied, eenheden, legenda's en
gegevensbediening. Hun koppen en omliggende panelen gebruiken dezelfde lichtere
weergave. Compacte weergave creëert geen ontbrekende waarnemingen of
verandert de betekenis van labels voor bron, status of analysekwaliteit niet.

Race Control houdt het volledige bericht zichtbaar en laat lange tekst doorlopen. Open
**Details** naast een bericht om de volledige datum en tijdstempel te lezen. Compacte
weergave verandert de berichtvolgorde, filters of afspeeltiming niet.

## Kies een minimale timingweergave {/* #choose-a-minimal-timing-presentation */}

Selecteer een **Timing**-module en gebruik **Moduleweergave** om de
weergave te kiezen. Open **Moduleopties** voor de onafhankelijke timingkeuzes.
Deze keuzes werken met de bestaande stijlen en dichtheidsinstellingen onder
**Weergave**. Je kunt compacte timing gebruiken in een comfortabele lay-out, of compacte
afstand met de huidige timingweergave.

| Instelling | Standaard | Wat het verandert |
| --- | --- | --- |
| **Moduleweergave** | Volg kaart | Compact gebruikt gekleurde timingtekst, kleinere bandmarkeringen en lichtere versieringen. Het behoudt je gekozen kolommen, timing-symbolen of tekst en de betekenis van elke kleur. Bestaande opgeslagen timingweergavekeuzes blijven expliciete modulekeuzes. |
| **Overzichtsrijen met uitklapbare details** | Uit | Toont de belangrijkste race- of kwalificatiewaarden en combineert GAP/INT in minder kolommen, ongeacht de kaartbreedte. Open een coureur voor de overige geselecteerde velden en recente ronden. |
| **GAP- en INT-kolommen** | Afzonderlijke kolommen | Gecombineerd toont INT naar de auto ervoor en GAP naar de leider in één kolom. |
| **Primaire waarde in gecombineerde GAP / INT** | INT | Kies welke waarde eerst verschijnt. Dit is een editorinstelling; gecombineerde kolommen en overzichtsrijen voegen geen GAP/INT-schakelaar toe aan de kaart. |
| **Coureursstatusbadges tonen** | Uit | Voegt geregistreerde straf-, onderzoeks- en pit- of uitvalstatus naast de coureur toe. |
| **Uitgevallen coureurs dimmen** | Uit | Vermindert de nadruk op coureurs die als uitgevallen zijn gemarkeerd. Pits uit en stilgevallen blijven afzonderlijke statussen. |
| **Bandenleeftijd naast de compound tonen** | Uit | Combineert de compound en de geregistreerde bandleeftijd in één cel. Leeftijdscijfers staan naast de bandmarkeringen. |
| **Te tonen kwalificatietijden** | Alle geselecteerde kwalificatieonderdelen | Volg het huidige Q/SQ-deel of kies één deel. Opgeslagen kolomkeuzes voor Q1–Q3/SQ1–SQ3 blijven beschikbaar. |

Bestaande opgeslagen kaarten behouden hun huidige weergave. De schakelaar **Toon live verschil** voor de aparte kolom blijft beschikbaar voor die lay-outs. Compact wijzigt alleen de weergave en behoudt je gekozen kolommen. Overzichtsrijen verplaatsen secundaire velden naar uitklapbare details; kwalificatiefocus blijft een aparte keuze.

Compact Timing past de kolommen positie, coureur en GAP/INT aan hun inhoud aan en lijnt hun koppen en waarden links uit. Sector- en rondetijdkolommen gebruiken de resterende breedte en lijnen hun waarden rechts uit; de door jou gekozen kolomvolgorde blijft ongewijzigd.

Onder **Inhoud en kolommen** kies je **Positie** voor alleen de positie of **Positie + wijziging** om gewonnen of verloren plaatsen van de bevestigde startopstelling voor dezelfde race of sprint op te nemen. Door een van beide kolommen te selecteren, vervangt die de andere op dezelfde locatie. **Positie** blijft de standaard. Bestaande opgeslagen keuzes voor positieverschil behouden hun kolomlocatie. Dezelfde alternatieven zijn beschikbaar onder **Coureurgegevens**.

Onder **Inhoud en kolommen** vervang je **S1**, **S2** of **S3** door het overeenkomstige veld **S1 met minisectors**, **S2 met minisectors** of **S3 met minisectors**. De compacte weergave lijnt sectorstijden bovenaan uit en toont kleine minisectorindicatoren eronder. Gewone sectorvelden blijven de standaard.

Minisectors tonen de laatst gemelde status van de provider. Ze hoeven niet per se dezelfde ronde te beschrijven als de sector tijd erboven. Rondecontext en de timinglegenda blijven beschikbaar om de waarden toe te lichten.

Een streepje bij positieverschil betekent dat een overeenkomende bevestigde grid niet beschikbaar is. Een strafbadge toont ontvangen beslissingen en houdt de beslissingscontext in de coureursdetails. Een pitstop op zich bevestigt geen service; een onbevestigde strafstatus mag niet worden gelezen als bewijs dat de straf nog niet is uitgezeten. Een stilgevallen auto is niet automatisch uitgevallen. Onbekende gegevens blijven onbekend.

## Aangepaste CSS toevoegen {/* #add-custom-css */}

1. Open **Weergave** en daarna **Aangepaste CSS (geavanceerd)**.
2. Voer CSS in zonder een `styles:`-voorvoegsel.
3. Controleer de voorbeeldweergave.
4. Sla de kaart op in Home Assistant.

Gebruik **Aangepaste CSS resetten** om het volledige aangepaste stylesheet te verwijderen. Het resetten van de
normale weergave-instellingen verwijdert de aangepaste CSS niet.

Wanneer je een dashboard als YAML bewerkt, gebruik dan de `styles` eigenschap:

```yaml
type: custom:f1-sensor-card
title: Race control
modules:
  - id: main-timing
    type: timing
styles: |
  ha-card {
    --f1-card-radius: 22px;
    --f1-surface: rgba(20, 25, 32, 0.88);
    backdrop-filter: blur(16px);
  }

  f1-module-view[data-module-type="timing"] {
    --f1-cell-padding: 6px 8px;
  }

  f1-module-view[data-module-type="timing"]::part(module-title) {
    color: var(--f1-accent);
    text-transform: uppercase;
  }
```

## Gebruik de ondersteunde variabelen {/* #use-the-supported-variables */}

Stel variabelen in op `ha-card` om de volledige kaart te stylen. Stel ze in op één
`f1-module-view` om alleen die module te wijzigen.

| Variabele | Regelt |
| --- | --- |
| `--f1-card-radius` | Buitenste hoekafronding van de kaart |
| `--f1-card-padding` | Buitenste tussenruimte van de kaart |
| `--f1-minimal-padding` | Buitenste tussenruimte voor de Minimal-stijl |
| `--f1-module-gap` | Ruimte tussen modules |
| `--f1-section-space` | Ruimte tussen koppen en secties |
| `--f1-cell-padding` | Celafstand voor timing- en resultatentabellen |
| `--f1-item-padding` | Compacte afstand tussen lijstitems |
| `--f1-table-radius` | Hoekafronding van het tabelkader |
| `--f1-surface` | Achtergrond van hoofdkaart en bedieningselementen |
| `--f1-panel` | Secundaire panelen en tabelkoppen |
| `--f1-row-alternate` | Achtergrond van afwisselende tabelrijen |
| `--f1-text` | Primaire tekstkleur |
| `--f1-muted` | Secundaire tekstkleur |
| `--f1-border` | Sterke randen |
| `--f1-divider` | Scheidingslijnen en subtiele randen |
| `--f1-accent` | Decoratief kaartaccent |
| `--f1-focus` | Toetsenbordfocusomlijning en links |
| `--f1-hover` | Zwevende achtergrond voor bedieningselementen |
| `--f1-heading-font` | Lettertype van modulekop |
| `--f1-heading-transform` | Teksttransformatie van modulekop |
| `--f1-module-heading-size` | Grootte van modulekop |
| `--f1-numerals` | Cijferlettertypevariant, zoals `tabular-nums` |

Kleuren voor timingstatus blijven gescheiden van decoratieve styling. Wijzig ze onder
**Toegankelijkheids- en timingkleuren** zodat hun tekst- en vormequivalenten behouden blijven
beschikbaar.

## Richt je op één module {/* #target-one-module */}

Elke module geeft het opgeslagen type en id weer:

```css
f1-module-view[data-module-type="weather"] {
  --f1-panel: rgba(80, 130, 180, 0.12);
}

f1-module-view[data-module-id="main-timing"] {
  --f1-table-radius: 14px;
}
```

Gebruik `data-module-type` voor elke module van één type. Gebruik `data-module-id` voor één
specifieke opgeslagen module. Module-id's blijven bij de module wanneer je deze herschikt.

## Stijl publieke onderdelen {/* #style-public-parts */}

Module-inhoud bevindt zich in een Shadow DOM. Gebruik in plaats daarvan de volgende publieke onderdelen
in plaats van te vertrouwen op privé klassennamen:

| Onderdeel | Inhoud |
| --- | --- |
| `module-content` | Volledige module-inhoud |
| `module-header` | Rij met modulekop |
| `module-title` | Moduletitel |
| `module-badge` | Sessie- of statusbadge naast de titel |
| `empty-state` | Bericht over ontbrekende of niet-beschikbare gegevens |
| `table-container` | Scrollbaar tabelkader |
| `table` | Timing- of resultaattabel |
| `table-header` | Tabelkopgroep |
| `table-row` | Tabelrij |
| `table-cell` | Tabelkop- of waardeveld |
| `driver-detail-row` | Uitgevouwen timingtabelrij onder een geselecteerde driver |
| `driver-detail` | Inhoud binnen de rij van één uitgevouwen driver |
| `result-grid` | Resultaatraster in plaats van een tabel |
| `result-card` | Eén resultaat in een resultaatraster |
| `metrics` | Overzicht van metriekverzameling |
| `metric` | Eén overzichtsmetriek |
| `controls` | Modulespecifieke bedieningselementen |
| `map` | Track Map-component |
| `chart` | Progressie- of rondegrafiekcomponent |
| `telemetry` | Replay-telemetriecomponent |

Bijvoorbeeld:

```css
f1-module-view::part(module-header) {
  border-bottom: 1px solid var(--f1-divider);
  padding-bottom: 8px;
}

f1-module-view[data-module-type="timing"]::part(table-row) {
  font-size: 0.92rem;
}
```

De card-shell stelt ook benoemde elementen beschikbaar, waaronder `card`, `header`, `title`,
`card-title`, `toolbar`, `tabs`, `modules`, `viewing-controls` en `empty-state`.
Gebruik in de aangepaste CSS-editor gewone selectors zoals
`ha-card`, `[part~="toolbar"]` of `[part~="tabs"]`.

## De grenzen begrijpen {/* #understand-the-boundaries */}

:::warning
Aangepaste CSS kan bedieningselementen verbergen, het contrast verlagen of lay-outs creëren die niet passen
op elk scherm. Controleer toetsenbordfocus, lichte en donkere thema’s, smalle lay-outs en de
toegankelijkheidsinstellingen die je gebruikt.
:::

Het aangepaste stylesheet is beperkt tot 32.768 tekens en blijft binnen deze
kaart. JavaScript-sjablonen, `@import`-regels en `url()`-bronnen worden niet
ondersteund. Gebruik de normale instellingen voor afbeelding, logo en typografie in plaats van
externe bronnen te laden vanuit CSS.

De gedocumenteerde variabelen, module-data-attributen en onderdelen vormen de ondersteunde
stijlinterface. Andere interne klassenamen kunnen tussen versies wijzigen.

Zie [kaarttoegankelijkheid](/cards/modular-accessibility) voor richtlijnen over contrast, beweging,
toetsenbord en schermlezers.
