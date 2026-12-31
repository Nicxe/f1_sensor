---
id: faq
title: Vanliga frågor
description: Korta svar om konfiguration, livedata, F1 Sensor-kortet, replay och valfri F1TV-åtkomst.
---

Hitta ett kort svar här eller använd [symtombaserad felsökning](/help/overview) för kontroller i turordning.

## Allmänna frågor {/* #general-questions */}

### Vilken releasekanal bör jag använda? {/* #which-release-channel-should-i-use */}

Använd stable för dagligt bruk. Beta är för att testa nästa release; dev är för utveckling eller ett specifikt test som leds av underhållaren. Se [uppdateringar och releasekanaler](/getting-started/release-channels).

### Behöver jag en API-nyckel eller ett separat väderkonto? {/* #do-i-need-an-api-key-or-a-separate-weather-account */}

Ingen API-nyckel krävs för vanlig konfiguration eller publik livetiming. Replay Mode kräver godkänd Formel 1-kontoåtkomst. Ett gratiskonto fungerade för de testade arkiven. Ytterligare autentiserade livefunktioner beror på kontobehörigheter och sessionens tillgänglighet. Börja med [installationen](/getting-started/installation).

### Kan jag visa data på en ESPHome-skärm? {/* #can-i-show-the-data-on-an-esphome-display */}

Ja, via Home Assistant. F1 Sensor körs i Home Assistant; en ESPHome-enhet kan använda entitetstillstånden genom sin Home Assistant-anslutning. [E-ink-exemplet](/example/e-ink) är ett separat skärmprojekt.

### Var finns träningstider och kvaltider? {/* #where-are-practice-and-qualifying-times */}

Använd modulen **Schedule** i [F1 Sensor-kortet](/cards/cards-overview) för helgens eller säsongens starttider. Lägg till **Timing** för att följa en aktiv tränings- eller kvalsession. Samma schemadata finns också i [entiteten Next race](/entities/next-race).

## Frågor om livedata {/* #live-data-questions */}

### Behöver jag F1TV Auth eller en F1 TV Pro-prenumeration? {/* #do-i-need-f1tv-auth-or-an-f1-tv-pro-subscription */}

Publik livetiming stöder sessionsstatus, banflaggor, Race Control, väder, förartiming, däck och bekräftade incidentvarningar utan F1TV Auth. Replay Mode behöver godkänd kontoåtkomst. [Historical archive](/features/historical-results) använder publicerade resultat utan parkoppling. Detta visar inte att kontot har tillgång till extra liveflöden eller F1 TV-videorepriser. Läs [vägledningen om konto och åtkomst](/features/f1tv-auth) före parkoppling.

### Varför fungerar Track Map i replay men inte live? {/* #why-does-track-map-work-in-replay-but-not-live */}

Replay kan innehålla arkiverade bilpositionsdata. Livepositioner kräver valfri F1TV-åtkomst och användbara data från den aktuella sessionen. En fungerande replay bevisar inte att åtkomst till livepositioner finns. Se [Track Map](/features/track-map).

### Varför är Pit Stops, Team Radio eller Championship Prediction otillgängliga? {/* #why-are-pit-stops-team-radio-or-championship-prediction-unavailable */}

De beror på extra data som publiceras för sessionen. Under livetiming kan de behöva F1TV Auth; under replay måste arkivet innehålla data. En godkänd token garanterar inte i sig alla dataflöden. Se [tillgänglighetsmatrisen](/features/f1tv-auth#availability-matrix).

### Varför har Pit Stops ett antal men inga stopptider? {/* #why-does-pit-stops-have-a-count-but-no-stop-times */}

Rapporterade depåräknare och tidsatta stopposter kommer från separata data. Ett positivt antal med en tom `stops`-lista är giltigt när timing rapporterar depåbesök men användbara detaljposter ännu inte har kommit. Antalet kan omfatta ett besök som slutar med att föraren bryter; det fastställer inte stillastående tid, tid i depågatan eller stoppvarv.

Däckstinter i Strategy analysis är också separata från stopptiming. En giltig token eller fungerande replay bevisar inte att alla livedetaljer för depåstopp är tillgängliga. Se [Pit Stops](/entities/pit-stops) för fält som kan vara null, räknarnas betydelse och skillnaden mellan stillastående tid, depågatstid och uppskattad tidsförlust.

Kortets [Pit stops-modul](/cards/pit-stops) visar rapporterade antal separat när en förare saknar detaljposter. En liveduration för depågatan kan lägga till en partiell detaljrad men kan inte fylla i saknad stillastående tid eller händelsetidsstämpel.

### Varför stannar livesensorerna mellan sessioner? {/* #why-do-live-sensors-stop-between-sessions */}

Mellan schemalagda sessioner visar liveobservationer `unknown` tills nya data kommer. Det är normalt i Integration Health. Om en livekälla slutar fungera under en session visar berörda entiteter `unavailable`. [Guiden för liveentiteter](/entities/live-data#availability-model) förklarar hur tillstånden används i automationer.

### Hur synkar jag uppdateringar med TV:n? {/* #how-do-i-match-updates-to-the-tv */}

Ställ in `number.f1_live_delay` manuellt eller mät fördröjningen med guidad kalibrering. [Live Delay](/features/live-delay) förklarar båda. För inspelade sessioner använder du [Replay Mode](/features/replay-mode) och dess uppspelningsreglage i stället.

### Kan jag se en session senare utan att få resultatet avslöjat? {/* #can-i-watch-a-session-later-without-seeing-results-first */}

Aktivera [No Spoiler Mode](/features/no-spoiler-mode) före sessionen. Ladda senare sessionsarkivet med [Replay Mode](/features/replay-mode). No Spoiler Mode är ingen inspelningstjänst, och arkivens täckning varierar.

### Replay Mode eller Developer mode? {/* #replay-mode-or-developer-mode */}

Använd Replay Mode för att titta på avslutade sessioner. [Developer mode](/help/developer-mode) använder en lokal timingdump för testning; det är ett annat arbetsflöde med andra reglage.

### Hur hittar jag Race Control, flaggor eller aktuell session? {/* #how-do-i-find-race-control-flags-or-the-current-session */}

Använd [Race Control](/entities/race-control) för meddelanden, [Track Status](/entities/track-status) för flaggor och [Current Session](/entities/current-session) för sessionsnamnet. [Session Status](/entities/session-status) rapporterar fasen, till exempel `live` eller `suspended`. En livefas visar inte i sig att det är ett lopp snarare än en träningssession.

### Kan jag visa varvräknaren och totalt antal varv? {/* #can-i-display-the-lap-counter-and-total-laps */}

Använd `sensor.f1_race_lap_count` och attributet `total_laps` när det finns. [Race Lap-referensen](/entities/race-lap) förklarar tillståndet. Saknat totalt varvantal kan betyda att källan ännu inte har levererat det.

### Kan jag visa minisektortider? {/* #can-i-show-minisector-times */}

Nej. Livetimingkällan levererar en status för varje minisektor men ingen tid per minisektor. I det modulära F1 Sensor-kortet lägger du till **S1/S2/S3 minisectors** för enbart statusblock eller **S1/S2/S3 with minisectors** för att placera blocken under den befintliga tiden för hela sektorn. Lila med en diamant betyder totalt bästa, grönt med en cirkel betyder personbästa och gult med en kvadrat betyder registrerat. Gult bevisar inte att minisektorn var långsammare än föregående varv.

Minisektorer är kortdata i stället för Home Assistant-sensorer eftersom de uppdateras snabbt för många förare och bara är användbara i aktuell sessionskontext. Om en session eller ett arkiv saknar segmentdata visar kortet sitt konfigurerade otillgänglighetstillstånd och håller vanlig sektortiming separat. Se [guiden för det modulära kortet](/cards/modular#show-minisectors).

## Felsökning {/* #troubleshooting */}

### Behöver jag en sensor för varje kortmodul? {/* #do-i-need-a-sensor-for-every-card-module */}

Nej. Med aktuella backendversioner hämtar det modulära kortet [data automatiskt](/features/card-data-and-sensors) för sina moduler. Behåll sensorentiteter för automationer, mallar, standardkort och äldre F1-kort. Livetiming, kontobehörigheter och sessionstillgänglighet gäller fortfarande. Manuell transkribering av Team Radio [kräver också sin sensorentitet](/features/team-radio-transcription).

### Installerar jag korten separat? {/* #do-i-install-the-cards-separately */}

Det modulära F1 Sensor-kortet följer med integrationen. Starta om Home Assistant efter installation och uppdatera webbläsaren. Följ sedan [Din första dashboard](/getting-started/first-dashboard). De utfasade korten för enskilda funktioner finns separat i det [frysta arkivet](https://github.com/Nicxe/f1-sensor-live-data-card).

### Varför ser jag fortfarande ett gammalt kort efter uppdateringen? {/* #why-do-i-still-see-an-old-card-after-updating */}

Webbläsaren kan ha cachat en äldre resurs eller en fristående resurs kan fortfarande vara konfigurerad. Följ [kortinstallation och laddningskontroller](/cards/installation). Om dashboarden fortfarande använder en utfasad korttyp följer du [kortmigreringen](/cards/modular-migration).

### Varför skiljer sig mitt entitetsnamn från dokumentationen? {/* #why-does-my-entity-name-differ-from-the-documentation */}

Visningsnamn kan vara översatta; äldre eller anpassade installationer kan också ha andra entitets-ID:n. Välj den faktiska entiteten i den visuella redigeraren. Exemplen använder standard-ID:n; de är inte instruktioner att byta namn på dina.

### Varför saknas nyligen tillagda sensorer? {/* #why-are-newly-added-sensors-missing */}

Öppna **F1 Sensor → Reconfigure**, aktivera livedata vid behov och välj funktionen. Vissa funktioner, bland annat Favorite Driver, måste väljas aktivt. Använd [konfigurationsguiden](/getting-started/add-integration).

## Hittar du inte svaret? {/* #cant-find-the-answer-youre-looking-for */}

Börja med [felsökning](/help/overview), [samla sedan loggar](/help/debug-logging) och [be om hjälp](/help/contact).
