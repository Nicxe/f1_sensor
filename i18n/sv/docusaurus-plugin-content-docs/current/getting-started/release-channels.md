---
id: release-channels
title: Uppdateringar och releasekanaler
description: Välj stable eller beta, uppdatera en befintlig installation och förstå vilka funktioner dokumentationen beskriver.
---

Välj **stable** för daglig användning. Kontrollera versionen i Home Assistant innan du följer instruktioner för en beta- eller utvecklingsversion.

## Uppdatera en befintlig installation {/* #upgrading-an-existing-setup */}

1. Kontrollera din installerade version och [läs versionsnyheterna](https://github.com/Nicxe/f1_sensor/releases). Säkerhetskopiera installationen. Om du har fristående kort bör du [planera hur de ska ersättas](/cards/modular-migration#before-upgrading) före uppdateringen.
2. I Home Assistant 2026.11 eller senare öppnar du **Inställningar → Uppdateringar** och installerar F1 Sensor-uppdateringen. I en äldre version som stöds uppdaterar du F1 Sensor i HACS. Vid manuell installation använder du [releasepaketet](/getting-started/installation#step-1---install-the-integration).
3. Starta om Home Assistant och ladda om dashboarden. Öppna ett kort och kontrollera dina vanliga entiteter. Behåll dina befintliga entitets-ID:n.
4. [Uppdatera importerade blueprints separat](/blueprints/track-status-light#import-the-blueprint) om deras källa har ändrats.

## Översikt över kanalerna {/* #channel-overview */}

| Kanal | Passar bäst för | Vad du kan förvänta dig |
| --- | --- | --- |
| Stable | Vanliga Home Assistant-installationer | Testade releaser som har flyttats från beta |
| Beta | Testsystem och användare som hjälper till att validera nästa release | Förhandsversioner som bör ligga nära stable men fortfarande kan innehålla fel |
| Dev | Underhållare och utvecklingstester | Alla nya opublicerade ändringar från den aktiva utvecklingsgrenen |

:::warning
Använd inte beta- eller dev-versioner som din enda Home Assistant-installation i produktion. Använd en separat testinstans när du validerar nytt beteende.
:::

## Stable-kanalen {/* #stable-channel */}

Stabila releaser publiceras från grenen `main`.
Detta är den rekommenderade kanalen för daglig användning, dashboards, automationer och hushållsrutiner som behöver förutsägbart beteende.

Installera stabila releaser via [Marketplace eller HACS](/getting-started/installation) eller från det senaste paketet som inte är en förhandsversion på GitHubs releasesida.

## Beta-kanalen {/* #beta-channel */}

Betareleaser publiceras från grenen `beta` efter att ändringar har flyttats från `dev`.
Använd beta när du vill validera nästa release innan den blir stabil.

Betaversioner kan innehålla nya funktioner, ändrat beteende och rättningar som behöver testas i verklig Home Assistant-användning. Läs versionsnyheterna före uppdatering och var beredd att samla loggar eller gå tillbaka till stable om något påverkar din installation.

Läs [betadokumentationen](https://nicxe.github.io/f1_sensor/beta/) när du använder denna kanal. Den följer grenen `beta` och kan beskriva funktioner som inte finns i den aktuella stabila releasen. Bannern och navigationen markerar att det är betadokumentation och länkar tillbaka till den stabila dokumentationen.

Så får du betauppdateringar i Home Assistant 2026.11 eller senare:

1. Öppna **Inställningar → Enheter och tjänster → Marketplace** och hitta Marketplace-enheten **F1 Sensor**.
2. Aktivera entiteten **Pre-release** om den är inaktiverad och slå sedan på reglaget **Pre-release**.
3. Installera den tillgängliga uppdateringen under **Inställningar → Uppdateringar** och starta sedan om Home Assistant.

För att välja en specifik tillgänglig beta öppnar du **Inställningar → Marketplace → F1 Sensor**, väljer trepunktsmenyn och sedan **Installera en annan version**. Välj betaversionen och starta om Home Assistant efter installationen. Se [Home Assistants Marketplace-guide](https://www.home-assistant.io/integrations/marketplace/) för detaljer.

I Home Assistant-versioner som stöds före 2026.11 använder du HACS: öppna **F1 Sensor**, välj **Redownload** i trepunktsmenyn, välj önskad betaversion och starta om Home Assistant.

Vägledning för testning finns under [Betatestning](/help/beta-tester).

### Releasekandidater {/* #release-candidates */}

En releasekandidat, till exempel `6.1.0-rc.1`, är beta-kanalens sista testfas. De planerade funktionerna är färdiga och testningen fokuserar på att hitta problem som skulle hindra en stabil release.

Releasekandidater publiceras från samma `beta`-gren och installeras med samma steg i Marketplace eller HACS som numrerade betaversioner. De är fortfarande förhandsversioner avsedda för testning. Läs betadokumentationen när du använder en RC.

Varje RC innehåller en fullständig lista över ändringar sedan föregående stabila version. Ytterligare rättningar kommer i `rc.2`, `rc.3` och senare kandidater, var och en med en uppdaterad fullständig lista. Efter slutlig validering flyttar underhållaren releasen till stable.

## Dev-kanalen {/* #dev-channel */}

Grenen `dev` innehåller allt aktivt utvecklingsarbete innan det flyttas till beta. Där hamnar de senaste ändringarna först.

Dev-versioner kan ändras snabbt, innehålla ofärdigt beteende eller kräva instruktioner från underhållaren som inte gäller vanliga releaser. Använd dev bara när du utvecklar integrationen lokalt eller när underhållaren uttryckligen ber dig testa en viss opublicerad ändring.

Vanliga användare bör inte installera direkt från `dev`. Vänta på en betarelease om du vill hjälpa till att testa nytt beteende med en säkrare uppgraderingsväg.

:::info[Dev-kanalen och Developer mode är olika saker]
**Dev-kanalen** avgör vilken version av F1 Sensor du installerar. **Developer mode** väljer en lokal replaydump som källa för livetiming vid upprepningsbara tester.

Att installera grenen `dev` aktiverar inte Developer mode automatiskt, och fälten för Developer mode förblir dolda om inte bygget uttryckligen aktiverar dem. Se [Developer Mode med replaydumpar](/help/developer-mode).
:::

## Gå tillbaka till stable {/* #switch-back-to-stable */}

Om en beta- eller dev-version orsakar problem återställer du en säkerhetskopia från innan installationen. Home Assistant rekommenderar att återställa en säkerhetskopia i stället för att installera en äldre version via Marketplace, eftersom den äldre versionen kanske inte är kompatibel med data som den nyare versionen har ändrat.

För att sluta få framtida betauppdateringar stänger du av reglaget **Pre-release** på F1 Sensors Marketplace-enhet. I äldre Home Assistant-versioner använder du motsvarande releaseinställningar i HACS. Läs [Home Assistants Marketplace-guide](https://www.home-assistant.io/integrations/marketplace/#installing-another-version) innan du byter version.

## Rapportera problem {/* #reporting-issues */}

Ange alltid vilken releasekanal du använder när du rapporterar ett problem. Vid beta- och dev-testning anger du exakt F1 Sensor-version, Home Assistant-version, om F1TV Auth är konfigurerat och om problemet uppstår under livetiming, Replay Mode eller vanliga uppdateringar av statiska data.

Läs [Felsökningsloggning och loggar](/help/debug-logging) innan du öppnar ett ärende.

## Äldre installationer {/* #older-installations */}

:::warning[Uppgradering från v3 till v4]
Efter uppdatering till v4.0.0 visas den ursprungliga gemensamma F1 Sensor-enheten som tom i Home Assistant och bör tas bort manuellt under **Inställningar > Enheter och tjänster > Enheter**.

Alla entitets-ID:n är oförändrade, så automationer och dashboardkort som hänvisar till entiteter via ID fortsätter fungera utan ändring. Dashboardvyer organiserade efter enhet och enhetsbaserade villkor eller triggers i automationer behöver däremot uppdateras så att de hänvisar till de nya underenheterna.
:::

För äldre fristående dashboardresurser använder du [guiden för kortmigrering](/cards/modular-migration).

## Förhandsvisningar av dokumentationen {/* #documentation-previews */}

En beta- eller förhandsvisningsbanner betyder att dokumentationen innehåller funktioner som inte finns i den stabila releasen. Kontrollera din installerade F1 Sensor-version innan du följer en guide för en ny funktion. Stabil dokumentation publiceras på dokumentationens huvudadress, medan betadokumentation publiceras under `/beta/`. Kanallänken i navigationen låter dig växla mellan dem.
