---
id: race-control-notifications
title: Ta emot Race Control-notifieringar
sidebar_label: Race Control-notifieringar
description: Vidarebefordra officiella Race Control-meddelanden och filtrera efter flagga, session och notifieringsmål.
---

<span id="race-control-notifications" />

Ta emot publicerade Race Control-meddelanden – flaggändringar, säkerhetsbil, straff, incidentrapporter och annat.

Blueprinten lyssnar på [Race Control-sensorn](/entities/race-control) och vidarebefordrar meddelanden till valfri notifieringstjänst. All filtrering är valfri, så du kan börja enkelt och förfina över tid.
:::tip[Synka med din TV]
Ställ in [Live Delay](/features/live-delay) så att det matchar sändningsfördröjningen och notifieringarna kommer vid rätt ögonblick.
:::
:::info[Race Control och incidentlarm]
Race Control Notifications vidarebefordrar officiella meddelanden. För neutrala larm om sannolika stillastående bilar med säkerhetsgrad och incidentfaser, använd blueprinten [Incident Notifications](/blueprints/incident-notifications).
:::

---


## Krav {/* #requirements */}

- F1 Sensor-integrationen installerad och konfigurerad med livedata aktiverat
- Minst en notifieringstjänst tillgänglig i Home Assistant (mobilapp, bestående notifiering, TTS med mera)

---

## Första fungerande notifieringen {/* #first-working-notification */}

1. Importera blueprinten och skapa en automation.
2. Välj din Race Control-sensor.
3. Konfigurera ett notifieringsmål eller en åtgärd som stöds.
4. Spara och granska filtren nedan. Börja med bara de flaggor eller sessionstyper du vill få.

Välj sedan bara de extra inställningar du behöver: [källa och fas](#step-2--configure-source), [sessionstyp](#step-3--session-scope-optional), [meddelandefilter](#step-4--configure-filters-optional), [leveransåtgärd](#step-6--add-a-notification-action) eller [mallvariabler](#template-variables).

Se [Incident Notifications](/blueprints/incident-notifications) för härledda larm om stillastående bilar i stället för officiella meddelanden.

## Importera blueprinten {/* #import-the-blueprint */}

[![Öppna din Home Assistant-instans och visa importdialogen med blueprinten förifylld.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fraw.githubusercontent.com%2FNicxe%2Ff1_sensor%2Fmain%2Fblueprints%2Ff1_race_control_notifications.yaml)

Eller gå till **Inställningar > Automationer och scener > Blueprints** och importera manuellt med adressen:

```text
https://raw.githubusercontent.com/Nicxe/f1_sensor/main/blueprints/f1_race_control_notifications.yaml
```
---


## Installation steg för steg {/* #step-by-step-setup */}

## Skapa automationen {/* #step-1--create-an-automation-from-the-blueprint */}

1. Gå till **Inställningar > Automationer och scener > Blueprints**
2. Hitta **F1 Sensor - Race Control Notifications**
3. Klicka på **Skapa automation**

---

## Datakälla {/* #step-2--configure-source */}
:::info[Hitta rätt entiteter]
Använd dokumentationens standard-`entity_id` när du söker, till exempel `sensor.f1_race_control`, `sensor.f1_session_status` och `sensor.f1_current_session`.

Visningsnamn kan vara översatta i Home Assistant. Om du har uppgraderat från en äldre version och redan har ett annat register-ID fortsätter du välja din befintliga entitet i stället för att döpa om den för att matcha dokumentationen.
:::

| Inställning | Beskrivning |
| --- | --- |
| **Race Control Sensor** | Välj `*_race_control`-sensorn från din F1 Sensor-integration |
| **Require Active Session Phase** | Aktivera för att bara få notifieringar under särskilda sessionsfaser |
| **Session Status Sensor** | Krävs om fasfiltrering är aktiverad. Välj `*_session_status`-sensorn |
| **Active Session Phases** | Vilka faser som ska utlösa notifieringar. Standard är `live` och `suspended` |
:::info
Session Status Sensor behövs bara när **Require Active Session Phase** är på. Om du lämnar det avstängt kommer notifieringar för alla meddelanden oavsett sessionstillstånd.
:::

---

## Valfri sessionsavgränsning {/* #step-3--session-scope-optional */}

Begränsa notifieringar till särskilda sessionstyper. Det är användbart om du bara vill få Race Control-meddelanden under lopp och kval och ignorera träning.

| Inställning | Beskrivning |
| --- | --- |
| **Enable Current Session Filter** | När aktiverat skickas notifieringar bara under valda sessionstyper. Avstängt som standard |
| **Current Session Sensor** | Välj `*_current_session`-sensorn. Krävs när filtret är aktiverat |
| **Allowed Current Sessions** | Vilka sessionstyper som ska skicka notifieringar. Standard är alla sessioner |
:::info
När filtret är aktiverat kontrollerar automationen [Current Session](/entities/current-session)-sensorn för att avgöra om en notifiering ska skickas. Om aktuell session inte finns i tillåten lista blockeras notifieringen oavsett övriga filterinställningar.
:::

---

## Valfria meddelandefilter {/* #step-4--configure-filters-optional */}

Alla filter är valfria och hopfällda som standard. Lämna dem tomma för att få varje Race Control-meddelande.

| Inställning | Beskrivning |
| --- | --- |
| **Allowed Flags** | Notifiera bara för särskilda flaggtyper. Lämna tomt för alla flaggor |
| **Filter Out Blue Flags** | Hoppa över notifieringar för `BLUE`-flaggmeddelanden. Användbart om viftade blå flaggor ger för många larm |
| **Allowed Categories** | Kategorinamn separerade med kommatecken eller semikolon. Lämna tomt för alla kategorier |
| **Include Keywords** | Notifiera bara när meddelandet innehåller minst ett av orden |
| **Exclude Keywords** | Hoppa över notifieringar när meddelandet innehåller något av orden |
:::info
**Filter Out Blue Flags** tillämpas före den vanliga listan över tillåtna flaggor. Om det är aktiverat blockeras blåflaggmeddelanden även när `BLUE` ingår i **Allowed Flags**.
:::

**Tillgängliga flaggvärden:**

| Flagga | När den visas |
| --- | --- |
| `CLEAR` | Banan är fri, normala tävlingsförhållanden |
| `GREEN` | Sessionsstart eller omstart |
| `YELLOW` | Gul flagga, fara på banan |
| `DOUBLE YELLOW` | Dubbel gulflagga, betydande fara |
| `VSC` | Virtual Safety Car aktiverad |
| `SC` | Safety Car ute |
| `RED` | Röd flagga, sessionen stoppad |
| `BLUE` | Blå flagga för en förare som blir varvad |
| `WHITE` | Långsamt fordon på banan |
| `BLACK` | Förare diskvalificerad |
| `CHEQUERED` | Sessionen avslutad |

---

## Notifieringsinställningar {/* #step-5--configure-notifications */}

| Inställning | Beskrivning |
| --- | --- |
| **Title Prefix** | Text före notifieringstiteln. Standard är `F1 Race Control` |
| **Include Fields in Message** | Extra detaljer under huvudmeddelandets text |
| **Cooldown (seconds)** | Paus mellan notifieringar för att minska larmmängden. Standard är `0` (ingen paus) |
| **Notification Actions** | Lägg till en eller flera Home Assistant-åtgärder för leverans |

**Tillgängliga fält för meddelandet:**

| Fält | Innehåll |
| --- | --- |
| Category | Typen av Race Control-händelse |
| Flag | Flaggan kopplad till meddelandet |
| Scope | Hela banan eller särskild sektor/bil |
| Sector | Vilken sektor som påverkas, om tillämpligt |
| Car number | Bilnumret om meddelandet gäller en viss förare |
| UTC | Meddelandets tidsstämpel |
| Event ID | Intern händelseidentifierare |
| Session phase | Aktuell sessionsfas vid meddelandets tidpunkt |

---

## Välj en leveransåtgärd {/* #step-6--add-a-notification-action */}

Lägg till din leveransåtgärd i fältet **Notification Actions**. Nedan finns exempel för de vanligaste tjänsterna.

**Mobilappsnotifiering:**

```yaml
- service: notify.mobile_app_your_phone
  data:
    title: "{{ notification_title }}"
    message: "{{ notification_message }}"
```

**Bestående notifiering (synlig i Home Assistants gränssnitt):**

```yaml
- service: persistent_notification.create
  data:
    title: "{{ notification_title }}"
    message: "{{ notification_message }}"
```

**Text-till-tal:**

```yaml
- service: tts.speak
  target:
    entity_id: tts.home_assistant_cloud
  data:
    message: "{{ race_control_message }}"
    media_player_entity_id: media_player.living_room
```

---

## Mallvariabler {/* #template-variables */}

Följande variabler är tillgängliga i notifieringsåtgärderna:

| Variabel | Beskrivning |
| --- | --- |
| `{{ notification_title }}` | Färdig titel som kombinerar prefix och flagga |
| `{{ notification_message }}` | Färdigt meddelande med valda fält |
| `{{ race_control_message }}` | Hela Race Control-meddelandet |
| `{{ race_control_category }}` | Händelsekategori |
| `{{ race_control_flag }}` | Flaggtyp |
| `{{ race_control_scope }}` | Omfattning (bana, sektor, bil) |
| `{{ race_control_sector }}` | Berörd sektor |
| `{{ race_control_car_number }}` | Bilnummer om tillämpligt |
| `{{ race_control_utc }}` | UTC-tidsstämpel |
| `{{ race_control_event_id }}` | Händelse-ID |
| `{{ race_control_session_phase }}` | Aktuell sessionsfas |

---

## Exempelkonfigurationer {/* #example-configurations */}

### Notifiera bara vid säkerhetsbil och röd flagga {/* #notify-only-for-safety-car-and-red-flag */}

Ställ **Allowed Flags** på `SC`, `VSC` och `RED`. Lämna alla andra filter tomma.

---

### Notifiera bara under loppet {/* #notify-only-during-the-race */}

Aktivera **Require Active Session Phase**, välj din Session Status-sensor och välj `live` och `suspended`. Aktivera även **Enable Current Session Filter**, välj din Current Session-sensor och ställ **Allowed Current Sessions** på `Race`. Enbart fasfiltret matchar också andra sessionstyper.

---

### Uteslut administrativa meddelanden {/* #exclude-administrative-messages */}

Ställ **Exclude Keywords** på `clerk, official, document` för att filtrera bort hänvisningar till FIA-dokument.

---

### Slipp upprepade blåflaggsnotifieringar {/* #silence-blue-flag-spam */}

Aktivera **Filter Out Blue Flags** om du vill behålla Race Control-notifieringar för incidenter, straff och säkerhetsbil utan upprepade meddelanden om viftade blå flaggor sent i loppet.

---

## Relaterat {/* #related */}

- [Race Control-sensor](/entities/race-control)
- [Session Status-sensor](/entities/session-status)
- [Incident Notifications-blueprint](/blueprints/incident-notifications)
- [Live Delay](/features/live-delay)
- [Track Status Light-blueprint](/blueprints/track-status-light)
