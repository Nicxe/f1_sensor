---
id: card-data-api
title: Kortdataprotokoll
description: Upptäckt per integrationspost, versionsstyrda direktdataprenumerationer, skyddsregler och livscykelgarantier för F1 Sensor-kortklienter.
---

Referensen beskriver modulkortets direkta datatransport. Sensortillstånd och attribut finns kvar när deras entiteter är valda. [Kortdata](/features/card-data-and-sensors) hanteras automatiskt och oberoende av sensorexponering. Modulprenumerationer aktiverar de gemensamma datakällor de behöver.

## Upptäck stöd {/* #discover-support */}

Skicka `f1_sensor/entities` via Home Assistants autentiserade WebSocket-API. Varje post innehåller befintliga entitetsmappningar och tillagd `data_api`-metadata: `protocol_version`, `supported`, `enabled`, `automatic`, `race_control_event`, `lap_history_version` och `configuration_required`. Aktuella backender anger `automatic: true`, listar alla stödda generiska områden i `enabled` och anger `configuration_required: false`. Tillgänglighet rapporteras separat för varje dataområde. Att annonsera en datamängd ger inte liveåtkomst eller autentiserad åtkomst.

En klient på en äldre backend utan `data_api` använder befintlig entitetsupptäckt. En klient med direktstöd väljer transport per dataområde. Ett fel, en skyddsblockering eller ett saknat svar från annonserad direkttransport tillåter inte tyst återgång till entitetsattribut.

## Prenumerera {/* #subscribe */}

```json
{
  "id": 10,
  "type": "f1_sensor/data/subscribe",
  "entry_id": "YOUR_CONFIG_ENTRY_ID",
  "protocol_version": 1,
  "data_keys": ["driver_standings", "constructor_standings"]
}
```

Kommandot bekräftar prenumerationen, skickar en egen första ögonblicksbild för varje begärt område och skickar därefter ändrade begärda områden. Det finns ingen separat inledande GET. Avsluta prenumerationen med Home Assistants vanliga `unsubscribe_events`-kommando. Okända poster, områden utan stöd och urladdad runtime ger uttryckliga fel. Den automatiska backenden har inget fel för saknad uppgraderingsbekräftelse.

## Läs ett teamkamratpar {/* #read-one-teammate-pairing */}

Prenumerera på `teammate_duels` för aktuell säsongs Grand Prix-ställning. Sammanfattningen ger teamet, båda förar-ID:n i visningsordning, deras segrar, antal avgjorda och uteslutna deltävlingar samt en revision för varje par. Den valfria sensorn använder samma sammanfattning.

När någon öppnar ett par, skicka `f1_sensor/teammate_duels/details` med prenumererat `entry_id`, heltalsvärdet `season`, `constructor_id`, ordnade `driver_ids` och parets `revision`. Svaret innehåller de enskilda loppen för paret. Uppslaget läser säsongsresultaten som integrationen redan har. En annan säsong eller föråldrad parrevision ger `changed`. Rensa gamla rader när sammanfattningen ändras eller skydd aktiveras.

## Läs teamstatistik {/* #read-team-statistics */}

[Team statistics-modulen](/cards/comparisons#team-statistics-module) prenumererar på `team_gp_stats` och `constructor_standings` för aktuell säsong. Lägg till `team_qualifying` för kvalmått och `team_sprint_stats` för sprintmått, helgtotaler, förarbidrag eller deltävlingens detaljer. Varje prenumeration omfattar alla konstruktörer. Ändrat teamval använder samma resultat.

De tre teamdatamängderna returnerar `season` och `rounds` under `payload.attributes`. Varje deltävling innehåller `round`, `race_name` och `teams`. Varje team har `id`, `name` och en lista `cars` med förarens `id` och `code`. Matcha team efter konstruktörs-ID inom samma post, säsong och deltävling. En förare kan byta team.

| Datamängd | Resultatfält |
| --- | --- |
| `team_gp_stats` | Varje bil har `position`, `classified`, `grid`, `points`, `laps`, `status` och `fastest`. Deltävlingen innehåller `winner_laps` och `sprint_scheduled`. |
| `team_sprint_stats` | Samma bilfält och `winner_laps` för sprintloppet. |
| `team_qualifying` | Varje bil har `position`, flaggorna `q2` och `q3` för registrerade tider och den signerade differensen `gap_ms` till snabbaste kvalförare i deras sista gemensamma tidtagna segment. |

Loppets `status` är `finished`, `dnf`, `dns`, `dsq` eller `unknown_status`. Läs `classified` separat eftersom en förare som bryter fortfarande kan få en klassificerad position. Bevara `null` för saknade värden. Till exempel bekräftar `sprint_scheduled: false` en helg utan sprint, medan `null` betyder att kalendern inte kan bekräfta schemat.

## Läs depåservice för team och teamkamrater {/* #read-pit-service-for-teams-and-teammates */}

Med aktuella GP-resultat laddade för posten och utan spoilerskydd, skicka `f1_sensor/history/pit_stops` med `entry_id`, resultatens heltalsår `year` och `comparison: true`. Utelämnad flagga behåller ursprunglig arkivsammanfattning. Inkludera `round_count` från alla publicerade GP-resultat för att uppdatera båda vyerna tillsammans när en ny deltävling kommer. Dela begäran mellan val. Kontrollera returnerad leverantör, år och status innan rader sammanfogas. Kasta gamla resultat vid byte av post, säsong eller föraruppställning.

Båda vyerna returnerar `refresh_after` i sekunder för stödda säsonger. Dela en uppdateringstimer per aktiv begäran. Pausa den i en dold flik och avbryt när sista läsaren lämnar. Ett tillfälligt anslutningsfel utan svar kan försöka igen efter 15 minuter.

Jämförelsen använder samma cachade DHL-tabeller och returnerar `rounds`. Varje post har Jolpicas `round`, ett `state` (`ready`, `stale`, `pending`, `failed` eller `unmatched`) och `teams[constructorId][driverId]` med publicerade stopp. Varje stopp har ett positivt heltal `time_ms`, valfritt `lap` och valfria DHL-`points`. Noll poäng räknas. En tom array betyder inget användbart stopp för deltagaren. Bara klara och uttryckligt märkta föråldrade deltävlingar ger tider. Integrationen utesluter loppet om plats, team eller förare inte kan matchas tillförlitligt. Om kalendern anger helgens början kan de verifierade stopptabellerna bekräfta ett GP-datum en eller två dagar senare på samma bana.

## Läs meddelandehöljen {/* #read-envelopes */}

Varje ögonblicksbild innehåller `protocol_version`, `entry_id`, `dataset`, `source`, `context`, `generation`, `revision`, `status`, `reason`, `timestamps` och `payload`. `payload` innehåller bearbetade `state` och `attributes`. Status är `ready`, `stale`, `loading`, `unavailable`, `blocked`, `unsupported` eller `closed`.

Källan är `static`, `live` eller `replay`. Livekontext identifierar session, replaygeneration, livefördröjning och kvaldel. Kvalkontext kommer omedelbart. Klienter döljer timing från en tidigare del tills matchande uppdatering kommer. No Spoiler Mode döljer delmetadata medan skyddet är aktivt. Statisk kontext innehåller känt år och deltävling. Tidsstämplar skiljer känd observationstid från mottagningstid. Okänd observationstid är `null`. Klienter får inte märka mottagningstid som källans aktualitet.

Replaykälla och sessionsidentitet följer aktiv indata, inklusive upphämtning innan transportuppspelningen startar. Val av en annan session i replaykontrollerna märker inte om data från transporten som fortfarande körs. När replay äger indata men dess index är okänt väntar sessionsbundna data på en verifierad identitet.

En generation avvecklar tidigare arbete efter omladdning, sessionsbyte eller ombyggnad av replay. Revision ordnar ändringar inom generationen. Klienter kasserar äldre revisioner och avvecklade generationer och slutar använda data efter `closed`. Kombinera inte liveområden från olika generationer.

Statiska områden publiceras vid ändring. Allmänna livedata begränsas till en publicering per sekund och område. Kontext- och skyddsändringar levereras omedelbart. No Spoiler Mode och Live Delay gäller första ögonblicksbilder, cacher och återanslutningar liksom senare uppdateringar.

Använd uttryckliga `status`- och `reason`-värden för att beskriva tillgänglighet. `source_inactive` ensamt bevisar inte vanligt uppehåll mellan sessioner. `source_update_failed` markerar en föråldrad källuppdatering. Åldern på ett sällan ändrat meddelande gör det inte. En `ready`-nyttolast kan innehålla okända enskilda värden utan att övriga fält blir otillgängliga.

Attribut för mästerskapsprognos inkluderar `session_key`, `session_type` och `prediction_status` (`waiting_for_session`, `not_applicable`, `waiting_for_prediction` eller `ready`). Prognosdata kräver ett identifierat Race eller Sprint. Äldre nyttolaster kan sakna de tillagda attributen och behålla befintlig tillgänglighetshantering.

Replaystatusattribut inkluderar `download_error_code` och `archive_identity`. Kända laddningskoder är `archive_identity_conflict` och `cache_normalization_incompatible`. En okänd kod behåller den generiska laddningsfelvisningen. Arkividentitetsstatus `missing` betyder otillräckligt underlag för att verifiera inspelningen, inte en känd konflikt. Båda fälten finns också på befintlig replaystatussensor.

## Varvhistorik för Race Trace {/* #lap-history-for-race-trace */}

Race Trace använder befintliga direktprenumerationer på `driver_positions` och `session_context`. Upptäckten annonserar `data_api.lap_history_version: 1`. Nyttolasten för `driver_positions` innehåller också `attributes.lap_history_version: 1` och `attributes.lap_history_session_type`. Det senare är känd sessionstyp, som `Race` eller `Sprint`, eller `null` när okänd. Den tillagda varvhistorikversionen är separat från höljets `protocol_version`.

Varje förare behåller befintliga `laps` och `completed_laps` och får `lap_metadata` med varvnummer som nyckel. Exempelvis kan en del av attributen för `driver_positions` innehålla:

```json
{
  "lap_history_version": 1,
  "lap_history_session_type": "Race",
  "drivers": [
    {
      "racing_number": "4",
      "completed_laps": 12,
      "laps": { "12": "1:30.000" },
      "lap_metadata": {
        "12": { "association": "confirmed", "reason": null }
      }
    }
  ]
}
```

| Koppling | Betydelse | Orsak |
| --- | --- | --- |
| `confirmed` | Varvnummer och registrerad tid kopplades uttryckligen ihop i samma timingobservation. | `null` |
| `inferred` | Ackumulatorn använde ett behållet varvnummer eller härledde ett nummer eftersom uppdateringen inte gav något. | `retained_lap_number` eller `missing_lap_number` |
| `ambiguous` | En sammanfogad ögonblicksbild fastställer inte kopplingen, eller en ändrad tid kan inte säkert kopplas till varvet. | `snapshot_unverified` eller `ambiguous_correction` |

Ett bekräftat par kan komma från `NumberOfLaps` och `LastLapTime.Value` i samma råa `TimingData`-rad, eller `LapNumber` och `LapTime` i samma råa `TimingAppData`-stintuppdatering. En sammanfogad första ögonblicksbild bevisar inte ensam att fälten kom tillsammans. Live och replay använder samma kopplingsregler.

Metadata hör till det för tillfället sparade `laps`-värdet. Ett oförändrat återställt värde kan behålla sitt tidigare underlag. Ett ändrat värde får inte ärva bekräftelse från en äldre tid. Bekräftelse fastställer kopplingen, inte officiell giltighet, sektorkonsistens eller lämplighet för tempoanalys. Separata strategikvalitetsfält behåller dessa betydelser.

Race Trace accepterar bara bekräftade, positiva, ändliga varaktigheter på varvnummer som inte överstiger förarens kända `completed_laps`, med tak vid varv 500. Saknad metadata förblir osäker. Bara varvnummer med erkänd kopplingsmetadata fastställer observerat intervall. Behållna äldre tider utan sådant underlag kan inte utöka axeln efter återställning av visningskontext. Härledda och tvetydiga observationer kan utöka intervallet som luckor. Normaliserade dubbla varvnycklar räknas en gång när tiderna överensstämmer. Motstridiga alias utan revisionsordning bryter den ackumulerade serien. En accepterad ersättningsögonblicksbild räknar om serien i stället för att lägga till ett extra varv.

Klienter kräver matchande post, källa, session, generation och fördröjningskontext i direktmeddelandena för timing och session och tillämpar revisions- och spoilerkontroller före beräkning. Race Trace är bara tillgängligt för identifierat Race eller Sprint. Okänd sessionstyp väntar. En känd annan typ är inte tillämplig. En äldre backend utan annonserat kontrakt stöds inte för måttet. Tillfälligt saknade data på en stödd backend är väntande och får inte utlösa återgång till entitetshistorik.

Kortet beräknar heltalsmillisekunddifferenser från sin fasta förankringspunkt innan sekunder formateras eller visat varvintervall beskärs. Det använder inte strategins tempofilter, härleder inget samtidigt loppavstånd och begär inget ytterligare uppströmsflöde. Se [Lap history chart](/cards/lap-history#lap-chart-module) för formel, urval och luckhantering.

### Valfria händelsemarkörer {/* #optional-event-markers */}

Lap history chart-alternativet `event_markers` har standardvärdet `[]`. Stödda värden är `pit`, `sc`, `vsc` och `red_flag`. Aktivering av en markörtyp använder befintlig gemensam analysprenumeration för posten. Den öppnar ingen ytterligare uppströms F1-anslutning. När ingen aktiverad modul behöver analys släpper kortet prenumerationen. Befintliga källåtkomstkrav gäller fortfarande, inklusive autentiserade `PitStopSeries`-data live.

Markörer har ett separat tillagt kontrakt. Direkta `driver_positions`-attribut innehåller `race_trace_observation`. Analyssvaret innehåller `race_trace_markers`. Båda innehåller `version: 1`, `status`, `reason` och `context`. Timing använder `timing_as_of`. Markörer använder `as_of` och en `events`-array begränsad till 500 händelser. Saknat markörstöd lämnar det ackumulerade varvtidsdiagrammet användbart.

Markörer projiceras från den befintliga gemensamma tidslinjen, vars lagringsgräns på 500 händelser räknar **alla** händelsekategorier, inklusive varje förares slutförda varv. Detta är inte ett separat utrymme för 500 markörhändelser. Rensning kan ta bort tidigare depåstopp och flaggövergångar innan loppet slutar, medan den oberoende varvhistorikackumulatorn fortfarande innehåller varven. Markörögonblicksbilden får inte beskrivas som fullständig lopphistorik.

Den gemensamma observationskontexten innehåller:

| Fält | Betydelse |
| --- | --- |
| `token` | Ogenomskinlig identitet för konsumerad visningskontext. |
| `entry_id`, `source`, `session_id` | Installation, live-/replaykälla och sessionsidentitet. |
| `source_epoch` | Epok för källa eller replayombyggnad. |
| `delay_epoch` | Epok för fördröjningsändring. Återgång till samma fördröjningsvärde återanvänder inte äldre kontext. |
| `delay_seconds` | Fördröjning kopplad till observationerna. |

Observationsmarkörer innehåller ett positivt heltal `sequence`, ett icke-negativt heltal `source_time_ms` och `time_domain`, antingen `utc` eller `replay_offset`. Sequence beskriver gemensam observationsordning för rådatapaket, inte en analysrevision eller ett publiceringsantal. Källtiden är UTC-epokmillisekunder eller replayförskjutningsmillisekunder enligt domänen. Ett exempel på timingobservation är:

```json
{
  "version": 1,
  "status": "ready",
  "reason": null,
  "context": {
    "token": "context-token",
    "entry_id": "entry-one",
    "source": "replay",
    "session_id": "session-one",
    "source_epoch": "rebuild-two",
    "delay_epoch": 2,
    "delay_seconds": 0
  },
  "timing_as_of": {
    "sequence": 120,
    "source_time_ms": 12000,
    "time_domain": "replay_offset"
  }
}
```

Timingbarriären kommer från faktiskt konsumerad rå timingindata. Sammanfogade första ögonblicksbilder, aktuell replayposition, mottagningstid och publiceringsrevisioner fastställer inte detta underlag. Klienter kräver matchande observationskontexter utöver grunddiagrammets direktdatakontext och spoilerkontroller.

Hela markörögonblicksbilden väntar när dess `as_of` ligger före `timing_as_of` i sekvens eller källtid, eller när tidsdomänerna skiljer sig. Varje händelse har `context_token` och `observation_cursor`, begränsade av ögonblicksbildens `as_of`. Varje referensförarförankring har egen `observation_cursor`, begränsad av händelsens markör. En bakdaterad händelse får inte låna en senare varvslutsobservation. Produkterna behåller oberoende revisioner. Att jämföra revisionsnummer ersätter inte dessa kontroller.

Varje normaliserad händelse har stabilt `event_id`, positivt heltal `revision`, `kind`, `phase`, `source` och valfri `description`:

| Typ | Nödvändig förankring | Faser |
| --- | --- | --- |
| `pit` | `driver_number`, heltal `lap_number`, `anchor_type: "driver_lap"`; källa `PitStopSeries`. | `point` |
| `sc`, `vsc`, `red_flag` | `reference_anchors[driver_number]` med heltal `lap_number`, `basis: "confirmed_completed"` och dess observationsmarkör; källa `TrackStatus`. | `start`, `ending`, `end` |

Varvnummer måste ligga inom 1–500. Globala markörer väljer bara diagrammets uttryckliga referensförare och betyder **efter den förarens observerade slutförda varv**. De använder inte ledarens varv, härleder ingen passagetid och beskriver inte exponering under ett helt varv. Fasen `ending` är ett besked, inte ett observerat klart läge. Saknade förankringar ritas inte. Saknade slutpunkter härleds inte. Klienten visar separata händelsepunkter i stället för att konstruera intervall eller `end_lap`-värden.

För varje händelseidentitet ersätter senaste revisionen föregående händelse före urval och filtrering av visningsintervall. En osäker korrigering får inte lämna en äldre punkt synlig. Motstridiga kandidater på samma revision är tvetydiga, och ogiltig händelseproveniens stoppar identiteten i stället för att återuppliva en äldre revision. Markörprojektion ändrar inte ackumulerade värden, fyller inte timingluckor och tillämpar inte strategins tempofilter. En punkt kan visas i den separata händelseremsan vid ett varv med saknad differens utan att hitta på ett vertikalt värde.

Väntan på timingbarriären kan bli lång när en flagg- eller depåhändelse kommer under ett avbrott eller efter sista råa timinguppdateringen. Rapportera detta som väntande markördata och behåll grunddiagrammet. Fördröjningsändringar, källbyten, tillbakaspolning, frånkoppling och okänt eller aktivt spoilerskydd måste rensa osäkra markörer och deras detaljer. Behållna eller frysta vyer kringgår inte reglerna.

## Gemensamt ägarskap och specialtransporter {/* #shared-ownership-and-special-transports */}

Runtime äger neutrala beräkningsmodeller, koordinatorlyssnare, sparade sessionsackumulatorer och tidsberoende uppdateringar. Befintliga leverantörer, HTTP-cacher, lagring och gemensam LiveBus sköter insamlingen. Inga dolda sensorentiteter skapas för kortdata. Flera klienter delar varje dataområde och underliggande koordinatorbehov. När sista klienten tas bort släpps dess behovsstyrda lyssnare. Nödvändig inkrementell historik behåller bakgrundsbehov inom befintliga sessionsfönster när livetiming är aktiverat. Statiska källor förbereds först vid behov, med överordnade källor klara före härledda prognoser, dokument eller banhistorik. Ett stängt kort släpper behovsstyrd polling och beroendelyssnare. En aktiv sensor behåller sitt eget behov.

Automatiska backender annonserar `race_control_event: "f1_sensor_race_control_data"` för liveuppdateringar av loggen adresserade per post. Kortkanalen aktiverar inte publika automationshändelser för installationen. Publik leverans av `f1_sensor_race_control_event` behåller tidigare sensor-/legacybehov. Äldre backender utan fältet använder befintlig händelseväg.

Karta, analys, minisektorer, arkiv och telemetri behåller specialiserade API:er. Race Control-loggläsningar och åtgärden `clear_race_control_log` accepterar `entry_id` för användning utan sensor eller befintligt `entity_id`. Ange en adress.

### Arkiverad träning och sprintkval {/* #archive-practice-and-sprint-qualifying */}

Svaret från `f1_sensor/history/catalog` identifierar tränings- och sprintkvalsessioner med verifierat schema genom att ange `coverage.results` till `on_demand`. En arkivklient begär vald klassificering via `f1_sensor/history/results` med exakt `year`, `round`, `session_key` och `session_type` från katalogen. Skicka `entry_id` för att adressera vald integrationsinstallation. Träningsnycklar skiljer FP1, FP2 och FP3 åt. Sprintkval använder `sprint_qualifying`, inklusive historiska sprint shootout-sessioner.

För Jolpicas alfaresultat är `coverage.provider` `jolpica` och `coverage.source` `jolpica_alpha`. Resultatet innehåller urvalsidentitet, klassificeringsrader, källangivelse och dessa extra fält.

| Fält | Betydelse |
| --- | --- |
| `coverage.results` | `available` för en klassificering, `no_data` för giltig tom klassificering, `not_yet_available` före uppslagsfönstret, `not_available` för en overifierad eller inställd session, eller `provider_unavailable` för misslyckat uppslag. |
| `coverage.stale` | En sparad tabell visas efter misslyckad omkontroll. |
| `coverage.reason` | Valfri orsak till otillgängligt resultat eller föråldrad tabell. |
| `fetched_at` | Hämtningstid för svarsdata som UTC ISO 8601, eller `null`. |
| `retry_at` | Tidigaste tid för ny kontroll som UTC ISO 8601, eller `null`. Gäller uttryckliga uppdateringar. |

Integrationen verifierar urvalet mot Ergasts sessionskatalog. Om katalogen är otillgänglig rapporterar uppslaget ett leverantörsfel. Uppslagsfönstret öppnas vid midnatt efter sessionens planerade datum i banans tidszon. Uppslag körs på begäran och använder gemensam cache. Bevara saknade fält när klassificeringen visas.

## Uppgraderingsmetadata {/* #upgrade-metadata */}

Konfigurationspostens schema 4.4 bevarar sensorkonfiguration och kräver inget uppgraderingsval. `card_data_notice_version` i postdata registrerar att engångsinformation visats. Det styr aldrig driften. Nya installationer börjar med informationen redan bekräftad.

Gamla `card_data_features`- och `data_choice_version`-värden behålls som inaktiva metadata när de finns. De begränsar varken kortåtkomst eller blockerar installation. `exposed_sensor_keys`, när det finns, förblir styrande lista över tillåtna sensorer. Befintlig äldre sensorvalssemantik bevaras när listan saknas. Frivillig minskning av sensorer kräver granskning innan registerposter tas bort.

Äldre backender utan `data_api` använder entitetsvägen. Äldre direktbackender kan fortfarande annonsera begränsade data eller `configuration_required`. Klienter behåller sin befintliga hantering som stoppar åtkomst vid osäkerhet för de versionerna. Den nya backendens funktion beror inte på detta äldre tillstånd.
