---
id: live-timing
title: Följ en session med Live Timing
sidebar_label: Livetiming
description: Aktivera livetiming i Home Assistant och kontrollera modulerna Timing och Race Control före nästa session.
keywords: [livetiming, live leaderboard, varvtider, tävlingsflaggor, konfigurera livetiming]
---

import {Figure} from '@site/src/components/Docs';

Följ positioner, varvtider och Race Control-meddelanden när de kommer. Publik timing fungerar utan ett Formel 1-konto.

## Aktivera livetiming {/* #turn-on-live-timing */}

1. Öppna **Inställningar → Enheter och tjänster → F1 Sensor → Reconfigure**. Om du lägger till integrationen använder du samma inställning under konfigurationen.
2. Aktivera **Enable live F1 API**. Inställningen är av som standard.
3. Behåll **Install the F1 Sensor dashboard card** aktiverat. Slutför konfigurationen och spara ändringarna.

Under **Enabled sensors** behåller du entiteter som används av automationer, mallar och standardkort. F1 Sensor-kortet begär sina data automatiskt. Exempelvis behöver [flaggbelysning](/blueprints/track-status-light) Track Status och Session Status även om en dashboard redan visar flaggorna.

## Visa timing på en dashboard {/* #put-timing-on-a-dashboard */}

1. Välj **Redigera dashboard → Lägg till kort → F1 Sensor**. Välj installationen du just konfigurerade om du har flera.
2. Välj **Follow the session** för Overview, Timing och Race Control. För att behålla en befintlig layout redigerar du det kortet och väljer **Add module → Timing** i stället.
3. Kontrollera **Preview data**. Mellan sessioner väljer du **Sample data** för att prova en tävlings- eller kvalsession. Märkningen **DEMO** visar att det är en förhandsvisning.
4. Byt tillbaka till **Actual data** och spara. Exempeldata visas bara i redigeraren.

Under en session letar du efter förarrader i **Timing**. En varvtid kräver ett registrerat varv. Race Control kan vara tyst tills ett officiellt meddelande kommer.

<Figure src="/img/cards/examples/replay-session.png" width={658} height={672} alt="Fri bana, tre förare med registrerade varvtider och ett meddelande om struken varvtid från Race Control." caption="Exemplet använder Replay Mode. Overview visar aktuellt varv, medan Timing visar varje förares senast avslutade varv." />

## Om tabellen är tom {/* #if-the-table-is-empty */}

Mellan sessioner är väntan normalt. Under en session kontrollerar du vald installation, [No Spoiler Mode](/features/no-spoiler-mode) och eventuell laddad replay. [Kontrollera sedan liveanslutningen](/help/overview#no-live-updates).

<details>
<summary>Se meddelandet om inaktiv källa</summary>

<Figure src="/img/cards/examples/timing-inactive.png" width={612} height={162} alt="Timing meddelar att datakällan är inaktiv och att aktuella sessionsdata inte är tillgängliga." caption="Här har replay stoppats och ingen livesession pågår. Starta en replay med registrerade varvtider för att testa kortet mellan sessioner." />

</details>

Om timing fungerar men kartan eller radion är tom kontrollerar du [kontoåtkomst och dataflödenas tillgänglighet](/features/f1tv-auth#availability-matrix). För att undvika att flaggor visas före TV-bilden [ställer du in Live Delay](/features/live-delay).

## Anpassa vyn {/* #adjust-your-view */}

[Välj timingkolumner](/cards/timing#choose-columns) eller [jämför minisektorer](/cards/minisectors). För en avslutad session kan du [ladda en replay](/features/replay-mode).
