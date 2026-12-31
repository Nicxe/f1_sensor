---
id: replay-controls
title: Replaykontroller
description: Hitta Replay Modes väljare, knappar, mediespelaråtgärder, uppspelningstillstånd och statusattribut.
---

Använd entiteterna för att välja, ladda och styra en avslutad F1-session. För normalt tittande, följ [Replay Mode](/features/replay-mode).

## Konfigurationsentiteter {/* #configuration-entities */}

| Entitet | Syfte |
| --- | --- |
| `select.f1_replay_year` | Välj säsongsår |
| `select.f1_replay_session` | Välj session att spela upp |
| `select.f1_replay_start_reference` | Välj var uppspelningen börjar |
| `button.f1_replay_load` | Ladda ned och förbered vald session |
| `button.f1_replay_play` | Starta eller återuppta uppspelning |
| `button.f1_replay_pause` | Pausa uppspelning |
| `button.f1_replay_stop` | Stoppa uppspelning och återgå till vila |
| `button.f1_replay_back_30` | Flytta replay 30 sekunder bakåt |
| `button.f1_replay_forward_30` | Flytta replay 30 sekunder framåt |
| `button.f1_replay_refresh` | Uppdatera sessionslistan |

## Mediespelarentitet {/* #media-player-entity */}

Entiteten `media_player.f1_replay_player` erbjuder vanliga mediespelarkontroller för replay.

**Tillstånd (enum)**
- Ett av: `idle`, `buffering`, `playing`, `paused`

**Funktioner**
- Kontroller för spela, pausa och stoppa
- Förflyttning till en viss uppspelningsposition
- Spårning av position och längd
- Kan styras via vanliga Home Assistant-mediespelaråtgärder och kompatibla kort eller automationer

**Attribut**

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| media_title | string | Namn på vald session |
| media_position | number | Aktuell position i sekunder |
| media_duration | number | Total längd i sekunder |
| replay_state | string | Replaytillstånd (`idle`, `selected`, `loading`, `ready`, `playing`, `paused`, `seeking`) |
| selected_session | string | Namn på vald session |
| selected_session_id | string | Intern sessionsidentifierare (så långt det går att fastställa) |
| playback_position_s | number | Aktuell position i sekunder |
| playback_remaining_s | number | Återstående tid i sekunder |
| playback_total_s | number | Total uppspelningslängd i sekunder |
| session_start_offset_s | number | Startförskjutning i sekunder i det underliggande sessionsarkivet (så långt det går att fastställa) |

---

## Replay Status-sensor {/* #replay-status-sensor */}

Entiteten `sensor.f1_replay_status` följer aktuellt tillstånd och ger detaljerade attribut.

**Tillstånd (enum)**
- Ett av: `idle`, `selected`, `loading`, `ready`, `playing`, `paused`, `seeking`

**Attribut**

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| selected_session | string | Namn på vald session |
| download_progress | number | Nedladdningsförlopp i procent (0–100) |
| download_error | string | Felmeddelande om nedladdningen misslyckades |
| playback_position_s | number | Aktuell uppspelningsposition i sekunder |
| playback_position_formatted | string | Aktuell position som HH:MM:SS |
| playback_total_s | number | Total uppspelningslängd i sekunder |
| playback_total_formatted | string | Total längd som HH:MM:SS |
| session_start_offset_s | number | Startförskjutning i sekunder i det underliggande sessionsarkivet (så långt det går att fastställa) |
| paused | boolean | True när uppspelningen är pausad |
| sessions_available | number | Antal tillgängliga sessioner för valt år |
| selected_year | number | Aktuellt valt år |
| index_year | number | År som sessionsindexet laddades från (så långt det går att fastställa) |
| index_status | string | Indexstatus som `ok`, `no_data` eller `error` (så långt det går att fastställa) |
| index_error | string | Feldetaljer när indexhämtning misslyckas (så långt det går att fastställa) |
| sync_points | list | Verifierade varv- eller kvaldelsstarter med ID, typ, värde och uppspelningsposition i sekunder |


## Uppspelningsposition och förflyttning {/* #playback-position-and-seeking */}

Uppspelningsposition och längd är relativa till vald startreferens. `session_start_offset_s` är sessionsstartens förskjutning i arkivet, inte aktuell uppspelningsposition.

Mediespelaren rapporterar `buffering` under laddning eller förflyttning. Det detaljerade `replay_state` skiljer `loading` från `seeking` och `selected` eller `ready` från `idle`. Under laddning eller förflyttning kan vanlig medieposition och längd vara noll. Använd replaytillståndet för att avgöra vad som ska visas.

Förflyttning stöds när replay är `ready`, `playing` eller `paused`. Flytta exempelvis till 90 sekunder efter vald startreferens:

```yaml
action: media_player.media_seek
target:
  entity_id: media_player.f1_replay_player
data:
  seek_position: 90
```

Replay-modulen använder `sync_points` för sessionsspecifika genvägar. Lopp och sprint kan ge varvstarter. Kval och sprintkval kan ge Q1–Q3- eller SQ1–SQ3-starter. Saknade markörer utelämnas i stället för att uppskattas.

:::warning[Tillbakaspolning kan upprepa händelser]
Historiska tillståndsändringar och händelser kan skickas igen när du spolar tillbaka. Replaydrivna automationer, lampor och notifieringar kan köras igen.
:::

## Nästa steg {/* #next-steps */}

- [Ladda och titta på replay](/features/replay-mode)
- [Pausa och fortsätt med din TV](/blueprints/replay-sync)
- [Håll kommande resultat dolda](/features/no-spoiler-mode)
- [Felsök replayladdning eller uppspelning](/entities/diagnostics#replay-status)
