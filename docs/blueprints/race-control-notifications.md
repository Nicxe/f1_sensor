---
id: race-control-notifications
title: Receive Race Control notifications
sidebar_label: Race Control notifications
description: Forward official Race Control messages and filter them by flag, session and notification target.
---

<span id="race-control-notifications" />

Receive published Race Control messages — flag changes, safety car deployments, penalties, incident reports, and more.

This blueprint listens to the [Race Control sensor](/entities/race-control) and forwards messages to any notification service you choose. All filtering is optional, so you can start simple and refine over time.
:::tip[Sync with your TV]
For notifications to arrive at the right moment, configure the [Live Delay](/features/live-delay) to match your broadcast offset.
:::
:::info[Race Control vs incident alerts]
Race Control Notifications forward official messages. For neutral likely stopped-car alerts with confidence and incident phases, use the [Incident Notifications](/blueprints/incident-notifications) blueprint.
:::

---


## Requirements

- F1 Sensor integration installed and configured with live data enabled
- At least one notification service available in Home Assistant (mobile app, persistent notification, TTS, etc.)

---

## First working notification

1. Import the blueprint and create an automation.
2. Select your Race Control sensor.
3. Configure one supported notification target or action.
4. Save and review the filters below. Start with only the flags or session types you want to receive.

Then choose only the additional settings you need: [source and phase](#step-2--configure-source), [session type](#step-3--session-scope-optional), [message filters](#step-4--configure-filters-optional), [delivery action](#step-6--add-a-notification-action) or [template variables](#template-variables).

See [Incident Notifications](/blueprints/incident-notifications) for inferred stopped-car alerts rather than official messages.

## Import the Blueprint

[![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fraw.githubusercontent.com%2FNicxe%2Ff1_sensor%2Fmain%2Fblueprints%2Ff1_race_control_notifications.yaml)

Or go to **Settings > Automations & Scenes > Blueprints** and import manually using the URL:

```text
https://raw.githubusercontent.com/Nicxe/f1_sensor/main/blueprints/f1_race_control_notifications.yaml
```
---


## Step-by-step Setup

## Create the automation {/* #step-1--create-an-automation-from-the-blueprint */}

1. Go to **Settings > Automations & Scenes > Blueprints**
2. Find **F1 Sensor - Race Control Notifications**
3. Click **Create Automation**

---

## Data source {/* #step-2--configure-source */}
:::info[Finding the right entities]
Use the standard `entity_id` from the docs when you search, for example `sensor.f1_race_control`, `sensor.f1_session_status`, and `sensor.f1_current_session`.

Display names may be translated in Home Assistant. If you upgraded from an older release and already have a different registry ID, keep selecting your existing entity instead of trying to rename it to match the docs.
:::

| Setting | Description |
| --- | --- |
| **Race Control Sensor** | Select the `*_race_control` sensor from your F1 Sensor integration |
| **Require Active Session Phase** | Enable this to only receive notifications during specific session phases |
| **Session Status Sensor** | Required if you enable phase filtering — select the `*_session_status` sensor |
| **Active Session Phases** | Which phases should trigger notifications. Defaults to `live` and `suspended` |
:::info
The Session Status Sensor is only needed when **Require Active Session Phase** is turned on. If you leave it off, notifications arrive for all messages regardless of session state.
:::

---

## Optional session scope {/* #step-3--session-scope-optional */}

Limit notifications to specific session types. This is useful if you only want to receive race control messages during the Race and Qualifying sessions, while ignoring Practice sessions.

| Setting | Description |
| --- | --- |
| **Enable Current Session Filter** | When enabled, notifications are only sent during the selected session types. Disabled by default |
| **Current Session Sensor** | Select the `*_current_session` sensor. Required when the filter is enabled |
| **Allowed Current Sessions** | Which session types should send notifications. Defaults to all sessions |
:::info
When this filter is enabled, the automation checks the [Current Session](/entities/current-session) sensor to decide whether to send a notification. If the current session is not in the allowed list, the notification is suppressed regardless of other filter settings.
:::

---

## Optional message filters {/* #step-4--configure-filters-optional */}

All filters are optional and collapsed by default. Leave them empty to receive every race control message.

| Setting | Description |
| --- | --- |
| **Allowed Flags** | Only notify for specific flag types. Leave empty to allow all flags |
| **Filter Out Blue Flags** | Skip notifications for `BLUE` flag messages. Useful if waved blue flags create too much noise |
| **Allowed Categories** | Comma or semicolon-separated category names. Leave empty to allow all categories |
| **Include Keywords** | Only notify when the message contains at least one of these words |
| **Exclude Keywords** | Skip notifications when the message contains any of these words |
:::info
**Filter Out Blue Flags** is applied before the regular flag allow-list. If you enable it, blue flag messages are suppressed even when `BLUE` is included in **Allowed Flags**.
:::

**Available flag values:**

| Flag | When it appears |
| --- | --- |
| `CLEAR` | Track is clear, normal racing conditions |
| `GREEN` | Session start or restart |
| `YELLOW` | Yellow flag, caution on track |
| `DOUBLE YELLOW` | Double yellow, significant hazard |
| `VSC` | Virtual Safety Car deployed |
| `SC` | Safety Car deployed |
| `RED` | Red flag, session stopped |
| `BLUE` | Blue flag shown to a driver being lapped |
| `WHITE` | Slow vehicle on track |
| `BLACK` | Driver disqualified |
| `CHEQUERED` | Session finished |

---

## Notification settings {/* #step-5--configure-notifications */}

| Setting | Description |
| --- | --- |
| **Title Prefix** | Text prepended to the notification title. Defaults to `F1 Race Control` |
| **Include Fields in Message** | Extra details added below the main message text |
| **Cooldown (seconds)** | Pause between notifications to reduce alert spam. Defaults to `0` (no cooldown) |
| **Notification Actions** | Add one or more Home Assistant actions for delivery |

**Available fields for the message body:**

| Field | What it contains |
| --- | --- |
| Category | The type of race control event |
| Flag | The flag associated with the message |
| Scope | Track-wide or specific sector/car |
| Sector | Which sector is affected (if applicable) |
| Car number | The car number if the message targets a specific driver |
| UTC | Timestamp of the message |
| Event ID | Internal event identifier |
| Session phase | Current session phase at the time of the message |

---

## Choose a delivery action {/* #step-6--add-a-notification-action */}

In the **Notification Actions** field, add your delivery action. Below are examples for the most common services.

**Mobile app notification:**

```yaml
- service: notify.mobile_app_your_phone
  data:
    title: "{{ notification_title }}"
    message: "{{ notification_message }}"
```

**Persistent notification (visible in Home Assistant UI):**

```yaml
- service: persistent_notification.create
  data:
    title: "{{ notification_title }}"
    message: "{{ notification_message }}"
```

**Text-to-speech:**

```yaml
- service: tts.speak
  target:
    entity_id: tts.home_assistant_cloud
  data:
    message: "{{ race_control_message }}"
    media_player_entity_id: media_player.living_room
```

---

## Template Variables

The following variables are available inside your notification actions:

| Variable | Description |
| --- | --- |
| `{{ notification_title }}` | Ready-to-use title combining prefix and flag |
| `{{ notification_message }}` | Ready-to-use message with selected fields |
| `{{ race_control_message }}` | The full race control message text |
| `{{ race_control_category }}` | Event category |
| `{{ race_control_flag }}` | Flag type |
| `{{ race_control_scope }}` | Scope (track, sector, car) |
| `{{ race_control_sector }}` | Affected sector |
| `{{ race_control_car_number }}` | Car number if applicable |
| `{{ race_control_utc }}` | UTC timestamp |
| `{{ race_control_event_id }}` | Event ID |
| `{{ race_control_session_phase }}` | Current session phase |

---

## Example Configurations

### Notify only for safety car and red flag

Set **Allowed Flags** to `SC`, `VSC`, and `RED`. Leave all other filters empty.

---

### Notify only during the race

Enable **Require Active Session Phase**, select your Session Status sensor, and choose `live` and `suspended`. Also enable **Enable Current Session Filter**, select your Current Session sensor, and set **Allowed Current Sessions** to `Race`. The phase filter alone also matches other session types.

---

### Exclude administrative messages

Set **Exclude Keywords** to `clerk, official, document` to filter out FIA document references.

---

### Silence blue flag spam

Enable **Filter Out Blue Flags** if you want to keep Race Control notifications for incidents, penalties, and safety car events without receiving repeated waved blue flag messages late in the race.

---

## Related

- [Race Control sensor](/entities/race-control)
- [Session Status sensor](/entities/session-status)
- [Incident Notifications blueprint](/blueprints/incident-notifications)
- [Live Delay](/features/live-delay)
- [Track Status Light blueprint](/blueprints/track-status-light)
