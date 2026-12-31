---
id: replay-sync
title: Följ TV:ns uppspelning och paus
sidebar_label: Replay Sync
description: Använd Replay Sync-blueprinten för att pausa och återuppta F1-timing med en kompatibel mediespelare.
---

<span id="f1-replay-sync" />

Låt F1-replay följa TV:ns uppspelnings- och paustillstånd när du har synkat sessionen manuellt. När du pausar huvud-TV:n pausas replay automatiskt. När du fortsätter återupptas replay. Du behöver inte pausa och återuppta replay manuellt varje gång du tar en paus.

Blueprinten fungerar med alla mediespelarentiteter som rapporterar uppspelning och paus – Apple TV, smart-TV eller andra spelare.
:::info[Replay Mode krävs]
Blueprinten kräver att [Replay Mode](/features/replay-mode) är inställt och att en session är laddad och spelas upp.
:::

---

## Importera blueprinten {/* #import-the-blueprint */}

[![Öppna din Home Assistant-instans och visa importdialogen med blueprinten förifylld.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fraw.githubusercontent.com%2FNicxe%2Ff1_sensor%2Fmain%2Fblueprints%2Ff1_replay_sync.yaml)

Eller gå till **Inställningar > Automationer och scener > Blueprints** och importera manuellt med adressen:

```text
https://raw.githubusercontent.com/Nicxe/f1_sensor/main/blueprints/f1_replay_sync.yaml
```

---

## Krav {/* #requirements */}

- F1 Sensor-integrationen installerad med Replay Mode aktiverat
- En session laddad och redo att spelas upp i Replay Mode
- En TV- eller mediespelarentitet som rapporterar tillstånden `playing` och `paused`

---

## Installation {/* #setup */}

### Steg 1 – Skapa en automation från blueprinten {/* #step-1--create-an-automation-from-the-blueprint */}

1. Gå till **Inställningar > Automationer och scener > Blueprints**
2. Hitta **F1 Replay Sync**
3. Klicka på **Skapa automation**

---

### Steg 2 – Konfigurera indata {/* #step-2--configure-inputs */}

| Inställning | Beskrivning |
| --- | --- |
| **Main TV** | Mediespelaren där du tittar på F1-replay. Alla mediespelarentiteter fungerar – Apple TV, smart-TV eller liknande |
| **F1 Replay Player** | Standardentiteten `media_player.f1_replay_player` från F1 Sensor-integrationen. Om du uppgraderat från en äldre version och redan har ett annat register-ID väljer du din befintliga replayspelarentitet i stället |

---

## Beteende {/* #behavior */}

Blueprinten bevakar tillståndsändringar på huvud-TV:n. När TV:n pausas och F1-replay spelas upp pausas replay. När TV:n fortsätter och replay är pausad återupptas replay.

Varje åtgärd kontrollerar aktuellt F1-replaytillstånd: TV-paus påverkar pågående replay, och TV-uppspelning återupptar pausad replay. Det betyder också att när TV:n fortsätter kan en F1-replay som du pausat manuellt återupptas. Stäng av automationen när du vill ha oberoende uppspelning.

Blueprinten laddar inte sessioner, matchar inte uppspelningspositioner och följer inte spolning på TV:n. Använd [replaykontrollerna](/features/replay-mode#replay-seek-controls) för att synka positionerna igen efter spolning.

---

## YAML-alternativ {/* #yaml-alternative */}

Lägg till följande två automationer under `automation:` i en Home Assistant-konfiguration eller inkluderad automationsfil och sammanfoga med din befintliga lista. Exemplet följer uppspelnings-/pausändringar. Det matchar inte uppspelningspositionen automatiskt. Ladda först F1-sessionen och synka manuellt. [Replay Sync-blueprinten](/blueprints/replay-sync) ger samma grundflöde utan att skriva YAML.

```yaml
automation:
  - alias: "Pause F1 replay when Apple TV pauses"
    trigger:
      - platform: state
        entity_id: media_player.apple_tv
        to: "paused"
    condition:
      - condition: state
        entity_id: media_player.f1_replay_player
        state: "playing"
    action:
      - service: media_player.media_pause
        target:
          entity_id: media_player.f1_replay_player

  - alias: "Resume F1 replay when Apple TV plays"
    trigger:
      - platform: state
        entity_id: media_player.apple_tv
        to: "playing"
    condition:
      - condition: state
        entity_id: media_player.f1_replay_player
        state: "paused"
    action:
      - service: media_player.media_play
        target:
          entity_id: media_player.f1_replay_player
```

Ersätt `media_player.apple_tv` med din faktiska mediespelarentitet. Detta fungerar med alla mediespelare som rapporterar uppspelnings- och paustillstånd.

---

## Relaterat {/* #related */}

- [Replay Mode](/features/replay-mode)
- [Live Delay](/features/live-delay)
