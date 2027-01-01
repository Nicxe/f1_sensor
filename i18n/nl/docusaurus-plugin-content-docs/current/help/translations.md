---
id: translations
title: "F1 Sensor vertalen"
description: "Vertaal F1 Sensor in Weblate of financier een AI-ondersteunde eerste versie, zodat je je kunt richten op het controleren en verfijnen van de taal."
---

De vertalingen van F1 Sensor worden onderhouden in Hosted Weblate. Je kunt rechtstreeks in je browser vertalen, een bestaande taal verbeteren, of een AI-ondersteunde eerste versie financieren en je tijd besteden aan review en verfijning.

## Kies hoe je kunt helpen {/* #choose-how-to-help */}

Je hoeft F1 Sensor niet te sponsoren om een vertaling bij te dragen. Kies het pad dat bij je past:

- **Vertaal in Weblate** wanneer je de tekst zelf wilt schrijven of controleren.
- **Gebruik de AI-ondersteunde start** wanneer een taal een eerste versie nodig heeft of veel onvertaalde strings heeft en je je liever wilt richten op natuurlijke formuleringen en terminologie.

Beide paden gebruiken dezelfde community-vertalingsworkflow. Engels blijft de brontaal en onvolledige vertalingen vallen terug op het Engels totdat er vertaalde tekst beschikbaar is.

## Vertaal in Weblate {/* #translate-in-weblate */}

1. Open het [F1 Sensor-project in Hosted Weblate](https://hosted.weblate.org/engage/f1-sensor/).
2. Kies de taal die je wilt vertalen of controleren.
3. Selecteer een component en open de onvertaalde of voorgestelde strings.
4. Vertaal de betekenis van de Engelse brontekst in plaats van de woordvolgorde over te nemen.
5. Sla je werk op in Weblate en ga door met de volgende string.

Als je taal of regionale variant niet wordt vermeld, [start een GitHub Discussion](https://github.com/Nicxe/f1_sensor/discussions/new?category=general). Vermeld de taalnaam en locale-code als je die weet, zoals `pt-BR` voor Portugees (Brazilië).

:::tip
Je kunt ook een taal verbeteren die al beschikbaar is. Correcties op terminologie, toon en regionale formuleringen zijn net zo nuttig als het vertalen van een nieuwe string.
:::

## Krijg een AI-ondersteunde eerste versie {/* #get-an-ai-assisted-first-pass */}

Het optionele AI-ondersteunde pad laat een externe vertaaldienst het zware werk in het begin doen. Het kan een eerste versie maken voor een nieuwe taal of een aanzienlijk gat in een bestaande taal opvullen. Een moedertaalspreker kan daarna tijd besteden aan de onderdelen waar beoordeling belangrijk is: natuurlijke formuleringen, Formule 1-terminologie, Home Assistant-formulering en regionaal gebruik.

De eenmalige sponsoring helpt de kosten van de externe vertaal-API te dekken. Dit maakt de AI-uitvoer niet definitief en neemt de noodzaak van communityreview niet weg.

### Vraag een AI-ondersteunde vertaling aan {/* #request-an-ai-assisted-translation */}

1. Open de [F1 Sensor GitHub Sponsors-pagina](https://github.com/sponsors/Nicxe).
2. Kies **Eenmalig** en selecteer **Een taal voor F1 Sensor toevoegen of voltooien**.
3. Voltooi de sponsoring.
4. Volg de link in het welkomstbericht om een GitHub Discussion te starten.
5. Geef aan welke taal of regionale variant je toegevoegd, voltooid of verbeterd wilt hebben. Vermeld de locale-code als je die weet.
6. Wacht op bevestiging van de huidige Weblate-status en de reikwijdte van de vertaling.

De maintainer beoordeelt eerst de Engelse bron en eventuele bestaande vertaling. De door AI gegenereerde tekst komt daarna als uitgangspunt in de normale vertaalworkflow terecht, waar deze in Weblate kan worden beoordeeld en gecorrigeerd voordat hij gebruikers bereikt.

:::info
De sponsoring dekt één eerste AI-ondersteunde pass voor de afgesproken taalomvang. Dit garandeert geen perfecte formulering of doorlopende automatische vertaling wanneer nieuwe Engelse tekst wordt toegevoegd.
:::

## Controleer een AI-ondersteunde vertaling {/* #review-an-ai-assisted-translation */}

AI is nuttig voor dekking, maar kan context missen. Wanneer je het werk controleert:

1. Controleer of de vertaling natuurlijk klinkt voor een moedertaalspreker.
2. Houd de terminologie van Formule 1 en Home Assistant consistent.
3. Controleer of korte labels nog steeds logisch zijn in kaarten en Home Assistant-bedieningen.
4. Behoud placeholders, cijfers en opmaak uit de Engelse bron.
5. Corrigeer regionale formuleringen wanneer de taal meerdere gangbare varianten heeft.

Als een zin dubbelzinnig is, gebruik dan de discussietools van Weblate of [start een GitHub Discussion](https://github.com/Nicxe/f1_sensor/discussions/new?category=general) voordat je gaat raden.

## Wanneer vertalingen beschikbaar komen {/* #when-translations-become-available */}

Weblate stuurt vertaalupdates via dezelfde review- en validatieketen als andere wijzigingen aan F1 Sensor. Goedgekeurde vertalingen worden opgenomen in een latere F1 Sensor-release; het opslaan van een string in Weblate werkt een geïnstalleerde integratie niet onmiddellijk bij.

Ontbrekende tekst blijft de Engelse bron gebruiken, zodat een onvolledige taal geleidelijk kan worden verbeterd zonder de rest van de integratie te blokkeren.
