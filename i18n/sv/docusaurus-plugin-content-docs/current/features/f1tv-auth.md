---
id: f1tv-auth
title: Datatillgång och F1TV-åtkomst
keywords: [inget F1TV-konto, behörigheter för livetiming, gratiskonto, abonnemang, token]
sidebar_label: F1TV-åtkomst och data
description: Jämför offentlig livetiming med autentiserad livedata, arkivmedia och Replay Mode innan du ansluter F1TV-åtkomst.
---

Du kan följa scheman, flaggor och offentlig tidtagning utan ett F1TV-konto. Anslut ett Formula 1-konto för Replay Mode eller ytterligare liveflöden.

## Tillgänglighetsmatris {/* #availability-matrix */}

| Du vill ha | Kontoåtkomst | Vad du kan förvänta dig |
| --- | --- | --- |
| Scheman, mästerskapsställningar och offentlig livetiming | Ingen token | Sessionsstatus, flaggor, Race Control, väder, förartider, däck och bekräftade incidentvarningar |
| Extra livefunktioner | Ansluten åtkomst och behörighet för flödet | Track Map, Pit Stops, Team Radio, Championship Prediction och extra telemetri beror på kontot och publicerade sessionsdata |
| Inspelad tidtagning med Replay Mode | Godkänd Formula 1-kontoåtkomst | Ett gratiskonto fungerade för de testade arkivresurserna; filer och täckning varierar mellan sessioner |
| Publicerade historiska resultat | Ingen F1TV Auth | Använd [Historiskt arkiv](/features/historical-results); det startar inte Replay Mode |

För skillnaderna mellan gratis- och betalkonton, [läs de daterade observationerna](/features/f1tv-access-evidence#availability-matrix). Täckningen varierar mellan sessioner och abonnemang.

## Anslut ett konto {/* #connect-an-account */}

1. Installera [F1TV Token Helper](https://chromewebstore.google.com/detail/f1tv-token-helper-beta/bbpgdcjohdjcechlffloekhpgdbjoafh) i en Chromium-webbläsare.
2. Under **Inställningar → Enheter och tjänster → F1 Sensor → Konfigurera om** väljer du **Connect F1TV access with Token Helper** och sedan **Open website**.
3. Behåll den ursprungliga parkopplingsfliken aktiv och öppna tillägget. Logga in på Formula 1 om du blir ombedd. Återgå till fliken, välj **Fetch** och sedan **Send to Home Assistant**.
4. När integrationen har laddats om kontrollerar du `sensor.f1_f1tv_token_status` och provar funktionen under en lämplig session. Om länken löper ut [startar du om parkopplingen från Home Assistant](/help/f1tv-auth-setup#step-1---start-pairing-from-home-assistant).

Dela aldrig tokenvärden, återanropsadresser eller skärmbilder från parkopplingen. Hjälpverktyget skickar auktoriseringsvärdet till din egen Home Assistant-instans.

### Vad livekontrollerna visar {/* #what-the-live-checks-establish */}

[Läs de fullständiga liveobservationerna](/features/f1tv-access-evidence#what-the-live-checks-establish), inklusive tysta flöden, testade tidsfönster, radiometadata och partiell depåtidtagning. En godkänd token bevisar aldrig i sig att ett visst flöde är tillgängligt.

## Hur F1TV Auth förändrar livetiming {/* #how-f1tv-auth-changes-live-timing */}

Offentlig livetiming fortsätter när åtkomst saknas, har löpt ut, är ogiltig eller avvisas. Ansluten åtkomst lägger till förfrågningar om extra liveflöden samt sökning i Formula 1-arkivet, nedladdningar, telemetri och Team Radio-media. Ditt konto behöver fortfarande behörighet och sessionen måste publicera lämpliga data.

## Vad kan jag följa utan ett F1TV-konto? {/* #what-works-without-f1tv-auth */}

Offentlig livetiming täcker de vanliga livefunktioner som de flesta kontrollpaneler och automationer använder:

| Offentliga livedata | Exempel |
| --- | --- |
| Sessionstillstånd | Aktuell session, sessionsstatus, sessionsklockor, varvräknare |
| Bana och tävlingsledning | Banstatus, Safety Car, Race Control-meddelanden, bangränser, utredningar |
| Väder | Liveväder vid banan under aktiva sessioner |
| Förartider | Förarlista, klassificering, timing app-data, däck, däckstatistik, topp tre |
| Incidentdetektering | Bekräftade varningar om sannolikt stillastående bilar eller incidenter på banan från offentlig tidtagning, Track Status och Race Control-kontext |

Ett tyst händelsestyrt flöde betyder inte i sig att autentiseringen har misslyckats. Se [observationerna av offentliga flöden](/features/f1tv-access-evidence#public-feed-observations) för begränsningarna i de testade sessionerna.

## Vad F1TV Auth kan tillföra under livesessioner {/* #what-f1tv-auth-can-add-during-live-sessions */}

Utöver de extra flödena i tabellen kan autentiserade bildata förbättra [formationsstart](/entities/formation-start) och hjälpa till att identifiera [tidigare incidentkandidater](/features/incident-detection).

## Krav på konto och åtkomst {/* #subscription-requirement */}

Ett kostnadsfritt Formula 1-konto fick tillgång till de testade tidtagningsarkiven, inklusive Replay Mode-resurser. Bilpositioner och telemetri i realtid kom bara med det testade betalkontot. Dessa resultat fastställer inte villkoren för varje abonnemang och garanterar inte varje arkivfil. [Läs de daterade konto- och arkivkontrollerna](/features/f1tv-access-evidence#archive-access-checks).

Tidtagningsarkiv ger inte tillgång till videorepriser på F1 TV. Formula 1 kan ändra behörigheter eller publicering i sitt inofficiella tidtagnings-API.

:::info[Om en funktion förblir tom]
Kontrollera token lokalt och bekräfta sedan att Formula 1 accepterar den. Kontot måste ha behörighet för flödet och sessionen måste publicera data.
:::

## Token Helper och förnyelse {/* #token-helper-and-renewal */}

Home Assistant frågar inte efter ditt Formula 1-lösenord. F1 Sensor försöker förnya token under dess sista 24 timmar, även när webbläsaren är stängd. Tillfälliga fel leder till nya försök. Du behöver parkoppla igen när den underliggande sessionen löper ut, återkallas eller saknas i token.

[Kontrollera utgångstid, förnya eller rensa åtkomst](/help/f1tv-auth-setup#step-3---understand-token-lifetime) med statussensorerna och reglagen. Den observerade sessionslivslängden på ungefär 30 dagar räknas från inloggningen.

## Integritet och säkerhet {/* #privacy-and-safety */}

F1 Sensor lagrar bara det auktoriseringsvärde som behövs för livetiming. Diagnostik och offentliga felrapporter ska aldrig innehålla tokenvärden, fullständiga `Authorization`-huvuden, cookies, återanropsadresser, nonce-värden eller webbläsarsessionsdata.

Det sparade auktoriseringsvärdet ingår i Home Assistants konfigurationspost och följer normalt med den till Home Assistant-säkerhetskopior. Behandla en säkerhetskopia som om den innehåller inloggningsuppgifter innan du delar den. Använd `button.f1_clear_f1tv_access` för att ta bort det sparade värdet och återkalla Formula 1-webbläsarsessionen om du misstänker att det har exponerats.

Nedladdad diagnostik kan innehålla maskerad tokenstatus och livetimingaktivitet. Den ska inte innehålla hemligheter eller högfrekvent telemetri.

## Begränsningar {/* #limitations */}

- Liveinformation om förarnas lopp och prognosdata kom med det testade betalkontot under ett lopp. En enskild prognosbild kan inte visa hur ofta prognoser ändras.
- Antal depåstopp, tid i depågatan och stillastående tid har separat täckning. Stillastående tid i realtid är fortfarande inte verifierad.
- Replay Mode använder samma sparade auktorisering som autentiserade livefunktioner. Arkivåtkomst och behörighet att ta emot ett liveflöde är separata saker.

## Relaterade sidor {/* #related-pages */}

- [Track Map](/features/track-map)
- [Incidentdetektering](/features/incident-detection)
- [Replay Mode](/features/replay-mode)
- [F1TV Token Helper](/help/f1tv-token-helper)
- [Konfigurera F1TV Auth](/help/f1tv-auth-setup)
- [Diagnostik](/entities/diagnostics)
