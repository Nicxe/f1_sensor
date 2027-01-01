---
id: installation
title: "F1 Sensor installeren"
description: "Installeer F1 Sensor in Home Assistant en bekijk je eerste dashboard tussen raceweekenden."
keywords: [HACS, Marketplace, download, install integration, getting started]
---

Begin met de stabiele release. Je kunt het raceschema op je eerste dashboard bekijken zonder Formula 1-account of een live sessie.

<span id="how-it-works" />
<span id="recommended-install-via-hacs" />
<span id="option-a-my-home-assistant" />
<span id="recommended-home-assistant-marketplace" />

## Installeren vanuit Marketplace {/* #step-1---install-the-integration */}

Meld je aan als beheerder op Home Assistant 2026.11 of later.

1. Open **Instellingen → Marketplace** en zoek naar **F1 Sensor**.
2. Selecteer **F1 Sensor → Installeren**, bekijk de details en bevestig **Installeren**.
3. Start Home Assistant opnieuw op als daarom wordt gevraagd. Als het installatieformulier opent, ga daar verder.

<span id="option-b-directly-in-hacs" />

### Oudere versies met HACS {/* #older-home-assistant-versions-hacs */}

Zoek op ondersteunde versies vóór 2026.11 naar **F1 Sensor** in **HACS**, download de integratie en start Home Assistant opnieuw op. Marketplace neemt installaties en updates over wanneer je upgradet naar 2026.11 of later.

<details>
<summary>Handmatig installeren vanuit een releasebestand</summary>

1. Download **f1_sensor.zip** van de [laatste stabiele release](https://github.com/Nicxe/f1_sensor/releases/latest). Kies het release-artefact, niet het bronarchief.
2. Pak de integratiebestanden uit in `config/custom_components/f1_sensor/`.
3. Start Home Assistant opnieuw op.

</details>

## F1 Sensor toevoegen {/* #step-2---add-the-integration-to-home-assistant */}

Als het formulier niet opende, selecteer **Instellingen → Apparaten & diensten → Integratie toevoegen** en zoek naar **F1 Sensor**, of [open de setup in Home Assistant](https://my.home-assistant.io/redirect/config_flow_start?domain=f1_sensor).

<span id="step-3---select-which-sensors-to-create" />

- Laat **Installeer de F1 Sensor-dashboardkaart** geselecteerd. De kaart haalt zijn gegevens automatisch op.
- Selecteer **Schakel live F1 API in** voor rondetijden en vlagsignalen. Laat F1TV-koppeling voor later, tenzij je [extra feeds of replay](/features/f1tv-auth) nodig hebt.
- Laat sensoren geselecteerd die door automatiseringen, sjablonen en andere kaarten worden gebruikt. Zie [configuratiekeuzes](/getting-started/add-integration#configuration-choices) als je het niet zeker weet.

## Controleer de installatie {/* #done */}

Zoek naar F1 Sensor onder **Apparaten & diensten**. Als het ontbreekt, controleer dan of de download voltooid is, start Home Assistant opnieuw op en vernieuw de browser. [Los de setup op](/help/overview) als het nog steeds niet verschijnt.

Zodra alles is ingesteld, [voeg je eerste dashboard toe](/getting-started/first-dashboard). Voor een bestaande installatie, [installeer een update](/getting-started/release-channels#upgrading-an-existing-setup).
