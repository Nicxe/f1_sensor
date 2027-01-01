---
id: track-map-markings
title: "Markeringen en bronnen van het circuit op de Track Map"
sidebar_label: "Track Map-bronnen"
description: "Kies optionele circuitlagen en bekijk hun beoordeelde seizoenen, basisbronnen en dekkingslimieten."
toc_max_heading_level: 3
---

import {Figure} from '@site/src/components/Docs';

Circuitmarkeringen zijn optionele lagen in de [Track Map-module](/features/track-map). De circuitomtrek, autoposities en statische markeringen hebben elk een aparte beschikbaarheid.

## Optionele circuitmarkeringen {/* #optional-circuit-markings */}

:::warning[Experimentele circuitmarkeringen]
De optionele circuitmarkeringen zijn experimenteel. Hun posities kunnen correcties nodig hebben naarmate meer sessies en lay-outs worden gecontroleerd. Als een markering er verkeerd uitziet, [meld dit op GitHub](https://github.com/Nicxe/f1_sensor/issues/new) met het circuit, het seizoen en een screenshot. De circuitomtrek en autoposities staan los van deze markeringen.
:::

Selecteer in de modulaire kaarteditor afzonderlijk de start/finishlijn, bochtnummers, sectorgrenzen, speed trap en detectie- en activeringspunten. Markeringen zijn alleen beschikbaar wanneer het sessiejaar, de circuitindeling en de kaartgeometrie overeenkomen met een gecontroleerde bron. De kaart gebruikt een doorgetrokken start/finishlijn, kleinere gestippelde sectorlijnen, compacte bochtnummers en kleine markeringen voor snelheids- en activeringspunten. Markeringen blijven zichtbaar wanneer een auto passeert; de uitklapbare lijst onder de kaart geeft hun volledige beschrijvingen. De kaart geeft aan wanneer een geselecteerde markering geen geverifieerde positie heeft voor de sessie.

<details>
<summary>Zie de startlijn en sectorgrenzen in Abu Dhabi</summary>

<Figure src="/img/cards/examples/replay-map-sectors.png" width={448} height={720} alt="Het circuit van Abu Dhabi met de startlijn bij PIA en stippellijnen voor de grenzen van sector twee en drie." caption="Deze replay gebruikt de kaart van het vorige seizoen voor de markeringen. De melding onder het circuit wijst op die beperking." />

</details>

Deze keuzes horen bij elke Track map-module. Wis **Show car markers** onder
**Module options** om het circuit zonder auto's te tonen, en voeg **Driver positions
list** toe als je de autostatussen nog steeds in tekst wilt zien. Bestaande kaarten behouden hun
huidige gedrag van de automarkeringen en krijgen geen markeringen totdat je een laag selecteert.

| Circuit en seizoen | Beoordeelde markeringen | Dekkingsnotitie |
| --- | --- | --- |
| Singapore, 2025 | Start/finish, bochten 1–19, twee sectorgrenzen, speed trap, drie DRS-detectiepunten, drie DRS-activeringspunten | Het vierde DRS-activeringspunt is weggelaten omdat de positie op de vereenvoudigde kaart niet met voldoende zekerheid kan worden geplaatst. |
| Silverstone, 2025 | Start/finish, bochten 1–18, twee sectorgrenzen, speed trap, twee DRS-detectiepunten, twee DRS-activeringspunten | Alle vermelde kaartpunten uit 2025 zijn opgenomen. |
| 2026: Australië, China, Japan, Miami, Canada, Monaco, Barcelona-Catalunya, Oostenrijk, Groot-Brittannië, België, Hongarije, Nederland, Italië, Azerbeidzjan, Singapore, Sepang, Madrid | Start/finish, genummerde bochten, twee sectorgrenzen, speed trap en FIA-punten voor Inhalen/Straight Mode met meetbare posities | Deze 17 circuits hebben gecontroleerde circuitgeometrie voor 2026 en FIA-evenementenkaarten. Sommige punten die alleen als bochtinvoer, apex of uitloop zijn opgegeven, zijn weggelaten omdat de vereenvoudigde kaart ze niet precies kan plaatsen. |
| 2026: Verenigde Staten (Austin), Mexico-Stad, São Paulo, Qatar, Abu Dhabi | Start/finish, genummerde bochten, twee sectorgrenzen en speed trap | Voorbereid op basis van FIA-evenementenkaarten van 2025 en eerdere coördinaatreferenties, weergegeven met een melding over een basis uit een vorig seizoen. Er worden geen Overtake- of Straight Mode-punten afgeleid uit DRS-gegevens van 2025. |

Sepang gebruikt de kaart van de Grand Prix van Bahrein 2026 in Maleisië en de Sepang-lay-out. Madrid gebruikt de kaart van de Grand Prix van Spanje 2026 en de Madring-lay-out; het hergebruikt niet de geometrie of annotaties van Barcelona-Catalunya. De catalogus van 2025 blijft beperkt tot Singapore en Silverstone.

De vijf bovenstaande aankomende locaties voor 2026 hebben een basis vóór de race, zodat hun stabiele markeringen beschikbaar zijn vóór de eerste sessie van 2026. De basis gebruikt de FIA-evenementenkaart van elke locatie voor 2025 voor gepubliceerde sectoren en speed-trap-offsets, en plaatst vervolgens bocht- en start/finishreferenties op de overeenkomende 2025 `Position.z` circuitvorm. Sommige coördinaatreferenties zijn afkomstig uit oudere leveranciersgegevens, daarom identificeert de kaart deze markeringen als een basis uit een vorig seizoen. Controleer ze aan de hand van de sessiespecifieke FIA-kaart van 2026 en de positiestroom zodra die beschikbaar komen. Las Vegas wordt bewust zonder annotaties gelaten omdat de beschikbare bochtnummering botst met de FIA-kaart van 2025 en nog niet veilig kan worden samengevoegd.

De basislijst is bewust beperkt tot stabiele, gemeten markeringen. De DRS-posities van 2025 vormen niet de locaties van Overtake of Straight Mode voor 2026, en dergelijke markeringen worden pas getoond wanneer een actuele FIA-bron bruikbare posities levert. De evenementenkaarten van de FIA zijn ook niet voldoende om een anker voor de pitstraat nauwkeurig op de vereenvoudigde middellijn te plaatsen, dus statische pitmarkeringen blijven niet beschikbaar. Correcties kunnen in de loop van raceweekends worden verzameld en samen als een catalogusupdate worden uitgebracht, in plaats van voor elk evenement een release te vereisen.

Sector 1 loopt van de start/finishlijn tot de eerste gestippelde grens. De kleine **S2**- en **S3**-labels geven aan waar die sectoren beginnen; de start/finishlijn markeert ook het einde van sector 3. Sectorgrenzen volgen de gepubliceerde locaties; het zijn geen gelijke derden van de ronde. **SPD** is het punt voor snelheidsmeting, niet een gemeten snelheid. **SM1–SM5** geven de activeringsgroepen van Straight Mode aan. Waar beide posities bestaan, verwijzen **SM1 N/L** en vergelijkbare labels naar twee nabije markeringen: een doorgetrokken markering voor activering met normale grip (**N**) en een gestippelde markering voor activering met lage grip (**L**). **SM2 N** heeft slechts één markering omdat de gepubliceerde kaart geen A2-punt met lage grip heeft. **OT** markeert activering van Overtake. De lijst onder de kaart geeft van elk punt de volledige beschrijving. DRS-, Overtake- en Straight Mode-markeringen tonen afzonderlijke detectie- of activeringspunten, niet volledige zones. Deze markeringen veranderen de timing of incidentberekeningen niet.

De FIA-circuittekeningen bevatten pitlanes, maar de gecontroleerde annotatiecatalogus bevat geen geverifieerd anker voor de pitlane op de vereenvoudigde kaart. De pitstatus van een coureur kan in de coureurslijst worden getoond; een statische pitlocatie heeft eerst een eigen coördinaatcontrole nodig voordat deze op het circuit kan worden gemarkeerd.

De posities worden gecontroleerd aan de hand van de FIA-kaart van elk circuit voor 2026 en een seizoensspecifieke bron van de middellijn. De bochtankers van Sepang gebruiken de openbare middellijn van Sepang, uitgelijnd met de telemetriegeometrie van 2026. De ankers van Madrid gebruiken de middellijn van het Madrid City Geoportal, uitgelijnd met de telemetriegeometrie van 2026. De catalogus legt voor elk ondersteund circuit deze bronlinks vast. De posities uit 2025 blijven gekoppeld aan de afzonderlijke Singapore- en Silverstone-bronnen die hierboven staan vermeld. Andere jaren en lay-outs blijven ongemarkeerd totdat ze afzonderlijk zijn beoordeeld. Autoposities en de circuitomtrek kunnen nog steeds worden weergegeven wanneer sommige of alle markeringen niet beschikbaar zijn.


## Dekkingslimieten {/* #coverage-limits */}

Circuitmarkeringen zijn beschikbaar voor Singapore en Silverstone in 2025; 17 circuits hebben gecontroleerde gegevens van evenementenkaarten uit 2026, en vijf meer hebben een duidelijk gelabelde basis van 2025. Las Vegas wordt niet geannoteerd totdat de conflicterende bochtverwijzingen kunnen worden samengevoegd. Het FIA-detectiepunt voor Inhalen in Madring staat alleen vermeld als 'Entry T22' zonder gemeten offset, dus het wordt weggelaten. Andere seizoenen en lay-outs hebben geen gecontroleerde markeringen, zelfs als hun kaartomtrek en autoposities beschikbaar zijn.

## Ga verder {/* #continue */}

- [Voeg de module Track Map toe](/features/track-map#add-the-track-map-module)
- [Berichten over kaarstatus interpreteren](/features/track-map#status-messages)
