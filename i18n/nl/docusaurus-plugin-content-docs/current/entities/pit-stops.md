---
id: pit-stops
title: "Pitstops"
description: "Vergelijk gerapporteerde pitbezoeken met de beschikbare stilstand- en pitlanetijden."
keywords: ["sensor.f1_pitstops", "pit stops pit lane pit count"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Vergelijk gerapporteerde pitbezoeken met de beschikbare stilstand- en pitlanetijden.

Toon op een dashboard [ pitbezoeken en stoptijden](/cards/pit-stops) zonder deze sensor zichtbaar te maken.

<EntityMeta id="pit-stops" />

<span id="state-and-attributes"></span>

:::info[Replay Mode of F1TV Auth live timing]
Deze entiteit blijft geregistreerd in Home Assistant. Ze wordt bijgewerkt in [Replay Mode](/features/replay-mode) en kan tijdens live sessies worden bijgewerkt wanneer [F1TV Auth](/features/f1tv-auth) is gekoppeld aan een geldig token en live pitstopgegevens beschikbaar zijn.

Aantallen en gedetailleerde stops staan los van elkaar. Openbare timing kan pit-aantallen per coureur bevatten terwijl de gedetailleerde stopfeed ontbreekt. De Pit Stops-entiteit en de kaartdataset gebruiken nog steeds de beschikbaarheidsregels van Replay Mode of geauthenticeerde live data; openbare bronaantallen alleen schakelen ze niet in zonder verbonden toegang. Een geaccepteerd token garandeert niet elk detailveld. Zie de [vergelijking van accountbeschikbaarheid](/features/f1tv-auth#availability-matrix).
:::

Gerapporteerde pit-aantallen en beschikbare stoprecords uit F1 Live Timing, gegroepeerd per auto.

## Status {/* #state */}

- Geheel getal: totaal gerapporteerd aantal pitstops voor de huidige sessie. Een pit-entry kan dit aantal verhogen voordat er een tijdgestuurd stoprecord beschikbaar is.
- `unknown` tijdens een geplande onderbreking of terwijl een gezonde, in aanmerking komende live bron nog geen pitgegevens heeft aangeleverd.
- Een gerapporteerd aantal van `0` is geldig.
- `unavailable`: de live- of replaybron voldoet momenteel niet aan de beschikbaarheidsvereisten van de entiteit.

**Voorbeeld**
```text
7
```

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `cars` | object | Kaart van racenummers naar gerapporteerde aantallen en beschikbare stoprecords |
| `last_update` | string of null | ISO-8601-tijdstip waarop Home Assistant deze dataset voor het laatst heeft geleverd, inclusief updates met alleen een aantal; niet het tijdstip van een pitstopgebeurtenis |

### `cars` entries (gekoppeld aan racenummer) {/* #cars-entries-keyed-by-racing-number */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `tla` | string of null | Coureurscode (TLA), indien beschikbaar |
| `name` | string of null | Naam van de coureur, indien beschikbaar |
| `team` | string of null | Teamnaam, indien beschikbaar |
| `count` | getal | Gerapporteerd aantal pitstops, of het aantal bewaarde detailrecords als dat hoger is; geen aantal geverifieerde stilstaande services |
| `stops` | lijst | Beschikbare stoprecords; per auto worden maximaal de tien meest recente records bewaard |

### `stops` entries {/* #stops-entries */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `lap` | getal of null | Stopronde geleverd door de bron; niet afgeleid van de huidige ronde of het pitstaantaantal |
| `timestamp` | string of null | Door de bron opgegeven tijdstip van de stop, indien beschikbaar |
| `pit_stop_time` | getal of null | Stilstandstijd in seconden, indien opgegeven door de bron |
| `pit_lane_time` | getal of null | Totale tijd in de pitstraat in seconden, indien beschikbaar |
| `pit_delta` | getal of null | Geschat tijdsverlies per ronde in seconden, wanneer voldoende rondehistorie beschikbaar is |
| `source` | string | `PitStopSeries` voor een gedetailleerd bronrecord, of `PitLaneTimeCollection` als terugval voor de live pitstraat-tijd |

## Tellingen zonder stopdetails {/* #counts-without-stop-details */}

Een positieve telling en een lege `stops`-lijst zijn samen geldig. Een auto kan bijvoorbeeld `count: 2` en `stops: []` hebben wanneer de timing twee pitbezoeken meldt, maar er nog geen bruikbare detailrecords per stop zijn binnengekomen. De telling levert de ontbrekende ronden of tijden niet aan.

Tellingen kunnen ook een laatste bezoek aan de pits omvatten dat eindigt met uitval. Tijdens de race in de Verenigde Staten op 25 oktober 2026 meldde de laatst beschikbare dataset 34 pitbezoeken, terwijl het latere detailarchief 32 getimede stoprecords bevatte. Twee auto's hadden elk één extra pitentry en bleven als uitgevallen in de pits staan. De telling en het totaal in de details beschrijven verschillende bronwaarnemingen.

Bandenstints en strategieanalyse gebruiken afzonderlijke timinggegevens. Een nieuwe stint of een bekende bandencompound bewijst niet hoe lang een stop stil stond.

## Pitstraat-tijd tijdens live sessies {/* #pit-lane-time-during-live-sessions */}

Wanneer verbonden toegang actief is, vraagt F1 Sensor via de bestaande gedeelde verbinding ook de live feed met pitstraatduur op. Een bruikbaar record heeft zowel een stopronde als een positieve duur nodig. Het kan een stoprecord toevoegen met `lap` en `pit_lane_time`, zelfs wanneer de gedetailleerde stopfeed nog ontbreekt. De `source` is `PitLaneTimeCollection`; `timestamp` en `pit_stop_time` blijven `null`, omdat die payload ze niet aanlevert.

De live feed verwijdert zijn tijdelijke rijen kort na publicatie. F1 Sensor bewaart het waargenomen stoprecord en negeert herhaalde levering van dezelfde auto en ronde. Als later voor die auto en ronde een gedetailleerd `PitStopSeries`-record binnenkomt, krijgt dat voorrang en levert het de velden die het daadwerkelijk bevat.

Deze terugval bewaart hoogstens één best-effortwaarneming per auto en ronde, omdat de feed geen stabiele stop-ID heeft. Hij kan meerdere bezoeken op dezelfde ronde niet onderscheiden en eerder gemiste stops niet herstellen. Een opnieuw verbonden feed is geen volledige stopgeschiedenis. De normale Replay Mode gebruikt de gearchiveerde gedetailleerde stoprecords; hij downloadt deze extra live feed niet om een onvolledig archief aan te vullen.

## De drie tijdvelden begrijpen {/* #understand-the-three-time-fields */}

**Stilstandstijd** (`pit_stop_time`) meet het stilstaande deel van de stop. **Pitstraat-tijd** (`pit_lane_time`) omvat het passeren van de pitstraat. Geen van beide velden is uitwisselbaar met het andere, en een onbekende tijd blijft `null` in plaats van `0`.

**Geschat verlies** (`pit_delta`) vergelijkt de langste van de stopronde en de daaropvolgende ronde met een referentierondetijd. De referentie is de mediaan van de beschikbare tijden van de drie ronden vóór de stop. Als die tijden ontbreken, gebruikt het de tweede tot en met vierde ronde na de stop. De berekening wacht op de volgende ronde en een bruikbare referentie, dus die kan na de stop binnenkomen of nog `null` blijven.

Deze schatting gebruikt rondetijden in plaats van een officiële pitverliesmeting. Verkeer, bandenslijtage en Safety Car-omstandigheden kunnen hier invloed op hebben. Ontbrekende stoprecords kunnen niet alleen uit de telling worden hersteld.

## Live en replaydekking {/* #live-and-replay-coverage */}

Tijdens de bemonsterde racevensters voor de Verenigde Staten op 25 oktober 2026 werden gerapporteerde tellingen bijgewerkt via Home Assistant, terwijl de geabonneerde `PitStopSeries`-detailfeed geen payloads leverde. Beide geteste accounts ontvingen openbare timing, en andere extra feeds werkten met het betaalde account. Dit verklaart niet waarom de detailfeed ontbrak of welke abonnementsregel voor alle accounts geldt.

De opgeslagen archieven van de races in Singapore en de Verenigde Staten bevatten respectievelijk 25 en 32 gedetailleerde stoprecords. Parsercontroles lazen alle 57 records correct, zonder duplicaten bij herhaalde invoer. Archiefgegevens kunnen daarom velden leveren die ontbraken in de waargenomen livelevering; het bewijst niet dat die velden live beschikbaar waren of dat elk archiefbestand toegankelijk zal zijn.

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="pit-stops" />
