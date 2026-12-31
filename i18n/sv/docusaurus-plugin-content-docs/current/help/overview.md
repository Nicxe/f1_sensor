---
id: overview
title: Hitta och åtgärda ett problem
description: Börja med symtomet, skilj väntan på data från konfigurationsproblem och samla användbara F1 Sensor-loggar.
---

En tom timingtabell mellan sessioner är normalt. Under en session börjar du med [kontrollerna för livedata](#no-live-updates).

## Var ska du börja? {/* #where-to-start */}

- **Integrationen saknas.** [Slutför installationen](/getting-started/installation) och starta om Home Assistant.
- **Kortet saknas.** Uppdatera webbläsaren efter omstarten och [kontrollera sedan kortresursen](/cards/installation#card-loading-checks).
- **Tom modul.** Kontrollera vald installation och [modulens datakrav](/features/card-data-and-sensors).
- **Automationen har slutat fungera.** [Kontrollera entitets-ID:t](#missing-entity-or-old-card) och att sensorn fortfarande är vald.
- **Inga bilar på Track Map.** [Läs kartstatusen](/features/track-map#status-messages) för att kontrollera åtkomst och positionsdata.
- **Timingen ligger före TV:n.** [Ställ in Live Delay](/features/live-delay) för din sändning.
- **Replay saknas.** [Kontrollera år och uppdatera listan](#a-replay-session-is-missing).
- **Frysta resultat.** Kontrollera om [No Spoiler Mode](/features/no-spoiler-mode) fortfarande är på.
- **Parkopplingen misslyckades.** Behåll ursprungsfliken aktiv och [kontrollera om länken har gått ut](/help/f1tv-token-helper#troubleshooting).
- **Recorder-varning.** [Kontrollera stora attribut](/help/issues) på resultatsensorer.

## Inga liveuppdateringar {/* #no-live-updates */}

Om inga livedata visas provar du först **Sample data** i kortredigeraren. En fungerande demo bekräftar att kortet kan renderas. Den kontrollerar inte livedataflödet.

1. Öppna F1 Sensors **Reconfigure** och kontrollera att **Enable live F1 API** är på.
2. För modulära kort kontrollerar du vald installation och modulens förklaring. Deras automatiska data kräver inte motsvarande sensorer. För en automation, mall, ett standardkort eller äldre F1-kort kontrollerar du att nödvändiga entiteter är valda.
3. Läs kortets sessionskontext, eller `sensor.f1_current_session` och `sensor.f1_session_status` om de är valda. Mellan sessioner visar vissa liveobservationer `unknown`. Under en session kan `unavailable` betyda att ett förväntat dataflöde har slutat svara.
4. Kontrollera `switch.f1_no_spoiler_mode`. Om den är på stoppas liveleveransen avsiktligt.
5. Om Replay Mode är aktivt stoppar du det när du vill återgå till livetiming.
6. För en autentiserad funktion kontrollerar du `sensor.f1_f1tv_token_status` och [tillgänglighetsmatrisen](/features/f1tv-auth#availability-matrix).

Om en diagnostikentitet är inaktiverad eller har ett annat ID hittar du den i integrationens entitetslista innan du kopierar en referens till dashboarden.

## En replaysession saknas {/* #a-replay-session-is-missing */}

1. Kontrollera året valt i `select.f1_replay_year`.
2. Uppdatera sessionslistan med `button.f1_replay_refresh`.
3. Kontrollera `sensor.f1_replay_status` efter `index_error` eller `download_error`.
4. Om sessionen precis avslutades provar du igen senare. Formel 1 styr när arkiverad timing blir tillgänglig.

Se [Replay Mode](/features/replay-mode#using-replay-mode) för laddning och uppspelning och [Replay-reglage](/reference/replay-controls#replay-status-sensor) för statusfält.

## Saknad entitet eller äldre kort {/* #missing-entity-or-old-card */}

Det modulära F1 Sensor-kortet hittar data från vald installation. Det behöver inte en aktiverad entitet för varje modul.

Standardkort, äldre F1-kort, mallar och automationer använder faktiska entitets-ID:n, som kan skilja sig från exemplen. Använd ID:t som visas under **Inställningar → Enheter och tjänster → Entiteter**. Kontrollera [dina sensorval](/getting-started/add-integration) om entiteten saknas.

Starta om Home Assistant och uppdatera webbläsaren efter uppdatering. Följ [migreringsguiden](/cards/modular-migration) om du använde det gamla fristående kortet. Kontrollera att det medföljande kortet fungerar innan du tar bort gamla resurser.

## Fungerar det fortfarande inte? {/* #still-not-working */}

[Samla felsökningsloggar](/help/debug-logging), återskapa problemet en gång och [välj rätt supportkanal](/help/contact). Ange versionerna av F1 Sensor och Home Assistant, session/läge samt förväntat och faktiskt resultat. Granska filerna efter autentiseringsuppgifter innan du delar dem.

Korta svar finns bland [vanliga frågor](/help/faq).
