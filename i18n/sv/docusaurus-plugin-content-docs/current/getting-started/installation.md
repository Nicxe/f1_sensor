---
id: installation
title: Installera F1 Sensor
description: Installera F1 Sensor i Home Assistant och kontrollera din första dashboard mellan tävlingshelgerna.
keywords: [HACS, Marketplace, nedladdning, installation, kom igång]
---

Börja med den stabila versionen. Du kan kontrollera tävlingsschemat på din första dashboard utan ett Formel 1-konto eller en pågående session.

<span id="how-it-works" />
<span id="recommended-install-via-hacs" />
<span id="option-a-my-home-assistant" />
<span id="recommended-home-assistant-marketplace" />

## Installera från Marketplace {/* #step-1---install-the-integration */}

Logga in som administratör i Home Assistant 2026.11 eller senare.

1. Öppna **Inställningar → Marketplace** och sök efter **F1 Sensor**.
2. Välj **F1 Sensor → Installera**, läs informationen och bekräfta med **Installera**.
3. Starta om Home Assistant om du uppmanas till det. Om konfigurationsformuläret öppnas fortsätter du där.

<span id="option-b-directly-in-hacs" />

### Äldre versioner med HACS {/* #older-home-assistant-versions-hacs */}

I versioner som stöds före 2026.11 söker du efter **F1 Sensor** i **HACS**, laddar ned integrationen och startar om Home Assistant. Marketplace tar över installationer och uppdateringar när du uppgraderar till 2026.11 eller senare.

<details>
<summary>Installera manuellt från en releasefil</summary>

1. Ladda ned **f1_sensor.zip** från [den senaste stabila releasen](https://github.com/Nicxe/f1_sensor/releases/latest). Välj releasefilen, inte källkodsarkivet.
2. Packa upp integrationsfilerna i `config/custom_components/f1_sensor/`.
3. Starta om Home Assistant.

</details>

## Lägg till F1 Sensor {/* #step-2---add-the-integration-to-home-assistant */}

Om formuläret inte öppnades väljer du **Inställningar → Enheter och tjänster → Lägg till integration** och söker efter **F1 Sensor**, eller [öppnar konfigurationen i Home Assistant](https://my.home-assistant.io/redirect/config_flow_start?domain=f1_sensor).

<span id="step-3---select-which-sensors-to-create" />

- Behåll **Install the F1 Sensor dashboard card** markerat. Kortet hämtar sina data automatiskt.
- Aktivera **Enable live F1 API** för timing och flaggor. Vänta med F1TV-parkoppling om du inte behöver [extra dataflöden eller replay](/features/f1tv-auth).
- Behåll sensorer som används av automationer, mallar och andra kort markerade. Läs om [konfigurationsvalen](/getting-started/add-integration#configuration-choices) om du är osäker.

## Kontrollera installationen {/* #done */}

Leta efter F1 Sensor under **Enheter och tjänster**. Om integrationen saknas kontrollerar du att nedladdningen slutfördes, startar om Home Assistant och uppdaterar webbläsaren. [Felsök installationen](/help/overview) om den fortfarande inte visas.

När konfigurationen är klar kan du [lägga till din första dashboard](/getting-started/first-dashboard). För en befintlig installation kan du [installera en uppdatering](/getting-started/release-channels#upgrading-an-existing-setup).
