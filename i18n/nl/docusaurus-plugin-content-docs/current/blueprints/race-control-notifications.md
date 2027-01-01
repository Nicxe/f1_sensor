---
id: race-control-notifications
title: "Race Control-meldingen ontvangen"
sidebar_label: "Race Control-meldingen"
description: "Officiële Race Control-berichten doorsturen en filteren op vlag, sessie en meldingstarget."
---

<span id="race-control-notifications" />

Ontvang gepubliceerde Race Control-berichten — vlagwisselingen, safetycar-deployments, straffen, incidentmeldingen en meer.

Deze blueprint luistert naar de [Race Control-sensor](/entities/race-control) en stuurt berichten door naar elke meldingsservice die je kiest. Alle filtering is optioneel, zodat je eenvoudig kunt beginnen en later kunt verfijnen.
:::tip[Synchroniseer met je tv]
Om meldingen op het juiste moment te ontvangen, configureer je de [Live Delay](/features/live-delay) zodat deze overeenkomt met je uitzendvertraging.
:::
:::info[Race Control versus incidentmeldingen]
Race Control-meldingen sturen officiële berichten door. Gebruik voor neutrale meldingen over waarschijnlijk stilgevallen auto’s met zekerheid en incidentfasen de blueprint [Incidentmeldingen](/blueprints/incident-notifications).
:::

---


## Vereisten {/* #requirements */}

- F1 Sensor-integratie geïnstalleerd en geconfigureerd met livegegevens ingeschakeld
- Ten minste één meldingsservice beschikbaar in Home Assistant (mobiele app, persistente melding, TTS, enz.)

---

## Eerste werkende melding {/* #first-working-notification */}

1. Importeer de blueprint en maak een automatisering aan.
2. Selecteer je Race Control-sensor.
3. Configureer één ondersteunde notificatiedoel of actie.
4. Sla de filters hieronder op en controleer ze. Begin alleen met de vlaggen of sessietypen die je wilt ontvangen.

Kies vervolgens alleen de extra instellingen die je nodig hebt: [bron en fase](#step-2--configure-source), [sessietype](#step-3--session-scope-optional), [berichtfilters](#step-4--configure-filters-optional), [meldingsactie](#step-6--add-a-notification-action) of [sjabloonvariabelen](#template-variables).

Zie [Incident Notifications](/blueprints/incident-notifications) voor afgeleide waarschuwingen voor gestopte auto’s in plaats van officiële berichten.

## Importeer de Blueprint {/* #import-the-blueprint */}

[![Open je Home Assistant-instantie en toon het importdialoogvenster voor de blueprint met een specifieke blueprint al ingevuld.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fraw.githubusercontent.com%2FNicxe%2Ff1_sensor%2Fmain%2Fblueprints%2Ff1_race_control_notifications.yaml)

Of ga naar **Settings > Automations & Scenes > Blueprints** en importeer handmatig met de URL:

```text
https://raw.githubusercontent.com/Nicxe/f1_sensor/main/blueprints/f1_race_control_notifications.yaml
```
---


## Stap-voor-stap installatie {/* #step-by-step-setup */}

## Maak de automatisering aan {/* #step-1--create-an-automation-from-the-blueprint */}

1. Ga naar **Settings > Automations & Scenes > Blueprints**
2. Zoek **F1 Sensor - Race Control Notifications**
3. Klik op **Create Automation**

---

## Gegevensbron {/* #step-2--configure-source */}
:::info[De juiste entiteiten vinden]
Gebruik de standaard `entity_id` uit de documentatie wanneer je zoekt, bijvoorbeeld `sensor.f1_race_control`, `sensor.f1_session_status` en `sensor.f1_current_session`.

Weergavenamen kunnen in Home Assistant vertaald zijn. Als je bent geüpgraded vanaf een oudere release en al een andere registry-ID hebt, blijf dan je bestaande entiteit selecteren in plaats van te proberen deze te hernoemen zodat hij overeenkomt met de documentatie.
:::

| Instelling | Beschrijving |
| --- | --- |
| **Race Control Sensor** | Selecteer de `*_race_control` sensor uit je F1 Sensor-integratie |
| **Actieve sessiefase vereisen** | Schakel dit in om alleen meldingen te ontvangen tijdens specifieke sessiefasen |
| **Sessiestatussensor** | Vereist als je fasefiltering inschakelt — selecteer de `*_session_status` sensor |
| **Actieve sessiefasen** | Welke fasen meldingen moeten activeren. Standaard `live` en `suspended` |
:::info
De Sessiestatussensor is alleen nodig wanneer **Actieve sessiefase vereisen** is ingeschakeld. Als je dit uit laat, komen meldingen voor alle berichten binnen, ongeacht de sessiestatus.
:::

---

## Optionele sessie-afbakening {/* #step-3--session-scope-optional */}

Beperk meldingen tot specifieke sessietypen. Dit is handig als je alleen race control-berichten wilt ontvangen tijdens de Race- en Kwalificatiesessies, terwijl je Vrije Training-sessies negeert.

| Instelling | Beschrijving |
| --- | --- |
| **Filter voor huidige sessie inschakelen** | Wanneer ingeschakeld, worden meldingen alleen verzonden tijdens de geselecteerde sessietypen. Standaard uitgeschakeld |
| **Sensor voor huidige sessie** | Selecteer de `*_current_session` sensor. Vereist wanneer het filter is ingeschakeld |
| **Toegestane huidige sessies** | Welke sessietypen meldingen moeten verzenden. Standaard alle sessies |
:::info
Wanneer dit filter is ingeschakeld, controleert de automatisering de [Current Session](/entities/current-session)-sensor om te bepalen of een melding moet worden verzonden. Als de huidige sessie niet in de toegestane lijst staat, wordt de melding onderdrukt, ongeacht andere filterinstellingen.
:::

---

## Optionele berichtfilters {/* #step-4--configure-filters-optional */}

Alle filters zijn optioneel en standaard samengevouwen. Laat ze leeg om elk race control-bericht te ontvangen.

| Instelling | Beschrijving |
| --- | --- |
| **Toegestane vlaggen** | Meld alleen voor specifieke vlagtypen. Laat leeg om alle vlaggen toe te staan |
| **Blauwe vlaggen filteren** | Sla meldingen voor `BLUE`-vlagberichten over. Handig als gezwaaide blauwe vlaggen te veel ruis veroorzaken |
| **Toegestane categorieën** | Komma- of puntkomma-gescheiden categorienamen. Laat leeg om alle categorieën toe te staan |
| **Trefwoorden opnemen** | Meld alleen wanneer het bericht ten minste één van deze woorden bevat |
| **Trefwoorden uitsluiten** | Sla meldingen over wanneer het bericht een van deze woorden bevat |
:::info
**Blauwe vlaggen filteren** wordt toegepast vóór de standaard allowlist voor vlaggen. Als je dit inschakelt, worden berichten met blauwe vlaggen onderdrukt, zelfs wanneer `BLUE` is opgenomen in **Toegestane vlaggen**.
:::

**Beschikbare vlagwaarden:**

| Vlag | Wanneer het verschijnt |
| --- | --- |
| `CLEAR` | Baan is vrij, normale raceomstandigheden |
| `GREEN` | Start of herstart van de sessie |
| `YELLOW` | Gele vlag, waarschuwing op de baan |
| `DOUBLE YELLOW` | Dubbele gele vlag, aanzienlijk gevaar |
| `VSC` | Virtuele Safety Car ingezet |
| `SC` | Safety Car ingezet |
| `RED` | Rode vlag, sessie gestopt |
| `BLUE` | Blauwe vlag getoond aan een coureur die op een ronde achterstand staat |
| `WHITE` | Langzaam voertuig op de baan |
| `BLACK` | Coureur gediskwalificeerd |
| `CHEQUERED` | Sessie beëindigd |

---

## Meldingsinstellingen {/* #step-5--configure-notifications */}

| Instelling | Beschrijving |
| --- | --- |
| **Titelvoorvoegsel** | Tekst die vóór de titel van de melding wordt geplaatst. Standaard `F1 Race Control` |
| **Velden opnemen in bericht** | Extra details onder de hoofdtekst van het bericht |
| **Cooldown (seconden)** | Pauze tussen meldingen om alarmspam te verminderen. Standaard `0` (geen cooldown) |
| **Meldingsacties** | Voeg een of meer Home Assistant-acties toe voor bezorging |

**Beschikbare velden voor de berichttekst:**

| Veld | Wat het bevat |
| --- | --- |
| Categorie | Het type racecontrolgebeurtenis |
| Vlag | De vlag die aan het bericht is gekoppeld |
| Bereik | Voor het hele circuit of een specifieke sector/wagen |
| Sector | Welke sector is getroffen (indien van toepassing) |
| Wagennummer | Het wagennummer als het bericht een specifieke coureur target |
| UTC | Tijdstempel van het bericht |
| Gebeurtenis-ID | Interne gebeurtenisidentifier |
| Sessiephase | Huidige sessiephase op het moment van het bericht |

---

## Kies een leveringsactie {/* #step-6--add-a-notification-action */}

Voeg in het veld **Notification Actions** je leveringsactie toe. Hieronder staan voorbeelden voor de meest voorkomende services.

**Melding in mobiele app:**

```yaml
- service: notify.mobile_app_your_phone
  data:
    title: "{{ notification_title }}"
    message: "{{ notification_message }}"
```

**Persistente melding (zichtbaar in de Home Assistant-interface):**

```yaml
- service: persistent_notification.create
  data:
    title: "{{ notification_title }}"
    message: "{{ notification_message }}"
```

**Tekst-naar-spraak:**

```yaml
- service: tts.speak
  target:
    entity_id: tts.home_assistant_cloud
  data:
    message: "{{ race_control_message }}"
    media_player_entity_id: media_player.living_room
```

---

## Sjabloonvariabelen {/* #template-variables */}

De volgende variabelen zijn beschikbaar binnen je meldingsacties:

| Variabele | Beschrijving |
| --- | --- |
| `{{ notification_title }}` | Klaar-voor-gebruik titel die prefix en vlag combineert |
| `{{ notification_message }}` | Klaar-voor-gebruik bericht met geselecteerde velden |
| `{{ race_control_message }}` | De volledige tekst van het racecontrolbericht |
| `{{ race_control_category }}` | Gebeurteniscategorie |
| `{{ race_control_flag }}` | Vlagtype |
| `{{ race_control_scope }}` | Bereik (circuit, sector, wagen) |
| `{{ race_control_sector }}` | Getroffen sector |
| `{{ race_control_car_number }}` | Wagennummer indien van toepassing |
| `{{ race_control_utc }}` | UTC-tijdstempel |
| `{{ race_control_event_id }}` | Gebeurtenis-ID |
| `{{ race_control_session_phase }}` | Huidige sessiephase |

---

## Voorbeeldconfiguraties {/* #example-configurations */}

### Alleen melden bij safety car en rode vlag {/* #notify-only-for-safety-car-and-red-flag */}

Stel **Allowed Flags** in op `SC`, `VSC` en `RED`. Laat alle andere filters leeg.

---

### Alleen tijdens de race notificeren {/* #notify-only-during-the-race */}

Schakel **Require Active Session Phase** in, selecteer je Session Status-sensor en kies `live` en `suspended`. Schakel ook **Enable Current Session Filter** in, selecteer je Current Session-sensor en stel **Allowed Current Sessions** in op `Race`. De fasefilter alleen komt ook overeen met andere sessietypen.

---

### Administratieve berichten uitsluiten {/* #exclude-administrative-messages */}

Stel **Exclude Keywords** in op `clerk, official, document` om FIA-documentverwijzingen eruit te filteren.

---

### Blauwe vlag-spam dempen {/* #silence-blue-flag-spam */}

Schakel **Filter Out Blue Flags** in als je Race Control-meldingen voor incidenten, straffen en safetycar-situaties wilt behouden zonder herhaalde berichten over gezwaaide blauwe vlaggen aan het einde van de race te ontvangen.

---

## Gerelateerd {/* #related */}

- [Race Control-sensor](/entities/race-control)
- [Session Status-sensor](/entities/session-status)
- [Incident Notifications-blueprint](/blueprints/incident-notifications)
- [Live Delay](/features/live-delay)
- [Track Status Light-blueprint](/blueprints/track-status-light)
