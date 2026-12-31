---
id: team-radio
title: "Stallradio"
description: "Hitta det senast publicerade radioklippet och de senaste meddelandena för den valda sessionen."
keywords: ["sensor.f1_team_radio", "audio clips recording"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Hitta det senast publicerade radioklippet och de senaste meddelandena för den valda sessionen.

:::warning[Experimentell transkribering]
[Transkribering](/features/team-radio-transcription) skickar ljud till din AI-leverantör endast när du kör åtgärden. Den har testats med Google Gemini AI Task och kan ändras. Du ansvarar för API-nyckeln, leverantörens villkor och eventuella avgifter.
:::

<EntityMeta id="team-radio" />

<span id="state-and-attributes"></span>

:::info[Replay Mode eller livetidtagning med F1TV Auth]
Denna entitet förblir registrerad i Home Assistant. Den uppdateras i [Replay Mode](/features/replay-mode) och kan uppdateras under livesessioner när [F1TV Auth](/features/f1tv-auth) har en giltig token och stallradiodata finns i realtid.
:::

Senaste utvalda stallradioklippet med löpande historik. Detta är inte förarnas fullständiga råa radioflöde; det följer de stallradioklipp som Formula 1 publicerar för sessionen.

## Tillstånd {/* #state */}

- ISO-8601-tidsstämpel för det senaste radioklippet, eller `unknown` när inget finns.

**Exempel**
```text
2026-07-05T14:01:01+00:00
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `utc` | sträng | ISO-8601-tidsstämpel för radioklippet |
| `received_at` | sträng | ISO-8601-tidsstämpel när Home Assistant tog emot meddelandet |
| `racing_number` | sträng | Förarens startnummer |
| `driver_tla` | sträng | Förarkod med tre bokstäver, till exempel `NOR` eller `HAM` |
| `driver_name` | sträng | Fullständigt förarnamn från livetidtagningen |
| `team_name` | sträng | Stallnamn från livetidtagningen |
| `team_color` | sträng | Stallfärg som hexadecimalt värde som börjar med `#` |
| `path` | sträng | Relativ sökväg till ljudfilen |
| `clip_url` | sträng | Fullständig URL till ljudklippet när tillgänglig |
| `sequence` | tal | Meddelanderäknare för deduplicering |
| `transcription_status` | sträng | `processing`, `completed` eller `failed` efter att transkriberingsåtgärden har använts |
| `transcription_text` | sträng | Fullständig engelsk transkribering när tillgänglig |
| `transcription_segments` | lista | Talarturer anonymt märkta som talare `A`, `B` eller `unknown` |
| `transcription_ai_task_entity_id` | sträng | AI Task-entiteten som skapade transkriberingen |
| `transcription_generated_at` | sträng | ISO-8601-tidsstämpel när transkriberingen slutfördes eller misslyckades |
| `transcription_error` | sträng | Kort felmeddelande när transkriberingen misslyckades |
| `raw_message` | objekt | Rå stallradioinspelning från tidtagningsflödet |
| `history` | lista | Löpande lista med senaste radioklipp, upp till 20 poster |

### Poster i `history` {/* #history-entries */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `utc` | sträng | ISO-8601-tidsstämpel för radioklippet |
| `racing_number` | sträng | Förarens startnummer |
| `driver_tla` | sträng | Förarkod med tre bokstäver |
| `driver_name` | sträng | Fullständigt förarnamn |
| `team_name` | sträng | Stallnamn |
| `team_color` | sträng | Stallfärg som hexadecimalt värde som börjar med `#` |
| `path` | sträng | Relativ sökväg till ljudfilen |
| `clip_url` | sträng | Fullständig URL till ljudklippet när tillgänglig |

Du kan använda `racing_number`, `driver_tla` eller `team_name` i mallar och automationer för att välja meddelanden från en viss förare eller ett visst stall. Förarkoden kan läsas från ljudfilens namn när föraruppgifter kommer sent. Övriga identitetsfält förblir `null` när Formula 1 inte tillhandahåller dem.

<span id="experimental-transcription"></span>
<span id="before-you-start"></span>
<span id="transcribe-the-latest-clip"></span>
<span id="view-the-result"></span>
<span id="cost-privacy-and-limitations"></span>
<span id="troubleshooting"></span>

## Transkriberingsguide {/* #transcription-guide */}

Se [Transkribera ett stallradioklipp](/features/team-radio-transcription) för fullständig konfiguration, åtgärdsexempel, visning av talarturer, kostnad, integritet, cachebeteende och felsökning. Den experimentella åtgärden accepterar endast det senast publicerade klippet och kräver entiteten Stallradio samt en AI Task-entitet som stöds.

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="team-radio" />
