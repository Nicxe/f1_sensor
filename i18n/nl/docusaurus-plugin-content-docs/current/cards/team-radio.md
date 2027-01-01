---
id: team-radio
title: "Luister naar Team Radio"
sidebar_label: Team Radio
description: "Configureer de experimentele Team Radio-module, afspelen, filters en handmatige transcripties."
toc_max_heading_level: 3
---

import {Figure} from '@site/src/components/Docs';

Luister naar geselecteerde radiofragmenten uit een live sessie of herhaling. Formula 1 publiceert afzonderlijke fragmenten, dus een stille lijst kan normaal zijn.

## Stel de module in {/* #set-up-the-module */}

:::warning[Experimentele functie]
Afspelen, weergave van transcripties en opgeslagen opties kunnen veranderen. Audio en transcriptie starten alleen wanneer je ze aanvraagt.
:::

1. Schakel [live timing](/features/live-timing) in en [koppel F1TV-toegang](/features/f1tv-auth#connect-an-account) voor live Team Radio, of laad een herhaling
   die radiofragmenten bevat.
2. Bewerk een **F1 Sensor**-kaart en kies **Module toevoegen → Team Radio (experimenteel)**.
3. Selecteer **Laatste overeenkomende bericht** of **Recente berichten** en sla op.
4. Wanneer een overeenkomend fragment binnenkomt, selecteer **Afspelen**. Wis eventuele coureur- of teamfilters als je meer fragmenten verwachtte.

<Figure src="/img/cards/examples/replay-team-radio.png" width={576} height={606} alt="Twee recente berichten met elk een afspeelknop, acht seconden voor PIA en twaalf voor NOR." caption="In deze replay staat bij het fragment van PIA de badge New Team Radio. Kies Play bij een van beide berichten om te luisteren zonder een transcript aan te vragen." />

## Zoek en speel een fragment af {/* #find-and-play-a-clip */}

**Laatste overeenkomende bericht** toont één fragment. **Recente berichten** toont tot tien fragmenten die nog in de lopende geschiedenis staan. Gebruik de coureur- of teamfocus van de kaart om de lijst te verfijnen, of stel onder **Module-opties** een aparte coureur of een apart team in.

Elk item kan het racenummer, de coureur, de teamkleuren en het logo, de tijd, afspeelbediening en transcriptie tonen. Als een fragment alleen het autnummer identificeert, kan de kaart de coureur en het team opzoeken in de coureurslijst.

Met **Nieuwe berichten markeren** aan toont een nieuw fragment **Nieuwe Team Radio** totdat je het afspeelt. Wijzigingen in de transcriptie laten de indicator ongewijzigd. Elke kaart houdt zijn eigen indicator bij. Na opnieuw laden begint de nieuwste clip als basis.

Als afspelen niet meer werkt, laad het dashboard opnieuw zodra de integratie het fragment ververst. De kaart gebruikt een ondertekende lokale media-URL die kan verlopen. De Formula 1-token blijft buiten de browser.

## Optionele transcriptie {/* #optional-transcription */}

Afspelen werkt zonder Team Radio-sensor. Voor een transcriptie moet je `sensor.f1_team_radio` ingeschakeld houden, [Google Gemini AI Task instellen](/features/team-radio-transcription) en in de moduleopties **AI Task-entiteit voor transcriptie** selecteren. Je levert de API-sleutel zelf aan. Het versturen van audio naar de provider kan kosten met zich meebrengen.

Selecteer **Transcriberen** naast **Afspelen** bij de nieuwste nog niet getranscribeerde clip. De knop voert `f1_sensor.transcribe_team_radio` uit zonder een herhaalde aanvraag af te dwingen. Je kunt de knop verbergen in de moduleopties. Hij is uitgeschakeld in voorbeelden en bevroren weergaven en ontbreekt bij oudere clips.

De kaart toont de opgeslagen transcriptie. Spreekbeurten wisselen af tussen de twee zijden van de kaart. Als spreekbeurten niet beschikbaar zijn, beslaat de tekst de volledige breedte. Transcripties kunnen fouten bevatten. Spraakscheiding kan de coureur of engineer niet identificeren.

Zie [transcriptiestatus en fouten](/features/team-radio-transcription#troubleshooting) als de aanvraag mislukt.

## Doorgaan {/* #continue */}

- [Bekijk Team Radio in de introductie op YouTube (01:18)](https://www.youtube.com/watch?v=R72LXKdiNxA&t=78s)
- [Handmatige transcriptie instellen](/features/team-radio-transcription)
- [Zoek fragmenten, geschiedenis en transcriptievelden op](/entities/team-radio)
- [Controleer account- en feedbeschikbaarheid](/features/f1tv-auth)
