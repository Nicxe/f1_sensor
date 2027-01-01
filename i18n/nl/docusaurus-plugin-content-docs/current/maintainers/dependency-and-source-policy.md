---
id: dependency-and-source-policy
title: "Beleid voor afhankelijkheden en gegevensbronnen"
description: "Onderhoud bewijsmateriaal voor afhankelijkheden, bronnen, release-archief en documentatie voor F1 Sensor."
---

Dit beleid beschrijft de controles die maintainers gebruiken voor afhankelijkheden, externe bronnen en release-inhoud. Het koppelt ook het ondersteunende bewijs en de documentatieworkflow.

## Runtime- en build-afhankelijkheden {/* #runtime-and-build-dependencies */}

F1 Sensor wordt geleverd zonder Python-runtime-afhankelijkheden van derden. JavaScript-pakketten in de repository ondersteunen documentatie, tests en releases; ze worden niet opgenomen in het Home Assistant-releasearchief.

Wijzigingen in afhankelijkheden en tooling draaien npm audit. Gewone wijzigingen, inclusief promoties, vergelijken de huidige advisories met zowel exacte lockfiles als blokkeren nieuw geïntroduceerde hoge of kritieke blootstelling. Security-gereedheid voor releases, wijzigingen in het securitybeleid en dagelijkse controles inspecteren alle huidige hoge en kritieke bevindingen, inclusief ontwikkelingsafhankelijkheden. Lage en middelmatige bevindingen blijven zichtbare waarschuwingen. Een onbereikbaar of ongeldig registreringsantwoord is een onvolledige beoordeling, geen verzonnen kwetsbaarheid of een schoon rapport.

Elke advisory wordt beoordeeld tegen de geïnstalleerde versie en het afhankelijkheidspad. Een bevinding in een releasetool betekent niet dat de Home Assistant-integratie dat pakket daadwerkelijk meelevert, maar build- en releasetools kunnen nog steeds veiligheidsrisico’s hebben. Niet-geaccepteerde ernstige bevindingen verhinderen het aanmaken van een release. De dagelijkse monitor gebruikt gecontroleerde tools om afhankelijkheidsmomentopnamen te lezen van `dev`, `beta` en `main` zonder de gescande branch te installeren of uit te voeren. De launcher moet op de standaardbranch bestaan voordat de planning kan worden uitgevoerd.

Een bevinding kan alleen tijdelijk worden geaccepteerd wanneer deze alleen voor buildgebruik is, geen upstream-oplossing heeft, de exacte advisory en het geïnstalleerde afhankelijkheidspad noemt, de blootstelling uitlegt en een vervaldatum heeft. Een actieve verlopen uitzondering doet volledige security-gereedheid mislukken; een verlopen vermelding voor een kwetsbaarheid die niet meer aanwezig is blokkeert niet-gerelateerd werk niet. Het verwijderen van een gerepareerde afhankelijkheid of verlopen uitzondering is geldig. Runtime-bevindingen worden nooit geaccepteerd via deze allowlist. Wekelijkse gegroepeerde npm- en GitHub Actions-versie-updates richten zich op `dev`. Grote updates blijven apart.

De [workflow voor het samenvoegen van Dependabot-updates](https://github.com/Nicxe/f1_sensor/blob/dev/.github/workflows/dependabot-automerge.yml) kan in aanmerking komende npm patch- en minor-updates samenvoegen in `dev` nadat de vereiste controles zijn geslaagd. De [geschiktheidscontroles](https://github.com/Nicxe/f1_sensor/blob/dev/.github/scripts/dependabot-automerge.cjs) beperken pakketten, gewijzigde bestanden, commits en afhankelijkheidspaden. Andere wijzigingen, waaronder GitHub Actions en release-tooling, vereisen handmatige beoordeling.

## Externe gegevens en media {/* #external-data-and-media */}

Bronnen voor externe gegevens en media worden vermeld in [`quality/data-sources.json`](https://github.com/Nicxe/f1_sensor/blob/dev/quality/data-sources.json). Maintainers moeten vóór de beoordelingsdatum en telkens wanneer een bron wijzigt de bron-URL, voorwaarden of licentie, attributievereisten, dataminimalisatie en voortdurende noodzaak beoordelen. De releasekwaliteitsworkflow laat verouderde bronbeoordelingen mislukken.

## Releasearchief {/* #release-archive */}

De releasebouwer pakt alleen de runtime-allowlist in, scant het archief op veelvoorkomende geheime patronen, maakt een SHA-256-controlesom en SPDX-SBOM aan, en verifieert deterministische uitvoer. Tests, replay-fixtures, onderhoudshulpprogramma’s, lokale instructies en documentatie zijn uitgesloten van het releasearchief.


## Wijzigingen in documentatie {/* #documentation-changes */}

Losse inhoudscorrecties volgen het `content` bijdragepad. Docusaurus-componenten, CSS, configuratie, build-tooling, tests en documentatie die aan niet-uitgebrachte code zijn gekoppeld volgen `dev`. De [bijdragegids](https://github.com/Nicxe/f1_sensor/blob/dev/CONTRIBUTING.md) definieert de branch- en reviewworkflow.

Voer `npm run test:docs` uit voor de productiebuild, documentatiecontroles en browsertests. Leg modulaire kaartafbeeldingen vast in Home Assistant en inspecteer de resultaten visueel. Volg de [documentatiestijlgids](https://github.com/Nicxe/f1_sensor/blob/dev/doc-style-guide.md) voor metadata, paginasjablonen, afbeeldingen en navigatie.

Productverificatie, documentatieverificatie en security-gereedheid voor releases hebben afzonderlijke resultaten. Publicatie vereist gezaghebbende geslaagde product- en documentatiejobs voor onveranderlijke commits in beide kanalen. Een mislukte Pages-implementatie is een leveringsfout, geen integratieregressie. Een beveiligings- of conceptaanmaakfout van de releasetool alleen maakt geverifieerde documentatie niet ongeldig. Releasepublicatie blijft handmatig.

Publicatie start bij een push naar beta of main en wacht op het vertrouwde product- en documentatiebewijs van de exacte commit. Mislukt, overgeslagen of ontbrekend bewijs autoriseert publicatie nooit. Betadocumentatie hoeft niet te worden gepromoveerd naar main, inclusief de eerste uitrol van de publicatieworkflow. Na het herstellen van verificatie of een wachttime-out, voer Documentatiepublicatie opnieuw uit zonder een andere codewijziging of releasepublicatie.

Houd openbare routes en belangrijke fragmentlinks werkend wanneer pagina’s worden herschikt. De Token Helper-koppelings-URL en de parameters ervan maken deel uit van het gedrag van de integratie; het privacybeleid behoudt ook een stabiele URL.

## Bewijs en securitymelding {/* #evidence-and-security-reporting */}

[Bronzen bewijs](https://github.com/Nicxe/f1_sensor/blob/dev/quality/bronze-evidence.md) koppelt de interne kwaliteitschecklist aan uitvoerbare controles. Het is een intern bewijsregister, geen bewering van officiële Home Assistant-certificering. Werk bewijs alleen bij nadat het bijbehorende gedrag is geverifieerd.

Gebruik het [securitybeleid](https://github.com/Nicxe/f1_sensor/blob/dev/SECURITY.md) voor ondersteunde versies en privékwetsbaarheidsmelding. Publiceer geen inloggegevens, koppelingsgegevens of privé-diagnostische archieven in openbare issues.
