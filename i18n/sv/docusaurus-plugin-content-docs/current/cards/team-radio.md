---
id: team-radio
title: Lyssna på Team Radio
sidebar_label: Team Radio
description: Konfigurera den experimentella Team Radio-modulen, uppspelning, filter och manuella transkriptioner.
toc_max_heading_level: 3
---

import {Figure} from '@site/src/components/Docs';

Lyssna på utvalda radioklipp från en livesession eller replay. Formula 1 publicerar enskilda klipp, så en tyst lista kan vara normalt.

## Ställ in modulen {/* #set-up-the-module */}

:::warning[Experimentell funktion]
Uppspelning, visning av transkriptioner och sparade alternativ kan ändras. Ljud och transkription startar bara när du begär dem.
:::

1. Aktivera [livetiming](/features/live-timing) och [anslut F1TV-åtkomst](/features/f1tv-auth#connect-an-account) för Team Radio live, eller ladda en replay som innehåller radioklipp.
2. Redigera ett **F1 Sensor**-kort och välj **Add module → Team Radio (experimental)**.
3. Välj **Latest matching message** eller **Recent messages** och spara.
4. Välj **Play** när ett matchande klipp kommer. Rensa eventuella förar- eller teamfilter om du förväntade dig fler klipp.

<Figure src="/img/cards/examples/replay-team-radio.png" width={576} height={606} alt="Två nyliga meddelanden, åtta sekunder för PIA och tolv för NOR, båda med en Play-knapp." caption="I denna replay markerar märket New Team Radio PIAs klipp. Välj Play på något av meddelandena för att lyssna utan att begära en transkription." />

## Hitta och spela upp ett klipp {/* #find-and-play-a-clip */}

**Latest matching message** visar ett klipp. **Recent messages** visar upp till tio klipp som finns kvar i den rullande historiken. Använd kortets förar- eller teamfokus för att begränsa listan, eller ange en separat förare eller ett separat team under **Module options**.

Varje post kan visa startnummer, förare, teamfärger och logotyp, tid, uppspelningskontroller och transkription. Om ett klipp bara anger bilnumret kan kortet slå upp förare och team i Driver List.

Med **Mark new messages** aktiverat visas **New Team Radio** för ett nytt klipp tills du spelar upp det. Ändringar i transkriptionen påverkar inte indikatorn. Varje kort hanterar sin egen indikator. Efter omladdning används det senaste klippet som utgångspunkt.

Om uppspelningen slutar fungera, ladda om dashboarden när integrationen har uppdaterat klippet. Kortet använder en signerad lokal medieadress som kan löpa ut. Formula 1-token skickas inte till webbläsaren.

## Valfri transkription {/* #optional-transcription */}

Uppspelning fungerar utan Team Radio-sensor. För transkription, behåll `sensor.f1_team_radio` aktiverad, [ställ in Google Gemini AI Task](/features/team-radio-transcription) och välj **AI Task entity for transcription** i modulinställningarna. Du anger API-nyckeln. Att skicka ljud till leverantören kan medföra kostnader.

Välj **Transcribe** bredvid **Play** på det senaste klippet som inte har transkriberats. Knappen kör `f1_sensor.transcribe_team_radio` utan att tvinga fram en upprepad begäran. Du kan dölja knappen i modulinställningarna. Den är inaktiverad i förhandsvisningar och frysta vyer och saknas på äldre klipp.

Kortet visar den sparade transkriptionen. Talarturer växlar mellan kortets två sidor. Om talarturer saknas fyller texten hela bredden. Transkriptioner kan innehålla fel. Röstseparation kan inte identifiera föraren eller ingenjören.

Se [transkriptionsstatus och fel](/features/team-radio-transcription#troubleshooting) om begäran misslyckas.

## Fortsätt {/* #continue */}

- [Se Team Radio i introduktionen på YouTube (01:18)](https://www.youtube.com/watch?v=R72LXKdiNxA&t=78s)
- [Ställ in manuell transkription](/features/team-radio-transcription)
- [Slå upp klipp, historik och transkriptionsfält](/entities/team-radio)
- [Kontrollera kontoåtkomst och dataflöden](/features/f1tv-auth)
