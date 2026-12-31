---
id: layout
title: Ordna moduler och ställ in kortets bredd
sidebar_label: Layout och bredd
description: Flytta och ändra storlek på moduler, använd kolumner och ge F1 Sensor-kortet tillräckligt med utrymme i Home Assistant.
toc_max_heading_level: 3
---

Välj staplat innehåll, flikar, kolumner eller oberoende staplar i [F1 Sensor-kortets redigerare](/cards/modular). Home Assistant styr kortets yttre bredd. F1 Sensors layout styr modulerna inuti kortet.

## Dra moduler på plats {/* #drag-modules-into-place */}

Öppna **Modules → Arrange modules** i kortredigeraren. Layoutöversikten visar varje modul som en namngiven ruta. Välj **Module layout → Columns** och **Columns in layout** för en layout med två, tre eller fyra kolumner.

- Dra i det prickade handtaget för att flytta en modul. En streckad kontur visar var den hamnar, och de andra rutorna flyttas för att visa den nya ordningen.
- I **Columns** drar du i pilhandtaget längst ned till höger på en ruta för att ändra bredd. Bredden låses till hela kolumner. Efterföljande moduler flyttas till nästa rad vid behov.
- Välj en ruta och använd **Width of selected module → Full card width** för att låta modulen fylla hela raden, även när antalet kolumner ändras.
- Använd **Undo** för att ångra en slutförd dragning. Tryck på **Escape** för att avbryta en dragning, eller släpp utanför översikten för att lämna ordningen oförändrad.

Du kan också använda de befintliga flyttknapparna och breddvalen. När ett handtag har fokus flyttar eller storleksändrar piltangenterna modulen. **Home** och **End** väljer första/sista positionen eller minsta/största bredden. Staplade moduler och flikar stöder omordning, medan breddhandtagen finns i **Columns**. Använd [**Independent stacks**](#stack-modules-independently) för att gruppera moduler under varandra bredvid en högre modul.

På små skärmar kan du rulla översikten i sidled för att nå alla kolumner. Dra bara från ett handtag. Resten av översikten stöder vanlig rullning med pekskärm. Dolda och villkorade moduler finns kvar i översikten, medan det färdiga kortet följer deras synlighetsregler. Rutornas höjd i översikten är illustrativ. Modulernas höjd på dashboarden följer innehållet.

Översikten ändrar modulernas ordning, gruppering och bredd inom kortet. Den sparar inte fasta radpositioner eller avsiktligt tomma celler. Spara kortet i Home Assistant för att behålla placeringen på dashboarden.

## Stapla moduler oberoende av varandra {/* #stack-modules-independently */}

Välj **Independent stacks** under **Module layout** för att ordna vertikala grupper i samma F1 Sensor-kort. Modulerna i varje grupp följer sina egna innehållshöjder. Placera till exempel Tyre history och Track map i en enkolumnsstapel bredvid en trekolumnsstapel med Timing. Track map börjar direkt under Tyre history i stället för att vänta tills Timing slutar.

Dra en modul till en markerad plats i en stapel, eller markera den och använd **Move to stack**. Välj **New stack** för att ge modulen en egen grupp. Ställ in **Stack width** för hela gruppen, inklusive **Full card width** för en Overview ovanför de andra staplarna. Använd **Undo** för att ångra en slutförd ändring.

Den sparade stapelordningen är också läsordningen på ett smalt kort. Kortet använder färre kolumner vid behov och placerar staplarna under varandra, med bibehållen modulordning inom varje stapel. Staplarnas ramar visas bara i layoutöversikten. Se det [fullständiga stapelexemplet](/cards/modular#stack-modules-beside-a-taller-module) för konfiguration och YAML.

## Ordna moduler i kolumner {/* #arrange-modules-in-columns */}

Välj **Columns** under **Card settings → Layout and shared focus → Layout** för att placera moduler bredvid varandra i samma kort. Ställ in **Maximum columns** på 2, 3 eller 4. Välj sedan varje modul och ställ in **Module width** på 1–4 kolumner eller **Full card width**.

Använd till exempel tre kolumner med Timing på **2 columns**, Track map på **1 column** och Race Control på **Full card width**. Timing och Track map delar första raden. Race Control fyller raden under dem.

Modulerna följer ordningen i modullistan, från vänster till höger och sedan vidare till nästa rad. Om en modul inte får plats i det återstående utrymmet börjar den på nästa rad. Senare moduler flyttas inte fram för att fylla tidigare luckor. Dolda moduler reserverar ingen kolumn.

### Ge kortet tillräckligt med utrymme {/* #give-the-card-enough-space */}

1. Tillåt tillräckligt många sektioner över dashboarden i inställningarna för Home Assistants vy **Sections**.
2. Redigera sektionen som innehåller kortet och öka dess bredd till 2, 3 eller 4 sektionskolumner.
3. Aktivera **Full width card** på kortets **Layout**-flik i Home Assistant.
4. Välj antalet modulkolumner och deras bredder i F1 Sensor-redigeraren.

Home Assistant styr kortets yttre bredd. **Maximum columns** ordnar bara innehållet inom det tillgängliga utrymmet. Det gör inte dashboardsektionen större. Se [kortstorlek i Home Assistant](https://www.home-assistant.io/dashboards/cards/#resizing-a-card).

Kortet använder färre kolumner när utrymmet är begränsat och staplar moduler på smala kort. En moduls bredd begränsas till de kolumner som får plats. **Full card width** fyller alltid en hel rad. Dina sparade bredder återkommer när kortet blir bredare. Även byte till **Stacked modules** eller **Tabs** behåller breddvalen.

Använd **Arrange modules** för att ange ordning och bredder. Home Assistant begränsar bredden på den inbyggda förhandsvisningen, så ett kort med flera kolumner kan se staplat ut där. Kontrollera slutlig layout på dashboarden med dess faktiska bredd. En enda sektion ger ett smalt kort även på en bred datorskärm.

<details>
  <summary>Valfritt YAML-exempel</summary>

```yaml
type: custom:f1-sensor-card
layout: columns
columns: 3
grid_options:
  columns: full
modules:
  - type: timing
    column_span: 2
  - type: map
    column_span: 1
  - type: race_control
    column_span: full
```

Placera kortet i en sektion som är tillräckligt bred för tre kolumner. Bredden på den omgivande sektionen ställs in separat i Home Assistant.

</details>

## Fortsätt {/* #continue */}

- [Gemensamt fokus och sessionsinställningar](/cards/shared-options)
- [Villkorad visning av moduler](/cards/shared-options#show-modules-conditionally)
- [Läsbara layouter och tangentbordsanvändning](/cards/modular-accessibility)
