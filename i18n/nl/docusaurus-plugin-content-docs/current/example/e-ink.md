---
id: e-ink
title: "F1 Pit Wall e-ink-display"
description: "Bouw een apart ESPHome-display met je Home Assistant-raceschema."
---

<span id="e-ink-display--f1-pit-wall" />

Een speciaal F1-schema-display gebouwd met ESPHome en een e-ink-scherm. Het leest F1 Sensor-entiteiten via Home Assistant en toont het komende raceweekend — circuit, datum, sessietijden — in een overzichtelijke, altijd-aan weergave die werkt zonder draaiend scherm of dashboard.

Dit is een apart project dat naast F1 Sensor wordt onderhouden en beschikbaar is als een kant-en-klare ESPHome-configuratie.
:::info[Projectrepository]
Volledige broncode, bedradingsinstructies en configuratiebestanden zijn beschikbaar op:
**[github.com/Nicxe/esphome](https://github.com/Nicxe/esphome)**
:::

![F1 Pit Wall e-ink-display](/img/F1_pitwall.png)

---

## Wat het toont {/* #what-it-shows */}

Het scherm is ingedeeld als een compact overzicht van het raceschema:

- **Volgende race** — circuitnaam, landenvlag, rondnummer en starttijd van de race in lokale tijd
- **Komende sessies** — kwalificatie-, vrije training- en sprinttijden voor het huidige raceweekend
- **Volgende races** — de volgende drie rondes in één oogopslag

Alle gegevens komen uit de entiteiten `sensor.f1_next_race` en `sensor.f1_current_season` die door F1 Sensor worden geleverd.

---

## Wat je nodig hebt {/* #what-you-need */}

- De gedocumenteerde hardware van het project: een Waveshare 7,5-inch e-paper display en een ESP32 e-paper driverboard. Controleer de [projecthardware en bekabeling](https://github.com/Nicxe/esphome#hardware) voordat je onderdelen kiest
- [ESPHome](https://esphome.io) geïnstalleerd
- F1 Sensor-integratie geïnstalleerd en geconfigureerd met de volgende race- en seizoensensoren ingeschakeld
- Home Assistant met de ESPHome-integratie

---

## Aan de slag {/* #getting-started */}

1. Open de **[F1 Pit Board-configuratie](https://github.com/Nicxe/esphome/blob/master/f1pitboard.yaml)** en het [F1 Home Assistant-pakket](https://github.com/Nicxe/esphome/blob/master/packages/f1.yaml)
2. Volg de hardware-opstelling en bekabelingshandleiding in de repository
3. Flash de ESPHome-configuratie naar je apparaat
4. Het display maakt verbinding met Home Assistant en begint automatisch gegevens van F1 Sensor op te halen
:::tip
De displayconfiguratie bevat geplande verversingen en een verversknop. Controleer de huidige code voor timing en energiegedrag voordat je iets wijzigt; het feit dat een e-inkpaneel een afbeelding vasthoudt betekent niet dat de controller is geconfigureerd voor diepe slaap.
:::

---

## Gerelateerd {/* #related */}

- [Next Race-sensor](/entities/next-race) — de belangrijkste gegevensbron voor het display
- [Seizoenskalender](/entities/season-calendar) — voor volledige sessieplandata
- [F1 Sensor-kaart](/cards/cards-overview) — voor live dashboards tijdens sessies
