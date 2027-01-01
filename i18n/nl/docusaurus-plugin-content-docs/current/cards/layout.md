---
id: layout
title: "Modules en kaartbreedte rangschikken"
sidebar_label: "Indeling en breedte"
description: "Verplaats en wijzig de grootte van modules, gebruik kolommen en geef de F1 Sensor-kaart genoeg ruimte in Home Assistant."
toc_max_heading_level: 3
---

Kies gestapelde inhoud, tabbladen, kolommen of onafhankelijke stapels in de [F1 Sensor-kaarteditor](/cards/modular). Home Assistant bepaalt de buitenste kaartbreedte; de F1 Sensor-indeling bepaalt de modules binnenin.

## Sleep modules op hun plaats {/* #drag-modules-into-place */}

Open **Modules → Modules rangschikken** in de kaarteditor. Het indelingsoverzicht
toont elke module als een benoemde tegel. Kies **Module-indeling → Kolommen** en
**Kolommen in indeling** voor een indeling met twee, drie of vier kolommen.

- Sleep de gestippelde hendel om een module te verplaatsen. Een gestippelde omlijning toont waar deze
  zal terechtkomen, en de andere tegels verschuiven om de resulterende volgorde te tonen.
- In **Kolommen** sleep je de pijlhendel aan de rechteronderrand van een tegel om
  de breedte ervan te wijzigen. Breedtes worden afgerond op hele kolommen; volgende modules lopen door naar de volgende
  rij wanneer nodig.
- Selecteer een tegel en gebruik **Breedte van geselecteerde module → Volledige kaartbreedte** om
  die module over de hele rij te laten lopen, zelfs wanneer het aantal kolommen verandert.
- Gebruik **Ongedaan maken** om een voltooide sleepactie terug te draaien. Druk op **Escape** om een sleepactie te annuleren,
  of laat een verplaatsing buiten het overzicht los om de volgorde ongewijzigd te laten.

Je kunt ook de bestaande verplaatsknoppen en breedteopties gebruiken. Met een hendel
gefocust verplaatsen of de grootte van de module aanpassen de pijltoetsen; **Home** en **End** selecteren de
eerste/laatste positie of kleinste/grootste breedte. Gestapelde modules en tabbladen ondersteunen
herschikken, terwijl breedtehendels beschikbaar zijn in **Kolommen**. Gebruik
[**Onafhankelijke stapels**](#stack-modules-independently) om modules onder elkaar te groeperen
naast een hogere module.

Scroll op kleine schermen het overzicht zijwaarts om alle kolommen te bereiken. Sleep alleen
vanaf een hendel; de rest van het overzicht ondersteunt normaal scrollen met aanraking.
Verborgen en voorwaardelijke modules blijven beschikbaar in het overzicht, terwijl de
voltooide kaart hun zichtbaarheidsregels respecteert. Tegelhoogten in het overzicht
zijn illustratief; modulehoogten op het dashboard volgen hun inhoud.

Het overzicht wijzigt de volgorde, groepering en breedte van modules binnen de kaart. Het
slaat geen vaste rijposities of opzettelijke lege cellen op. Sla de kaart op in Home
Assistant om de indeling op je dashboard te behouden.

## Modules afzonderlijk stapelen {/* #stack-modules-independently */}

Kies **Independent stacks** onder **Module layout** om verticale groepen
binnen dezelfde F1 Sensor-kaart te ordenen. De modules van elke groep volgen hun eigen inhoud
hoogten. Plaats bijvoorbeeld Tyre history en Track map in een stapel met één kolom
naast een Timing-stapel met drie kolommen. Track map begint direct onder Tyre history
in plaats van te wachten tot Timing eindigt.

Sleep een module naar een gemarkeerde positie binnen een stapel, of selecteer deze en gebruik
**Verplaatsen naar stapel**. Kies **Nieuwe stapel** om de module een eigen groep te geven. Stel
**Stapelbreedte** in voor de hele groep, inclusief **Volledige kaartbreedte** voor een
Overzicht boven de andere stapels. Gebruik **Ongedaan maken** om een voltooide wijziging terug te draaien.

De opgeslagen stapelvolgorde is ook de leesvolgorde op een smalle kaart. De kaart gebruikt
zo nodig minder kolommen en plaatst de stapels onder elkaar, waarbij
de volgorde van de modules in elke stapel behouden blijft. Stapelframes verschijnen alleen in het lay-outoverzicht.
Zie het [complete stapelvoorbeeld](/cards/modular#stack-modules-beside-a-taller-module)
voor configuratie en YAML.

## Modules in kolommen rangschikken {/* #arrange-modules-in-columns */}

Kies **Columns** onder **Card settings → Layout and shared focus → Layout**
om modules naast elkaar binnen één kaart te plaatsen. Stel **Maximum columns** in op
2, 3 of 4 en selecteer vervolgens elke module en stel de **Module width** in op 1–4 kolommen
of **Volledige kaartbreedte**.

Gebruik bijvoorbeeld drie kolommen met Timing op **2 kolommen**, Track map op
**1 kolom** en Race Control op **Volledige kaartbreedte**. Timing en Track map delen
de eerste rij; Race Control vult de rij daaronder.

Modules volgen de volgorde in de modulelijst, van links naar rechts en daarna naar
de volgende rij. Als een module niet in de resterende ruimte past, begint deze op de
volgende rij. Latere modules schuiven niet naar voren om eerdere gaten op te vullen. Verborgen modules
reserveren geen kolom.

### Geef de kaart voldoende ruimte {/* #give-the-card-enough-space */}

1. Sta in Home Assistant's **Sections**-weergave-instellingen voldoende secties over
   op het dashboard.
2. Bewerk de sectie met de kaart en vergroot de breedte naar 2, 3 of 4
   sectiekolommen.
3. Schakel op het Home Assistant **Layout**-tabblad van de kaart **Volledige kaartbreedte** in.
4. Kies in de F1 Sensor-editor het aantal kolommen en de breedtes van de modules.

Home Assistant bepaalt de buitenste kaartbreedte. **Maximum columns** rangschikt alleen
inhoud binnen de beschikbare ruimte; het vergroot het dashboardgedeelte niet.
Zie [Kaartformaat in Home Assistant](https://www.home-assistant.io/dashboards/cards/#resizing-a-card).

De kaart gebruikt minder kolommen wanneer er weinig ruimte is en stapelt modules op smalle
kaarten. De breedte van een module is beperkt tot de kolommen die passen; **Full card width**
vult altijd een rij. Je opgeslagen breedtes keren terug wanneer de kaart breder wordt.
Overschakelen naar **Stacked modules** of **Tabs** behoudt die breedtekeuzes ook.

Gebruik **Arrange modules** om de volgorde en breedtes in te stellen. Home Assistant beperkt de
breedte van de ingebouwde preview, dus een kaart met meerdere kolommen kan daar gestapeld lijken.
Controleer de uiteindelijke indeling op het dashboard op de werkelijke breedte. Een enkele sectie
blijft een smalle kaart, zelfs op een breed bureaubladscherm.

<details>
  <summary>Optioneel YAML-voorbeeld</summary>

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

Plaats deze kaart in een sectie die breed genoeg is voor drie kolommen. De bijbehorende
breedte van de sectie wordt afzonderlijk geconfigureerd in Home Assistant.

</details>

## Verdergaan {/* #continue */}

- [Gedeelde focus- en sessie-instellingen](/cards/shared-options)
- [Conditionele modulezichtbaarheid](/cards/shared-options#show-modules-conditionally)
- [Leesbare indelingen en toetsenbordgebruik](/cards/modular-accessibility)
