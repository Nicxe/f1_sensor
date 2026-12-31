---
id: f1tv-auth-setup
title: Anslut valfri F1TV-åtkomst
sidebar_label: Parkoppling och förnyelse
description: Parkoppla Token Helper med Home Assistant, verifiera åtkomsten och förnya en livetimingtoken som snart löper ut.
---

Använd den här guiden om du behöver parkoppla igen, kontrollera en token som snart löper ut eller felsöka avvisad åtkomst. För att avgöra om du ska ansluta, [läs funktionslistan](/features/f1tv-auth#availability-matrix).

## Förutsättningar {/* #prerequisites */}

- Installera F1 Sensor och ha ditt Formula 1-konto redo.
- Installera [F1TV Token Helper](https://chromewebstore.google.com/detail/f1tv-token-helper-beta/bbpgdcjohdjcechlffloekhpgdbjoafh) i Chrome eller en annan Chromium-webbläsare.
- Kontrollera [live- och arkivbehörigheter](/features/f1tv-auth#subscription-requirement) för din funktion. En lyckad parkoppling bekräftar inte ensam åtkomsten.

Om du behöver rapportera ett problem [aktiverar du felsökningsloggning](/help/debug-logging) innan du återskapar det. Granska loggen efter privat information innan du delar den.

## Så fungerar det {/* #how-it-works */}

Offentlig livetiming fungerar utan parkoppling. Token Helper läser ett kortlivat auktoriseringsvärde från din egen Formula 1-webbläsarsession och skickar det bara till din egen Home Assistant-parkopplings återanrop. Home Assistant frågar inte efter ditt Formula 1-användarnamn eller lösenord.

Extra livefunktioner behöver lämpliga kontobehörigheter och publicerade data; parkoppling låser inte upp varje flöde. Verifiera offentlig tidtagning, tokenstatus och den särskilda funktion du vill använda efter konfigurationen.

## Tillgänglighet {/* #availability */}

Börja med [tillgänglighetsmatrisen](/features/f1tv-auth#availability-matrix). Om parkopplingen lyckas men en funktion saknas kontrollerar du kontots behörigheter och om sessionen publicerar flödet. En lyckad reprisnedladdning bekräftar bara åtkomst till just den inspelningen.

## Incidentdetektering och F1TV Auth {/* #incident-detection-and-f1tv-auth */}

Bekräftade varningar fungerar med offentlig livetiming. Autentiserade bildata kan förbättra tidigare kandidatsignaler och Track Map kan ge positionskontext. Se [Incidentdetektering](/features/incident-detection) innan du aktiverar tidiga varningar.

## Steg 1 – Starta parkoppling från Home Assistant {/* #step-1---start-pairing-from-home-assistant */}

I Home Assistant:

1. Öppna **Inställningar**.
2. Gå till **Enheter och tjänster**.
3. Öppna **F1 Sensor**.
4. Välj **Konfigurera om**.
5. Välj **Connect F1TV access with Token Helper**.
6. Välj **Open website** när Home Assistant visar det externa steget.

Home Assistant öppnar [parkopplingssidan för F1TV Token Helper](/help/f1tv-token-helper).
Håll den fliken öppen och aktiv innan du öppnar tillägget.

Parkopplingssessioner är kortlivade.
Om hjälpverktyget säger att parkopplingen har löpt ut återgår du till Home Assistant och startar parkopplingen igen.

## Steg 2 – Skicka F1TV-åtkomst till Home Assistant {/* #step-2---send-f1tv-access-to-home-assistant */}

Använd hjälpverktyget i samma webbläsare som du loggar in på Formula 1 med:

1. Behåll parkopplingssidan som aktiv flik.
2. Öppna popupfönstret för tillägget **F1TV Token Helper**.
3. Om hjälpverktyget säger att ingen token finns tillgänglig väljer du **Sign in** och loggar in på Formula 1.
4. Återgå till den ursprungliga parkopplingsfliken, öppna hjälpverktyget igen och välj **Fetch**.
5. När hjälpverktyget är redo väljer du **Send to Home Assistant**.

Hjälpverktyget lagrar endast Home Assistant-parkopplingssessionen tillfälligt medan du loggar in.
Det lagrar inte F1TV-token permanent.

Home Assistant bör slutföra parkopplingen, spara auktoriseringsvärdet för livetiming och ladda om integrationen.

## Steg 3 – Förstå tokenlivslängden {/* #step-3---understand-token-lifetime */}

F1TV-token är kortlivad.
Den är vanligtvis giltig i bara några dagar. F1 Sensor försöker automatiskt förnya den under dess sista 24 timmar med sessionen som redan finns i den sparade token. Home Assistant försöker även förnya om det startar med en utgången token och en användbar session. Du kan stänga webbläsaren efter parkopplingen. Förnyelse görs efter bästa förmåga; den garanterar inte permanent inloggning eller oavbruten åtkomst.

Den underliggande Formula 1-sessionen har en observerad livslängd på ungefär 30 dagar från den ursprungliga inloggningen. Automatisk tokenförnyelse förlänger inte den tidsgränsen, och Formula 1 kan återkalla sessionen tidigare. När sessionen löper ut eller avvisas använder du Home Assistant-reparationen eller Token Helper för att logga in igen och återansluta. Tokenvärden utan en användbar session kräver manuell förnyelse.

Tillfälliga anslutningsfel leder till nya försök med ökande fördröjning. Övervakningen av tokenutgång fortsätter medan Home Assistant försöker igen, så en misslyckad begäran döljer inte en utgången token.

Integrationen tillhandahåller två hjälpsensorer så att du kan övervaka tokenstatus från Home Assistant:

```text
sensor.f1_f1tv_token_status
sensor.f1_f1tv_token_expires_at
```

Använd `sensor.f1_f1tv_token_status` för att se om token är lokalt korrekt formaterad och inte utgången, snart löper ut, har löpt ut, är ogiltig eller avvisad. En lokalt korrekt formaterad token är inte bevisat äkta förrän Formula 1 accepterar den vid en begäran till källsystemet. Giltig status bekräftar inte varje kontobehörighet och bevisar inte att ett visst liveflöde publicerar data.
Använd `sensor.f1_f1tv_token_expires_at` för att se när den aktuella token löper ut.

Integrationen tillhandahåller också två hjälpknappar när F1TV-åtkomst finns:

```text
button.f1_refresh_f1tv_access
button.f1_clear_f1tv_access
```

Använd `button.f1_refresh_f1tv_access` för att begära förnyelse. Om en ny webbläsarinloggning behövs öppnar den den befintliga parkopplingsaviseringen för Token Helper. Tillfälliga fel leder automatiskt till nya försök utan att du ombeds logga in igen.
Använd `button.f1_clear_f1tv_access` för att ta bort den sparade token och återgå till offentlig livetiming. Replay Mode och Formula 1-arkivmedia förblir otillgängliga tills åtkomst ansluts igen.

Den sparade token ingår i Home Assistants konfigurationspost och följer normalt med den till Home Assistant-säkerhetskopior. Behandla delade säkerhetskopior som inloggningsuppgifter. Om du misstänker exponering rensar du den sparade token och återkallar Formula 1-webbläsarsessionen innan du parkopplar igen.

När token löper ut eller avvisas ska offentlig livetiming fortsätta fungera.
Replay Mode och Formula 1-arkivmedia behöver godkänd kontoåtkomst. Ytterligare livedata behöver också lämpliga kontobehörigheter och publicerade uppdateringar.

## Steg 4 – Verifiera offentlig reservåtkomst först {/* #step-4---verify-public-fallback-first */}

Bekräfta att offentlig livetiming fortfarande fungerar innan du förlitar dig på ytterligare kontoåtkomst.

Under en aktiv Formula 1-session kontrollerar du att relevanta offentliga liveentiteter får aktuella uppdateringar, till exempel:

```text
sensor.f1_track_status
sensor.f1_session_status
sensor.f1_race_control
sensor.f1_driver_positions
```

Kontrollera sedan tokenstatussensorn och den extra funktion du valt. För Track Map tittar du efter nya bilpositioner under aktivitet på banan; en godkänd token räcker inte ensam. Vissa flöden publicerar bara när en händelse inträffar eller under en lämplig session, så ett tyst träningsflöde är inget bevis på ett autentiseringsproblem.

## Felsökning {/* #troubleshooting */}

### Hjälpverktyget visar inte Home Assistant-parkopplingen {/* #the-helper-does-not-show-home-assistant-pairing */}

Behåll parkopplingssidan som aktiv flik och öppna hjälpverktyget igen.
Om det inte fungerar kopierar du hela webbadressen från parkopplingssidan, öppnar **Pairing link** i hjälpverktyget, klistrar in adressen och väljer **Connect**.

### Hjälpverktyget öppnas men bara manuell export är tillgänglig {/* #the-helper-opens-but-only-manual-export-is-available */}

Kontrollera att du startade **Connect F1TV access with Token Helper** från Home Assistant innan du öppnade hjälpverktyget.

### Home Assistant avvisar parkopplingen {/* #home-assistant-rejects-the-pairing */}

Starta en ny parkopplingssession i Home Assistant.
Den gamla sessionen kan ha löpt ut, redan använts eller skapats innan Home Assistant startades om.

### Token är giltig men en extra funktion saknar data {/* #the-token-is-valid-but-an-extra-feature-has-no-data */}

En giltig tokenstatus kontrollerar token lokalt. Formula 1 måste också acceptera token, ditt konto måste ha åtkomst till det nödvändiga flödet och det flödet måste publicera data för sessionen.

Jämför funktionen med [tillgänglighetsmatrisen](/features/f1tv-auth#availability-matrix). Biltelemetri och positioner i realtid saknades med det testade gratiskontot även när offentlig tidtagning och radiometadata i realtid fungerade. Den [daterade livejämförelsen](/features/f1tv-access-evidence#what-the-live-checks-establish) beskriver mottagna prognosdata och saknade `PitStopSeries`-detaljer.

För Pit Stops kontrollerar du antal och detaljposter separat. Ett rapporterat antal kan uppdateras medan stopptider förblir okända; däckstinter fyller inte i de saknade tiderna. Ett senare arkiv kan innehålla detaljposter även när de inte levererades live. Se [Pit Stops](/entities/pit-stops) innan du tolkar saknade detaljer som ett tokenfel. Att en arkivbegäran misslyckas fastställer inte heller om ett liveflöde är tillgängligt.

### Offentlig livetiming slutar fungera {/* #public-live-timing-stops-working */}

Det är ett fel.
Ett F1TV-autentiseringsfel ska bara begränsa de extra F1TV-autentiserade livefunktionerna.
Offentlig livetiming ska fortsätta utan en token.
