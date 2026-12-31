---
id: beta-tester
title: Testa en betarelease
description: Testa en förhandsversion i en separat Home Assistant-installation och rapportera användbara resultat.
---

Prova en kommande ändring, återskapa ett rapporterat problem eller kontrollera en rättning i en separat Home Assistant-installation.

:::danger[Viktiga rekommendationer]
Betaversioner garanteras inte vara stabila.
Installera inte betaversioner i din Home Assistant-instans i produktion.
Använd en separat testmiljö, utvecklingsinstans eller sekundär Home Assistant-installation där omstarter och tillfälliga problem är acceptabla.
:::

Skillnaden mellan stable, beta och dev beskrivs under [Releasekanaler](/getting-started/release-channels).

## Vad det innebär att vara betatestare {/* #what-it-means-to-be-a-beta-tester */}

Som betatestare hjälper du till genom att:

1. Testa nya funktioner innan de släpps officiellt.
2. Hitta fel, regressioner eller oväntat beteende.
3. Ge återkoppling och förbättringsförslag.
4. Skapa tydliga och välbeskrivna GitHub-ärenden.
5. Följa upp rapporterade problem och testa rättningar igen vid behov.

Du behöver inte vara utvecklare, men det hjälper om du har grundläggande kunskap om Home Assistant, kan läsa loggar och beskriva problem med tillräckligt sammanhang för att de ska kunna återskapas.

## Installera en betaversion {/* #install-a-beta-version */}

Följ [installationsstegen för beta](/getting-started/release-channels#beta-channel), starta om Home Assistant och kontrollera sedan installerad version. Läs versionsnyheterna för att välja vad du ska testa och aktivera felsökningsloggning innan du återskapar ett problem.

## Beta jämfört med dev {/* #beta-vs-dev */}

Beta är den vanliga testkanalen för förhandsversioner. Dev innehåller aktivt opublicerat arbete och bör bara användas för utveckling eller ett specifikt test som leds av underhållaren. Läs [releasekanaler](/getting-started/release-channels) för hela skillnaden och [gå tillbaka till stable](/getting-started/release-channels#switch-back-to-stable) för en tillförlitlig återgång.

## Vad du ska testa {/* #what-to-test */}

När du validerar en betarelease fokuserar du på de ändrade områdena i versionsnyheterna och beteenden som påverkar verkliga dashboards, automationer och uppdateringsflöden:

1. Installation och uppdatering av betareleaser via Marketplace eller HACS samt återställning av säkerhetskopia vid återgång till stable.
2. Publik livetiming utan F1TV Auth.
3. Valfri F1TV Auth-konfiguration och förnyelse via Token Helper.
4. Track Maps beteende under livesessioner och Replay Mode.
5. Formuleringar, säkerhetsgrad och aviseringstid för Incident Detection.
6. Replay Mode-reglage, inklusive sökreglaget och 30-sekundersknapparna.
7. Det medföljande F1 Sensor-kortet efter omstart och omladdning av webbläsaren.

## Aktivera felsökningsloggning {/* #enable-debug-logging */}

Felsökningsloggar behövs ofta när du rapporterar betaproblem.
Följ [Felsökningsloggning och loggar](/help/debug-logging) innan du återskapar problemet.

## Testa med Developer mode {/* #developer-mode-testing */}

Developer mode låter underhållare köra integrationen med en lokal inspelning av livetimingdata. Det är användbart för upprepningsbara tester utan att vänta på en aktiv Formel 1-session.

:::warning[Endast utvecklingsversioner]
Developer mode ingår inte i den vanliga betatestningen. Konfigurationsfälten är dolda om inte den installerade versionen aktiverar utvecklargränssnittet.

Använd vanligt [Replay Mode](/features/replay-mode) när du vill titta på en avslutad session. Använd [Developer Mode med replaydumpar](/help/developer-mode) bara när du utvecklar F1 Sensor eller när underhållaren ber dig testa en viss dump.
:::

Guiden för Developer mode förklarar när läget ska användas, varför det är användbart för regressionstester, hur timing i lokala dumpar fungerar och hur integrationen återställs till Live mode.

## Rapportera problem och återkoppling {/* #report-issues-and-feedback */}

Tydliga felrapporter är viktiga för att förbättra integrationen.
Använd GitHub Issues för buggar, fel och funktioner som inte fungerar:

```text
https://github.com/Nicxe/f1_sensor/issues
```

Använd GitHub Discussions för frågor, idéer och allmän återkoppling:

```text
https://github.com/Nicxe/f1_sensor/discussions/190
```

:::info
Rätt kanal hjälper till att hålla utvecklingen fokuserad och lättare att följa.
:::

## Skriv ett användbart ärende {/* #write-a-useful-issue */}

Ange exakta versioner av F1 Sensor och Home Assistant, releasekanal, publik/autentiserad live eller replay/utvecklarläge, steg för att återskapa samt förväntat och faktiskt beteende. Lägg till tokenstatus, livetimingdiagnostik och Track Map-status när det är relevant. Den [fullständiga checklistan för loggar och rapporter](/help/debug-logging#what-to-include-in-an-issue) listar fälten och kraven på att dölja känslig information.

Skärmbilder, skärminspelningar eller dashboardexempel hjälper när de visar sensortillstånd, timing eller ett visuellt problem. Följ upp när underhållaren ber dig testa en rättning igen eller lämna fler detaljer.

## Testa incidentdetektering {/* #test-incident-detection */}

Använd neutrala formuleringar och notera varningsfas, säkerhetsgrad, förare, session och tidssammanhang. Följ den [fullständiga checklistan för betaincidenter](/help/debug-logging#beta-incident-checks) när du samlar loggar; den omfattar depå- och Track Map-kontext samt incidenthändelsens data.
