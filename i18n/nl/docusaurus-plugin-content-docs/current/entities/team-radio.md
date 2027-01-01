---
id: team-radio
title: "Team Radio"
description: "Vind het laatst gepubliceerde radioclip en recente berichten voor de geselecteerde sessie."
keywords: ["sensor.f1_team_radio", "audio clips recording"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Vind het laatst gepubliceerde radioclip en recente berichten voor de geselecteerde sessie.

:::warning[Experimentele transcriptie]
[Transcriptie](/features/team-radio-transcription) stuurt audio alleen naar je AI-provider wanneer je de actie uitvoert. Het is getest met Google Gemini AI Task en kan veranderen. Je bent verantwoordelijk voor de API-sleutel, de voorwaarden van de provider en eventuele kosten.
:::

<EntityMeta id="team-radio" />

<span id="state-and-attributes"></span>

:::info[Replay Mode of F1TV Auth live timing]
Deze entiteit blijft geregistreerd in Home Assistant. Hij wordt bijgewerkt in [Replay Mode](/features/replay-mode) en kan worden bijgewerkt tijdens live sessies wanneer [F1TV Auth](/features/f1tv-auth) is gekoppeld met een geldig token en live teamradiogegevens beschikbaar zijn.
:::

Laatste geselecteerde teamradioclip met een doorlopende geschiedenis. Dit is niet de volledige ruwe driver-radiostream; het volgt de Team Radio-clips die Formula 1 voor de sessie publiceert.

## Status {/* #state */}

- ISO-8601-tijdstempel van de meest recente radioclip, of `unknown` wanneer er geen beschikbaar zijn.

**Voorbeeld**
```text
2026-07-05T14:01:01+00:00
```

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `utc` | string | ISO-8601-tijdstempel van de radioclip |
| `received_at` | string | ISO-8601-tijdstempel waarop Home Assistant het bericht ontving |
| `racing_number` | string | Startnummer van de coureur |
| `driver_tla` | string | Drieletterige coureurcode, zoals `NOR` of `HAM` |
| `driver_name` | string | Volledige naam van de coureur uit de live timing-feed |
| `team_name` | string | Teamnaam uit de live timing-feed |
| `team_color` | string | Teamkleur als hexadecimale waarde die begint met `#` |
| `path` | string | Relatief pad naar het audiobestand |
| `clip_url` | string | Volledige URL naar de audioclip wanneer beschikbaar |
| `sequence` | number | Berichtenteller voor deduplicatie |
| `transcription_status` | string | `processing`, `completed`, of `failed` nadat de transcriptieactie is gebruikt |
| `transcription_text` | string | Volledige Engelse transcriptie wanneer beschikbaar |
| `transcription_segments` | lijst | Gesproken beurten anoniem gelabeld als spreker `A`, `B`, of `unknown` |
| `transcription_ai_task_entity_id` | string | AI Taak-entiteit die de transcriptie heeft geproduceerd |
| `transcription_generated_at` | string | ISO-8601 tijdstempel wanneer de transcriptie is voltooid of mislukt |
| `transcription_error` | string | Korte foutmelding wanneer de transcriptie is mislukt |
| `raw_message` | object | Ruwe teamradio-opname uit de timingfeed |
| `history` | lijst | Doorlopende lijst met recente radiofragmenten, maximaal 20 items |

### `history` items {/* #history-entries */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `utc` | string | ISO-8601 tijdstempel van het radiofragment |
| `racing_number` | string | Autonummer van de coureur |
| `driver_tla` | string | Drierletterige coureurcode |
| `driver_name` | string | Volledige naam van de coureur |
| `team_name` | string | Teamnaam |
| `team_color` | string | Teamkleur als hexadecimale waarde beginnend met `#` |
| `path` | string | Relatief pad naar het audiobestand |
| `clip_url` | string | Volledige URL naar het audiofragment wanneer beschikbaar |

Je kunt `racing_number`, `driver_tla` of `team_name` gebruiken in sjablonen en automatiseringen om berichten van een specifieke coureur of een specifiek team te selecteren. De coureurcode kan worden afgelezen uit de bestandsnaam van het audiobestand wanneer de gegevens van de coureur later binnenkomen. Andere identiteitsvelden blijven `null` wanneer Formula 1 deze niet verstrekt.

<span id="experimental-transcription"></span>
<span id="before-you-start"></span>
<span id="transcribe-the-latest-clip"></span>
<span id="view-the-result"></span>
<span id="cost-privacy-and-limitations"></span>
<span id="troubleshooting"></span>

## Transcribatiegids {/* #transcription-guide */}

Gebruik [Een teamradiofragment transcriberen](/features/team-radio-transcription) voor de volledige opzet, actievoorbeelden, weergave van sprekerbeurten, kosten, privacy, cachegedrag en probleemoplossing. De experimentele actie accepteert alleen het laatst gepubliceerde fragment en vereist de Team Radio-entiteit en een ondersteunde AI Taak-entiteit.

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="team-radio" />
