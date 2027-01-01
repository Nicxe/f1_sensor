---
id: track-map
title: "Auto’s volgen op Track Map"
sidebar_label: Track Map
description: "Begrijp de beschikbaarheid van Track Map, voeg de kaart toe en los wachtende of verouderde positiedata op."
---

import {Figure} from '@site/src/components/Docs';

Volg auto’s rond het circuit met de module **Track map**. Live posities vereisen toegang tot het account. Voor een herhaling moet het archief positiedata bevatten.

## Beschikbaarheid {/* #availability */}

| Modus | Beschikbaarheid |
| --- | --- |
| Publieke live timing | Niet beschikbaar tijdens livesessies |
| F1TV Auth live timing | Vereist accountmachtiging voor live autoposities en bruikbare positiedata uit de actieve sessie |
| Replay Mode | Beste poging wanneer het replayarchief autopoositiedata bevat |

Live Track Map is afhankelijk van [F1TV Auth](/features/f1tv-auth) en de live-datamachtigingen van je account. Tijdens de FP1 in de Verenigde Staten op 23 oktober 2026 kwamen live posities binnen met het geteste betaalde account en kwamen ze niet binnen met het geteste gratis account in vijf vergelijkingsvensters. Een geldig token alleen garandeert geen live posities. Deze observatie stelt niet vast wat de vereisten zijn voor elk abonnementsplan.

Replay Track Map kan werken met een gratis Formule 1-account wanneer het archief van de voltooide sessie bruikbare autoposities bevat. Toegang tot archieven en toegang tot live posities zijn afzonderlijk.

Tijdens livesessies volgt Track Map de ingestelde [Live Delay](/features/live-delay). Dit houdt de automarkers in lijn met de andere modules en met vertraagde tv- of streaminguitzendingen. Replay Track Map heeft geen vertraging.

## Voeg de module Track Map toe {/* #add-the-track-map-module */}

Bewerk een **F1 Sensor**-kaart en selecteer **Module toevoegen > Track map**. Begin met automatische invoerselectie en pas vervolgens de coureurslabels, focus, kaartoriëntatie, rondevoortgang en weergave van de baanstatus aan onder **Moduleopties**.

Voor een kaart die alleen de kaart bevat:

```yaml
type: custom:f1-sensor-card
version: 3
title: F1 Track Map
modules:
  - type: map
    id: map-1
```

De module gebruikt de F1 Sensor-installatie die voor de kaart is geselecteerd. Deze kan de gedeelde coureursfocus overnemen of een onafhankelijke focus gebruiken.

## Wat je kunt verwachten {/* #what-to-expect */}

De kaart toont een circuitomtrek, coureursmarkeringen, optionele rondevoortgang en context van de baanstatus. Als de sessie geen bruikbare autoposities levert, wacht de kaart in plaats van misleidende locaties te tonen.

<Figure src="/img/cards/examples/replay-track-map.png" width={502} height={720} alt="De kaart toont PIA in ronde 35 van 58. In de lijst eronder staat dat auto 81 op de baan rijdt." caption="Replay van Abu Dhabi met de coureursfocus op Filter. Schakel over naar Highlight om ook de andere auto's te blijven zien." />

Als Formule 1 een ongeldig positiekader publiceert, bijvoorbeeld een kader waarin elke auto op de baan dezelfde coördinaten nul heeft, markeert de kaart de positiedata als niet beschikbaar en houdt de laatst bruikbare markeringen verouderd in plaats van elke auto naar de verkeerde plek te verplaatsen. De kaart herstelt automatisch wanneer geldige posities terugkeren.

Ondersteunde circuits kunnen snel een kaart tonen. Voor nieuwere of niet-ondersteunde circuits kan replaydata genoeg bruikbare positiebijwerkingen nodig hebben voordat de kaart kan worden getekend.

<details>
<summary>Waarom kan ik het circuit zien maar geen auto’s?</summary>

<Figure src="/img/cards/examples/track-map-empty.png" width={550} height={675} alt="Het circuit van Abu Dhabi is zichtbaar zonder markeringen. Het aantal coureurs staat op nul." caption="Na het stoppen van de replay kan de omtrek zichtbaar blijven. Controleer of er een actieve sessie met positiegegevens is en verwijder eventuele coureursfilters." />

</details>

## Optionele circuitmarkeringen {/* #optional-circuit-markings */}

Geef optioneel start/finish, bochten, sectoren, snelheidsmeting en gecontroleerde activatie- of detectiepunten weer. Deze lagen zijn experimenteel en afhankelijk van het circuit, het seizoen en de geometrie. Bestaande kaarten krijgen geen markeringen totdat je een laag selecteert.

[Kies lagen en lees de volledige dekking en broncatalogus](/features/track-map-markings).

## Gele vlaggen in replay {/* #yellow-flags-in-replay */}

Selecteer **Marshalvlaggen tonen (replay-pilot)** onder **Moduleopties** om lokale gele vlaggen te tonen. Deze optie staat standaard uit. Een enkele gele lijn betekent geel. Een dubbele amberkleurige lijn betekent dubbel geel. De lijst onder de kaart toont de betrokken marshalsectornummers.

De markeringen benaderen de intervallen tussen genummerde lichtpanelen. Marshalsectoren staan los van de drie timingsectoren. De pilot beslaat deze Grand Prix-weekenden.

- **2025** – Sakhir (Bahrein)
- **2026** – Melbourne, Montréal, Spielberg, Silverstone, Spa-Francorchamps, Monza, Baku, Singapore, Austin, Mexico-Stad, São Paulo, Las Vegas en Lusail

Je kunt de laag tijdens het afspelen of terwijl de weergave gepauzeerd is inschakelen. De kaart toont de vlaggen op het huidige afspeelpunt zodra de opname is gecontroleerd. Door te zoeken worden ze op de nieuwe positie opnieuw opgebouwd.

**Marshalvlaggen niet beschikbaar** betekent dat de kaart de huidige vlaggen niet kan verifiëren. Dit kan gebeuren wanneer het archief sinds de beoordeling is gewijzigd. Op een beoordeelde statische kaart kunnen vlaggen verschijnen, zelfs wanneer er geen automarkeringen zijn. Livesessies hebben geen marshal-overlay.

Schakel voor automatiseringen de sensor [Replay marshal flags](/features/replay-mode#replay-marshal-flags) in voordat je een sessie laadt.

<span id="add-the-track-map-card" />
<span id="card-options" />


## Statusmeldingen {/* #status-messages */}

| Status | Betekenis |
| --- | --- |
| `Live` | De kaart ontvangt live Track Map-gegevens |
| `Replay` | Replay Mode speelt Track Map-gegevens af |
| `Waiting` | Er is een sessie geladen, maar er zijn nog geen autoposities beschikbaar |
| `Stale` | De nieuwste live positiedata is te oud om te vertrouwen |
| `No position data` | Replay-positiedata is op dit moment niet beschikbaar in de geladen sessie |
| `No geometry` | Autoposities bestaan, maar de kaartomtrek is nog niet gereed |
| `No session` | Er is geen live- of replaysessie geladen voor Track Map |
| `Not loaded` | De kaart heeft nog geen Track Map-snapshot ontvangen |

Als autoposities ontbreken, verouderd of onvolledig zijn, wacht de kaart in plaats van misleidende autoposities te tonen.

## Context van incidentlocatie {/* #incident-location-context */}

Wanneer Track Map-gegevens vers genoeg zijn, kan [Incident Detection](/features/incident-detection) ze gebruiken als optionele locatiecontext. Dit kan een neutrale locatiesamenvatting toevoegen aan `f1_sensor_incident`-gebeurtenissen, zoals status op de baan, een benaderd baangedeelte, een verouderde status of pitlane-context.

Het benaderde gedeelte verdeelt de kaartomtrek in drie gelijke lengtes. Het is geen officieel timing- of marshallsector en staat los van gecontroleerde circuitmarkeringen. Verouderde posities, pitlane-context en even nabije secties met conflicterende derde delen leveren geen actueel benaderd gedeelte op. Vertrouwen in de status van een auto op de baan betekent niet dat er een officiële sector is vastgesteld.

Een bekende mismatch tussen de sessie en het circuit of de lay-out van de omtrek onderdrukt ook het benaderde gedeelte. Als er geen gecontroleerde lay-outkoppeling bestaat, beschrijft een weergegeven derde deel de geselecteerde omtrek; het verifieert die omtrek niet aan de hand van het historische seizoen.

Voor bestaande automatiseringen behouden `sector` en signalen zoals `track_map_sector_2` hun eerdere geometriegebaseerde betekenis. Nieuwe gebruikers kunnen `approximate_track_third` en `sector_basis: geometry_third` lezen; een onbekend derde deel is `null`.

Track Map is niet vereist voor incidentdetectie. Openbare bevestigde incidentmeldingen blijven werken zonder F1TV Auth en zonder Track Map.

## Problemen oplossen {/* #troubleshooting */}

### Auto’s worden niet weergegeven tijdens een live sessie {/* #cars-do-not-show-during-a-live-session */}

Live Track Map vereist [F1TV Auth](/features/f1tv-auth), accountmachtiging voor live posities en gepubliceerde positiedata. Controleer `sensor.f1_f1tv_token_status` en bekijk daarna de status van de Track Map-kaart. Een `valid`-token kan nog steeds horen bij een account dat geen live posities ontvangt; herhaald koppelen alleen is geen test van die machtigingen. Als de diagnostische entiteit aanwezig is, kan `sensor.f1_live_timing_mode` ook helpen bevestigen dat live timing actief is.

### Replay toont een kaart, maar live niet {/* #replay-shows-a-map-but-live-does-not */}

Replay Mode kan gearchiveerde autpositiegegevens na de sessie gebruiken. Dat betekent niet dat dezelfde gegevens beschikbaar zijn via openbare live timing. Live Track Map heeft nog steeds F1TV Auth en accountmachtiging voor live posities nodig.

### De kaart zegt Verouderd {/* #the-card-says-stale */}

De laatste live positiebijwerking is ouder dan het versheidsvenster van Track Map. Dit kan gebeuren wanneer Formule 1 stopt met het publiceren van positiebijwerkingen, de sessie inactief is of het opgeslagen token niet meer werkt.

### De kaart zegt Geen geometrie {/* #the-card-says-no-geometry */}

De kaart heeft autpositiegegevens, maar kan de kaartomtrek nog niet tekenen. Dit komt vaker voor op nieuwere of niet-ondersteunde circuits, vooral voordat er genoeg replaygegevens beschikbaar zijn.

## Beperkingen {/* #limitations */}

- Live Track Map vereist een actieve F1-sessie met bruikbare positiedata, werkende F1TV Auth en accountmachtiging voor live posities.
- Replay Track Map is een best-effort en is afhankelijk van de gearchiveerde sessiedata.
- De kaartomtrek kan voor onbekende circuits niet beschikbaar zijn totdat er genoeg replaygegevens bestaan.
- Track Map is een module in de F1 Sensor-dashboardkaart, niet een normale Home Assistant-entiteit.
- Circuitmarkeringen zijn in 2025 beschikbaar voor Singapore en Silverstone; 17 circuits hebben beoordeelde 2026 event-mapgegevens, en vijf meer hebben een duidelijk gelabelde 2025-baseline. Las Vegas wordt niet geannoteerd totdat de conflicterende bochtverwijzingen kunnen worden verzoend. Madring's FIA-inhaaldetectiepunt staat alleen vermeld als “Entry T22” zonder gemeten offset, dus die wordt weggelaten. Andere seizoenen en lay-outs hebben geen beoordeelde markeringen, zelfs als hun kaartomtrek en autoposities beschikbaar zijn. Zie [de volledige markeercatalogus en bronnen](/features/track-map-markings).

## Optionele demonstratie {/* #optional-demonstration */}

[Bekijk Track Map in de introductie op YouTube (00:48)](https://www.youtube.com/watch?v=R72LXKdiNxA&t=48s).

[Open de bestaande Track Map-animatie](/img/track_map_card.gif) als je de beweging van markeringen wilt zien. De schriftelijke instructies behandelen de installatie zonder animatie.

## Gerelateerde pagina's {/* #related-pages */}

- [F1TV Auth](/features/f1tv-auth)
- [Replay Mode](/features/replay-mode)
- [Incident Detection](/features/incident-detection)
- [F1 Sensor-kaart](/cards/cards-overview)
- [Diagnostiek](/entities/diagnostics)
