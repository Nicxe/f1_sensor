---
id: f1tv-access-evidence
title: "F1TV-toegang controles en bewijs"
description: "Lees de gedateerde accountvergelijkingen, observaties van live-feeds en archieflimieten achter de beschikbaarheidsgids van F1 Sensor."
toc_max_heading_level: 3
---

Dit zijn observaties van specifieke accounts en sessievensters, geen gegarandeerde abonnementsniveaus. Gebruik de [gids over gegevensbeschikbaarheid](/features/f1tv-auth) om een functie te kiezen of [je account te koppelen](/help/f1tv-auth-setup).

## Beschikbaarheidsmatrix {/* #availability-matrix */}

De live kolommen beschrijven het huidige gedrag van F1 Sensor en de accounts die zijn getest tijdens de eerste vrije training in de Verenigde Staten op 23 oktober en geselecteerde racevensters op 25 oktober 2026. Het zijn observaties, geen gegarandeerde abonnementsniveaus; elke live functie vereist ook dat Formula 1 geschikte gegevens publiceert. De tests gebruikten afzonderlijke observatievensters, niet een ononderbroken opname van elke feed voor de hele race.

| Functie of gegevens | Zonder accounttoken | Gratis account met geaccepteerd token | Betaald account met geaccepteerd token |
| --- | --- | --- | --- |
| Sessiestatus, baantoestand, safety car, raceleiding, weer | Publieke live timing | Publieke live timing | Publieke live timing |
| Couplassement, timing en banden | Publieke live timing | Publieke live timing | Publieke live timing |
| Bevestigde detectie van incidenten | Gebruikt publieke live timing | Gebruikt publieke live timing | Gebruikt publieke live timing |
| Live trackkaart en context van incidentlocatie | Niet live beschikbaar | Positiegegevens niet ontvangen door het geteste account | Recente positiegegevens geverifieerd met het geteste account |
| Autotelemetrie voor eerdere incidentkandidaten en verfijning van de startopstelling | Niet live beschikbaar | Autotelemetrie niet ontvangen door het geteste account | Recente autotelemetrie geverifieerd; elke functie heeft nog steeds een geschikte sessie nodig |
| Teamradio | Verbind toegang om dit in F1 Sensor in te schakelen | Metadata van live clips geverifieerd | Gepubliceerde clipmetadata ontvangen |
| Pitstoptellingen | Tellingen uit publieke bronnen kunnen bestaan, maar de entiteit Pit Stops en de kaartdataset vereisen verbonden toegang | Tellingupdates geverifieerd via Home Assistant | Tellingupdates geverifieerd via Home Assistant |
| Duur in de pitstraat | Verbind toegang om Pit Stops in F1 Sensor in te schakelen | Alternatieve duurfeed niet getest met dit account | Eén live duurrecord geverifieerd; brede dekking blijft niet geverifieerd |
| Stilstaande pitstoptijd | Verbind toegang om Pit Stops in F1 Sensor in te schakelen | Geen live `PitStopSeries`-details waargenomen | Geen live `PitStopSeries`-details waargenomen |
| Voorspelling van het kampioenschap | Verbind de toegang om deze in F1 Sensor in te schakelen | Geen feed waargenomen in de vergeleken race-sample | Voorspellingsgegevens ontvangen tijdens de race |

Replay Mode gebruikt gearchiveerde gegevens afzonderlijk. Een gratis account heeft toegang gehad tot de geteste replaybronnen, waaronder gearchiveerde telemetrie en radio; afspelen hangt nog steeds af van de beschikbare bestanden van de geselecteerde sessie.


## Wat de live controles vaststellen {/* #what-the-live-checks-establish */}

Openbare timing leverde tijdens de training en de race nieuwe updates zonder token en met beide accounts. Opeenvolgende gratis/betaalde vergelijkingen ontvingen live autotelemetrie (`CarData.z`) en posities (`Position.z`) alleen met het geteste betaalde account. Tijdens de race ontving dat account ook actuele rijder-race-informatie (`DriverRaceInfo`) en voorspellingsgegevens (`ChampionshipPrediction`). Dit ondersteunt waargenomen toegangsverschillen voor deze accounts en vensters; het stelt geen regel vast voor elk betaald abonnement of een wijziging die op die datum is doorgevoerd.

Team Radio-metadata kwam ook binnen met het gratis account. Anonieme live radio-metadata is niet getest, en de integratie blijft deze feed alleen opvragen met verbonden toegang. Een afzonderlijke audiobestandscontrole slaagde zonder accounttoken en met beide accounts; dat bewijst geen anonieme toegang tot live radio-metadata. Afspelen via Home Assistant vereist nog steeds Home Assistant-authenticatie.

Pit-tellingen liepen op tijdens de race, maar er werd geen `PitStopSeries` detailpayload ontvangen in de opgeslagen vergelijkingsvensters met beide accounts. Dit onderscheid staat los van tokengezondheid: een telling bewijst niet de ronde, stilstandtijd of pitlane-tijd van een stop. De oorzaak van de ontbrekende live detailfeed blijft onbevestigd. Zie [Pit Stops](/entities/pit-stops) voor de betekenis van de tellingen en de beschikbare velden.

Een afzonderlijke diagnostiek voor het betaalde account ontving één `PitLaneTimeCollection` record met een pitlane-duur en ronde. De duur kwam overeen met hetzelfde evenement in het latere detailarchief, maar bevatte geen stilstandtijd. Controles over 57 gearchiveerde stops ondersteunen dat onderscheid. F1 Sensor gebruikt deze feed als een live [pitlane-tijd fallback](/entities/pit-stops#pit-lane-time-during-live-sessions) naar beste kunnen, en bewaart de observaties die het ontvangt. Het ene vastgelegde live evenement bewijst geen volledige live dekking of toegang met een gratis of anoniem account.

## Observaties van openbare feeds {/* #public-feed-observations */}

De classificatie van de openbare stream is ongewijzigd. Publicatie verschilt per sessie: er werd bijvoorbeeld geen feed voor het aantal ronden waargenomen tijdens de FP1-controles. Een stille, door gebeurtenissen aangestuurde feed betekent op zichzelf niet dat de authenticatie is mislukt.

## Controles van archieftoegang {/* #archive-access-checks */}

Verbind je Formule 1-account via de [F1TV Token Helper](/help/f1tv-token-helper). Op 21 oktober 2026 kregen zowel een gratis account als een betaald account toegang tot de archiefindex en dezelfde 18 geteste timingstreams; het anonieme verzoek aan de archiefindex gaf 401 terug. Voor die geverifieerde archiefbronnen was geen betaald abonnement vereist.

Dit zijn gearchiveerde timinggegevens, geen toegang tot F1 TV-videoreplay. Het garandeert niet elk bestand voor elke sessie: afzonderlijke `PitStopSeries` verzoeken na de sessie op 23 en 25 oktober gaven 403 terug, wat geen uitsluitsel gaf over publicatietijdstip of toegang. De opgeslagen detailarchieven van Singapore en de Verenigde Staten waren later beschikbaar voor parsercontroles op 26 oktober. Dit geeft niet aan wanneer ze beschikbaar kwamen en verandert de eerdere live observaties niet. Live feeds en archiefbestanden vereisen aparte controles. Formula 1 kan de toegang of publicatie op zijn onofficiële timing-API wijzigen.


## De uitkomst interpreteren {/* #interpreting-the-result */}

Een lokaal correct gevormde, niet-verlopen token bewijst geen authenticiteit. Acceptatie door de upstream bewijst niet elke feedtoestemming. Een toegestane feed kan nog steeds stil zijn wanneer er geen relevante gegevens worden gepubliceerd.

De opgeslagen observaties bewijzen geen volledige live dekking, de vereisten van elk betaald abonnement of het exacte publicatietijdstip van latere archiefbestanden.
