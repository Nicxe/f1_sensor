---
id: incident-notifications
title: Incidentnotifieringar
description: Ställ in filtrerade Home Assistant-notifieringar för sannolika stillastående bilar och bekräftade incidentuppdateringar.
---

Få notifieringar om sannolika stillastående bilar och banincidenter utan att skriva YAML. Blueprinten lyssnar på `f1_sensor_incident`-händelser och använder försiktiga standardval så att normal träningskörning och tidiga kandidatsignaler inte skapar onödiga larm.

För funktionens fullständiga beteende, se [Incident Detection](/features/incident-detection).

:::warning[Ingen kraschdetektering]
Notifieringarna betyder att F1 Sensor upptäckt en sannolik stillastående bil eller banincident. De garanterar inte att en krasch inträffat.
:::

:::tip[Synka med din TV]
Ställ in [Live Delay](/features/live-delay) så att det matchar sändningsfördröjningen och notifieringarna kommer vid rätt ögonblick.
:::

---

## Krav {/* #requirements */}

- F1 Sensor-integrationen installerad med livedata aktiverat
- Minst en notifieringstjänst tillgänglig i Home Assistant
- Händelsen `f1_sensor_incident` tillgänglig under live- eller replaysessioner

---

## Första fungerande notifieringen {/* #first-working-notification */}

1. Importera blueprinten och skapa en automation.
2. Konfigurera en notifieringstjänst eller ett notify-entitetsmål.
3. Behåll standardfiltren för medium/high säkerhetsgrad, Race/Sprint/Qualifying och kandidater avstängda vid första installationen.
4. Spara och kontrollera sedan automationsspårningen efter en matchande incidenthändelse. Ingen notifiering förväntas innan en händelse passerar filtren.

Valfria villkor för närvaro, TV och tysta timmar förklaras efter grundinställningen.

## Importera blueprinten {/* #import-the-blueprint */}

[![Öppna din Home Assistant-instans och visa importdialogen med blueprinten förifylld.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fraw.githubusercontent.com%2FNicxe%2Ff1_sensor%2Fmain%2Fblueprints%2Ff1_incident_notifications.yaml)

Eller gå till **Inställningar > Automationer och scener > Blueprints** och importera manuellt med adressen:

```text
https://raw.githubusercontent.com/Nicxe/f1_sensor/main/blueprints/f1_incident_notifications.yaml
```

---


## Installation steg för steg {/* #step-by-step-setup */}

### Steg 1 – Skapa en automation från blueprinten {/* #step-1---create-an-automation-from-the-blueprint */}

1. Gå till **Inställningar > Automationer och scener > Blueprints**
2. Hitta **F1 Sensor - Incident Notifications**
3. Klicka på **Skapa automation**

### Steg 2 – Välj notifieringsmål {/* #step-2---choose-notification-targets */}

Konfigurera minst ett mål i avsnittet **Notification Targets**.

| Inställning | Exempel | Beskrivning |
| --- | --- | --- |
| **Notify Services** | `notify.mobile_app_your_phone` | Ange ett eller flera tjänstenamn separerade med kommatecken eller semikolon |
| **Notify Entity Targets** | `notify.your_device` | Välj en eller flera notify-entiteter som stöder `notify.send_message` |

Du kan använda endera metoden eller kombinera dem. Automationen skickar inget förrän minst ett notifieringsmål har konfigurerats.

### Steg 3 – Granska filter {/* #step-3---review-filters */}

Standardfiltren är avsiktligt försiktiga.

| Inställning | Standard | Beskrivning |
| --- | --- | --- |
| **Minimum Confidence** | Medium | Notifiera om incidenter med medelhög och hög säkerhetsgrad |
| **Session Types** | Race, Sprint, Qualifying | Uteslut Practice-, Testing- och Unknown-sessioner |
| **Notify Candidate Events** | Off | Ignorera tidigare och mindre säkra kandidathändelser |
| **Notify When Cleared** | Off | Skicka ingen separat uppdatering när incidenten avslutas |
| **Title Prefix** | `F1 Incident Alert` | Ange notifieringstiteln som visas före säkerhetsgraden |

Träningspass kan innehålla installationsvarv, garagearbete, långsam körning och testprocedurer. Aktivera Practice bara om du accepterar fler larm, eller kräv säkerhetsgraden `high` för träning.

Om du aktiverar kandidathändelser kan vissa larm komma från bilrörelsedata via F1TV Auth kopplade till gul flagga, Virtual Safety Car, Safety Car eller röd flagga. Hantera larmen försiktigt eftersom de kommer tidigare än bekräftat underlag från publik timing eller Race Control.

När Track Map-platsdata finns kan händelsen innehålla en valfri platssammanfattning, exempelvis `on track, approximate track section 2 of 3`. Dessa avsnitt delar bankonturen i tredjedelar. De är inte officiella timingsektorer. Blueprinten kan inkludera sammanfattningen i notifieringstexten, men Track Map och F1TV Auth krävs inte för grundflödet för incidentlarm.

Publika bekräftade incidentlarm fungerar utan F1TV Auth. F1TV Auth kan förbättra kandidatsignaler, och Track Map kan förbättra platskontext när aktuella positionsdata finns.

Notifieringstjänster som stöds får en stabil tagg baserad på `incident_id`. Det låter senare uppdateringar ersätta befintlig notifiering i stället för att skapa en dubblett.

### Steg 4 – Lägg till aktiveringsvillkor {/* #step-4---add-activation-conditions */}

Aktiveringsvillkor är valfria. Lämna dem tomma om incidentnotifieringar alltid ska använda filtren ovan.

| Inställning | Standard | Beskrivning |
| --- | --- | --- |
| **Presence Devices** | Tomt | Om angivet måste minst en vald enhetsspårare vara `home` |
| **Media Player Gate** | Tomt | Om angivet måste vald mediespelare vara `on`, `idle` eller `playing` |
| **Enable Do Not Disturb Window** | Off | Blockerar incidentnotifieringar under angivet tidsfönster |
| **DND Start Time** | `23:00:00` | Start på det tysta tidsfönstret |
| **DND End Time** | `07:00:00` | Slut på det tysta tidsfönstret |
| **Activation Condition** | Tomt | Extra Home Assistant-villkor som måste uppfyllas innan notifiering skickas |

Använd aktiveringsvillkor när du bara vill ha incidentlarm medan någon är hemma, en Formel 1-skärm är aktiv eller utanför tysta timmar.

## Kontrollera automationen {/* #check-your-automation */}

Spara automationen, bekräfta att den är aktiverad och granska spårningen efter en matchande incidenthändelse. Ett tyst notifieringsmål är normalt när ingen händelse passerar säkerhetsgrads- och sessionsfiltren. Du kan kontrollera [incidenthändelsens nyttolast](/entities/events#on-track-incident) oberoende av notifieringsåtgärden.

## Notifieringarnas formulering {/* #notification-wording */}

Blueprintmeddelanden använder neutrala formuleringar som:

```text
Possible on-track incident: GAS stopped
Session: Race
Location: on track, sector 2
```

Undvik formuleringar som ”krasch” om inte Race Control uttryckligen använder det ordet i meddelandet du skickar.

---

## Relaterat {/* #related */}

- [Den binära sensorn On-track Incident](/entities/on-track-incident)
- [Incident Detection](/features/incident-detection)
- [Incidenthändelser](/entities/events#on-track-incident)
- [Race Control-notifieringar](/blueprints/race-control-notifications)
- [Live Delay](/features/live-delay)
