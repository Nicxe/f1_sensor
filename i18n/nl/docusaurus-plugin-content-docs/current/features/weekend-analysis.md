---
id: weekend-analysis
title: "Analyseer een Formule 1-sessie"
sidebar_label: "Sessieanalyse"
description: "Gebruik tijdlijn-, strategie-, gevechten- en replay-telemetriemodules om een live of opgenomen sessie te begrijpen."
---

import {Figure, FlowSteps} from '@site/src/components/Docs';

Combineer analysismodules in de [F1 Sensor-kaart](/cards/cards-overview) om van een sessieoverzicht naar de gebeurtenissen, het tempo en de gevechten erachter te gaan. De modules kunnen dezelfde sessie-, coureur- en teamfocus delen.

<FlowSteps label="Stappen voor sessieanalyse" steps={[
  {title: "Verbinding maken", description: "Volg een live sessie of laad een replay uit het archief."},
  {title: "Focus kiezen", description: "Kies een coureur, team of referentie voor tijdsverschillen."},
  {title: "Verkennen", description: "Bekijk de tijdlijn, strategie, duels of opgenomen telemetrie."},
  {title: "Controleren", description: "Raadpleeg Race Control en de gepubliceerde uitslagen voor de officiële resultaten."}
]} />

## Bouw een analysekaart {/* #build-an-analysis-card */}

1. Voeg een **F1 Sensor**-kaart toe met **Bouw je eigen**, of bewerk een bestaande kaart.
2. Voeg **Overzicht** toe voor sessie- en baanstatus. Gebruik de [Timing-gids](/cards/timing) wanneer je ook live sectoren, pushrondes of coureurdetails wilt.
3. Voeg de analysismodules toe die je vragen beantwoorden: **Sessietijdlijn**, **Strategieanalyse**, **Gevechten en positiewisselingen**, **Rondetijdgeschiedeniskaart**, **Baankaart** of **Replay-telemetrie**.
4. Voeg **Race Control** toe voor officiële berichten en **Resultaten** voor gepubliceerde klasseringen.
5. Kies onder **Indeling en gedeelde focus** de bron en optioneel een coureur of team.

Schakel voor live gebruik de relevante timingfuncties in de F1 Sensor-integratie in. Voeg voor opgenomen gebruik **Replay** toe, laad een sessie en start het afspelen zodat analyse de timing kan ontvangen.

Openbare timing levert sessiecontext. Optionele [F1TV Auth](/features/f1tv-auth) kan live streams toevoegen, terwijl replay afhangt van de gegevens die in het archief van die sessie zijn gepubliceerd. Replay-telemetrie heeft een geladen replay nodig met bruikbare samples voor de geselecteerde ronden.

## Lees de sessietijdlijn {/* #read-the-session-timeline */}

**Sessie tijdlijn** combineert waargenomen sessie-, baanstatus-, Race Control-, onderzoek-, ronde-, pitstop-, weer-, radio-, positie-, gevechts- en classificatiegebeurtenissen. Filter categorieën, zoek tekst, kies volgorde en beperk het aantal gebeurtenissen.

<Figure src="/img/cards/examples/replay-timeline.png" width={680} height={331} alt="Vier gebeurtenissen in de pits met tijden, coureurscodes, rondenummers en de bron van de replay." caption="Met de nieuwste gebeurtenis bovenaan staat de stop van PIA in ronde 34 als eerste in de lijst. Zoek dezelfde stop in Pit stops op aan de hand van de coureur en de ronde." />

Open [Pitstops](/cards/pit-stops) om de stilstandstijd en pitlane-tijd te controleren wanneer de opname die bevat.

Gebeurtenistijden volgen de tijdzone en het 12/24-uursformaat in je Home Assistant-profiel. De tijdlijn en de details van de geselecteerde gebeurtenis tonen dezelfde lokale tijd als **Race Control** voor hetzelfde bericht. Sorteren gebruikt de onderliggende gebeurtenistijd, dus het wijzigen van de weergavetijdzone verandert de volgorde niet.

Een gebeurtenis zonder geverifieerde tijd toont geen klokwaarde. Dit geldt ook voor oudere gegevens waarvan de tijdzone niet kan worden vastgesteld. Gebeurtenissen zonder tijd verschijnen na getimede gebeurtenissen; gebruik categoriefilters of **Alles tonen** om ze te vinden wanneer de rijlimiet ze verbergt.

Een analysegebeurtenis is een interpretatie van waargenomen timing. De bewijswaarde is niet hetzelfde als een officiële Race Control-beslissing. Ontbrekende radio-, pit- of weergegevens betekenen dat die gebeurtenissen afwezig kunnen zijn.

## Begrijp strategische schattingen {/* #understand-strategy-estimates */}

**Strategieanalyse** kan vastgelegde stints, vergelijkingen van compounds, tempo van teamgenoten, geschatte compound-overgangen en waargenomen pitcyclusresultaten tonen. De module scheidt vastgelegde waarden van schattingen en bevat waar beschikbaar bewijs- of steekproefaantallen.

Gematchte vergelijkingen vereisen ronden die geschikt zijn voor tempoanalyse. Pitronden, verwijderde tijden, onvolledige of inconsistente timing, onbekende baanstatus en geïdentificeerde onderbrekingen komen niet in aanmerking. Er is geen correctie voor brandstofbelasting of verkeer. Een vergelijking kan daarom wachten op bruikbare voltooide ronden, zelfs nadat de timing is begonnen.

Open **Methode en ondersteunende ronden** om de methode, gebruikte ronden en uitsluitingen te zien. De inhouds-, compound-, bewijswaarde- en schone-rondenfilters bepalen de weergegeven rijen; een coureurfilter verandert de sessiebrede compound-aggregaten niet.

<details>
<summary>Zie hoe een kleine steekproef een stintschatting beïnvloedt</summary>

<Figure src="/img/cards/examples/replay-stints.png" width={768} height={644} alt="Vier stints met per rij het mediane tempo, één zuivere ronde en een bewijsscore van 20%." caption="Elke rij in deze replay bevat maar één zuivere ronde. Controleer het aantal metingen voordat je conclusies trekt over het tempo." />

</details>

### Vergelijk gematchte teamgenootronden {/* #compare-matched-teammate-laps */}

**Gekoppeld tempoverschil** gebruikt de mediaan van individuele rondetijdverschillen, met de eerst vermelde coureur min de tweede. Coureurs worden geordend op racenummer, zodat sorteren of focus het teken niet omkeert. Negatieve waarden betekenen dat de eerste coureur kortere tijden in de gematchte steekproef noteerde; een exacte nul is een gelijkspel. Er zijn minstens drie paren nodig met hetzelfde rondenummer, dezelfde bandencompound en een waargenomen groene fase. De geregistreerde bandleeftijden bij de start van elke ronde mogen maximaal twee ronden verschillen.

Zo geven tijden van `[90, 91, 100]` seconden tegenover `[91, 99, 101]` verschillen van `[-1, -8, -1]` en een mediaan van **−1 seconde**. Als je de twee afzonderlijke medianen van elkaar aftrekt, krijg je **−8 seconden**, wat een andere vraag beantwoordt.

De weergegeven **spreiding (Q1–Q3)** beschrijft die gekoppelde verschillen. Kwartielen gebruiken lineaire interpolatie bij index `(n − 1) × p`, met `p` gelijk aan 0,25 of 0,75. Dit is een beschrijving van de steekproef, geen betrouwbaarheidsinterval. Mogelijke paren tellen elke ronde mee die voor een van beide coureurs is waargenomen. Een ontbrekende observatie of mislukte matchregel sluit die ronde eenmaal uit, met één primaire reden. Mogelijke paren zijn dus gebruikte paren plus uitgesloten paren; minder dan drie bruikbare paren leveren geen vergelijking of winnaar op.

Beschrijvende mediane tempo's per coureur en compoundsamenvattingen blijven beschikbaar. Ze kunnen verschillende rijfases omvatten en maken niet duidelijk welk bandencompound intrinsiek sneller is. Oudere integratiegegevens zonder overeenkomende metadata blijven beschrijvend en leveren geen gekoppelde winnaar op.

### Lees trends en schattingen voor stintwissels {/* #read-trends-and-stint-change-estimates */}

**Waargenomen rondetijdtrend** past een rechte lijn aan op rondeduur tegen bekende bandleeftijd aan het begin van elke ronde. Het gebruikt de laatst waargenomen groene fase binnen één geregistreerde stint, met minstens vijf geschikte ronden die samen minstens vier ronden bandleeftijd beslaan. Zijn er in de laatste fase te weinig metingen, dan gebruikt de kaart geen trend uit een eerdere fase. Een waarde van `+0.2 s/lap` beschrijft stijgende geregistreerde rondetijden; het is geen meting van fysieke banddegradatie. Onbekende bandleeftijd blijft onbekend, ook wanneer de opname halverwege een stint begint.

**Geschat tijdverlies bij stintwissel** trekt de mediaan van bruikbare ronden uit de vorige stint af van de duur van de waargenomen overgangsronde. De basislijn gebruikt alle bruikbare ronden in de laatst waargenomen groene fase van die stint. Er is een waargenomen fysieke bandenwissel nodig, die overgangsronde met consistente timing en minstens drie bruikbare basisronden. De ondersteunende details vermelden de overgangs- en basisronden. Nul- en negatieve schattingen zijn geldige rekenkundige resultaten en worden weergegeven zoals vastgelegd.

Deze schatting staat los van stilstandtijd, pitlanetijd en de **Geschat rondeverlies** die door **Pitstops** wordt getoond, die een eigen methode voor referentieronden heeft. Een eerste momentopname na een bandenwissel bewijst niet waar die wissel plaatsvond. Onvolledig bewijs maakt de nieuwe schatting niet beschikbaar. Bestaande kaartconfiguratie blijft werken; oudere backend-trend- en verliesvelden worden niet vervangen voor deze strengere waarden.

## Begrijp gevechten en positiewisselingen {/* #understand-battles-and-position-changes */}

**Gevechten en positiewisselingen** toont huidige gevechten, gevechtsgeschiedenis of gedetecteerde positiewisselingen. Gebruik de focus op coureur of team om het overzicht te verfijnen en te filteren op bewijswaarde.

<details>
<summary>Zie de hiaten achter drie gevechtsschattingen</summary>

<Figure src="/img/cards/examples/replay-battles.png" width={690} height={474} alt="Current battles toont drie paren coureurs met hun waargenomen tijdsverschillen. Elk verschil is aangeduid als een afgeleide schatting." caption="In deze replay bedraagt het verschil tussen SAI en ALB 0,154 seconden. Open Active battle estimate om de onderliggende waarnemingen te bekijken." />

</details>

Een verandering in timingpositie alleen bewijst geen inhaalactie op de baan. Pitstops, straffen, achterronden en baanstatus kunnen ook de volgorde veranderen. Lees de ondersteunende signalen en gebruik **Race Control** of **Resultaten** voordat je een belangrijk incident of een classificatie als officieel beschouwt.

## Vergelijk replayronden {/* #compare-replay-laps */}

**Replay-telemetrie** vergelijkt tot vier geselecteerde coureur/ronde-paren uit de geladen replay. Het kan geregistreerde snelheidscurves en een gegevenstabel voor dezelfde samples tonen.

Gebruik eerst de replay-sessieselector en kies daarna alleen ronden die in de telemetriecatalogus bestaan. Vergelijking van live telemetrie en afgeleide hoekannotaties zijn niet beschikbaar. Een archiefklassering impliceert niet dat telemetrie of volledige sectorgegevens bestaan.

<Figure src="/img/cards/examples/replay-telemetry.png" width={710} height={521} alt="Replaytelemetrie met Hamilton en Piastri geselecteerd voor ronde 20 en de knop Compare selected laps ingeschakeld." caption="Selecteer een coureur en een opgenomen ronde en kies Add lap. Herhaal dit voor de tweede coureur en kies Compare selected laps om de dekking te controleren." />

Dit is retrospectieve analyse van de volledige geladen opname, zodat je ronden kunt selecteren voorbij het huidige afspeelpunt. No Spoiler Mode beschermt nog steeds de toegang tot de weergave.

Lapvensters gebruiken de vastgelegde observaties van het afgeronde-rondetotaal van elke coureur. Het zijn benaderende tijdsvensters, geen geverifieerde doorkomsttijden bij de finishlijn. Een latere update van rondetijd of sector verschuift een eerdere observatie niet. Een opname met late start kan geen ontbrekende voorafgaande rondegrens leveren; de eerste ronde vereist ook een vastgelegde sessiestart. Safety Car-perioden en rode-vlagpauzes blijven binnen het geobserveerde venster zonder verzonnen tijdcorrectie. Gaten in telemetrie blijven gaten, en afstandsschattingen worden achterwege gelaten wanneer de vastgelegde dekking onvoldoende is.

## Kies de juiste module na een sessie {/* #choose-the-right-module-after-a-session */}

| Vraag | Module |
| --- | --- |
| Wat was de gepubliceerde classificatie? | Resultaten of Historisch archief |
| Hoe veranderden posities of rondetijden? | Rondegeschiedenisgrafiek of Historisch archief |
| Hoe heeft het kampioenschap zich ontwikkeld? | Seizoensvoortgang |
| Wat gebeurde er tijdens een vastgelegde sessie? | Herhaling met Sessie-tijdlijn, Strategie-analyse of Gevechten en positiewisselingen |
| Wat publiceerden de officials? | Race Control of FIA-documenten |

Classificatie, rondeverloop, analyse en telemetrie hebben afzonderlijke dekking. Een gepubliceerd resultaat garandeert geen rondegrafiek of replaytelemetrie.

## Spoilers en lege modules {/* #spoilers-and-empty-modules */}

Houd [No Spoiler Mode](/features/no-spoiler-mode) actief totdat je resultaten wilt onthullen. De lokale spoilerkeuze van de kaart kan extra verbergen toevoegen, maar kan de integratiebrede bescherming niet overschrijven.

Een lege module kan betekenen dat er geen overeenkomende gerichte gebeurtenissen zijn, te weinig schone ronden, een replay zonder de vereiste samples of een bron die de gegevens nog niet heeft gepubliceerd. Gebruik de uitleg van de module om de volgende controle te kiezen. Controleer bij een verbindingsfout de geselecteerde integratie en bron met [controles voor het laden van de kaart](/cards/installation#card-loading-checks).
