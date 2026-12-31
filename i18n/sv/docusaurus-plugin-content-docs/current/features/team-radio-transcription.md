---
id: team-radio-transcription
title: Transkribera ett teamradioklipp
sidebar_label: Radiotranskribering
description: Transkribera det senaste Team Radio-klippet manuellt med en Google Gemini AI Task-entitet, med instruktioner för konfiguration, kostnad, integritet och felsökning.
---

Transkribera det senast publicerade Team Radio-klippet på engelska. Talarbeteckningarna `A` och `B` skiljer röster åt utan att identifiera föraren eller ingenjören.

:::warning[Kostnad och integritet]
När du kör åtgärden skickas klippet till din AI-leverantör. Du ansvarar för API-nyckeln, leverantörens villkor och eventuella avgifter.
:::

## Experimentell transkribering {/* #experimental-transcription */}

F1 Sensor använder åtgärden `f1_sensor.transcribe_team_radio`. Den körs bara på begäran. Det experimentella gränssnittet kan ändras.

### Innan du börjar {/* #before-you-start */}

Aktivera sensorn **Team Radio** i integrationens alternativ för transkribering. Automatiska kortdata kan visa klipp utan sensorn, men den nuvarande transkriberingsåtgärden och kortets kommando **Transcribe** riktar sig till en sensorentitet.

1. Skapa en Gemini API-nyckel i [Google AI Studio](https://aistudio.google.com/app/apikey).
2. Öppna **Inställningar** > **Enheter och tjänster** > **Lägg till integration** i Home Assistant och lägg till **Google Gemini**.
3. Behåll den rekommenderade konfigurationen eller skapa en underpost för **AI Task**. Home Assistant skapar då en entitet liknande `ai_task.google_ai_task`.
4. Vänta på ett live- eller reprisklipp med teamradio. Din teamradioentitet måste ha attributet `clip_url` innan klippet kan transkriberas.

Endast Google Gemini AI Task stöds i den här experimentella implementationen. Andra AI Task-leverantörer kan väljas i gränssnittet, men har inte validerats för MP3-transkribering.

### Transkribera det senaste klippet {/* #transcribe-the-latest-clip */}

Öppna **Utvecklarverktyg** > **Åtgärder**, välj **Experimental: Transcribe team radio** och ange dina egna entitets-ID:n:

```yaml
action: f1_sensor.transcribe_team_radio
data:
  entity_id: sensor.f1_team_radio
  ai_task_entity_id: ai_task.google_ai_task
```

Statusen ändras till `processing` medan begäran körs och sedan till `completed` eller `failed`. Läs `transcription_error` på teamradioentiteten om den misslyckas.

Den experimentella Team Radio-modulen i det modulära F1 Sensor-kortet kan köra
samma åtgärd. Välj **AI Task entity for transcription** i modulalternativen
och tryck sedan på den lilla knappen **Transcribe** bredvid **Play** vid det senaste
meddelandet som ännu inte transkriberats. Kortet begär inte tvingad omtranskribering och
erbjuder inte knappen för äldre historikposter eftersom åtgärden endast accepterar
det senast publicerade klippet.

### Visa resultatet {/* #view-the-result */}

Den fullständiga transkriberingen lagras i `transcription_text`. Enskilda talaravsnitt finns i `transcription_segments`, där talarna betecknas `A`, `B` eller `unknown`.

De strukturerade talaravsnitten kan visas i ett Markdown-kort:

```yaml
type: markdown
content: |-
  {% for segment in state_attr('sensor.f1_team_radio', 'transcription_segments') or [] %}
  **{{ segment.speaker }}:** {{ segment.text }}

  {% endfor %}
```

### Kostnad, integritet och begränsningar {/* #cost-privacy-and-limitations */}

Åtgärden är manuell. F1 Sensor skickar aldrig teamradioljud automatiskt till en AI-leverantör. När du kör åtgärden skickas MP3-filen till den valda leverantören, vilket kan medföra avgifter. Tillfälliga lokala ljudfiler tas bort efter begäran.

Ett färdigt resultat cachelagras för det aktuella klippet medan F1 Sensor förblir laddat. Att köra åtgärden igen med `force: false` skapar inte en ny AI-begäran för klippet. `force: true` skickar avsiktligt en ny begäran. Cachen återställs när integrationen laddas om eller Home Assistant startas om.

### Felsökning {/* #troubleshooting */}

- **No team radio clip is currently available**: vänta på ett nytt live- eller reprisradioklipp och bekräfta att `clip_url` finns.
- **Select an AI Task entity**: välj Google Gemini AI Task-entiteten, inte dess konversations- eller tal-till-text-entitet.
- **Transcription failed**: kontrollera `transcription_error` och bekräfta sedan att Gemini API-nyckeln är giltig och att det konfigurerade kontot kan använda den valda modellen.

## Relaterade referenser {/* #related-references */}

- [Team Radio-tillstånd, attribut och klipphistorik](/entities/team-radio)
- [Konfigurera Team Radio-modulen för kontrollpanelen](/cards/team-radio)
- [Kontoåtkomst och tillgängliga liveflöden](/features/f1tv-auth)
