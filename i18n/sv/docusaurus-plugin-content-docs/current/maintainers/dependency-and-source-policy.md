---
id: dependency-and-source-policy
title: Policy för beroenden och datakällor
description: Underhåll underlag för F1 Sensors beroenden, källor, releasearkiv och dokumentation.
---

Denna policy beskriver projektets kontroller av beroenden, externa källor och releaseinnehåll. Den länkar också till underlaget och dokumentationsflödet.

## Runtime- och byggberoenden {/* #runtime-and-build-dependencies */}

F1 Sensor levereras utan Python-runtimeberoenden från tredje part. JavaScript-paketen i kodförrådet används för dokumentation, tester och releaser. De kopieras inte till releasearkivet för Home Assistant.

Ändringar i beroenden och verktyg kör npm audit. Vanliga ändringar, inklusive befordringar mellan grenar, jämför aktuella säkerhetsmeddelanden mot båda exakta låsfilerna och blockerar nytillkommen exponering med hög eller kritisk allvarlighetsgrad. Kontrollen av säkerhetsberedskap inför release, ändringar i säkerhetspolicyn och dagliga kontroller granskar alla aktuella fynd med hög eller kritisk allvarlighetsgrad, även utvecklingsberoenden. Fynd med låg eller måttlig allvarlighetsgrad är fortsatt synliga varningar. Ett otillgängligt eller ogiltigt registersvar innebär en ofullständig bedömning, inte en påhittad sårbarhet eller en felfri rapport.

Varje säkerhetsmeddelande bedöms mot installerad version och beroendesökväg. Ett fynd i ett releaseverktyg betyder inte att Home Assistant-integrationen levererar paketet, men bygg- och releaseverktyg kan ändå vara exponerade. Allvarliga fynd som inte har accepterats förhindrar att en release skapas. Den dagliga övervakningen använder granskade verktyg för att läsa beroendeögonblicksbilder från `dev`, `beta` och `main` utan att installera eller köra den granskade grenen. Startflödet måste finnas på standardgrenen innan schemat kan köras.

Ett fynd kan accepteras tillfälligt endast om det gäller byggmiljön, saknar en rättning uppströms, anger exakt säkerhetsmeddelande och installerad beroendesökväg, förklarar exponeringen och har ett slutdatum. Ett aktivt men utgånget undantag stoppar den fullständiga kontrollen av säkerhetsberedskap. En utgången post för en sårbarhet som inte längre finns blockerar däremot inte annat arbete. Det är tillåtet att ta bort ett rättat beroende eller ett avvecklat undantag. Runtimefynd accepteras aldrig via denna undantagslista. Veckovisa grupperade uppdateringar av npm- och GitHub Actions-versioner riktas mot `dev`. Större versionsuppdateringar hålls separata.

[Dependabots mergeflöde](https://github.com/Nicxe/f1_sensor/blob/dev/.github/workflows/dependabot-automerge.yml) kan slå samman godkända npm-patchar och mindre versionsuppdateringar till `dev` när de obligatoriska kontrollerna passerat. [Behörighetskontrollerna](https://github.com/Nicxe/f1_sensor/blob/dev/.github/scripts/dependabot-automerge.cjs) begränsar paket, ändrade filer, commits och beroendesökvägar. Andra ändringar, inklusive GitHub Actions och releaseverktyg, behöver manuell granskning.

## Externa data och medier {/* #external-data-and-media */}

Externa data- och mediekällor listas i [`quality/data-sources.json`](https://github.com/Nicxe/f1_sensor/blob/dev/quality/data-sources.json). Underhållare måste granska källadressen, villkor eller licens, krav på upphovsangivelse, dataminimering och fortsatt behov före granskningsdatumet och när en källa ändras. Releasens kvalitetsflöde stoppar föråldrade källgranskningar.

## Releasearkiv {/* #release-archive */}

Releasebyggaren paketerar endast filerna på runtimens tillåtelselista, söker igenom arkivet efter vanliga mönster för hemligheter, skapar en SHA-256-kontrollsumma och en SPDX-SBOM samt verifierar deterministiskt resultat. Tester, replayfixturer, underhållsverktyg, lokala instruktioner och dokumentation ingår inte i releasearkivet.

## Dokumentationsändringar {/* #documentation-changes */}

Fristående innehållsrättelser följer bidragsvägen via `content`. Docusaurus-komponenter, CSS, konfiguration, byggverktyg, tester och dokumentation kopplad till ännu ej släppt kod följer `dev`. [Bidragsguiden](https://github.com/Nicxe/f1_sensor/blob/dev/CONTRIBUTING.md) definierar flödet för grenar och granskning.

Kör `npm run test:docs` för produktionsbygge, dokumentationskontroller och webbläsartester. Ta bilder av modulkortet i Home Assistant och granska resultatet visuellt. Följ [dokumentationens stilguide](https://github.com/Nicxe/f1_sensor/blob/dev/doc-style-guide.md) för metadata, sidmallar, bilder och navigation.

Produktverifiering, dokumentationsverifiering och säkerhetsberedskap inför release har separata resultat. Publicering kräver auktoritativa, godkända produkt- och dokumentationsjobb för oföränderliga commits i båda kanalerna. En misslyckad Pages-driftsättning är ett leveransfel, inte en regression i integrationen. Ett säkerhetsfel i releaseverktyg eller ett misslyckat skapande av releaseutkast ogiltigförklarar inte ensamt verifierad dokumentation. Releasepublicering är fortsatt manuell.

Publicering startar vid en push till beta eller main och inväntar betrott produkt- och dokumentationsunderlag för exakt den commiten. Misslyckat, överhoppat eller saknat underlag ger aldrig rätt till publicering. Betadokumentation kräver ingen befordran till main, inte heller vid den första utrullningen av publiceringsflödet. Efter rättad verifiering eller överskriden väntetid kan Documentation publication köras om utan ytterligare kodändring eller releasepublicering.

Behåll publika adresser och viktiga fragmentlänkar när sidor organiseras om. Token Helpers parkopplingsadress och parametrar ingår i integrationens beteende. Även integritetspolicyn behåller en stabil adress.

## Underlag och säkerhetsrapportering {/* #evidence-and-security-reporting */}

[Bronsunderlaget](https://github.com/Nicxe/f1_sensor/blob/dev/quality/bronze-evidence.md) kopplar den interna kvalitetschecklistan till körbara kontroller. Det är ett internt evidensregister, inte ett påstående om officiell certifiering från Home Assistant. Uppdatera underlaget först efter att motsvarande beteende har verifierats.

Använd [säkerhetspolicyn](https://github.com/Nicxe/f1_sensor/blob/dev/SECURITY.md) för versioner som stöds och privat rapportering av sårbarheter. Publicera inte inloggningsuppgifter, parkopplingsdata eller privata diagnostikarkiv i publika ärenden.
