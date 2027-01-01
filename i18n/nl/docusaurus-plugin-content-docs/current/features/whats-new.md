---
id: whats-new
title: "Wat is er nieuw"
description: "Ontdek F1 Sensor 7.0, met onder andere Next race, vergelijkingen tussen teamgenoten, historische resultaten, replayvlaggen en podiumautomatiseringen."
---

In F1 Sensor 7.0 kun je aftellen naar de volgende sessie, teamgenoten vergelijken en eerdere races verkennen vanaf één dashboardkaart. Je kunt ook lokale gele vlaggen in herhalingen volgen en een automatisering activeren wanneer het Grand Prix-podium wordt gepubliceerd.

Controleer je geïnstalleerde versie en [documentatiekanaal](/getting-started/release-channels#documentation-previews) voordat je deze functies probeert.

Start Home Assistant opnieuw op en herlaad het dashboard nadat je F1 Sensor hebt bijgewerkt, om de bijpassende kaartbestanden te laden. Zie [installatie en updates van de kaart](/cards/installation) als de kaart of een optie ontbreekt.

## Wat is er nieuw in 7.0 {/* #whats-new-in-70 */}

### Plan het volgende raceweekend {/* #plan-the-next-race-weekend */}

In **Overview** open je **Module options** en stel je **Overview mode** in op **Next race**. Tussen sessies door kun je de afteltimer, het weekendformaat, het schema en het aantal ronden zien. Verken recente winnaars en snelste ronden, plus de race-ronderecords voor Sakhir en Monza in 2027.

Meld je aan bij Formula 1 in de integratie om de voorlopige of bevestigde eerste startrij te zien wanneer een sprint- of Grand Prix-startopstelling beschikbaar is. Je opgeslagen lay-out keert terug wanneer de sessie begint. Zie [Volgende race tussen sessies](/cards/weekend#next-race-between-sessions).

### Coureurs en teams vergelijken {/* #compare-drivers-and-teams */}

- [Teammate duels](/cards/comparisons#teammate-duels-module) laat je twee coureurs vergelijken in de **Comparison**- of **Table**-weergave. Bekijk Grand Prix- en sprintresultaten, uitvalbeurten en kwalificatieverschillen in seconden en procenten.
- [Team statistics](/cards/comparisons#team-statistics-module) volgt het seizoen van een constructeur over coureurswissels heen.
- [Pit service](/cards/comparisons#pit-service) laat je stilstandstijden bij pitstops in beide modules vergelijken. Zie welke teamgenoot de lagere mediane stoptijd had bij elke Grand Prix.

### Eerdere sessies verkennen {/* #explore-past-sessions */}

In **Historical archive** kun je de [kolom met de beste rondetijd](/features/historical-results#add-the-archive-module) toevoegen aan een Grand Prix-classificatie om de snelste ronde van elke coureur te zien. Je kunt ook [resultaten van vrije trainingen en sprintkwalificaties](/features/historical-results#practice-and-sprint-qualifying) bekijken of [pitstops per team](/features/historical-results#pit-stops-by-team) over een seizoen vergelijken.

### Volg vlaggen en automatiseer podiumupdates {/* #follow-flags-and-automate-podium-updates */}

- Schakel [Replay marshal flags](/features/replay-mode#replay-marshal-flags) in voordat je een opname laadt om te zien welke sectoren lokale gele of dubbele gele vlaggen hebben.
- Schakel **Last Race Results** in en gebruik het [podiumevenement van de Grand Prix](/entities/events#grand-prix-podium) om een automatisering te activeren zodra alle drie de podiumplaatsen zijn gepubliceerd.

### Bepaal wanneer modules verschijnen {/* #control-when-modules-appear */}

Nieuwe **NOT**-groepen tonen een module alleen wanneer geen van de voorwaarden overeenkomt. Opgeslagen groepen behouden hun oorspronkelijke gedrag. Zie [Zichtbaarheidsvoorwaarden](/cards/shared-options#show-modules-conditionally) om te kiezen hoe de groep werkt.

## Begin met één kaart {/* #start-with-one-card */}

Voeg **F1 Sensor** toe vanuit de Home Assistant-kaartkiezer en kies een van de zes presets:

| Je wilt… | Begin met |
| --- | --- |
| Plan het volgende evenement | **Raceweekend** |
| Vergelijk de huidige en verwachte weersomstandigheden | **Weervergelijking** |
| Volg de vrije training, kwalificatie, sprint of race | **Volg de sessie** |
| Houd één coureur in focus | **Mijn coureur** |
| Beoordeel resultaten en het kampioenschapsverloop | **Resultaten en kampioenschap** |
| Kies zelf elke module | **Bouw je eigen** |

Presets zijn bewerkbare startpunten. Ze gebruiken allemaal `custom:f1-sensor-card` en dezelfde editor.

## Modules combineren {/* #combine-20-modules */}

Gebruik de [modulezoeker](/cards/cards-overview#find-a-module) om plannings-, timing-, replay- en analysismodules te vergelijken en hun gegevensvereisten te controleren.

Modules kunnen opnieuw worden geordend, gedupliceerd, uitgeschakeld of beperkt tot geselecteerde sessiefasen. Ze kunnen de coureur, het team en de sessiefocus van de kaart overnemen of onafhankelijke keuzes behouden.

## Inhoud en presentatie samen configureren {/* #configure-content-and-presentation-together */}

De visuele editor omvat nu:

- modulevelden, filters en presentatie
- gedeelde of vastgezette live-, replay- en archiefsessies
- gestapelde of tabbladindelingen
- F1-, Home Assistant- en Minimal-visuele stijlen
- dichtheid, typografie, logo's, vlaggen, teamkleuren en bandweergave
- timingkleuren met vorm- of tekstsignalen
- gedrag bij niet-beschikbare gegevens, behouden metingen en Freeze-weergave
- herbruikbare sjablonen en volledige JSON-export/import

Zie [Bouw je F1 Sensor-kaart](/cards/modular) voor de volledige workflow, [gerichte modulegidsen](/cards/modular#choose-the-information-you-want) voor gedetailleerd gedrag en [gedeelde instellingen](/cards/shared-options) voor exacte kaartbrede bedieningselementen.

## Een bestaand dashboard verplaatsen {/* #move-an-existing-dashboard */}

De kaarttypes voor één doel zijn uit de integratie verwijderd. Zie [Verplaatsen naar de F1 Sensor-kaart](/cards/modular-migration) om een tegel te vervangen of het gearchiveerde pakket te vinden.

## Gebruik archief, replay en analyse bewust {/* #use-archive-replay-and-analysis-deliberately */}

| Nodig | Gebruik |
| --- | --- |
| Blader door een gepubliceerde eerdere classificatie | Historisch archief |
| Speel een opgenomen sessie af via F1-entiteiten | Replay |
| Vergelijk opgenomen ronden van coureurs | Replays van telemetrie |
| Bekijk bewijs van tempo en pitcyclus | Strategieanalyse |
| Bekijk gedetecteerde sessiegebeurtenissen | Tijdlijn van de sessie |
| Bekijk close racing en positiewijzigingen | Gevechten en positiewijzigingen |

Het selecteren van een historisch archief start de afspeelmodus niet. Replay en Live Delay blijven gedeelde integratiebedieningen in plaats van onafhankelijke spelers binnen elke kaart.

## Ken de datalimieten {/* #know-the-data-limits */}

Openbare timing, optionele F1TV-gegevens, historische providers en replay-archieven hebben verschillende dekkingen. Ontbrekende informatie wordt weergegeven als niet beschikbaar in plaats van geraden. Een resultaat kan bestaan zonder rondevoortgang of telemetrie, en een live kaart vereist nog steeds bruikbare gegevens over de autopositie.

Als iets niet verschijnt, controleer dan of F1 Sensor en de kaartbron actueel zijn en bekijk vervolgens de geselecteerde installatie, module-uitleg en ingeschakelde integratiefuncties. Volg [de gids voor probleemoplossing](/help/overview) voor de volgende controles.
