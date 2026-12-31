---
id: release-channels
title: Updates and release channels
description: Choose stable or beta, update an existing installation, and understand which features are documented.
---

Choose **stable** for everyday use. Check the version in Home Assistant before following instructions for a beta or development build.

## Update an existing installation {/* #upgrading-an-existing-setup */}

1. Check your installed version and [read the release notes](https://github.com/Nicxe/f1_sensor/releases). Back up your setup. If you have standalone cards, [plan their replacement](/cards/modular-migration#before-upgrading) before updating.
2. On Home Assistant 2026.11 or later, open **Settings → Updates** and install the F1 Sensor update. On an older supported release, update F1 Sensor in HACS. If you installed manually, use the [release package](/getting-started/installation#step-1---install-the-integration).
3. Restart Home Assistant and reload the dashboard. Open a card and check your usual entities. Keep your existing entity IDs.
4. [Update imported blueprints separately](/blueprints/track-status-light#import-the-blueprint) if their source has changed.

## Channel overview

| Channel | Best for | What to expect |
| --- | --- | --- |
| Stable | Normal Home Assistant installations | Tested releases promoted from beta |
| Beta | Test systems and users helping validate the next release | Pre-release builds that should be close to stable but may still contain bugs |
| Dev | Maintainers and development testing | All new unreleased changes from the active development branch |

:::warning
Do not use beta or dev builds as your only production Home Assistant installation. Use a separate test instance when you are validating new behavior.
:::

## Stable channel

Stable releases are published from the `main` branch.
This is the recommended channel for daily use, dashboards, automations, and household routines that need predictable behavior.

Install stable releases through [Marketplace or HACS](/getting-started/installation) or from the latest non-pre-release package on the GitHub releases page.

## Beta channel

Beta releases are published from the `beta` branch after changes have been promoted from `dev`.
Use beta when you want to validate the next release before it becomes stable.

Beta builds can include new features, changed behavior, and fixes that need real Home Assistant testing. Read the release notes before updating, and be ready to collect logs or switch back to stable if something affects your setup.

Read the [beta documentation](https://nicxe.github.io/f1_sensor/beta/) when you
use this channel. It follows the `beta` branch and can describe features that
are not available in the current stable release. The banner and navigation
identify it as beta documentation and link back to the stable documentation.

To receive beta updates in Home Assistant 2026.11 or later:

1. Open **Settings → Devices & services → Marketplace** and find the **F1 Sensor** Marketplace device.
2. Enable its **Pre-release** entity if it is disabled, then turn on the **Pre-release** switch.
3. Install the available update from **Settings → Updates**, then restart Home Assistant.

To select a specific available beta, open **Settings → Marketplace → F1 Sensor**, select the three-dot menu and choose **Install another version**. Select the beta and restart Home Assistant after installation. See the [Home Assistant Marketplace guide](https://www.home-assistant.io/integrations/marketplace/) for details.

On supported Home Assistant versions before 2026.11, use HACS: open **F1 Sensor**, choose **Redownload** from its three-dot menu, select the desired beta version and restart Home Assistant.

For testing guidance, see [Beta Testing](/help/beta-tester).

### Release candidates

A release candidate, such as `6.1.0-rc.1`, is the final testing phase of the beta
channel. Its planned features are complete, and testing focuses on finding
problems that would prevent a stable release.

Release candidates are published from the same `beta` branch and installed
through the same Marketplace or HACS steps as numbered betas. They remain pre-releases intended
for testing. Read the beta documentation when using an RC.

Every RC includes a complete list of changes since the previous stable version.
Further corrections appear in `rc.2`, `rc.3`, and later candidates, each with an
updated complete list. After final validation, the maintainer promotes the
release to stable.

## Dev channel

The `dev` branch contains all active development work before it is promoted to beta.
It is where the newest changes land first.

Dev builds can change quickly, include incomplete behavior, or require maintainer instructions that do not apply to normal releases. Use dev only when you are developing the integration locally or when the maintainer explicitly asks you to test a specific unreleased change.

Normal users should not install directly from `dev`. Wait for a beta release if you want to help test new behavior with a safer upgrade path.

:::info[Dev channel and Developer mode are different]
The **Dev channel** selects which version of F1 Sensor you install. **Developer mode** selects a local replay dump as the live timing source for repeatable testing.

Installing the `dev` branch does not automatically activate Developer mode, and the Developer mode fields remain hidden unless the build explicitly enables them. See [Developer Mode with Replay Dumps](/help/developer-mode).
:::

## Switch back to stable

If a beta or dev build causes problems, restore a backup made before installing it. Home Assistant recommends restoring a backup rather than installing an earlier version through Marketplace, because the older version may not be compatible with data changed by the newer one.

To stop receiving future beta updates, turn off the **Pre-release** switch on the F1 Sensor Marketplace device. On older Home Assistant versions, use the corresponding HACS release settings. Read the [Home Assistant Marketplace guide](https://www.home-assistant.io/integrations/marketplace/#installing-another-version) before changing versions.

## Reporting issues

When you report a problem, always include which release channel you are using.
For beta and dev testing, include the exact F1 Sensor version, Home Assistant version, whether F1TV Auth is configured, and whether the issue happens during live timing, Replay Mode, or normal static data updates.

See [Debug Logging and Logs](/help/debug-logging) before opening an issue.

## Older installations

:::warning[Upgrading from v3 to v4]
After updating to v4.0.0, the original single F1 Sensor device will appear empty in Home Assistant and should be removed manually from **Settings > Devices & Services > Devices**.

All entity IDs remain unchanged, so automations and dashboard cards that reference entities by their ID will continue to work without modification. However, dashboard views organized by device and any device-based conditions or triggers in automations will need to be updated to reference the new sub-devices.
:::

For older standalone dashboard resources, use the [card migration guide](/cards/modular-migration).

## Documentation previews

A beta or preview banner means the documentation includes features that are not
in the stable release. Check your installed F1 Sensor version before following a
new feature guide. Stable documentation is published at the main documentation
URL, while beta documentation is published below `/beta/`. The channel link in
the navigation lets you switch between them.
