---
id: team-radio-transcription
title: "Een teamradioclip transcriberen"
sidebar_label: "Radio-transcriptie"
description: "Transcribeer handmatig de nieuwste Team Radio-clip met een Google Gemini AI Task-entiteit, inclusief configuratie, kosten, privacy en probleemoplossing."
---

Transcribeer de laatst gepubliceerde Team Radio-clip in het Engels. Sprekerlabels `A` en `B` scheiden stemmen zonder de coureur of engineer te identificeren.

:::warning[Kosten en privacy]
Door deze actie uit te voeren wordt de clip naar je AI-provider verzonden. Je bent verantwoordelijk voor de API-sleutel, de voorwaarden van de provider en eventuele kosten.
:::

## Experimentele transcriptie {/* #experimental-transcription */}

F1 Sensor gebruikt de `f1_sensor.transcribe_team_radio`-actie. Deze wordt alleen uitgevoerd wanneer daarom wordt gevraagd. De experimentele interface kan veranderen.

### Voordat je begint {/* #before-you-start */}

Schakel de sensor **Team Radio** in via de integratie-opties voor transcriptie. Automatische kaartgegevens kunnen clips weergeven zonder deze sensor, maar de huidige transcriptieactie en het **Transcribe**-commando van de kaart richten zich op een sensorentiteit.

1. Maak een Gemini API-sleutel aan in [Google AI Studio](https://aistudio.google.com/app/apikey).
2. Open in Home Assistant **Instellingen** > **Apparaten & diensten** > **Integratie toevoegen** en voeg **Google Gemini** toe.
3. Behoud de aanbevolen configuratie of maak een subitem **AI Task** aan. Home Assistant maakt dan een entiteit aan die lijkt op `ai_task.google_ai_task`.
4. Wacht op een live of replay Team Radio-clip. Je Team Radio-entiteit moet een `clip_url`-attribuut hebben voordat deze kan worden getranscribeerd.

Alleen Google Gemini AI Task wordt ondersteund voor deze experimentele implementatie. Andere AI Task-providers kunnen in de interface worden geselecteerd, maar zijn niet gevalideerd voor MP3-transcriptie.

### De nieuwste clip transcriberen {/* #transcribe-the-latest-clip */}

Open **Ontwikkelaarstools** > **Acties**, selecteer **Experimenteel: Team radio transcriberen** en voer je eigen entiteits-ID's in:

```yaml
action: f1_sensor.transcribe_team_radio
data:
  entity_id: sensor.f1_team_radio
  ai_task_entity_id: ai_task.google_ai_task
```

De status verandert naar `processing` terwijl de aanvraag wordt uitgevoerd en daarna naar `completed` of `failed`. Als het mislukt, lees dan `transcription_error` op de Team Radio-entiteit.

De experimentele Team Radio-module in de modulaire F1 Sensor-kaart kan dezelfde
actie uitvoeren. Selecteer je **AI Task-entiteit voor transcriptie** in de module
opties en druk vervolgens op de kleine knop **Transcribe** naast **Play** bij het nieuwste
niet-getranscribeerde bericht. De kaart vraagt geen geforceerde hertranscriptie aan, en het
biedt de knop niet aan voor oudere geschiedenisitems, omdat de actie
alleen de laatst gepubliceerde clip accepteert.

### Het resultaat bekijken {/* #view-the-result */}

De volledige transcriptie wordt opgeslagen in `transcription_text`. Afzonderlijke spreekbeurten zijn beschikbaar in `transcription_segments`, waar sprekers worden aangeduid als `A`, `B` of `unknown`.

De gestructureerde spreekbeurten kunnen in een Markdown-kaart worden weergegeven:

```yaml
type: markdown
content: |-
  {% for segment in state_attr('sensor.f1_team_radio', 'transcription_segments') or [] %}
  **{{ segment.speaker }}:** {{ segment.text }}

  {% endfor %}
```

### Kosten, privacy en beperkingen {/* #cost-privacy-and-limitations */}

De actie is handmatig. F1 Sensor stuurt teamradio-audio nooit automatisch naar een AI-provider. Wanneer je de actie uitvoert, wordt het MP3-bestand naar de geselecteerde provider verzonden en kunnen er kosten aan verbonden zijn. Tijdelijke lokale audiobestanden worden na de aanvraag verwijderd.

Een voltooid resultaat wordt in de cache opgeslagen voor de huidige clip zolang F1 Sensor geladen blijft. Als je de actie opnieuw uitvoert met `force: false`, wordt er voor die clip geen nieuwe AI-aanvraag gedaan. `force: true` verstuurt opzettelijk een nieuwe aanvraag. De cache wordt gereset wanneer de integratie opnieuw wordt geladen of Home Assistant opnieuw wordt gestart.

### Probleemoplossing {/* #troubleshooting */}

- **Er is momenteel geen teamradio-clip beschikbaar**: wacht op een nieuwe live- of replay-radioclip en controleer dat `clip_url` aanwezig is.
- **Selecteer een AI Task-entiteit**: kies de Google Gemini AI Task-entiteit, niet de conversation- of speech-to-text-entiteit.
- **Transcriptie mislukt**: controleer `transcription_error` en bevestig vervolgens dat de Gemini API-sleutel geldig is en dat het geconfigureerde account het geselecteerde model kan gebruiken.

## Gerelateerde verwijzingen {/* #related-references */}

- [Status, attributen en clipgeschiedenis van Team Radio](/entities/team-radio)
- [Stel de dashboardmodule Team Radio in](/cards/team-radio)
- [Beschikbaarheid van account en live feed](/features/f1tv-auth)
