---
id: installation
title: Install F1 Sensor
description: Install F1 Sensor in Home Assistant and check your first dashboard between race weekends.
keywords: [HACS, Marketplace, download, install integration, getting started]
---

Start with the stable release. You can check the race schedule on your first dashboard without a Formula 1 account or a live session.

<span id="how-it-works" />
<span id="recommended-install-via-hacs" />
<span id="option-a-my-home-assistant" />
<span id="recommended-home-assistant-marketplace" />

## Install from Marketplace {/* #step-1---install-the-integration */}

On Home Assistant 2026.11 or later, sign in as an administrator.

1. Open **Settings → Marketplace** and search for **F1 Sensor**.
2. Select **F1 Sensor → Install**, review the details and confirm **Install**.
3. Restart Home Assistant if prompted. If the setup form opens, continue there.

<span id="option-b-directly-in-hacs" />

### Older versions with HACS {/* #older-home-assistant-versions-hacs */}

On supported versions before 2026.11, search for **F1 Sensor** in **HACS**, download the integration and restart Home Assistant. Marketplace takes over installations and updates when you upgrade to 2026.11 or later.

<details>
<summary>Install manually from a release file</summary>

1. Download **f1_sensor.zip** from the [latest stable release](https://github.com/Nicxe/f1_sensor/releases/latest). Choose the release asset, not the source archive.
2. Extract the integration files into `config/custom_components/f1_sensor/`.
3. Restart Home Assistant.

</details>

## Add F1 Sensor {/* #step-2---add-the-integration-to-home-assistant */}

If the form did not open, select **Settings → Devices & services → Add integration** and search for **F1 Sensor**, or [open setup in Home Assistant](https://my.home-assistant.io/redirect/config_flow_start?domain=f1_sensor).

<span id="step-3---select-which-sensors-to-create" />

- Keep **Install the F1 Sensor dashboard card** selected. The card gets its data automatically.
- For timing and flags, turn on **Enable live F1 API**. Leave F1TV pairing for later unless you need [extra feeds or replay](/features/f1tv-auth).
- Keep sensors used by automations, templates and other cards selected. See [configuration choices](/getting-started/add-integration#configuration-choices) if you are unsure.

## Check the installation {/* #done */}

Look for F1 Sensor under **Devices & services**. If it is missing, check that the download finished, restart Home Assistant and refresh the browser. [Troubleshoot setup](/help/overview) if it still does not appear.

Once configured, [add your first dashboard](/getting-started/first-dashboard). For an existing installation, [install an update](/getting-started/release-channels#upgrading-an-existing-setup).
