---
id: replay-controls
title: "Afspelbesturing"
description: "Vind Replay Mode-keuzelijsten, knoppen, media player-acties, afspeelstatussen en statusattributen."
---

Gebruik deze entiteiten om een voltooide F1-sessie te selecteren, laden en bedienen. Volg voor de normale kijkworkflow [Replay Mode](/features/replay-mode).

## Configuratie-entiteiten {/* #configuration-entities */}

| Entiteit | Doel |
| --- | --- |
| `select.f1_replay_year` | Selecteer het seizoenjaar |
| `select.f1_replay_session` | Selecteer welke sessie je wilt afspelen |
| `select.f1_replay_start_reference` | Kies waar het afspelen begint |
| `button.f1_replay_load` | Download en bereid de geselecteerde sessie voor |
| `button.f1_replay_play` | Start of hervat afspelen |
| `button.f1_replay_pause` | Pauzeer afspelen |
| `button.f1_replay_stop` | Stop afspelen en keer terug naar inactief |
| `button.f1_replay_back_30` | Ga 30 seconden terug in de replay |
| `button.f1_replay_forward_30` | Ga 30 seconden vooruit in de replay |
| `button.f1_replay_refresh` | Ververs de sessielijst |

## Media Player-entiteit {/* #media-player-entity */}

De `media_player.f1_replay_player`-entiteit biedt standaard media player-bediening voor afspelen.

**Status (enum)**
- Een van: `idle`, `buffering`, `playing`, `paused`

**Functies**
- Bediening voor afspelen, pauzeren en stoppen
- Ga naar een specifieke afspeelpositie
- Positie- en duurregistratie
- Kan worden bediend via standaard Home Assistant-media player-acties en compatibele kaarten of automatiseringen

**Attributen**

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| media_title | string | Naam van de geselecteerde sessie |
| media_position | number | Huidige positie in seconden |
| media_duration | number | Totale duur in seconden |
| replay_state | string | Herhalingsstatus (`idle`, `selected`, `loading`, `ready`, `playing`, `paused`, `seeking`) |
| selected_session | string | Naam van de geselecteerde sessie |
| selected_session_id | string | Interne sessie-ID (naar beste vermogen) |
| playback_position_s | number | Huidige positie in seconden |
| playback_remaining_s | number | Resterende tijd in seconden |
| playback_total_s | number | Totale afspeelduur in seconden |
| session_start_offset_s | number | Startoffset in seconden vanaf het onderliggende sessiearchief (naar beste vermogen) |

---

## Herhalingsstatussensor {/* #replay-status-sensor */}

De `sensor.f1_replay_status`-entiteit houdt de huidige status bij en biedt gedetailleerde attributen.

**Status (enum)**
- Een van: `idle`, `selected`, `loading`, `ready`, `playing`, `paused`, `seeking`

**Attributen**

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| selected_session | string | Naam van de geselecteerde sessie |
| download_progress | number | Downloadvoortgang in percentage (0–100) |
| download_error | string | Foutmelding als het downloaden is mislukt |
| playback_position_s | number | Huidige afspeelpositie in seconden |
| playback_position_formatted | string | Huidige positie als HH:MM:SS |
| playback_total_s | nummer | Totale afspeelduur in seconden |
| playback_total_formatted | string | Totale duur als HH:MM:SS |
| session_start_offset_s | nummer | Startoffset in seconden vanaf het onderliggende sessiearchief (naar beste kunnen) |
| gepauzeerd | boolean | Waar wanneer het afspelen gepauzeerd is |
| sessions_available | nummer | Aantal beschikbare sessies voor het geselecteerde jaar |
| selected_year | nummer | Momenteel geselecteerd jaar |
| index_year | nummer | Jaar waaruit de sessie-index is geladen (naar beste kunnen) |
| index_status | string | Indexstatus zoals `ok`, `no_data` of `error` (naar beste kunnen) |
| index_error | string | Foutdetails wanneer het ophalen van de index mislukt (naar beste kunnen) |
| sync_points | lijst | Bevestigde start van een ronde of kwalificatie-onderdeel, met een ID, type, waarde en afspeelpositie in seconden |


## Afspeelpositie en zoeken {/* #playback-position-and-seeking */}

Afspeelposities en duur zijn relatief aan de gekozen startreferentie voor afspelen. `session_start_offset_s` is de offset van het begin van de sessie in het archief; dit is niet de huidige afspeelpositie.

De mediaspeler rapporteert `buffering` tijdens het laden of zoeken. De gedetailleerde `replay_state` onderscheidt `loading` van `seeking`, en `selected` of `ready` van `idle`. Tijdens het laden of zoeken kunnen de standaard mediaposities en duur nul zijn; gebruik de replaystatus om te bepalen wat je weergeeft.

Zoeken wordt ondersteund wanneer replay `ready`, `playing` of `paused` is. Zoek bijvoorbeeld naar 90 seconden na de gekozen startreferentie:

```yaml
action: media_player.media_seek
target:
  entity_id: media_player.f1_replay_player
data:
  seek_position: 90
```

De Replay-module gebruikt `sync_points` om sessiespecifieke snelkoppelingen te bieden. Race- en sprintrace-sessies kunnen ronde-starts bieden. Kwalificatie- en sprintkwalificatie-sessies kunnen Q1–Q3- of SQ1–SQ3-starts bieden. Ontbrekende markeringen worden weggelaten in plaats van geschat.

:::warning[Terugspoelen kan gebeurtenissen herhalen]
Historische statuswijzigingen en gebeurtenissen kunnen opnieuw worden uitgezonden wanneer je terugspoelt. Op replay gebaseerde automatiseringen, lampen en meldingen kunnen opnieuw worden uitgevoerd.
:::

## Volgende stappen {/* #next-steps */}

- [Een replay laden en bekijken](/features/replay-mode)
- [Pauzeren en hervatten met je tv](/blueprints/replay-sync)
- [Komende resultaten verbergen](/features/no-spoiler-mode)
- [Replay-laden of afspelen diagnosticeren](/entities/diagnostics#replay-status)
