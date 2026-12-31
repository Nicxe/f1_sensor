---
id: f1tv-access-evidence
title: Kontroller och belägg för F1TV-åtkomst
description: Läs de daterade kontojämförelserna, observationerna av liveflöden och arkivbegränsningarna bakom F1 Sensors tillgänglighetsguide.
toc_max_heading_level: 3
---

Det här är observationer från specifika konton och sessionstidsfönster, inte garanterade abonnemangsnivåer. Använd [guiden till datatillgång](/features/f1tv-auth) för att välja en funktion eller [ansluta åtkomst](/help/f1tv-auth-setup).

## Tillgänglighetsmatris {/* #availability-matrix */}

Livekolumnerna beskriver F1 Sensors nuvarande beteende och de konton som testades under USA:s FP1 den 23 oktober och utvalda tidsfönster under loppet den 25 oktober 2026. De är observationer, inte garanterade abonnemangsnivåer; varje livefunktion kräver också att Formula 1 publicerar lämpliga data. Testerna använde separata observationsfönster, inte en oavbruten inspelning av varje flöde under hela loppet.

| Funktion eller data | Utan kontotoken | Gratiskonto med godkänd token | Betalkonto med godkänd token |
| --- | --- | --- | --- |
| Sessionstillstånd, Track Status, Safety Car, Race Control, väder | Offentlig livetiming | Offentlig livetiming | Offentlig livetiming |
| Förarklassificering, tidtagning och däck | Offentlig livetiming | Offentlig livetiming | Offentlig livetiming |
| Bekräftad incidentdetektering | Använder offentlig livetiming | Använder offentlig livetiming | Använder offentlig livetiming |
| Live Track Map och positionskontext för incidenter | Inte tillgängligt live | Positionsdata togs inte emot av det testade kontot | Nya positionsdata verifierades med det testade kontot |
| Biltelemetri för tidigare incidentkandidater och förbättrad formationsstart | Inte tillgängligt live | Biltelemetri togs inte emot av det testade kontot | Ny biltelemetri verifierades; varje funktion behöver fortfarande en lämplig session |
| Team Radio | Anslut åtkomst för att aktivera det i F1 Sensor | Metadata för liveklipp verifierades | Publicerade klippmetadata togs emot |
| Antal depåstopp | Offentliga källvärden kan finnas, men Pit Stops-entiteten och kortets datauppsättning kräver ansluten åtkomst | Uppdaterade antal verifierades via Home Assistant | Uppdaterade antal verifierades via Home Assistant |
| Tid i depågatan | Anslut åtkomst för att aktivera Pit Stops i F1 Sensor | Alternativt tidsflöde testades inte med detta konto | En tidsuppgift i realtid verifierades; bred täckning är fortfarande inte verifierad |
| Stillastående depåstoppstid | Anslut åtkomst för att aktivera Pit Stops i F1 Sensor | Inga `PitStopSeries`-detaljer observerades live | Inga `PitStopSeries`-detaljer observerades live |
| Championship Prediction | Anslut åtkomst för att aktivera det i F1 Sensor | Inget flöde observerades i loppjämförelsens utvalda tidsfönster | Prognosdata togs emot under loppet |

Replay Mode använder arkiverade data separat. Ett gratiskonto har fått tillgång till de testade reprisresurserna, inklusive arkiverad telemetri och radio; uppspelningen beror fortfarande på vilka filer som finns för den valda sessionen.

## Vad livekontrollerna visar {/* #what-the-live-checks-establish */}

Offentlig tidtagning gav nya uppdateringar utan token och med båda kontona under träningen och loppet. Sekventiella jämförelser av gratis- och betalkonton tog emot biltelemetri (`CarData.z`) och positioner (`Position.z`) i realtid bara med det testade betalkontot. Under loppet fick det kontot även ny förarinformation (`DriverRaceInfo`) och prognosdata (`ChampionshipPrediction`). Detta stöder observerade åtkomstskillnader för dessa konton och tidsfönster; det fastställer inte en regel för varje betalabonnemang eller en ändring som infördes det datumet.

Team Radio-metadata kom också med gratiskontot. Anonyma radiometadata i realtid testades inte och integrationen fortsätter att begära detta flöde endast med ansluten åtkomst. En separat kontroll av ljudfiler lyckades utan kontotoken och med båda kontona; det fastställer inte anonym åtkomst till radiometadata i realtid. Uppspelning via Home Assistant kräver fortfarande Home Assistant-autentisering.

Antalet depåstopp ökade under loppet, men inga detaljdata från `PitStopSeries` togs emot i de sparade jämförelsefönstren med något av kontona. Den skillnaden är oberoende av tokenstatus: ett antal fastställer inte varvet för ett stopp, stillastående tid eller tid i depågatan. Orsaken till det saknade detaljflödet i realtid är fortfarande inte verifierad. Se [Pit Stops](/entities/pit-stops) för hur antal ska tolkas och vilka fält som finns.

En separat diagnostikkörning med betalkonto fick en `PitLaneTimeCollection`-post med tid i depågatan och varv. Tiden motsvarade samma händelse i det senare detaljarkivet men innehöll ingen stillastående tid. Kontroller av 57 arkiverade stopp stöder den skillnaden. F1 Sensor använder detta flöde som en [reservkälla för tid i depågatan i realtid](/entities/pit-stops#pit-lane-time-during-live-sessions) i den mån data finns och behåller de observationer som tas emot. Den enda fångade livehändelsen bevisar inte fullständig livetäckning eller åtkomst med ett gratis- eller anonymt konto.

## Observationer av offentliga flöden {/* #public-feed-observations */}

Klassificeringen av offentliga strömmar är oförändrad. Publiceringen varierar mellan sessioner: till exempel observerades inget varvräknarflöde under FP1-kontrollerna. Ett tyst händelsestyrt flöde betyder inte i sig att autentiseringen har misslyckats.

## Kontroller av arkivåtkomst {/* #archive-access-checks */}

Anslut ditt Formula 1-konto via [F1TV Token Helper](/help/f1tv-token-helper). Den 21 oktober 2026 fick både ett gratiskonto och ett betalkonto tillgång till arkivindexet och samma 18 testade tidtagningsströmmar; den anonyma begäran om arkivindex gav 401. Ett betalabonnemang krävdes inte för dessa verifierade arkivresurser.

Detta är arkiverade tidtagningsdata, inte tillgång till videorepriser på F1 TV. Det garanterar inte varje fil för varje session: enskilda `PitStopSeries`-förfrågningar efter sessionerna den 23 och 25 oktober gav 403, vilket inte gav ett entydigt svar om publiceringstidpunkt eller åtkomst. De sparade detaljarkiven för loppen i Singapore och USA fanns tillgängliga för senare parserkontroller den 26 oktober. Detta visar inte när de blev tillgängliga och ändrar inte de tidigare liveobservationerna. Liveflöden och arkivfiler behöver separata kontroller. Formula 1 kan ändra åtkomst eller publicering i sitt inofficiella tidtagnings-API.

## Tolka resultatet {/* #interpreting-the-result */}

En lokalt korrekt formaterad token som inte har löpt ut bevisar inte äkthet. Att källsystemet accepterar den bevisar inte behörighet för varje flöde. Ett tillåtet flöde kan fortfarande vara tyst när inga relevanta data publiceras.

De sparade observationerna fastställer inte fullständig livetäckning, kraven för varje betalabonnemang eller den exakta publiceringstidpunkten för senare arkivfiler.
