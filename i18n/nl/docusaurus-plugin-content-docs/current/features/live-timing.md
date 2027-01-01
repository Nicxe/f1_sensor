---
id: live-timing
title: "Volg een sessie met Live Timing"
sidebar_label: Live Timing
description: "Schakel live timing in Home Assistant in en controleer de modules Timing en Race Control vóór de volgende sessie."
keywords: [live timing, live leaderboard, lap times, race flags, live timing setup]
---

import {Figure} from '@site/src/components/Docs';

Volg posities, rondetijden en Race Control-berichten terwijl ze binnenkomen. Publieke timing werkt zonder Formula 1-account.

## Schakel live timing in {/* #turn-on-live-timing */}

1. Open **Instellingen → Apparaten en diensten → F1 Sensor → Opnieuw configureren**. Als je de integratie toevoegt, gebruik je tijdens de installatie dezelfde instelling.
2. Schakel **Live F1 API inschakelen** in. Deze instelling staat standaard uit.
3. Laat **Installeer de F1 Sensor-dashboardkaart** ingeschakeld. Voltooi de installatie en sla je wijzigingen op.

Houd onder **Ingeschakelde sensoren** alle entiteiten die door automatiseringen, sjablonen en standaardkaarten worden gebruikt. De F1 Sensor-kaart vraagt automatisch zijn eigen gegevens op. Bijvoorbeeld, [vlaglichten](/blueprints/track-status-light) hebben Track Status en Session Status nodig, zelfs als een dashboard de vlaggen al toont.

## Zet timing op een dashboard {/* #put-timing-on-a-dashboard */}

1. Selecteer **Dashboard bewerken → Kaart toevoegen → F1 Sensor**. Kies de installatie die je net hebt geconfigureerd als je er meerdere hebt.
2. Kies **Volg de sessie** voor Overzicht, Timing en Race Control. Om een bestaande lay-out te behouden, bewerk je die kaart en selecteer je in plaats daarvan **Module toevoegen → Timing**.
3. Controleer **Voorbeeldgegevens**. Tussen sessies kun je **Voorbeelddaten** kiezen om een race- of kwalificatiesessie te proberen. Het label **DEMO** identificeert de voorbeeldweergave.
4. Schakel terug naar **Werkelijke gegevens** en sla op. Voorbeelddaten verschijnen alleen in de editor.

Kijk tijdens een sessie naar coureursrijen in **Timing**. Voor een rondetijd moet een ronde zijn geregistreerd. Race Control kan stil blijven totdat er een officieel bericht binnenkomt.

<Figure src="/img/cards/examples/replay-session.png" width={658} height={672} alt="Een vrije baan, drie coureurs met geregistreerde rondetijden en een bericht van Race Control over een geschrapte rondetijd." caption="Dit voorbeeld gebruikt de Replay Mode. Overview toont de huidige ronde en Timing de laatst voltooide ronde van elke coureur." />

## Als de tabel leeg is {/* #if-the-table-is-empty */}

Tussen sessies is wachten normaal. Controleer tijdens een sessie de geselecteerde installatie, [No Spoiler Mode](/features/no-spoiler-mode) en eventuele geladen replay. Daarna [controleer je de liveverbinding](/help/overview#no-live-updates).

<details>
<summary>Zie het inactieve bronbericht</summary>

<Figure src="/img/cards/examples/timing-inactive.png" width={612} height={162} alt="Timing meldt dat de gegevensbron inactief is en dat de huidige sessiegegevens niet beschikbaar zijn." caption="Hier is de replay gestopt en is er geen live sessie. Start een replay met geregistreerde rondetijden om de kaart tussen sessies te testen." />

</details>

Als timing werkt maar de kaart of radio leeg is, controleer dan [accounttoegang en beschikbaarheid van feeds](/features/f1tv-auth#availability-matrix). Om te voorkomen dat vlaggen verschijnen voordat het tv-beeld dat doet, [stel Live Delay in](/features/live-delay).

## Pas je weergave aan {/* #adjust-your-view */}

[Kies timingkolommen](/cards/timing#choose-columns) of [vergelijk minisectors](/cards/minisectors). Voor een beëindigde sessie, [laad een replay](/features/replay-mode).
