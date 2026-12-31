---
id: track-map-markings
title: Banmarkeringar och källor för Track Map
sidebar_label: Track Map-källor
description: Välj valfria banlager och granska deras verifierade säsonger, baslinjekällor och täckningsbegränsningar.
toc_max_heading_level: 3
---

import {Figure} from '@site/src/components/Docs';

Banmarkeringar är valfria lager i [Track map-modulen](/features/track-map). Bankonturen, bilpositionerna och de statiska markeringarna har separat tillgänglighet.

## Valfria banmarkeringar {/* #optional-circuit-markings */}

:::warning[Experimentella banmarkeringar]
De valfria banmarkeringarna är experimentella. Deras positioner kan behöva korrigeras när fler sessioner och layouter kontrolleras. Om en markering ser fel ut [rapporterar du den på GitHub](https://github.com/Nicxe/f1_sensor/issues/new) med bana, säsong och en skärmbild. Bankonturen och bilpositionerna är separata från dessa markeringar.
:::

I den modulära kortredigeraren väljer du start-/mållinje, kurvnummer, sektorgränser, fartfälla samt detekterings- och aktiveringspunkter separat. Markeringar är bara tillgängliga när sessionsår, banlayout och kartgeometri matchar en granskad källa. Kartan använder en heldragen start-/mållinje, mindre streckade sektorlinjer, kompakta kurvnummer och små streck för hastighets- och aktiveringspunkter. Markeringarna förblir synliga när en bil passerar; den expanderbara listan under kartan ger deras fullständiga beskrivningar. Kortet säger till när en vald markering saknar verifierad position för sessionen.

<details>
<summary>Se startlinjen och sektorgränserna i Abu Dhabi</summary>

<Figure src="/img/cards/examples/replay-map-sectors.png" width={448} height={720} alt="Abu Dhabi-banan med startlinjen vid PIA och streckade gränser för sektor två och tre." caption="Den här reprisen använder föregående säsongs karta för markeringarna. Meddelandet under banan beskriver den begränsningen." />

</details>

Dessa val tillhör varje Track map-modul. Avmarkera **Show car markers** under
**Module options** för att visa banan utan bilar och lägg till **Driver positions
list** om du fortfarande vill ha bilarnas status i text. Befintliga kort behåller
sitt nuvarande beteende för bilmarkörer och får inga markeringar förrän du väljer ett lager.

| Bana och säsong | Granskade markeringar | Täckningsanmärkning |
| --- | --- | --- |
| Singapore, 2025 | Start/mål, kurvor 1–19, två sektorgränser, fartfälla, tre DRS-detekteringspunkter, tre DRS-aktiveringspunkter | Den fjärde DRS-aktiveringspunkten utelämnas eftersom dess position inte kan placeras tillförlitligt på den förenklade kartan. |
| Silverstone, 2025 | Start/mål, kurvor 1–18, två sektorgränser, fartfälla, två DRS-detekteringspunkter, två DRS-aktiveringspunkter | Alla listade kartpunkter för 2025 ingår. |
| 2026: Australien, Kina, Japan, Miami, Kanada, Monaco, Barcelona-Catalunya, Österrike, Storbritannien, Belgien, Ungern, Nederländerna, Italien, Azerbajdzjan, Singapore, Sepang, Madrid | Start/mål, numrerade kurvor, två sektorgränser, fartfälla och FIA Overtake-/Straight Mode-punkter med mätbara positioner | Dessa 17 banor har granskad bangeometri och FIA-evenemangskartor för 2026. Vissa punkter som bara anges som kurvingång, apex eller kurvutgång utelämnas eftersom den förenklade kartan inte kan placera dem exakt. |
| 2026: USA (Austin), Mexico City, São Paulo, Qatar, Abu Dhabi | Start/mål, numrerade kurvor, två sektorgränser och fartfälla | Förberedda utifrån FIA-evenemangskartor från 2025 och tidigare positionskoordinatreferenser, med ett meddelande om baslinje från föregående säsong. Inga Overtake- eller Straight Mode-punkter härleds från 2025 års DRS-data. |

Sepang använder kartan för Bahrains Grand Prix 2026 i Malaysia och dess Sepang-layout. Madrid använder kartan för Spaniens Grand Prix 2026 och Madring-layouten; den återanvänder inte Barcelona-Catalunyas geometri eller annoteringar. Katalogen för 2025 är fortfarande begränsad till Singapore och Silverstone.

De fem kommande 2026-banorna ovan har en baslinje inför loppet så att deras stabila markeringar finns före den första 2026-sessionen. Baslinjen använder varje banas FIA-evenemangskarta från 2025 för publicerade sektorer och fartfällans avstånd och placerar sedan kurv- och start-/målreferenser på motsvarande bankontur från 2025 års `Position.z`. Vissa koordinatreferenser kommer från äldre leverantörsdata, så kortet identifierar dessa markeringar som en baslinje från föregående säsong. Granska dem mot evenemangets specifika FIA-karta och positionsström för 2026 när dessa finns tillgängliga. Las Vegas lämnas avsiktligt utan annoteringar eftersom tillgänglig kurvnumrering strider mot FIA-kartan från 2025 och ännu inte kan förenas säkert.

Baslinjelistan är avsiktligt begränsad till stabila, uppmätta markeringar. DRS-positionerna från 2025 fastställer inte Overtake- eller Straight Mode-positionerna för 2026, och inga sådana markeringar visas förrän en aktuell FIA-källa ger användbara positioner. FIA:s evenemangskartor räcker inte heller för att exakt placera en depågatereferens på den förenklade mittlinjen, så statiska depåmarkörer förblir otillgängliga. Korrigeringar kan samlas över flera tävlingshelger och levereras tillsammans som en kataloguppdatering i stället för att kräva en version för varje tävling.

Sektor 1 går från start-/mållinjen till den första streckade gränsen. De små etiketterna **S2** och **S3** markerar var dessa sektorer börjar; start-/mållinjen markerar också slutet på sektor 3. Sektorgränserna följer de publicerade platserna; de är inte lika stora tredjedelar av varvet. **SPD** är hastighetsmätpunkten, inte en uppmätt hastighet. **SM1–SM5** identifierar aktiveringsgrupper för Straight Mode. Där båda positionerna finns hänvisar **SM1 N/L** och liknande etiketter till två närliggande streck: ett heldraget streck för aktivering vid normalt grepp (**N**) och ett streckat för aktivering vid lågt grepp (**L**). **SM2 N** har bara ett streck eftersom den publicerade kartan saknar en A2-punkt för lågt grepp. **OT** markerar Overtake-aktivering. Listan under kartan ger varje punkts fullständiga beskrivning. DRS-, Overtake- och Straight Mode-markeringar visar enskilda detekterings- eller aktiveringspunkter, inte hela zoner. Dessa markeringar ändrar inte tidtagnings- eller incidentberäkningar.

FIA:s banritningar innehåller depågator, men den granskade annoteringskatalogen innehåller ingen verifierad depågatereferens på den förenklade kartan. Förarnas depåstatus kan visas i förarlistan; en statisk depåposition behöver en egen koordinatgranskning innan den kan markeras på banan.

Positionerna kontrolleras mot varje banas FIA-karta för 2026 och en säsongsspecifik mittlinjekälla. Sepangs kurvreferenser använder den offentliga Sepang-mittlinjen anpassad till telemetrigeometrin för 2026. Madrids referenser använder mittlinjen från Madrid City Geoportal anpassad till telemetrigeometrin för 2026. Katalogen registrerar dessa källänkar för varje stödd bana. Positionerna för 2025 är fortfarande knutna till de separata Singapore- och Silverstone-källorna ovan. Andra år och layouter förblir omarkerade tills de granskats separat. Bilpositioner och bankonturen kan fortfarande visas när vissa eller alla markeringar är otillgängliga.

## Täckningsbegränsningar {/* #coverage-limits */}

Banmarkeringar finns för Singapore och Silverstone 2025; 17 banor har granskade evenemangskartdata för 2026 och fem till har en tydligt märkt 2025-baslinje. Las Vegas annoteras inte förrän dess motstridiga kurvreferenser kan förenas. Madrings FIA Overtake-detekteringspunkt anges bara som “Entry T22” utan uppmätt avstånd och utelämnas därför. Andra säsonger och layouter saknar granskade markeringar, även om kartkonturen och bilpositionerna finns.

## Fortsätt {/* #continue */}

- [Lägg till Track map-modulen](/features/track-map#add-the-track-map-module)
- [Tolka kartans statusmeddelanden](/features/track-map#status-messages)
