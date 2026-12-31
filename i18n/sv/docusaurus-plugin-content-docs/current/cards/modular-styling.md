---
id: modular-styling
title: Styla F1 Sensor-kortet med egen CSS
sidebar_label: Utseende och CSS
description: Använd avgränsad CSS, stabila F1-variabler och publika delar för att anpassa ett F1 Sensor-kort.
toc_max_heading_level: 3
---

F1 Sensor-kortet har visuella utseendekontroller för vanliga ändringar och avgränsad egen CSS för avancerade layouter. Egen CSS påverkar bara kortet där du lägger till den.

## Börja med den visuella redigeraren {/* #start-with-the-visual-editor */}

Använd vanliga utseendekontroller innan du lägger till CSS:

1. Redigera **F1 Sensor**-kortet.
2. Öppna **Appearance**.
3. Välj önskad stil, tema, täthet, yta, typografi och färger.
4. Öppna **Custom CSS (advanced)** bara för ändringar som de vanliga kontrollerna inte erbjuder.

Förhandsvisningen använder samma CSS som det sparade kortet. Spara dashboarden först efter att du kontrollerat de smala och breda layouter du använder.

För att placera Tyre history och Track map under varandra bredvid en högre Timing-modul, välj [**Independent stacks** i layoutkontrollerna](/cards/modular#stack-modules-beside-a-taller-module). Varje stapel styr sitt eget vertikala flöde inom samma kort, utan fasta modulhöjder eller egen CSS. Variabeln `--f1-module-gap` styr avståndet mellan staplar och mellan modulerna inom varje stapel.

## Välj en kompakt presentation {/* #choose-a-compact-presentation */}

Ställ **Card presentation** på **Compact** under **Appearance** för lättare presentation i hela modulkortet. **Current** förblir standard. Varje modul stöder den gemensamma inställningen och en egen åsidosättning.

Välj en modul och öppna **Module appearance** för att välja **Follow card**, **Current** eller **Compact**. Det låter dig prova kompakt presentation i en modul eller behålla en moduls aktuella presentation medan resten följer kortet. Ett tidigare sparat **Timing presentation**-val bevaras som ett uttryckligt modulval. Ställ **Module presentation** på **Follow card** om du i stället vill att modulen använder kortets inställning.

Korttiteln och de yttre mellanrummen är gemensamma för hela kortet. En moduls **Current**-åsidosättning bevarar modulens innehållsstil.

Kompakt presentation använder lättare rubriker, mindre identitets- och däckmarkeringar samt diskretare tabell- och meddelandedekoration. Den behåller valda kolumner, filter, källval och modulalternativ. Väderlayout, kombinerade INT/GAP-värden, timingöversiktsrader och däckinnehåll förblir separata val. Pekskärmskontroller behåller större tryckytor även när innehållet runt dem är kompakt. Modulernas huvudtext förblir minst 14 px och växer med större grundteckensnitt, så en mindre teckenstorlek i Home Assistant inte krymper datan en andra gång.

Diagram, bankartor och telemetri behåller sin läsyta, enheter, teckenförklaringar och datakontroller. Deras rubriker och omgivande paneler använder samma lättare presentation. Kompakt presentation skapar inte saknade observationer och ändrar inte betydelsen av käll-, status- eller analyskvalitetsetiketter.

Race Control behåller hela meddelandet synligt och radbryter lång text. Öppna **Details** bredvid ett meddelande för att läsa fullständigt datum och tidsstämpel. Kompakt presentation ändrar inte meddelandeordning, filter eller uppspelningstidpunkt.

## Välj en minimal Timing-presentation {/* #choose-a-minimal-timing-presentation */}

Välj en **Timing**-modul och använd **Module appearance** för att välja presentation. Öppna **Module options** för oberoende timingval. Valen fungerar med befintliga stilar och täthetsinställningar under **Appearance**. Du kan använda kompakt timing i en luftig layout eller kompakta mellanrum med aktuell timingpresentation.

| Inställning | Standard | Vad den ändrar |
| --- | --- | --- |
| **Module presentation** | Follow card | Compact använder färgad timingtext, mindre däckmarkeringar och lättare dekoration. Valda kolumner, timingsymboler eller text och färgernas betydelse behålls. Befintliga sparade Timing presentation-val förblir uttryckliga modulval. |
| **Overview rows with expandable details** | Off | Visar huvudsakliga lopp- eller kvalvärden och kombinerar GAP/INT i färre kolumner vid alla kortbredder. Öppna en förare för resterande valda fält och senaste varv. |
| **GAP and INT columns** | Separate columns | Combined visar INT till bilen framför och GAP till ledaren i samma kolumn. |
| **Primary value in combined GAP / INT** | INT | Välj vilket värde som visas först. Detta är en redigerarinställning. Kombinerade kolumner och översiktsrader lägger inte till en GAP/INT-växlare på kortet. |
| **Show driver status badges** | Off | Lägger till registrerade straff, utredningar och depå- eller brutetstatus bredvid föraren. |
| **Dim retired drivers** | Off | Tonar ned förare markerade som brutna. Depåutfart och stillastående förblir separata statusar. |
| **Show tyre age beside the compound** | Off | Kombinerar gummiblandningen och dess registrerade däckålder i en cell. Ålderstalen placeras i linje bredvid däckmarkeringarna. |
| **Qualifying times to show** | All selected qualifying parts | Följ aktuell Q/SQ-del eller välj en del. Sparade Q1–Q3-/SQ1–SQ3-kolumnval finns kvar. |

Befintliga sparade kort behåller aktuell presentation. **Show live gap toggle** för separata kolumner finns kvar för sådana layouter. Compact ändrar bara presentation och behåller valda kolumner. Översiktsrader flyttar sekundära fält till expanderbara detaljer. Kvalfokus förblir ett separat val.

Kompakt Timing anpassar position-, förar- och GAP/INT-kolumner efter innehållet och vänsterställer rubriker och värden. Sektor- och varvtidskolumner använder återstående bredd och högerställer värdena. Din valda kolumnordning ändras inte.

Välj **Position** under **Content and columns** för enbart position eller **Position + change** för att inkludera vunna eller förlorade placeringar från bekräftad startgrid för samma lopp eller sprint. Valet ersätter den andra kolumnen på samma plats. **Position** förblir standard. Befintliga sparade positionsförändringsval behåller sin kolumnplats. Samma alternativ finns under **Driver details**.

Ersätt **S1**, **S2** eller **S3** under **Content and columns** med motsvarande fält **S1 with minisectors**, **S2 with minisectors** eller **S3 with minisectors**. Kompakt presentation placerar sektortider överst och visar små minisektorindikatorer under. Vanliga sektorfält förblir standard.

Minisektorer visar leverantörens senast rapporterade status. De beskriver inte garanterat samma varv som sektortiden ovanför. Varvkontext och timingförklaring finns kvar för att förklara värdena.

Ett streck för positionsförändring betyder att matchande bekräftad grid saknas. Ett straffmärke visar mottagna beslut och behåller beslutskontexten i förardetaljerna. Ett depåbesök bekräftar inte ensamt att ett straff avtjänats. Obekräftad straffstatus får inte läsas som bevis för att straffet fortfarande inte är avtjänat. En stillastående bil har inte automatiskt brutit. Okända data förblir okända.

## Lägg till egen CSS {/* #add-custom-css */}

1. Öppna **Appearance** och sedan **Custom CSS (advanced)**.
2. Ange CSS utan prefixet `styles:`.
3. Kontrollera förhandsvisningen.
4. Spara kortet i Home Assistant.

Använd **Reset custom CSS** för att ta bort hela den egna stilmallen. Återställning av vanliga utseendekontroller tar inte bort egen CSS.

När du redigerar en dashboard i YAML använder du egenskapen `styles`:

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

## Använd variablerna som stöds {/* #use-the-supported-variables */}

Ange variabler på `ha-card` för att styla hela kortet. Ange dem på en enskild `f1-module-view` för att bara ändra den modulen.

| Variabel | Styr |
| --- | --- |
| `--f1-card-radius` | Yttre kortets hörnradie |
| `--f1-card-padding` | Yttre kortets utfyllnad |
| `--f1-minimal-padding` | Yttre utfyllnad för stilen Minimal |
| `--f1-module-gap` | Avstånd mellan moduler |
| `--f1-section-space` | Avstånd mellan rubriker och avsnitt |
| `--f1-cell-padding` | Utfyllnad i timing- och resultattabellceller |
| `--f1-item-padding` | Utfyllnad i kompakta listposter |
| `--f1-table-radius` | Tabellramens hörnradie |
| `--f1-surface` | Bakgrund för huvudkort och kontroller |
| `--f1-panel` | Sekundära paneler och tabellrubriker |
| `--f1-row-alternate` | Bakgrund för alternerande tabellrader |
| `--f1-text` | Primär textfärg |
| `--f1-muted` | Sekundär textfärg |
| `--f1-border` | Tydliga kantlinjer |
| `--f1-divider` | Avdelare och diskreta kantlinjer |
| `--f1-accent` | Dekorativ kortaccent |
| `--f1-focus` | Tangentbordsfokusram och länkar |
| `--f1-hover` | Bakgrund för kontroller vid hovring |
| `--f1-heading-font` | Teckensnittsfamilj för modulrubriker |
| `--f1-heading-transform` | Textomvandling för modulrubriker |
| `--f1-module-heading-size` | Modulrubrikernas storlek |
| `--f1-numerals` | Siffervariant, exempelvis `tabular-nums` |

Timingstatusfärger är separata från dekorativ styling. Ändra dem under **Accessibility and timing colors** så att motsvarande text och former finns kvar.

## Rikta stilen mot en modul {/* #target-one-module */}

Varje modul exponerar sin sparade typ och sitt ID:

```css
f1-module-view[data-module-type="weather"] {
  --f1-panel: rgba(80, 130, 180, 0.12);
}

f1-module-view[data-module-id="main-timing"] {
  --f1-table-radius: 14px;
}
```

Använd `data-module-type` för alla moduler av samma typ. Använd `data-module-id` för en särskild sparad modul. Modul-ID:n följer med modulen när du ändrar dess ordning.

## Styla publika delar {/* #style-public-parts */}

Modulinnehållet ligger i en Shadow DOM. Använd följande publika delar i stället för att förlita dig på privata klassnamn:

| Del | Innehåll |
| --- | --- |
| `module-content` | Hela modulinnehållet |
| `module-header` | Modulens rubrikrad |
| `module-title` | Modultitel |
| `module-badge` | Sessions- eller statusmärke bredvid titeln |
| `empty-state` | Meddelande om saknade eller otillgängliga data |
| `table-container` | Rullningsbar tabellram |
| `table` | Timing- eller resultattabell |
| `table-header` | Tabellens rubrikgrupp |
| `table-row` | Tabellrad |
| `table-cell` | Tabellrubrik- eller värdecell |
| `driver-detail-row` | Utfälld Timing-tabellrad under en vald förare |
| `driver-detail` | Innehållet i en utfälld förarrad |
| `result-grid` | Resultatrutnät i stället för tabell |
| `result-card` | Ett resultat i ett resultatrutnät |
| `metrics` | Samling av översiktsmått |
| `metric` | Ett översiktsmått |
| `controls` | Modulspecifika kontroller |
| `map` | Track Map-komponenten |
| `chart` | Utvecklings- eller varvdiagramskomponenten |
| `telemetry` | Replaytelemetrikomponenten |

Till exempel:

```css
f1-module-view::part(module-header) {
  border-bottom: 1px solid var(--f1-divider);
  padding-bottom: 8px;
}

f1-module-view[data-module-type="timing"]::part(table-row) {
  font-size: 0.92rem;
}
```

Kortskalet exponerar även namngivna element, bland annat `card`, `header`, `title`, `card-title`, `toolbar`, `tabs`, `modules`, `viewing-controls` och `empty-state`. Rikta stilar mot dem i CSS-redigeraren med vanliga selektorer som `ha-card`, `[part~="toolbar"]` eller `[part~="tabs"]`.

## Förstå gränserna {/* #understand-the-boundaries */}

:::warning
Egen CSS kan dölja kontroller, minska kontrast eller skapa layouter som inte passar alla skärmar. Kontrollera tangentbordsfokus, ljust och mörkt tema, smala layouter och de tillgänglighetsinställningar du använder.
:::

Den egna stilmallen är begränsad till 32 768 tecken och stannar inom kortet. JavaScript-mallar, `@import`-regler och `url()`-resurser stöds inte. Använd vanliga bild-, logotyp- och typografiinställningar i stället för att ladda fjärrresurser från CSS.

De dokumenterade variablerna, moduldataattributen och delarna är det stödda stylinggränssnittet. Andra interna klassnamn kan ändras mellan versioner.

Se [kortets tillgänglighet](/cards/modular-accessibility) för vägledning om kontrast, rörelse, tangentbord och skärmläsare.
