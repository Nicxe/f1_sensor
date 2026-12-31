---
id: favorite-driver
title: Follow your favorite driver
sidebar_label: Favorite Driver
description: Select a driver once and use their position, timing and pit activity in dashboards and automations.
---

Select a driver once to follow their position and timing. You can trigger an automation when they gain a place, enter the pits or retire.

## Enable and select

1. Open **Settings → Devices & services → F1 Sensor → Reconfigure**.
2. Turn on **Enable live F1 API** and select **Favorite driver (live)** under **Enabled sensors**.
3. Open the **Drivers** device and find `select.f1_favorite_driver`.
4. Choose the driver's three-letter abbreviation when the driver list is available.

The feature is opt-in for both new and existing installations. Your selection is saved for this integration entry and restored after a restart. Select **No driver** to clear it.

## Add it to a dashboard

Use `sensor.f1_favorite_driver` in a standard Home Assistant entity card. Its state is the selected driver's position; its attributes add timing, tyre, pit and team details. The sensor can be unavailable until the selected driver appears in timing data.

```yaml
type: entities
entities:
  - select.f1_favorite_driver
  - sensor.f1_favorite_driver
```

Use your existing entity IDs if Home Assistant assigned different ones.

## Favorite Driver or Focus driver?

**Favorite Driver** is saved by the integration and drives this sensor and its automation triggers. The card's **Focus driver** is a browser dashboard selection used by supported modules. Changing one does not automatically change the other. Use [shared card focus](/cards/shared-options#choose-layout-and-shared-focus) to coordinate browser selections or [Timing driver details](/cards/timing#compare-driver-details) to inspect drivers without changing focus.

## React to that driver's session

When you create a device automation on the **Drivers** device, choose a Favorite Driver trigger for position gained/lost, entered/exited pits or retired. Start with one trigger and a simple notification, then add your usual presence or TV conditions.

The triggers follow [Live Delay](/features/live-delay). Replayed changes can trigger actions again after rewinding; avoid treating them as a unique live alert.

## If no driver data appears

Confirm the feature and live data are enabled, a driver is selected, and a live or replay session contains that driver. Selecting a name does not create historical timing that the source did not publish.

See the [entity reference](/entities/favorite-driver) and [device triggers](/reference/device-triggers) for exact fields and behavior.
