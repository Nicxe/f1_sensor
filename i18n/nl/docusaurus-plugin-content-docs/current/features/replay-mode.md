---
id: replay-mode
title: "Bekijk een sessie met Replay Mode"
sidebar_label: Replay Mode
description: "Laad een voltooide Formule 1-sessie, koppel deze aan je opname en bedien het afspelen van het dashboard."
---

import {Figure} from '@site/src/components/Docs';

Speel gearchiveerde timing af naast je eigen video-opname. Je dashboard, lampen en meldingen kunnen de opgenomen sessie volgen.

## Voordat je begint {/* #before-you-start */}

- Koppel een Formule 1-account via [de instellingen voor F1TV-toegang](/help/f1tv-auth-setup). Een gratis account werkte voor de geteste archiefbronnen; voor elke sessie zijn nog steeds gepubliceerde bestanden nodig.
- Zorg voor je eigen video-opname of replayservice. F1 Sensor levert timinggegevens, geen toegang tot F1 TV-videoreplay.
- Voor later kijken, zet [No Spoiler Mode](/features/no-spoiler-mode) **aan voordat de live sessie begint**. Laat het aanstaan tot je de actuele resultaten wilt zien.
- Gebruik de normale Replay Mode. Een lokale dump, ontwikkelbuild en betaald F1 TV-abonnement zijn niet vereist voor het geteste timingarchief.

:::warning[Terugspoelen kan acties herhalen]
Terugspoelen kan historische statuswijzigingen en gebeurtenissen opnieuw afspelen. Automatiseringen, verlichting, incident alerts en meldingen op basis van replay kunnen opzettelijk opnieuw worden uitgevoerd.
:::

## Wat je kunt verwachten {/* #what-to-expect */}

Bewerk je **F1 Sensor⟧**-kaart en kies **Add module → Replay** om de bediening samen te brengen. Je kunt ook de onderstaande entiteiten op het apparaat **System** gebruiken. Behoud je bestaande ID's als ze verschillen van de voorbeelden.

<Figure src="/img/cards/examples/replay-choose.png" width={660} height={250} alt="De module Replay toont No replay loaded met uitgeschakelde afspeelknoppen en daaronder Choose replay." caption="Vouw Choose replay uit om een opname te selecteren. Na het laden kun je de afspeelknoppen gebruiken." />

[Bekijk het replayvoorbeeld op YouTube (01:38)](https://www.youtube.com/watch?v=R72LXKdiNxA&t=98s).

## Replay Mode gebruiken {/* #using-replay-mode */}

### Stap 1 - Selecteer een sessie {/* #step-1---select-a-session */}

1. Om het vooraf geselecteerde jaar te gebruiken, druk op `button.f1_replay_refresh` om de sessies te laden. Om een ander jaar te gebruiken, kies je het met `select.f1_replay_year`; hierdoor worden de sessies van dat jaar geladen.
2. Gebruik `select.f1_replay_session` om een sessie uit dat jaar te kiezen.

De lijst wordt op verzoek geladen om onnodige archiefaanvragen te voorkomen. Na het laden toont deze de voltooide sessies van het geselecteerde jaar, met de meest recente bovenaan.
:::info[Beschikbaarheid van gegevens]
Publicatie van het archief wordt beheerd door Formula 1. Een voltooide sessie is mogelijk niet direct beschikbaar; ververs de sessielijst later als deze ontbreekt.
:::

### Stap 2 - Kies de startreferentie {/* #step-2---choose-the-start-reference */}

Gebruik `select.f1_replay_start_reference` om te kiezen waar het afspelen begint:

- **Formationsstart (race/sprint)** - Het afspelen begint vanaf de formatieronde. Dit is de standaard en aanbevolen optie voor races en sprints, omdat je je kunt richten op het kijken naar de start in plaats van op een knop te drukken bij het doven van de lichten.
- **Live sessie** - Het afspelen begint bij het doven van de lichten (races) of wanneer de pituitgang open gaat (training/kwalificatie). Dit is de meest nauwkeurige optie, maar vereist dat je op het exacte moment op afspelen drukt.
:::info
De optie voor formationsstart geldt alleen voor race- en sprintsessies. Voor training en kwalificatie begint het afspelen altijd vanaf het moment dat de sessie live ging.
:::
:::tip[Timing van de formatieronde]
De startpositie van de formatieronde wordt geschat. Als het archief geen bruikbare eerdere formatiemarker biedt, begint het afspelen in plaats daarvan bij de live referentie van de sessie. Vergelijk de geladen start met je opname en pas het afspelen zo nodig aan.
:::

### Stap 3 - Laad de sessie {/* #step-3---load-the-session */}

Druk op `button.f1_replay_load` om de sessiegegevens te downloaden.

Wacht tot `sensor.f1_replay_status` aangeeft dat de sessie klaar is. Als het downloaden mislukt, [controleer het archief en het account](/help/overview#a-replay-session-is-missing).

### Stap 4 - Synchroniseer met je uitzending {/* #step-4---sync-with-your-broadcast */}

Start de sessie op je tv of streamingdienst. Zodra je ziet dat de sessie begint, druk je op `button.f1_replay_play` of gebruik je `media_player.f1_replay_player` op precies dat moment.

**Voor races en sprints** (met referentie voor de formatieronde): druk op afspelen wanneer de formatieronde begint.

**Voor races en sprints met Sessie live:** druk op afspelen bij het doven van de lichten.

**Voor training en kwalificatie:** druk op afspelen wanneer de sessie live gaat bij het openen van de pitstraat.

Vergelijk de sessieklok of het rondennummer met je opname. Als ze uit elkaar lopen, pas dan de afspeelbalk aan.

### Stap 5 - Beheer het afspelen {/* #step-5---control-playback */}

Als je je tv pauzeert, pauzeer dan de replay om synchroon te blijven. Wanneer je hervat, hervat je ook de replay.

- **Pauzeren** - Druk op `button.f1_replay_pause` of pauzeer `media_player.f1_replay_player`
- **Hervatten** - Druk op `button.f1_replay_play` of speel af `media_player.f1_replay_player`
- **Zoeken met de afspeelbalk** - Sleep de afspeelbalk in de Replay-module in de F1 Sensor-kaart en laat hem los op de gewenste positie
- **30 seconden terug** - Druk op `button.f1_replay_back_30` om de replay 30 seconden terug te zetten
- **30 seconden vooruit** - Druk op `button.f1_replay_forward_30` om de replay 30 seconden vooruit te zetten
- **Stoppen** - Druk op `button.f1_replay_stop` om het afspelen te beëindigen en terug te keren naar inactief

<Figure src="/img/cards/examples/replay-controls.png" width={660} height={567} alt="Gepauzeerde replay van Abu Dhabi met een afspeelbalk, knoppen voor stappen van 30 seconden en een rondekeuze." caption="De replay staat op 51 minuten en 51 seconden na het gekozen startpunt. Gebruik de afspeelbalk voor een grote sprong of de knoppen van 30 seconden voor een kleine correctie." />

---

## Replay-zoekbediening {/* #replay-seek-controls */}

Gebruik de [afspeelbalk, knoppen voor 30 seconden of geverifieerde markers voor ronden en kwalificatie](/features/replay-seeking) om je opname te laten overeenkomen. Terugspoelen kan historische gebeurtenissen en meldingen opnieuw afspelen.

<span id="dragging-the-playbar" />

<span id="how-the-30-second-buttons-work" />

<span id="syncing-to-a-lap-or-qualifying-part" />

<span id="what-to-expect-1" />

<span id="best-way-to-use-it" />

[Lees het volledige zoekgedrag en de praktische synchronisatiestappen](/features/replay-seeking#replay-seek-controls).


## Na laden of zoeken {/* #replay-improvements */}

Laden en zoeken herstellen de opgebouwde timingstatus van de sessie. Grote sprongen kunnen nog even `seeking` tonen; wacht tot die handeling is voltooid voordat je een ander commando verzendt. Voor een eerder bekeken sessie kan het nodig zijn om opnieuw te downloaden.

De selectoren, afspeelknoppen en mediaspeler blijven de bedieningselementen voor Replay Mode. Je hoeft ze na een update niet opnieuw aan te maken. Terugspoelen kan nog steeds dezelfde historische gebeurtenissen opnieuw genereren, houd daarom rekening met het hierboven beschreven meldingsgedrag.

Een geladen replay levert ook vergelijkingen van geselecteerde ronden in [Replay-telemetrie](/features/weekend-analysis#compare-replay-laps). Bladeren door [Historisch archief](/features/historical-results) is een aparte handeling: het toont classificaties en laadt of start geen replay.

### Controle van archief en opgeslagen sessies {/* #archive-checks-and-saved-sessions */}

Vóór het afspelen vergelijkt F1 Sensor de sessie- en meeting-ID's van het archief met je selectie. Een conflicterende ID stopt het laden voordat er gearchiveerde sensorupdates of meldingen worden geleverd. Kies een andere sessie of probeer het opnieuw nadat het archief is gecorrigeerd. Ontbrekende ID's laten het archief ongeverifieerd; overeenkomende ID's garanderen niet dat elke timingwaarde correct is.

Verstreken archieftijden gebruiken millisecondeprecisie. Decimale seconden worden consistent geïnterpreteerd, fijnere precisie wordt afgekapt en ongeldige tijdstempels worden overgeslagen in plaats van de start van de sessie te worden. Duur kan meer dan 24 uur bedragen.

Een opgeslagen sessie van een incompatibele timestamp-parser wordt opnieuw gedownload wanneer je deze laadt. Als dat downloaden mislukt, blijft afspelen niet beschikbaar en kun je het later opnieuw proberen. Een vervanging wordt pas bruikbaar nadat de bestanden zijn gebouwd en gecontroleerd. Compatibele opgeslagen sessies worden hergebruikt, en verbeteringen die alleen de index betreffen vereisen geen extra download.

## Wanneer Developer mode te gebruiken {/* #replay-mode-vs-developer-mode */}

Gebruik Replay Mode om een voltooide sessie te bekijken. [De ontwikkelaarsmodus](/help/developer-mode#developer-mode-vs-replay-mode) is bedoeld voor herhaalbare tests met een lokale dump; hij start wanneer de integratie wordt geladen, heeft geen pauze- of zoekbediening en is verborgen in normale builds.

## Replay Mode vs live F1TV Auth {/* #replay-mode-vs-live-f1tv-auth */}

Publieke live timing werkt zonder token. [F1TV Auth](/features/f1tv-auth) wordt zowel gebruikt voor extra live functies tijdens een echte livesessie als voor het downloaden van Replay Mode-gegevens nadat de sessie is voltooid.

Dit betekent dat Replay Mode soms gegevens kan tonen die openbare live timing tijdens de livesessie niet liet zien. Bijvoorbeeld kunnen Pit Stops, Team Radio, Championship Prediction, Track Map en context van de locatie van incidenten in replay werken wanneer het archief de benodigde gegevens bevat.

Pit-aantallen en gedetailleerde stoprecords zijn gescheiden. De opgeslagen race-archieven van Singapore en de Verenigde Staten bevatten stilstand- en pitlane-tijden die ontbraken in de bemonsterde live `PitStopSeries` levering van de Verenigde Staten. Dit garandeert niet elk archief of directe publicatie na een sessie. Alleen een downloadfout na de sessie bewijst niet dat het account geen live toegang heeft. Replay gebruikt gearchiveerde gedetailleerde stoprecords; de live fallback voor pitlane-tijd vult een ontbrekend replay-archief niet aan. Zie [Pit Stops](/entities/pit-stops) voor de betekenis van aantallen en nullable tijdvelden.

## Wat Replay Mode kan afspelen {/* #what-replay-mode-can-replay */}

| Gegevens | Replaygedrag |
| --- | --- |
| Publieke live timing | Sessie-status, baanstatus, Race Control, weer, coureurstiming, banden en top drie kunnen worden afgespeeld wanneer beschikbaar in het archief |
| Pitstops | Werkt wanneer het replay-archief pitstopgegevens bevat |
| Teamradio | Werkt wanneer het replay-archief teamradioclips bevat |
| Kampioenschapsvoorspelling | Werkt wanneer het replay-archief voorspellingsgegevens bevat |
| Formatiestart | Werkt voor race- en sprintsessies wanneer de replaygegevens dit ondersteunen |
| Trackkaart | Beste poging wanneer het replay-archief voertuigposities bevat |
| Incidentdetectie | Werkt op basis van gerepliceerde openbare timing en kan, wanneer beschikbaar, de locatiewaarden van de Replay Track Map gebruiken |

Replay Track Map is een beste poging. Als de geladen sessie geen bruikbare voertuigpositiegegevens bevat, wacht de [Track Map](/features/track-map)-kaart in plaats van misleidende voertuigposities weer te geven.

---

## Entiteiten {/* #entities */}

Replay Mode voegt verschillende bedieningselementen toe aan Home Assistant.

### Configuratie-entiteiten {/* #configuration-entities */}

De [volledige lijst met bedieningselementen](/reference/replay-controls#configuration-entities) bevat de selectors voor jaar, sessie en startreferentie, plus knoppen voor laden, afspelen, pauzeren, stoppen, zoeken en verversen.

### Mediaplayer {/* #media-player */}

Gebruik `media_player.f1_replay_player` voor standaard afspelen, pauzeren, stoppen, zoeken en positiebewaking. Het kan worden bediend door compatibele mediaplayers, dashboards en afstandsbedieningen. Zie [statussen en attributen](/reference/replay-controls#media-player-entity).

### Statussensor {/* #status-sensor */}

| Entiteit | Doel |
| --- | --- |
| `sensor.f1_replay_status` | Toont de huidige replaystatus en voortgang |

### Dashboardkaart {/* #dashboard-card */}

Voeg de **Replay**-module toe aan de [F1 Sensor-kaart](/cards/modular). Deze combineert de Replay Mode-selectors, bedieningen voor laden/afspelen/pauzeren/stoppen, synchronisatie van ronde of kwalificatiegedeelte, afspeelbalk om te slepen, zoekknoppen van 30 seconden, vernieuwknop en voortgangsweergave in één module. Voeg **Replay telemetry** toe wanneer je ook opgenomen ronden van coureurs wilt vergelijken.

---

## Replay-marshallflags {/* #replay-marshal-flags */}

Schakel voor sectorlampen **Replay marshal flags** in op het systeemapparaat **voordat je een sessie laadt**. Dit is standaard uitgeschakeld. Inschakelen kan de integratie opnieuw laden en het afspelen stoppen. Het werkt alleen voor ondersteunde opnamen.

<span id="example-for-two-wled-segments" />

[Controleer de dekking en sensorvelden](/entities/marshal-flags) of [map vlaggen naar WLED-segmenten](/entities/marshal-flags#example-for-two-wled-segments).

<span id="media-player-entity" />
<span id="replay-status-sensor" />

## Voorbeeld: synchroniseren met Apple TV {/* #example-sync-with-apple-tv */}

Gebruik de [Replay Sync-blueprint](/blueprints/replay-sync) na handmatige uitlijning, of kopieer het [volledige YAML-alternatief voor Apple TV](/blueprints/replay-sync#yaml-alternative). Het volgt afspelen en pauzeren, niet de afspeelpositie of het overslaan op de tv.

## Aanvullende entiteiten in Replay Mode {/* #additional-entities-in-replay-mode */}

Replay Mode stuurt ondersteunde gearchiveerde timing via de live-entiteiten van de integratie. Dit kan gegevens omvatten die openbare live timing niet biedt. Ingeschakelde entiteiten kunnen worden bijgewerkt wanneer het archief de vereiste gegevens bevat, en sommige kunnen ook live worden bijgewerkt met optionele [F1TV Auth](/features/f1tv-auth).

| Entiteit | Beschrijving |
| --- | --- |
| `sensor.f1_pitstops` | Pitstopevenementen en timing per auto |
| `sensor.f1_championship_prediction_drivers` | Voorspelde standen in het coureurskampioenschap |
| `sensor.f1_championship_prediction_teams` | Voorspelde standen in het constructeurskampioenschap |
| `binary_sensor.f1_formation_start` | Detectie van formatiestart voor race- en sprintsessies |

Ingeschakelde entiteiten kunnen geregistreerd blijven voordat het afspelen begint. Buiten Replay Mode hangt beschikbaarheid af van de live sessie, optionele F1TV Auth en de gepubliceerde gegevens. Zie de [beschikbaarheidsmatrix](/features/f1tv-auth#availability-matrix).

De [Track Map-module](/features/track-map) is geen normale entiteit. Deze kan replay-voertuigposities tonen wanneer het replay-archief de benodigde positiegegevens bevat.

Zie voor volledige details over elke entiteit de referentie voor [Live Data](/entities/live-data).

---

## Beperkingen {/* #limitations */}

- Terwijl replay actief is, ontvangt de integratie geen live data. Stop de replay om terug te keren naar de live modus.
- Replay vervangt niet elke entiteit door historische data. Met name [Starting Grid](/entities/starting-grid) behoudt de huidige of aankomende weekendcontext in plaats van te worden overschreven door een oudere replay.
- De livevertraging-calibratiefunctie is uitgeschakeld tijdens replay.
- Bij lange sprongen kan de replaystatus kort `seeking` weergeven terwijl de integratie de juiste sessiestatus herstelt.
- Terugspoelen kan historische gebeurtenissen opnieuw afspelen, waardoor replay-gestuurde automatiseringen en meldingen opnieuw kunnen worden uitgevoerd.
- De locatiecontext van de gereproduceerde Track Map is een best-effort en kan ontbreken voor sessies zonder bruikbare autocodedata.
- Replay Mode beschermt je op zichzelf niet tegen spoilers. Gebruik [No Spoiler Mode](/features/no-spoiler-mode) om je dashboard bevroren te houden totdat je klaar bent om te kijken.
