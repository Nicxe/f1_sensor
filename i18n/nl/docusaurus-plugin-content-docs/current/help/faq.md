---
id: faq
title: "Veelgestelde vragen"
description: "Korte antwoorden over installatie, live gegevens, de F1 Sensor-kaart, replay en optionele F1TV-toegang."
---

Vind hier een kort antwoord, of gebruik [probleemoplossing op basis van symptomen](/help/overview) voor controles in volgorde.

## Algemene vragen {/* #general-questions */}

### Welke releasekanaal moet ik gebruiken? {/* #which-release-channel-should-i-use */}

Gebruik stable voor dagelijks gebruik. Beta is voor het testen van de volgende release; dev is voor ontwikkeling of een specifieke test onder leiding van een maintainer. Zie [updates en releasekanalen](/getting-started/release-channels).

### Heb ik een API-sleutel of een apart weeraccount nodig? {/* #do-i-need-an-api-key-or-a-separate-weather-account */}

Voor normale installatie of openbare live timing is geen API-sleutel vereist. Replay Mode vereist geaccepteerde Formula 1-accounttoegang. Voor de geteste archieven werkte een gratis account. Extra geauthenticeerde live functies zijn afhankelijk van accountrechten en sessiebeschikbaarheid. Begin met [installatie](/getting-started/installation).

### Kan ik de gegevens op een ESPHome-display tonen? {/* #can-i-show-the-data-on-an-esphome-display */}

Ja, via Home Assistant. F1 Sensor draait in Home Assistant; een ESPHome-apparaat kan de entiteitsstatussen via zijn Home Assistant-verbinding gebruiken. Het [e-ink-voorbeeld](/example/e-ink) is een apart displayproject.

### Waar zijn de tijden voor vrije training en kwalificatie? {/* #where-are-practice-and-qualifying-times */}

Gebruik de module **Schedule** in de [F1 Sensor-kaart](/cards/cards-overview) voor weekend- of seizoensstarts. Voeg **Timing** toe om een actieve vrije training of kwalificatiesessie te volgen. Dezelfde planningsgegevens zijn ook beschikbaar via de [Next race-entiteit](/entities/next-race).

## Vragen over live gegevens {/* #live-data-questions */}

### Heb ik F1TV Auth of een F1 TV Pro-abonnement nodig? {/* #do-i-need-f1tv-auth-or-an-f1-tv-pro-subscription */}

Openbare live timing ondersteunt sessiestatus, baanvlaggen, Race Control, weer, coureurstijden, banden en bevestigde incidentmeldingen zonder F1TV Auth. Replay Mode heeft geaccepteerde accounttoegang nodig. [Historisch archief](/features/historical-results) gebruikt gepubliceerde resultaten zonder koppeling. Dit verleent geen toegang tot extra live feeds of F1 TV-video-opnames. Lees de [richtlijnen voor account en toegang](/features/f1tv-auth) voordat je koppelt.

### Waarom werkt Track Map wel in replay, maar niet live? {/* #why-does-track-map-work-in-replay-but-not-live */}

Replay kan gearchiveerde gegevens over de auto-positie bevatten. Live posities vereisen optionele F1TV-toegang en bruikbare gegevens van de huidige sessie. Als replay werkt, bewijst dat niet dat live positie-toegang beschikbaar is. Zie [Track Map](/features/track-map).

### Waarom zijn Pit Stops, Team Radio of Championship Prediction niet beschikbaar? {/* #why-are-pit-stops-team-radio-or-championship-prediction-unavailable */}

Ze zijn afhankelijk van extra gegevens die voor de sessie zijn gepubliceerd. Tijdens live timing kunnen ze F1TV Auth vereisen; tijdens replay moet het archief de gegevens bevatten. Een geaccepteerd token alleen garandeert niet alle feeds. Zie de [beschikbaarheidsmatrix](/features/f1tv-auth#availability-matrix).

### Waarom heeft Pit Stops een telling maar geen stoptijden? {/* #why-does-pit-stops-have-a-count-but-no-stop-times */}

Gerapporteerde pit-aantallen en getimede stoprecords komen uit afzonderlijke gegevens. Een positief aantal met een lege `stops` lijst is geldig wanneer timing pitbezoeken meldt maar bruikbare detailrecords nog niet zijn aangekomen. Aantallen kunnen een bezoek omvatten dat eindigt in uitval; ze stellen geen stilstandtijd, pitlane-duur of een stopronde vast.

Bandenstints in Strategyanalyse zijn ook apart van stoptiming. Een geldig token of een werkende replay bewijst niet dat alle live pitdetails beschikbaar zijn. Zie [Pit Stops](/entities/pit-stops) voor nullable velden, betekenis van aantallen en het verschil tussen stilstandtijd, pitlanetijd en geschat verlies.

De [Pit stops-module](/cards/pit-stops) van de kaart toont gerapporteerde aantallen afzonderlijk wanneer een coureur geen detailrecords heeft. Een live pitlaneduur kan een gedeeltelijke detailrij toevoegen, maar kan de ontbrekende stilstandtijd of gebeurtenistijdstempel niet invullen.

### Waarom stoppen live sensoren tussen sessies? {/* #why-do-live-sensors-stop-between-sessions */}

Tussen geplande sessies tonen live waarnemingen `unknown` totdat nieuwe gegevens binnenkomen. Dit is normaal in Integration Health. Als een live bron tijdens een sessie uitvalt, tonen getroffen entiteiten `unavailable`. De [gids voor live entiteiten](/entities/live-data#availability-model) legt uit hoe je deze statussen in automatiseringen gebruikt.

### Hoe zorg ik dat updates overeenkomen met de tv? {/* #how-do-i-match-updates-to-the-tv */}

Stel `number.f1_live_delay` handmatig in of meet de vertraging met begeleide kalibratie. [Live Delay](/features/live-delay) legt beide uit. Voor opgenomen sessies gebruik je in plaats daarvan [Replay Mode](/features/replay-mode) en de afspeelbediening ervan.

### Kan ik een sessie later bekijken zonder eerst de resultaten te zien? {/* #can-i-watch-a-session-later-without-seeing-results-first */}

Schakel vóór de sessie [No Spoiler Mode](/features/no-spoiler-mode) in. Laad later het sessie-archief met [Replay Mode](/features/replay-mode). No Spoiler Mode is geen opnameservice, en de archiefdekking varieert.

### Replay Mode of Developer mode? {/* #replay-mode-or-developer-mode */}

Gebruik Replay Mode om voltooide sessies te bekijken. [De ontwikkelaarsmodus](/help/developer-mode) gebruikt een lokale timingdump voor testen; het is een andere workflow met andere bediening.

### Hoe vind ik Race Control, vlaggen of de huidige sessie? {/* #how-do-i-find-race-control-flags-or-the-current-session */}

Gebruik [Race Control](/entities/race-control) voor berichten, [Track Status](/entities/track-status) voor vlaggen, en [Current Session](/entities/current-session) voor de sessienaam. [Session Status](/entities/session-status) meldt de fase, zoals `live` of `suspended`. Een livefase alleen identificeert geen race in plaats van een oefensessie.

### Kan ik de rondeteller en het totaal aantal ronden weergeven? {/* #can-i-display-the-lap-counter-and-total-laps */}

Gebruik `sensor.f1_race_lap_count` en het bijbehorende `total_laps` attribuut wanneer beschikbaar. De referentie [Race Lap](/entities/race-lap) legt de status uit. Ontbrekende totalen kunnen betekenen dat de bron ze nog niet heeft aangeleverd.

### Kan ik minisector-tijden tonen? {/* #can-i-show-minisector-times */}

Nee. De live timingbron levert een status voor elke minisector, maar geen tijd voor
elk ervan. Voeg in de modulaire F1 Sensor-kaart **S1/S2/S3 minisectors** toe voor alleen status
blokken, of **S1/S2/S3 with minisectors** om die blokken onder de
bestaande volledige sectietijd te plaatsen. Paars met een ruit betekent de beste overall tijd, groen met een
cirkel betekent persoonlijke beste tijd, en geel met een vierkant betekent opgenomen. Geel bewijst
niet dat de minisector langzamer was dan de voorafgaande ronde.

Minisectors zijn kaartgegevens in plaats van Home Assistant-sensoren omdat ze
snel worden bijgewerkt voor veel coureurs en alleen nuttig zijn in de context van de huidige sessie. Als een
sessie of archief geen segmentgegevens heeft, toont de kaart de geconfigureerde onbeschikbare
status en houdt gewone sector timing gescheiden. Zie [de handleiding voor de modulaire kaart](/cards/modular#show-minisectors).

## Problemen oplossen {/* #troubleshooting */}

### Heb ik voor elk kaartonderdeel een sensor nodig? {/* #do-i-need-a-sensor-for-every-card-module */}

Nee. Op huidige backends krijgt de modulaire kaart [automatisch gegevens](/features/card-data-and-sensors) voor zijn modules. Houd sensor-entiteiten aan voor automatiseringen, sjablonen, standaardkaarten en oudere F1-kaarten. Live timing, accountrechten en sessiebeschikbaarheid blijven van kracht. Handmatige Team Radio-transcriptie [vereist ook de bijbehorende sensor-entiteit](/features/team-radio-transcription).

### Moet ik de kaarten apart installeren? {/* #do-i-install-the-cards-separately */}

De modulaire F1 Sensor-kaart wordt meegeleverd met de integratie. Start Home Assistant opnieuw op na installatie en ververs je browser, en volg dan [Je eerste dashboard](/getting-started/first-dashboard). De uitgefaseerde kaarten voor één doel zijn afzonderlijk beschikbaar in het [gearchiveerde project](https://github.com/Nicxe/f1-sensor-live-data-card).

### Waarom zie ik na het bijwerken nog steeds een oude kaart? {/* #why-do-i-still-see-an-old-card-after-updating */}

De browser heeft mogelijk een oudere bron in de cache, of er staat nog steeds een losse bron geconfigureerd. Volg de [controles voor de installatie en het laden van de kaart](/cards/installation). Als het dashboard nog steeds een verouderd kaarttype gebruikt, volg dan [de migratiehandleiding voor de kaart](/cards/modular-migration).

### Waarom wijkt mijn entiteitsnaam af van de documentatie? {/* #why-does-my-entity-name-differ-from-the-documentation */}

Weergavenamen kunnen worden vertaald; oudere of aangepaste installaties kunnen ook andere entiteits-ID's hebben. Selecteer de daadwerkelijke entiteit in de visuele editor. Voorbeelden gebruiken standaard-ID's; ze zijn geen instructie om die van jou te hernoemen.

### Waarom ontbreken nieuw toegevoegde sensoren? {/* #why-are-newly-added-sensors-missing */}

Open **F1 Sensor → Reconfigure**, schakel live gegevens in indien nodig, en selecteer de functie. Sommige functies, waaronder Favorite Driver, zijn opt-in. Gebruik de [configuratiehandleiding](/getting-started/add-integration).

## Kun je het antwoord dat je zoekt niet vinden? {/* #cant-find-the-answer-youre-looking-for */}

Begin met [de gids voor probleemoplossing](/help/overview), verzamel daarna [logbestanden](/help/debug-logging) en [vraag om hulp](/help/contact).
