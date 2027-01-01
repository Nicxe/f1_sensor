---
id: beta-tester
title: "Test een bètaversie"
description: "Test een pre-release in een aparte Home Assistant-opstelling en rapporteer nuttige resultaten."
---

Probeer een aankomende wijziging uit, reproduceer een gemeld probleem of controleer een fix in een aparte Home Assistant-installatie.

:::danger[Belangrijke aanbevelingen]
Bètaversies zijn niet gegarandeerd stabiel.
Installeer bètaversies niet in je productie-Home Assistant-instantie.
Gebruik een aparte testomgeving, ontwikkelinstantie of secundaire Home Assistant-opstelling waar herstarts en tijdelijke problemen acceptabel zijn.
:::

Voor het verschil tussen stabiele, bèta- en ontwikkelbuilds, zie [Releasekanalen](/getting-started/release-channels).

## Wat het betekent om bètatester te zijn {/* #what-it-means-to-be-a-beta-tester */}

Als bètatester help je door:

1. Nieuwe functies testen voordat ze officieel worden uitgebracht.
2. Fouten, regressies of onverwacht gedrag identificeren.
3. Feedback en suggesties voor verbetering geven.
4. Duidelijke en goed beschreven GitHub-issues aanmaken.
5. Op gemelde problemen reageren en fixes opnieuw testen wanneer dat nodig is.

Je hoeft geen ontwikkelaar te zijn, maar het helpt als je basiskennis van Home Assistant hebt, logs kunt lezen en problemen met genoeg context kunt beschrijven om ze te reproduceren.

## Een bètaversie installeren {/* #install-a-beta-version */}

Volg de [stappen voor bètainstallatie](/getting-started/release-channels#beta-channel), start Home Assistant opnieuw op en controleer vervolgens de geïnstalleerde versie. Lees de release-opmerkingen om te kiezen wat je wilt testen en schakel debuglogging in voordat je een probleem reproduceert.

## Bèta vs. ontwikkel {/* #beta-vs-dev */}

Bèta is het normale testkanaal voor pre-releases. Dev bevat actieve, nog niet uitgebrachte werkzaamheden en moet alleen worden gebruikt voor ontwikkeling of een specifieke test onder leiding van een maintainer. Volg [releasekanalen](/getting-started/release-channels) voor het volledige onderscheid en [terugschakelen naar stabiel](/getting-started/release-channels#switch-back-to-stable) voor een betrouwbare terugvaloptie.

## Wat te testen {/* #what-to-test */}

Wanneer je een bètarelease valideert, richt je je op de gewijzigde onderdelen die in de release-opmerkingen staan en op het gedrag dat echte dashboards, automatiseringen en updateflows beïnvloedt:

1. Bètareleases installeren en bijwerken via Marketplace of HACS, en een back-up terugzetten bij terugkeer naar stabiel.
2. Openbare live timing zonder F1TV Auth.
3. Optionele F1TV Auth-instelling en verlenging via de Token Helper.
4. Gedrag van Track Map in live sessies en Replay Mode.
5. Bewoording, betrouwbaarheid en meldingstijd van Incident Detection.
6. Bedieningen van Replay Mode, inclusief de zoekbalk en knoppen voor 30 seconden.
7. De meegeleverde F1 Sensor-kaart na herstart en browserherladen.

## Debuglogging inschakelen {/* #enable-debug-logging */}

Debuglogs zijn vaak vereist wanneer je beta-problemen meldt.
Volg [Foutopsporing en logboeken](/help/debug-logging) voordat je het probleem opnieuw probeert te reproduceren.

## Testen in ontwikkelaarsmodus {/* #developer-mode-testing */}

Met de ontwikkelaarsmodus kunnen beheerders de integratie uitvoeren met een lokale opname van live timinggegevens. Dit is handig voor herhaalbaar testen zonder te wachten op een actieve Formule 1-sessie.

:::warning[Alleen ontwikkelbuilds]
De ontwikkelaarsmodus maakt geen deel uit van het normale beta-testproces. De configuratievelden zijn verborgen, tenzij de geïnstalleerde build de ontwikkelaarsinterface inschakelt.

Gebruik de normale [Replay Mode](/features/replay-mode) wanneer je een voltooide sessie wilt bekijken. Gebruik [Ontwikkelaarsmodus met replaybestanden](/help/developer-mode) alleen wanneer je F1 Sensor ontwikkelt of wanneer de beheerder je vraagt een specifieke dump te testen.
:::

De handleiding voor de ontwikkelaarsmodus legt uit wanneer je deze modus gebruikt, waarom hij nuttig is voor regressietests, hoe de timing van lokale dumps werkt en hoe je de integratie terugzet naar Live-modus.

## Problemen en feedback melden {/* #report-issues-and-feedback */}

Duidelijke foutmeldingen zijn essentieel om de integratie te verbeteren.
Gebruik GitHub Issues voor bugs, fouten en niet-werkende functionaliteit:

```text
https://github.com/Nicxe/f1_sensor/issues
```

Gebruik GitHub Discussions voor vragen, ideeën en algemene feedback:

```text
https://github.com/Nicxe/f1_sensor/discussions/190
```

:::info
Het gebruik van het juiste kanaal helpt om de ontwikkeling gericht te houden en makkelijker te volgen.
:::

## Schrijf een nuttig issue {/* #write-a-useful-issue */}

Vermeld de exacte versies van F1 Sensor en Home Assistant, het releasekanaal, publieke/geauthenticeerde live- of replay-/ontwikkelaarsmodus, stappen om het probleem te reproduceren, verwacht gedrag en daadwerkelijk gedrag. Voeg, indien relevant, de status van tokengezondheid, live timing-diagnostiek en Track Map toe. De [volledige checklist voor logboeken en rapportage](/help/debug-logging#what-to-include-in-an-issue) bevat de velden en vereisten voor het redacten.

Screenshots, schermopnames of dashboardvoorbeelden zijn nuttig wanneer ze sensorstatussen, timing of een visueel probleem tonen. Volg op wanneer de beheerder je vraagt een oplossing opnieuw te testen of meer details te geven.

## Incident Detection testen {/* #test-incident-detection */}

Gebruik neutrale bewoordingen en noteer de alarmeringsfase, betrouwbaarheid, coureur, sessie en timingcontext. Volg de [volledige checklist voor incidenten in de bètaversie](/help/debug-logging#beta-incident-checks) bij het verzamelen van logs; deze bevat context van pitlane en Track Map en de payload van het incidentgebeurtenis.
