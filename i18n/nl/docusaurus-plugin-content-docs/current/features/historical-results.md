---
id: historical-results
title: "Blader door historische resultaten"
sidebar_label: "Historisch archief"
description: "Gebruik de module Historisch archief om eerdere classificaties en rondekaarten te bekijken zonder Replay Mode te starten."
---

import {Figure} from '@site/src/components/Docs';

Voeg de module **Historisch archief** toe aan de [F1 Sensor-kaart](/cards/cards-overview) om gepubliceerde classificaties, rondetijden en ronde-positiehistorie uit eerdere seizoenen te bekijken. Archiefaanvragen staan los van Replay Mode.

## Voordat je begint {/* #before-you-start */}

Werk F1 Sensor bij en laad het dashboard opnieuw. Je hebt een werkende F1 Sensor-installatie en toegang tot de provider van historische resultaten nodig. F1TV Auth en een actieve live sessie zijn niet vereist.

## Voeg de archiefmodule toe {/* #add-the-archive-module */}

1. Bewerk een **F1 Sensor**-kaart of voeg er een nieuwe toe met **Bouw je eigen**.
2. Selecteer **Module toevoegen > Historisch archief**.
3. Kies onder **Moduleopties** het jaar en de archiefweergave.
4. Sla de kaart op.
5. Kies voor klassementen en rondegrafieken een Grand Prix en een beschikbare sessie. Kies voor pitstopstatistieken een seizoen.

<details>
<summary>Toon de resultaten van de Australische Grand Prix van 2025</summary>

<Figure src="/img/cards/examples/archive-classification.png" width={780} height={577} alt="Historical archive met 2025, Australian Grand Prix en Race geselecteerd boven de eerste vijf geklasseerde coureurs." caption="Kies met de drie keuzelijsten een ander jaar, een andere Grand Prix of een andere sessie. Met Show all zie je de hele uitslag zonder een replay te starten." />

</details>

| Archiefweergave | Wat het toont |
| --- | --- |
| **Klassering** | Gepubliceerde resultaten van race, sprint, kwalificatie, training en sprintkwalificatie |
| **Rondetijd** | Geregistreerde geschiedenis van rondetijden voor geselecteerde coureurs |
| **Rondepositie** | Geregistreerde positie per ronde voor geselecteerde coureurs |
| **Pitstops per team** | Stationaire tijden voor elk team gedurende het geselecteerde seizoen |

Race- en sprintklasseringen kunnen de startgrid, ronden, finishstatus en punten bevatten. Kwalificatie kan positie en Q1–Q3-tijden bevatten. Sommige sessies of oudere seizoenen hebben onvolledige informatie; een leeg veld betekent niet dat de waarde nul was.

Voor een Grand Prix voeg je **Beste ronde** toe onder de aangepaste kolommen van de module om ieders gepubliceerde persoonlijke besttijd te tonen. **Snelste ronde van de race** markeert de inzending die Jolpica op de eerste plaats zet. Open de details van de coureur om het gepubliceerde nummer van de beste ronde te zien. Elk veld kan afzonderlijk ontbreken, ook in oudere resultaten.

Informatie over de beste ronde komt uit dezelfde klassementaanvraag. Het toevoegen van de kolom gebruikt de bestaande cache van het archief en gedeelde aanvragen.

Archiefgegevens worden op aanvraag opgehaald. Het kiezen van een evenement laadt niet elk seizoen op de achtergrond en start geen herhaling.

Automatische selectie gebruikt gepubliceerde starttijden. Wanneer een sessie alleen een datum heeft, komt deze in aanmerking nadat die dag is verstreken in de tijdzone van het circuit, of in elke tijdzone als de tijdzone van het circuit onbekend is. Als twee sessies niet betrouwbaar kunnen worden geordend, kies er dan een in de sessieselector. Je kunt ook handmatig een sessie zonder tijd selecteren; een verstreken datum garandeert niet dat de klassering al is gepubliceerd.

Als de sessieselector verborgen is en automatische selectie de sessie niet kan bepalen, opent **Kies een geregistreerde sessie** deze tijdelijk. Dit verandert je opgeslagen kaartinstellingen niet. Expliciet geannuleerde sessies worden uitgesloten van automatische selectie, maar je kunt ze nog steeds handmatig selecteren om beschikbare gegevens te bekijken.

Gepubliceerde klasseringen kunnen later worden gecorrigeerd. Door het archief te vernieuwen kunnen die correcties worden opgehaald; een lege respons is geen bewijs van een definitief resultaat.

### Pitstops per team {/* #pit-stops-by-team */}

Selecteer **Pitstops per team** onder **Archiefweergave** om te vergelijken hoe lang auto's tijdens de service stil stonden. Het gemiddelde per team bevat elke gepubliceerde getimede stop voor dat team, inclusief stops met nul beloningspunten. De snelste stop is de kortste individuele tijd. Doorrijden via de pitlane wordt niet meegeteld.

Controleer het aantal stops en het aantal vertegenwoordigde Grands Prix naast elk team. Een ontbrekende tijd telt niet als nul. Vouw **Stops per duur** uit om de aantallen en percentages onder drie seconden en ten minste vijf seconden te vergelijken.

Deze weergave vraagt het geselecteerde seizoen op bij [DHL InMotion](https://inmotion.dhl/en/formula-1/fastest-pit-stop-award/overview) op aanvraag, beginnend met het archief van 2018. De eerste aanvraag kan even duren, omdat Home Assistant één tabel per race leest. Kaarten delen de lokale cache tussen dashboardbezoeken en herstarts. Het archief en beide vergelijkingen kunnen gepubliceerde tijden tonen vanaf de geplande racedag in UTC. Toekomstige datums worden overgeslagen.

Elke seizoensaanvraag heeft een limiet van één minuut, inclusief de tijd die wordt gewacht op andere seizoenen. Als de limiet wordt bereikt, toont de kaart de beschikbare resultaten. Zichtbare kaarten hervatten automatisch vanuit de gedeelde cache. Tijdens de raceweek controleren ze een nieuw lege racetabel na 15 minuten opnieuw. Een verborgen tabblad hervat wanneer je terugkeert. Je kunt ook **Controleren op bijgewerkte resultaten** of **Archief opnieuw proberen** gebruiken. Hervat een vastgelopen kaart voordat je op updates controleert.

De kaart telt races die op publicatie wachten apart van mislukte aanvragen, zelfs wanneer er geen tijden beschikbaar zijn. De duurgroepen gebruiken de gepubliceerde tijden. Een mediaan kan een halve milliseconde bevatten wanneer twee middentijden worden gemiddeld.

De kaart bewaart de laatst geverifieerde resultaten en markeert ze als opgeslagen als de tabel een positie overslaat, een tijd in de ranglijst weglaat of tegenstrijdige tijden geeft voor dezelfde coureur in één ronde. Als een anders geldige tabel minder stops heeft, wacht de integratie op een overeenkomende respons bij een latere controle voordat de wijziging wordt geaccepteerd.

Gearchiveerde races en races met gepubliceerde tijden blijven in de vergelijking. Als een eerdere race zonder resultaten uit de huidige kalender verdwijnt, moet een tweede overeenkomende controle de wijziging bevestigen. Toekomstige races kunnen onmiddellijk worden verplaatst of verwijderd.

Na een snelheidslimiet, een netwerkfout of drie opeenvolgende ongeldige racetabellen pauzeert Home Assistant aanvragen gedurende ten minste 15 minuten. De telling loopt over seizoenen heen en wordt gereset na een geldige racetabel of een pauze wegens drie ongeldige tabellen. Herhaalde fouten voor dezelfde race verdubbelen de wachttijd tot zes uur, zodat andere races kunnen verversen. Als de racedatum afwijkt van het begin van het weekend, vereist een wijziging naar een andere plausibele stopdatum twee overeenkomende antwoorden. Een langere wachttijd die door de provider wordt gevraagd, geldt ook na een herstart. Het ontladen van de laatste F1 Sensor-vermelding annuleert actieve aanvragen. Het verwijderen ervan wist ook de gedeelde cache voor pitstoptijden.

```yaml
type: custom:f1-sensor-card
version: 3
modules:
  - type: archive
    options:
      content: pit_stop_statistics
      year: 2026
```

Stationaire tijden komen van DHL InMotion. Copyright © DHL International GmbH. Alle rechten voorbehouden. Zie [gebruiksvoorwaarden van DHL](https://inmotion.dhl/en/terms-of-use).

### Training en sprintkwalificatie {/* #practice-and-sprint-qualifying */}

Kies in **Klassering** voor **Training 1**, **Training 2**, **Training 3** of **Sprintkwalificatie**. Je kunt de module ook vastzetten op een van deze sessies. Training toont de gepubliceerde positie, coureur, team, beste ronde en voltooide ronden. Sprintkwalificatie toont positie, coureur, team en gepubliceerde SQ1–SQ3-tijden. Een resultaatregel kan lege tijdvelden hebben.

Het archief heeft een gepubliceerde starttijd en de tijdzone van het circuit nodig om deze sessies te controleren. Het controleert eerst een geselecteerde sessie vanaf de dag na de geplande datum op het circuit. Het publicatiemoment en de historische dekking van Jolpica variëren. Als een controle mislukt nadat het archief eerder een tabel heeft opgehaald, kan de kaart de opgeslagen resultaten met hun ophaaltijd tonen. Gebruik **Controleren op bijgewerkte resultaten** wanneer de kaart aangeeft dat er nog een controle beschikbaar is. Zie [Jolpica's experimentele resultaten-API](https://github.com/jolpica/jolpica-f1/discussions/319) en de [Jolpica-gegevensvoorwaarden](https://github.com/jolpica/jolpica-f1/blob/main/TERMS.md).

## Open eerst het archief {/* #open-the-archive-first */}

Gebruik de visuele editor voor de normale configuratie. Deze YAML maakt een kaart met alleen de module Historisch archief en begint met 2024 geselecteerd:

```yaml
type: custom:f1-sensor-card
version: 3
title: Historical results
modules:
  - type: archive
    id: archive-1
    options:
      year: 2024
      content: classification
      show_session_selector: true
```

Bij meerdere F1 Sensor-installaties kies je de bedoelde installatie in de editor. Een integratie-item-ID is iets anders dan een sensor-entiteits-ID.

## Archief of Replay? {/* #archive-or-replay */}

| Kies | Wat gebeurt er |
| --- | --- |
| **Historisch archief** | Haalt een klassering, rondenreeks of seizoensvergelijking van pitstops op. Andere modules behouden hun geconfigureerde bron. |
| **Herhaling > Laden** | Laadt gearchiveerde timing voor afspelen via ondersteunde F1-entiteiten, modules en automatiseringen. |
| **Herhaalde telemetrie** | Vergelijkt geselecteerde ronden uit de herhaling die al in de integratie is geladen. |

Om de timing van een gearchiveerde sessie te analyseren, laad je die sessie in [Replay Mode](/features/replay-mode) en gebruik je de [analysemodule](/features/weekend-analysis). Alleen selecteren in Historisch archief start het afspelen niet.

Zie voor een opgeslagen sessie-identiteit [een sessie volgen of vastpinnen](/cards/shared-options#follow-or-pin-a-session). Een pin behoudt de context; het start geen afspelen.

## Wanneer gegevens ontbreken {/* #when-data-is-missing */}

- **Geen evenementen of sessies:** controleer het jaar en probeer een andere gepubliceerde sessie. Historische beschikbaarheid varieert per seizoen en sessietype.
- **Een fout met Opnieuw proberen:** probeer het opnieuw na het controleren van de verbinding. Door de kaart opnieuw te installeren kan een niet-beschikbare provider niet reageren.
- **Klassering zonder rondenhistorie:** klasseringen, rondenverloop en telemetrie hebben aparte dekking.
- **Verborgen resultaten:** controleer [No Spoiler Mode](/features/no-spoiler-mode) en onthul de gegevens pas wanneer je er klaar voor bent.
- **Module niet beschikbaar:** bevestig dat de juiste F1 Sensor-installatie is geselecteerd en gebruik de [kaart-laadcontroles](/cards/installation#card-loading-checks).

Als je nog steeds een verouderde Results-, Session Archive- of Lap Position Progression-kaart gebruikt, volg dan [Overschakelen naar de F1 Sensor-kaart](/cards/modular-migration).
