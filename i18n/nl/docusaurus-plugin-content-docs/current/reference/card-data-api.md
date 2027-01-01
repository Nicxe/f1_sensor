---
id: card-data-api
title: "Card-gegevensprotocol"
description: "Detectie per entry, versiebeheer voor directe gegevensabonnementen, beschermingsregels en levenscyclusgaranties voor F1 Sensor-kaartclients."
---

Deze referentie beschrijft het directe gegevenstransport van de modulaire kaart. Sensorstatussen en attributen blijven beschikbaar wanneer hun entiteiten zijn geselecteerd. [Card-gegevens](/features/card-data-and-sensors) zijn automatisch en onafhankelijk van sensorblootstelling. Modulesabonnementen halen de gedeelde gegevensbronnen op die ze nodig hebben.

## Ondersteuning ontdekken {/* #discover-support */}

Verzend `f1_sensor/entities` via de geauthenticeerde WebSocket-API van Home Assistant. Elke entry bevat de bestaande entiteitskoppelingen en aanvullende `data_api`-metadata: `protocol_version`, `supported`, `enabled`, `automatic`, `race_control_event`, `lap_history_version` en `configuration_required`. Huidige backends stellen `automatic: true` in, vermelden alle ondersteunde generieke gebieden in `enabled` en stellen `configuration_required: false` in. Beschikbaarheid wordt per gegevensgebied apart gerapporteerd; het adverteren van een dataset geeft geen live of geauthenticeerde toegang.

Een client op een oudere backend zonder `data_api` gebruikt bestaande entiteitsdetectie. Een client met directe ondersteuning kiest het transport per gegevensgebied. Een fout, beschermingsblokkade of ontbrekend antwoord van een geadverteerd direct transport autoriseert geen stille terugval naar entiteitattributen.

## Abonneren {/* #subscribe */}

```json
{
  "id": 10,
  "type": "f1_sensor/data/subscribe",
  "entry_id": "YOUR_CONFIG_ENTRY_ID",
  "protocol_version": 1,
  "data_keys": ["driver_standings", "constructor_standings"]
}
```

De opdracht bevestigt het abonnement, verstuurt eerst zijn eigen initiële snapshot voor elk aangevraagd gebied en stuurt daarna gewijzigde aangevraagde gebieden. Er is geen aparte initiële GET. Afmelden gebeurt met de standaard `unsubscribe_events`-opdracht van Home Assistant. Onbekende entries, niet-ondersteunde gebieden en een niet-geladen runtime geven expliciete fouten terug. In de automatische backend is er geen upgrade-bevestigingsfout.

## Eén teamgenootkoppeling lezen {/* #read-one-teammate-pairing */}

Abonneer je op `teammate_duels` voor Grand Prix-scores van het huidige seizoen. De samenvatting geeft het team, beide coureur-ID's in de weergegeven volgorde, hun overwinningen, aantallen beslechte en uitgesloten rondes, en een revisie voor elke koppeling. De optionele sensor gebruikt dezelfde samenvatting.

Wanneer iemand een koppeling opent, stuur dan `f1_sensor/teammate_duels/details` met het geabonneerde `entry_id`, het gehele getal `season`, `constructor_id`, geordende `driver_ids` en de `revision` van die koppeling. Het antwoord bevat de afzonderlijke races voor die koppeling. De opzoeking leest de seizoensresultaten die al door de integratie worden bijgehouden. Een ander seizoen of een verouderde koppelingrevisie geeft `changed` terug. Wis oude rijen wanneer de samenvatting verandert of wanneer bescherming van kracht wordt.

## Teamstatistieken lezen {/* #read-team-statistics */}

De [Teamstatistiekenmodule](/cards/comparisons#team-statistics-module) abonneert zich op `team_gp_stats` en `constructor_standings` voor het huidige seizoen. Voeg `team_qualifying` toe voor kwalificatiemaatstaven en `team_sprint_stats` voor sprintmaatstaven, weekendtotalen, bijdragen van coureurs of rondedetails. Elk abonnement dekt alle constructeurs. Het wijzigen van de teamselectie gebruikt dezelfde resultaten.

De drie teamdatasets geven `season` en `rounds` terug onder `payload.attributes`. Elke ronde bevat `round`, `race_name` en `teams`. Elk team heeft een `id`, een `name` en een lijst met `cars` met coureur-`id` en `code`. Koppel teams aan de hand van de constructor-ID binnen dezelfde entry, hetzelfde seizoen en dezelfde ronde. Een coureur kan van team wisselen.

| Dataset | Resultaatvelden |
| --- | --- |
| `team_gp_stats` | Elke auto heeft `position`, `classified`, `grid`, `points`, `laps`, `status` en `fastest`. De ronde bevat `winner_laps` en `sprint_scheduled`. |
| `team_sprint_stats` | Dezelfde autofields en `winner_laps` voor de sprintrace. |
| `team_qualifying` | Elke auto heeft `position`, vlaggen `q2` en `q3` voor vastgelegde tijden, en het ondertekende gat `gap_ms` tot de snelste kwalificatie-deelnemer in hun laatste gedeelde getimede segment. |

De race-`status` is `finished`, `dnf`, `dns`, `dsq` of `unknown_status`. Lees `classified` afzonderlijk, omdat een coureur die uitvalt nog steeds een geklasseerde positie kan krijgen. Behoud `null` voor ontbrekende waarden. Bijvoorbeeld: `sprint_scheduled: false` bevestigt een weekend zonder sprint, terwijl `null` betekent dat de kalender het schema niet kan bevestigen.

## Pitservice voor teams en teamgenoten lezen {/* #read-pit-service-for-teams-and-teammates */}

Met huidige GP-resultaten geladen voor de entry en zonder spoilers, stuur `f1_sensor/history/pit_stops` met `entry_id`, het gehele getal `year` van die resultaten en `comparison: true`. Als de vlag wordt weggelaten, blijft de oorspronkelijke archiefsamenvatting behouden. Neem `round_count` uit alle gepubliceerde GP-resultaten op om beide weergaven samen te verversen wanneer er een nieuwe ronde arriveert. Deel de aanvraag over selecties. Controleer de teruggegeven provider, het jaar en de status voordat je rijen samenvoegt. Verwerp oude resultaten bij een wijziging in entry, seizoen of line-up.

Beide weergaven geven `refresh_after` terug in seconden voor ondersteunde seizoenen. Deel één vernieuwings-timer per actieve aanvraag. Pauzeer die in een verborgen tabblad en annuleer hem wanneer de laatste lezer vertrekt. Een tijdelijke verbindingsfout zonder antwoord kan na 15 minuten opnieuw worden geprobeerd.

De vergelijking gebruikt dezelfde gecachte DHL-tabellen en geeft `rounds` terug. Elk item bevat de Jolpica `round`, een `state` (`ready`, `stale`, `pending`, `failed` of `unmatched`) en `teams[constructorId][driverId]` met de gepubliceerde stops. Elke stop heeft een positief geheel getal `time_ms`, optionele `lap` en optionele DHL `points`. Nul punten tellen mee. Een lege array geeft aan dat er voor die deelnemer geen bruikbare stop is. Alleen gereedgemaakte en expliciet als verouderd gemarkeerde rondes leveren tijden. De integratie sluit een race uit als die het circuit, team of de coureur niet betrouwbaar kan matchen. Als de kalender het begin van het weekend vermeldt, kunnen de geverifieerde leaderboardstops een GP-datum een of twee dagen later op hetzelfde circuit bevestigen.

## Enveloppen lezen {/* #read-envelopes */}

Elke snapshot bevat `protocol_version`, `entry_id`, `dataset`, `source`, `context`, `generation`, `revision`, `status`, `reason`, `timestamps` en `payload`. `payload` bevat verwerkte `state` en `attributes`. Status is `ready`, `stale`, `loading`, `unavailable`, `blocked`, `unsupported` of `closed`.

Bron is `static`, `live` of `replay`. Live context identificeert de sessie, replay-generatie, livevertraging en kwalificatiegedeelte. Kwalificatiecontext komt onmiddellijk binnen; clients verbergen timing uit een eerder deel totdat de bijbehorende update arriveert. No Spoiler Mode verbergt de deelmetadata terwijl bescherming actief is. Statische context bevat bekend seizoen en bekende ronde. Tijdstempels onderscheiden bekende observatietijd van ontvangsttijd; onbekende observatietijd is `null`. Clients mogen ontvangsttijd niet als versheid van de bron labelen.

Replaybron en sessie-identiteit volgen de actieve input, inclusief het inhalen voordat het afspelen van de transportstream begint. Een andere sessie selecteren in de replaybediening herlabelt gegevens van de nog lopende transportstream niet. Wanneer replay de input bezit maar de index onbekend is, wacht sessiegebonden data op een geverifieerde identiteit.

Een generatie trekt eerder werk in na herladen, sessiewijzigingen of heropbouw van de replay. Revisie ordent wijzigingen binnen de generatie. Clients verwerpen oudere revisies en ingetrokken generaties, en stoppen met het gebruiken van gegevens na `closed`. Combineer geen livegebieden uit verschillende generaties.

Statische gebieden publiceren bij wijziging. Algemene livegegevens zijn beperkt tot één publicatie per seconde per gebied. Context- en beschermingswijzigingen worden onmiddellijk geleverd. No Spoiler Mode en Live Delay gelden voor initiële snapshots, caches en herverbindingen, evenals voor latere updates.

Gebruik expliciete `status`- en `reason`-waarden bij het beschrijven van beschikbaarheid. `source_inactive` alleen bewijst geen normale sessiestilstand. `source_update_failed` markeert een verouderde bronupdate; de leeftijd van een bericht dat zelden verandert niet. Een `ready`-payload kan onbekende individuele waarden bevatten zonder dat de andere velden onbeschikbaar worden.

Attributen voor kampioenschapsvoorspelling omvatten `session_key`, `session_type` en `prediction_status` (`waiting_for_session`, `not_applicable`, `waiting_for_prediction` of `ready`). Voorspellingsgegevens vereisen een geïdentificeerde Race of Sprint. Oudere payloads kunnen deze aanvullende attributen missen en behouden hun bestaande afhandelingswijze voor beschikbaarheid.

Attributen voor replaystatus omvatten `download_error_code` en `archive_identity`. Bekende laadcodes zijn `archive_identity_conflict` en `cache_normalization_incompatible`; een onbekende code behoudt de generieke presentatie van de laadfout. Status `missing` van de archiefidentiteit betekent dat er onvoldoende bewijs was om de opname te verifiëren, niet een bekende conflictstatus. Beide velden zijn ook beschikbaar op de bestaande replaystatussensor.

## Rondengeschiedenis voor Race Trace {/* #lap-history-for-race-trace */}

Race Trace gebruikt de bestaande directe abonnementen `driver_positions` en `session_context`. Detectie adverteert `data_api.lap_history_version: 1`; de `driver_positions`-payload bevat ook `attributes.lap_history_version: 1` en `attributes.lap_history_session_type`. Dit laatste is het bekende sessietype, zoals `Race` of `Sprint`, of `null` zolang het onbekend is. Deze aanvullende versie van de rondengeschiedenis staat los van de `protocol_version` van de envelop.

Elke coureur behoudt de bestaande velden `laps` en `completed_laps` en voegt `lap_metadata` toe, gekoppeld aan het rondenummer. Bijvoorbeeld kan een deel van de `driver_positions`-attributen het volgende bevatten:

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

| Associatie | Betekenis | Reden |
| --- | --- | --- |
| `confirmed` | De rondetijd en de geregistreerde tijd werden expliciet gekoppeld in dezelfde timingwaarneming. | `null` |
| `inferred` | De accumulator gebruikte een bewaarde rondetijd of leidde een waarde af omdat de update er geen verstrekte. | `retained_lap_number` of `missing_lap_number` |
| `ambiguous` | Een samengevoegde momentopname legt de koppeling niet vast, of een gewijzigde tijd kan niet veilig aan die ronde worden gekoppeld. | `snapshot_unverified` of `ambiguous_correction` |

Een bevestigde koppeling kan afkomstig zijn van `NumberOfLaps` en `LastLapTime.Value` in dezelfde ruwe `TimingData`-rij, of `LapNumber` en `LapTime` in dezelfde ruwe `TimingAppData`-stintupdate. Een samengevoegde initiële momentopname alleen bewijst niet dat die velden samen zijn aangekomen. Live en replay gebruiken dezelfde associatieregels.

Metadata hoort bij de momenteel opgeslagen `laps`-waarde. Een ongewijzigde herstelde waarde kan zijn eerdere bewijs behouden; een gewijzigde waarde kan geen bevestiging erven van een oudere tijd. Bevestiging legt de associatie vast, niet de officiële geldigheid, sectorconsistentie of geschiktheid voor tempoanalyse. De afzonderlijke kwaliteitsvelden van de strategie bewaren die betekenissen.

Race Trace accepteert alleen bevestigde, positieve, eindige duurwaarden op rondetijden die niet groter zijn dan de bekende `completed_laps` van de coureur, afgetopt op ronde 500. Ontbrekende metadata blijft onzeker. Alleen rondetijden met herkende associatiemetadata leggen het waargenomen bereik vast; bewaarde oude tijden zonder dat bewijs kunnen de as niet verlengen na een reset van de kijkcontext. Afgeleide en dubbelzinnige waarnemingen kunnen dat bereik als gaten uitbreiden. Genormaliseerde dubbele rondesleutels tellen één keer mee wanneer hun tijden overeenkomen; tegenstrijdige aliassen zonder revisievolgorde verbreken de cumulatieve reeks. Een geaccepteerde vervangende momentopname herberekent de reeks in plaats van nog een ronde toe te voegen.

Clients vereisen overeenkomende entry-, bron-, sessie-, generatie- en vertragingscontexten over de directe timing- en sessie-enveloppen heen, en passen hun revisie- en spoilercontroles toe vóór de berekening. Race Trace is alleen beschikbaar voor een geïdentificeerde Race of Sprint. Onbekend sessietype wacht; een bekend ander type is niet van toepassing. Een oudere backend zonder het geadverteerde contract wordt niet ondersteund voor deze meting. Tijdelijk ontbrekende gegevens op een ondersteunde backend zijn in afwachting en mogen geen fallback naar entiteitgeschiedenis activeren.

De kaart berekent gehele millisecondeverschillen vanaf zijn vaste anker voordat seconden worden geformatteerd of het weergegeven rondereik wordt bijgesneden. Ze gebruikt geen tempofilters van de strategie, leidt geen gelijktijdig raceverschil af en vraagt geen extra upstream-feed op. Zie [Grafiek met rondetijden](/cards/lap-history#lap-chart-module) voor de formule, selectie en gap-gedrag.

### Optionele gebeurtenismarkeringen {/* #optional-event-markers */}

De optie `event_markers` van de Lap history chart is standaard ingesteld op `[]`. Ondersteunde waarden zijn `pit`, `sc`, `vsc` en `red_flag`. Door een markeertype in te schakelen wordt het bestaande gedeelde analyseabonnement voor die invoer gebruikt. Er wordt geen andere upstream F1-verbinding geopend. Wanneer geen ingeschakelde module analyse nodig heeft, laat de kaart zijn abonnement los. Bestaande vereisten voor brontoegang blijven van kracht, inclusief geauthenticeerde live `PitStopSeries`-gegevens.

Markeringen hebben een afzonderlijk additief contract. De directe `driver_positions`-attributen omvatten `race_trace_observation`; het analyseantwoord omvat `race_trace_markers`. Beide bevatten `version: 1`, `status`, `reason` en `context`. Timing gebruikt `timing_as_of`; markeringen gebruiken `as_of` en een `events`-array, beperkt tot 500 gebeurtenissen. Ontbrekende ondersteuning voor markeringen laat de cumulatieve rondetijddiagram bruikbaar.

Markeringen worden geprojecteerd vanuit de bestaande gedeelde tijdlijn, waarvan de bewaarbeperking van 500 gebeurtenissen **alle** gebeurteniscategorieën telt, inclusief de voltooide ronden van elke coureur. Dit is geen aparte toewijzing van 500 markeringsgebeurtenissen. Uitval kan eerdere pitstops en vlagwisselingen verwijderen voordat de race eindigt, terwijl de onafhankelijke accumulator van de rondegeschiedenis die rondes nog steeds bevat. De markeringsmomentopname mag niet worden beschreven als volledige racegeschiedenis.

De gedeelde observatiecontext bevat:

| Veld | Betekenis |
| --- | --- |
| `token` | Ondoorzichtige identiteit van de verbruikte kijkcontext. |
| `entry_id`, `source`, `session_id` | Installatie, live-/replaybron en sessie-identiteit. |
| `source_epoch` | Bron- of replay-heropbouw-epoch. |
| `delay_epoch` | Epoch van vertragingswijziging; terugkeren naar dezelfde vertragingswaarde hergebruikt geen oudere context. |
| `delay_seconds` | Vertraging die met die waarnemingen is geassocieerd. |

Observatiecursors bevatten een positief geheel getal `sequence`, een niet-negatief geheel getal `source_time_ms` en `time_domain`, ofwel `utc` of `replay_offset`. Sequentie beschrijft de gedeelde observatievolgorde van ruwe frames, niet een analyse-revisie of publicatietelling. Brontijd is UTC-epochmilliseconden of replay-offsetmilliseconden volgens het domein. Een voorbeeld van een timingwaarneming is:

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

De timingbarrière komt van daadwerkelijk verbruikte ruwe timinginvoer. Samengevoegde initiële momentopnamen, de huidige replaypositie, ontvangsttijd en publicatierevisies leggen dat bewijs niet vast. Clients vereisen overeenkomende observatiecontexten evenals de directe-gegevenscontext van de basisgrafiek en spoilercontroles.

De volledige markeringsmomentopname wacht wanneer de `as_of` vóór `timing_as_of` ligt in sequentie of brontijd, of wanneer de tijddomeinen verschillen. Elke gebeurtenis draagt `context_token` en `observation_cursor`, begrensd door de `as_of` van de momentopname. Elk anker van de referentiecoureur heeft zijn eigen `observation_cursor`, begrensd door de cursor van de gebeurtenis. Een achteraf gedateerde gebeurtenis kan geen latere voltooiingswaarneming lenen. Producten behouden onafhankelijke revisies; hun revisienummers vergelijken is geen vervanging voor deze controles.

Elke genormaliseerde gebeurtenis heeft een stabiele `event_id`, een positief geheel getal `revision`, `kind`, `phase`, `source` en optionele `description`:

| Type | Vereist anker | Fases |
| --- | --- | --- |
| `pit` | `driver_number`, geheel getal `lap_number`, `anchor_type: "driver_lap"`; bron `PitStopSeries`. | `point` |
| `sc`, `vsc`, `red_flag` | `reference_anchors[driver_number]` met geheel getal `lap_number`, `basis: "confirmed_completed"` en zijn observatiecursor; bron `TrackStatus`. | `start`, `ending`, `end` |

Rondetijden moeten binnen 1–500 liggen. Globale markeringen selecteren alleen de expliciete referentiecoureur van de grafiek en betekenen **na de geobserveerde voltooide ronde** van die coureur. Ze gebruiken niet de ronde van de leider, leiden geen kruistijd af en beschrijven geen blootstelling over de volledige ronde. De `ending`-fase is een aankondiging, geen geobserveerde duidelijke toestand. Ontbrekende ankers blijven ongeplot; ontbrekende eindpunten worden niet afgeleid. De client toont afzonderlijke gebeurtenispunten in plaats van intervallen of `end_lap`-waarden te construeren.

Voor elke gebeurtenisidentiteit vervangt de nieuwste revisie de vorige gebeurtenis vóór selectie en filtering van het weergavebereik. Een onveilige correctie mag geen ouder punt zichtbaar laten. Tegenstrijdige kandidaten met dezelfde revisie zijn dubbelzinnig, en ongeldige herkomst van een gebeurtenis veto't die identiteit in plaats van een oudere revisie nieuw leven in te blazen. Markerprojectie wijzigt geen cumulatieve waarden, vult geen timinggaten op en past geen tempofilters van de strategie toe. Een punt kan verschijnen in de aparte gebeurtenisstrook op een ronde met een ontbrekende delta, zonder een verticale waarde te verzinnen.

Wachten op de timingbarrière kan langer duren wanneer een vlag- of pitgebeurtenis arriveert tijdens een onderbreking of na de laatste ruwe timingupdate. Rapporteer dit als markeringsgegevens in behandeling terwijl de basisgrafiek behouden blijft. Veranderingen in vertraging, bronveranderingen, terugspoelen, verbreken van de verbinding en onbekende of actieve spoilerbeveiliging moeten onveilige markeringen en hun details wissen; behouden of bevroren weergaven omzeilen deze regels niet.

## Gedeeld eigenaarschap en speciale transporten {/* #shared-ownership-and-special-transports */}

Runtime bezit neutrale rekenmodellen, coördinatorlisteners, bewaarde sessie-accumulatoren en tijdsafhankelijke updates. Bestaande providers, HTTP-caches, opslag en de gedeelde LiveBus voeren de verzameling uit. Er worden geen verborgen sensorentiteiten gemaakt voor kaartgegevens. Meerdere clients delen elk gegevensgebied en de onderliggende vraag van de coördinator; het verwijderen van de laatste client laat de on-demand listeners vrij. Benodigde incrementele geschiedenis behoudt achtergrondvraag binnen bestaande sessievensters wanneer live timing is ingeschakeld. Statische bronnen laden lui op, waarbij bovenliggende bronnen gereed zijn vóór afgeleide voorspellingen, documenten of circuitgeschiedenis. Het sluiten van een kaart laat on-demand polling en afhankelijkheidslisteners vrij; een actieve sensor behoudt zijn eigen vraag.

Automatische backends adverteren `race_control_event: "f1_sensor_race_control_data"` voor live logupdates op adresniveau. Dit kaartkanaal schrijft een installatie niet in voor openbare automatiseringsgebeurtenissen. Openbare `f1_sensor_race_control_event`-levering behoudt zijn eerdere sensor-/oude vraag. Oudere backends zonder dit veld gebruiken het bestaande gebeurtenispad.

Kaart-, analyse-, minisector-, archief- en telemetriesystemen behouden hun gespecialiseerde API's. Reads van de Race Control-logboeken en de `clear_race_control_log`-actie accepteren `entry_id` voor gebruik zonder sensor, of de bestaande `entity_id`. Geef één adres op.

### Archieftraining en sprintkwalificatie {/* #archive-practice-and-sprint-qualifying */}

Het `f1_sensor/history/catalog`-antwoord identificeert trainings- en sprintkwalificatiesessies met een geverifieerd schema door `coverage.results` in te stellen op `on_demand`. Een archiefclient vraagt een geselecteerde classificatie op via `f1_sensor/history/results` met de exacte `year`, `round`, `session_key` en `session_type` uit de catalogus. Geef `entry_id` door om de gekozen integratie-installatie aan te spreken. Trainingssleutels onderscheiden FP1, FP2 en FP3. Sprintkwalificatie gebruikt `sprint_qualifying`, inclusief historische sprint shootout-sessies.

Voor de alpha-resultaten van Jolpica is `coverage.provider` `jolpica` en `coverage.source` `jolpica_alpha`. Het resultaat bevat de selectie-identiteit, classificatierijen, attributie en deze extra velden.

| Veld | Betekenis |
| --- | --- |
| `coverage.results` | `available` voor een classificatie, `no_data` voor een geldige lege classificatie, `not_yet_available` vóór het opzoekvenster, `not_available` voor een ongeverifieerde of geannuleerde sessie, of `provider_unavailable` voor een mislukte opvraging. |
| `coverage.stale` | Een opgeslagen tabel wordt getoond na een mislukte hercontrole. |
| `coverage.reason` | Optionele reden voor een niet-beschikbaar resultaat of verouderde tabel. |
| `fetched_at` | UTC ISO 8601-opvraagtijd voor de responsgegevens, of `null`. |
| `retry_at` | Vroegste UTC ISO 8601-tijd voor een nieuwe controle, of `null`. Dit geldt voor expliciete verversingen. |

De integratie verifieert de selectie aan de hand van de Ergast-sessiecatalogus. Als de catalogus niet beschikbaar is, rapporteert de opvraging een providerfout. Het opzoekvenster opent om middernacht na de geplande datum van de sessie in de tijdzone van het circuit. Opvragingen worden op verzoek uitgevoerd en gebruiken een gedeelde cache. Behoud ontbrekende velden bij het weergeven van een classificatie.

## Metadata voor upgrade {/* #upgrade-metadata */}

Config-entryschema 4.4 behoudt de sensorconfiguratie en vereist geen upgradekeuze. `card_data_notice_version` in entrygegevens legt vast dat eenmalige informatie is getoond. Het bepaalt nooit de werking. Nieuwe installaties starten met deze informatie al bevestigd.

Oude `card_data_features`- en `data_choice_version`-waarden blijven behouden als inerte metadata wanneer ze aanwezig zijn; ze beperken noch de toegang tot de kaart, noch blokkeren ze de setup. `exposed_sensor_keys`, wanneer aanwezig, blijft de gezaghebbende allowlist voor sensoren. Bestaande semantiek voor legacysensorselectie blijft behouden wanneer die allowlist ontbreekt. Vrijwillige verminderingen van sensoren vereisen beoordeling voordat registryvermeldingen worden verwijderd.

Oudere backends zonder `data_api` gebruiken het entiteitspad. Oudere directe backends kunnen nog steeds beperkte gegevens of `configuration_required` aankondigen; clients behouden hun bestaande fail-closed-afhandeling voor die versies. De nieuwe backendwerking is niet afhankelijk van die legacystatus.
