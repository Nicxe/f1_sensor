---
id: replay-sync
title: "Volg het afspelen en pauzeren van je tv"
sidebar_label: Replay Sync
description: "Gebruik de Replay Sync-blueprint om F1-timing te pauzeren en te hervatten met een compatibele mediaspeler."
---

<span id="f1-replay-sync" />

Laat F1-replay de afspeel- en pauzestatus van je tv volgen nadat je de sessie handmatig hebt gesynchroniseerd. Wanneer je je primaire tv pauzeert, pauzeert de replay automatisch. Wanneer je hervat, wordt de replay hervat. Je hoeft de replay niet telkens handmatig te pauzeren en weer te starten wanneer je een pauze neemt.

De blueprint werkt met elke media player-entiteit — Apple TV, een smart-tv of elke andere speler die afspeel- en pauzestatussen rapporteert.
:::info[Replay Mode vereist]
Deze blueprint vereist dat [Replay Mode](/features/replay-mode) is ingesteld en dat er een sessie is geladen en wordt afgespeeld.
:::

---

## De blueprint importeren {/* #import-the-blueprint */}

[![Open je Home Assistant-instantie en toon het importdialoogvenster voor blueprints met een specifieke blueprint vooraf ingevuld.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fraw.githubusercontent.com%2FNicxe%2Ff1_sensor%2Fmain%2Fblueprints%2Ff1_replay_sync.yaml)

Of ga naar **Settings > Automations & Scenes > Blueprints** en importeer handmatig via de URL:

```text
https://raw.githubusercontent.com/Nicxe/f1_sensor/main/blueprints/f1_replay_sync.yaml
```

---

## Vereisten {/* #requirements */}

- F1 Sensor-integratie geïnstalleerd met Replay Mode ingeschakeld
- Een sessie geladen en klaar om af te spelen in Replay Mode
- Een tv- of media player-entiteit die `playing`- en `paused`-statussen rapporteert

---

## Instellen {/* #setup */}

### Stap 1 — Maak een automatisering vanuit de blueprint {/* #step-1--create-an-automation-from-the-blueprint */}

1. Ga naar **Settings > Automations & Scenes > Blueprints**
2. Zoek **F1 Replay Sync**
3. Klik op **Create Automation**

---

### Stap 2 — Configureer invoer {/* #step-2--configure-inputs */}

| Instelling | Beschrijving |
| --- | --- |
| **Hoofd-tv** | De mediaspeler waarop je de F1-replay bekijkt. Elke media player-entiteit werkt — Apple TV, smart-tv of vergelijkbaar |
| **F1 Replay Player** | De standaard `media_player.f1_replay_player`-entiteit uit de F1 Sensor-integratie. Als je vanaf een oudere release bent geüpgraded en al een ander registry-ID hebt, selecteer dan in plaats daarvan je bestaande replay player-entiteit |

---

## Gedrag {/* #behavior */}

De blueprint bewaakt je primaire tv op statuswijzigingen. Wanneer de tv pauzeert en de F1-replay momenteel wordt afgespeeld, wordt de replay gepauzeerd. Wanneer de tv wordt hervat en de F1-replay momenteel gepauzeerd is, wordt de replay hervat.

Elke actie controleert de huidige F1-replaystatus: tv-pauze beïnvloedt een afspelende replay; tv-afspelen hervat een gepauzeerde replay. Dit betekent ook dat het hervatten van de tv een F1-replay kan hervatten die je handmatig hebt gepauzeerd. Schakel de automatisering uit wanneer je onafhankelijke weergave wilt.

Deze blueprint laadt geen sessies, synchroniseert de afspeelposities niet en volgt geen seek op de tv. Gebruik de [afspeelbediening](/features/replay-mode#replay-seek-controls) om de posities na het zoeken opnieuw uit te lijnen.

---

## YAML-alternatief {/* #yaml-alternative */}

Voeg de volgende twee automatiseringen toe onder `automation:` in een Home Assistant-configuratie of opgenomen automatiseringsbestand, en voeg ze samen met je bestaande lijst. Dit voorbeeld volgt afspeel-/pauzewijzigingen; het komt de afspeelpositie niet automatisch overeen. Laad eerst de F1-sessie en lijn deze handmatig uit. De [Replay Sync-blueprint](/blueprints/replay-sync) biedt dezelfde basisworkflow zonder YAML te schrijven.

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

Vervang `media_player.apple_tv` door je daadwerkelijke media player-entiteit. Dit werkt met elke mediaspeler die afspeel- en pauzestatussen rapporteert.

---

## Gerelateerd {/* #related */}

- [Replay Mode](/features/replay-mode)
- [Live Delay](/features/live-delay)
