---
id: release-channels
title: "Updates en releasekanalen"
description: "Kies stabiel of bèta, werk een bestaande installatie bij en begrijp welke functies gedocumenteerd zijn."
---

Kies **stabiel** voor dagelijks gebruik. Controleer de versie in Home Assistant voordat je instructies voor een bèta- of ontwikkelbuild volgt.

## Een bestaande installatie bijwerken {/* #upgrading-an-existing-setup */}

1. Controleer je geïnstalleerde versie en [lees de release-opmerkingen](https://github.com/Nicxe/f1_sensor/releases). Maak een back-up van je setup. Als je losse kaarten hebt, [plan hun vervanging](/cards/modular-migration#before-upgrading) voordat je bijwerkt.
2. Open op Home Assistant 2026.11 of later **Instellingen → Updates** en installeer de F1 Sensor-update. Werk op een oudere ondersteunde release F1 Sensor bij in HACS. Als je handmatig hebt geïnstalleerd, gebruik dan het [releasepakket](/getting-started/installation#step-1---install-the-integration).
3. Start Home Assistant opnieuw op en herlaad het dashboard. Open een kaart en controleer je gebruikelijke entiteiten. Behoud je bestaande entiteits-ID's.
4. [Werk geïmporteerde blueprints afzonderlijk bij](/blueprints/track-status-light#import-the-blueprint) als hun bron is gewijzigd.

## Kanaaloverzicht {/* #channel-overview */}

| Kanaal | Het meest geschikt voor | Wat je kunt verwachten |
| --- | --- | --- |
| Stabiel | Normale Home Assistant-installaties | Geteste releases die vanuit bèta worden doorgezet |
| Bèta | Testsystemen en gebruikers die helpen de volgende release te valideren | Vooraf vrijgegeven builds die dicht bij stabiel horen te zijn, maar nog steeds bugs kunnen bevatten |
| Dev | Beheerders en ontwikkeltests | Alle nieuwe, nog niet vrijgegeven wijzigingen uit de actieve ontwikkelbranch |

:::warning
Gebruik bèta- of dev-builds niet als je enige productie-installatie van Home Assistant. Gebruik een aparte testinstantie wanneer je nieuw gedrag valideert.
:::

## Stabiel kanaal {/* #stable-channel */}

Stabiele releases worden gepubliceerd vanuit de `main`-branch.
Dit is het aanbevolen kanaal voor dagelijks gebruik, dashboards, automatiseringen en huishoudelijke routines die voorspelbaar gedrag vereisen.

Installeer stabiele releases via [Marketplace of HACS](/getting-started/installation), of via het nieuwste pakket dat geen pre-release is op de GitHub-releasespagina.

## Bèta-kanaal {/* #beta-channel */}

Bèta-releases worden gepubliceerd vanuit de `beta`-branch nadat wijzigingen zijn doorgezet vanuit `dev`.
Gebruik bèta wanneer je de volgende release wilt valideren voordat die stabiel wordt.

Bèta-builds kunnen nieuwe functies, gewijzigd gedrag en fixes bevatten die echte Home Assistant-tests vereisen. Lees de releaseopmerkingen voordat je bijwerkt, en wees voorbereid om logs te verzamelen of terug te schakelen naar stabiel als iets invloed heeft op je opstelling.

Lees de [bèta-documentatie](https://nicxe.github.io/f1_sensor/beta/) wanneer je
dit kanaal gebruikt. Het volgt de `beta`-branch en kan functies beschrijven die
niet beschikbaar zijn in de huidige stabiele release. De banner en navigatie
duiden het aan als bèta-documentatie en linken terug naar de stabiele documentatie.

Om bèta-updates te ontvangen in Home Assistant 2026.11 of later:

1. Open **Instellingen → Apparaten & diensten → Marketplace** en zoek het Marketplace-apparaat **F1 Sensor**.
2. Schakel de entiteit **Pre-release** in als die is uitgeschakeld, en zet vervolgens de schakelaar **Pre-release** aan.
3. Installeer de beschikbare update via **Instellingen → Updates** en start vervolgens Home Assistant opnieuw op.

Om een specifieke beschikbare bèta te kiezen, open **Instellingen → Marketplace → F1 Sensor**, selecteer het driepuntjesmenu en kies **Een andere versie installeren**. Selecteer de bèta en start Home Assistant opnieuw op na de installatie. Zie de [Home Assistant Marketplace-gids](https://www.home-assistant.io/integrations/marketplace/) voor meer informatie.

Op ondersteunde Home Assistant-versies vóór 2026.11 gebruik je HACS: open **F1 Sensor**, kies **Opnieuw downloaden** in het driepuntjesmenu, selecteer de gewenste bèta-versie en start Home Assistant opnieuw op.

Zie [Bèta-testen](/help/beta-tester) voor testaanwijzingen.

### Releasekandidaten {/* #release-candidates */}

Een releasekandidaat, zoals `6.1.0-rc.1`, is de laatste testfase van het bèta
kanaal. De geplande functies zijn compleet en het testen richt zich op het vinden van
problemen die een stabiele release zouden verhinderen.

Releasekandidaten worden gepubliceerd vanuit dezelfde `beta`-branch en geïnstalleerd
via dezelfde Marketplace- of HACS-stappen als genummerde bètaversies. Ze blijven pre-releases die bedoeld zijn
voor testen. Lees de bètadocumentatie wanneer je een RC gebruikt.

Elke RC bevat een complete lijst met wijzigingen sinds de vorige stabiele versie.
Verdere correcties verschijnen in `rc.2`, `rc.3` en latere kandidaten, elk met een
bijgewerkte complete lijst. Na de definitieve validatie promoveert de maintainer de
release naar stabiel.

## Dev-kanaal {/* #dev-channel */}

De `dev`-branch bevat al het actieve ontwikkelwerk voordat deze wordt gepromoveerd naar beta.
Hier landen de nieuwste wijzigingen als eerste.

Dev-builds kunnen snel veranderen, onvolledig gedrag bevatten of instructies van de maintainer vereisen die niet van toepassing zijn op normale releases. Gebruik dev alleen wanneer je de integratie lokaal ontwikkelt of wanneer de maintainer je expliciet vraagt een specifieke nog niet vrijgegeven wijziging te testen.

Normale gebruikers moeten niet rechtstreeks vanaf `dev` installeren. Wacht op een bètarelease als je wilt helpen nieuwe functionaliteit te testen met een veiliger upgradepad.

:::info[Dev-kanaal en ontwikkelaarsmodus zijn verschillend]
Het **Dev-kanaal** bepaalt welke versie van F1 Sensor je installeert. **Ontwikkelaarsmodus** selecteert een lokale replay-dump als de live timing-bron voor reproduceerbaar testen.

Het installeren van de `dev`-branch activeert Ontwikkelaarsmodus niet automatisch, en de velden van Ontwikkelaarsmodus blijven verborgen tenzij de build ze expliciet inschakelt. Zie [Ontwikkelaarsmodus met replaybestanden](/help/developer-mode).
:::

## Terugschakelen naar stabiel {/* #switch-back-to-stable */}

Als een beta- of dev-build problemen veroorzaakt, herstel dan een back-up die is gemaakt voordat je deze installeerde. Home Assistant raadt aan een back-up te herstellen in plaats van een eerdere versie via Marketplace te installeren, omdat de oudere versie mogelijk niet compatibel is met gegevens die door de nieuwere versie zijn gewijzigd.

Om geen toekomstige beta-updates meer te ontvangen, zet je de schakelaar **Pre-release** uit op het Marketplace-apparaat van F1 Sensor. Gebruik op oudere Home Assistant-versies de bijbehorende HACS-release-instellingen. Lees de [Home Assistant Marketplace-gids](https://www.home-assistant.io/integrations/marketplace/#installing-another-version) voordat je van versie verandert.

## Problemen melden {/* #reporting-issues */}

Wanneer je een probleem meldt, vermeld dan altijd welk releasekanaal je gebruikt.
Voor beta- en dev-tests: vermeld de exacte F1 Sensor-versie, Home Assistant-versie, of F1TV Auth is geconfigureerd, en of het probleem optreedt tijdens live timing, Replay Mode of normale statische gegevensupdates.

Zie [Foutopsporing en logboeken](/help/debug-logging) voordat je een issue opent.

## Oudere installaties {/* #older-installations */}

:::warning[Upgraden van v3 naar v4]
Na het bijwerken naar v4.0.0 zal het oorspronkelijke enkele F1 Sensor-apparaat leeg lijken in Home Assistant en moet het handmatig worden verwijderd uit **Instellingen > Apparaten & services > Apparaten**.

Alle entity-ID's blijven ongewijzigd, dus automatiseringen en dashboardkaarten die naar entities verwijzen via hun ID blijven werken zonder aanpassing. Dashboardweergaven die per apparaat zijn georganiseerd en alle apparaatgebaseerde voorwaarden of triggers in automatiseringen moeten echter worden bijgewerkt om naar de nieuwe sub-apparaten te verwijzen.
:::

Voor oudere zelfstandige dashboardresources gebruik je de [kaart-migratiegids](/cards/modular-migration).

## Documentatievoorbeelden {/* #documentation-previews */}

Een beta- of previewbanner betekent dat de documentatie functies bevat die niet
in de stabiele release zitten. Controleer je geïnstalleerde F1 Sensor-versie voordat je een
nieuwe-functiegids volgt. Stabiele documentatie wordt gepubliceerd op de hoofd-
documentatie-URL, terwijl bètadocumentatie hieronder wordt gepubliceerd op `/beta/`. De kanaallink in
de navigatie laat je tussen beide schakelen.
