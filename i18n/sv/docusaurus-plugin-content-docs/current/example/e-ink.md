---
id: e-ink
title: F1 Pit Wall-skärm med e-papper
description: Bygg en separat ESPHome-skärm med tävlingsschemat från Home Assistant.
---

<span id="e-ink-display--f1-pit-wall" />

En särskild F1-schemaskärm byggd med ESPHome och e-papper. Den läser F1 Sensor-entiteter via Home Assistant och visar den kommande tävlingshelgen – bana, datum och sessionstider – i ett tydligt, ständigt synligt format som fungerar utan en aktiv skärm eller dashboard.

Detta är ett separat projekt som underhålls vid sidan av F1 Sensor och finns som en färdig ESPHome-konfiguration.
:::info[Projektets kodförråd]
Fullständig källkod, kopplingsanvisningar och konfigurationsfiler finns på:
**[github.com/Nicxe/esphome](https://github.com/Nicxe/esphome)**
:::

![F1 Pit Wall-skärm med e-papper](/img/F1_pitwall.png)

---

## Vad den visar {/* #what-it-shows */}

Skärmen är utformad som en kompakt översikt över tävlingsschemat:

- **Nästa lopp** – bannamn, landsflagga, omgångsnummer och loppets starttid i lokal tid
- **Kommande sessioner** – kval-, tränings- och sprinttider för aktuell tävlingshelg
- **Följande lopp** – en snabb översikt över de tre nästa omgångarna

Alla data kommer från entiteterna `sensor.f1_next_race` och `sensor.f1_current_season` i F1 Sensor.

---

## Vad du behöver {/* #what-you-need */}

- Projektets dokumenterade hårdvara: en Waveshare e-pappersskärm på 7,5 tum och ett ESP32-styrkort för e-papper. Kontrollera [projektets hårdvara och koppling](https://github.com/Nicxe/esphome#hardware) innan du väljer delar
- [ESPHome](https://esphome.io) installerat
- F1 Sensor-integrationen installerad och konfigurerad med sensorerna för nästa lopp och säsongen aktiverade
- Home Assistant med ESPHome-integrationen

---

## Kom igång {/* #getting-started */}

1. Öppna **[F1 Pit Board-konfigurationen](https://github.com/Nicxe/esphome/blob/master/f1pitboard.yaml)** och dess [F1-paket för Home Assistant](https://github.com/Nicxe/esphome/blob/master/packages/f1.yaml)
2. Följ anvisningarna för hårdvara och inkoppling i kodförrådet
3. Installera ESPHome-konfigurationen på enheten
4. Skärmen ansluter till Home Assistant och börjar automatiskt hämta data från F1 Sensor
:::tip
Skärmkonfigurationen innehåller schemalagda uppdateringar och en uppdateringsknapp. Kontrollera aktuell kod för tids- och strömbeteende innan du ändrar den. Att en e-papperspanel behåller en bild innebär inte att styrkortet är konfigurerat för djupsömn.
:::

---

## Relaterat {/* #related */}

- [Sensorn Nästa lopp](/entities/next-race) – skärmens huvudsakliga datakälla
- [Säsongskalender](/entities/season-calendar) – för fullständiga sessionsscheman
- [F1 Sensor-kortet](/cards/cards-overview) – för dashboards under pågående sessioner
