---
id: incident-detection
title: Förstå incidentvarningar
sidebar_label: Incidentvarningar
description: Använd försiktiga varningar om stillastående bilar, förstå tillförlitlighet och faser och välj aviseringsfilter.
---

import {FlowSteps} from '@site/src/components/Docs';

Incident Detection identifierar sannolikt stillastående bilar och incidenter på banan utifrån live- eller repristidtagningens sammanhang. Funktionen är utformad för neutrala varningar, indikatorer i kontrollpanelen och automationer som ska reagera när en session kan ha en händelse som motiverar försiktighet.

:::warning[Ingen kraschdetektering]
Incident Detection bevisar inte att en krasch har inträffat. Använd neutrala formuleringar som "möjlig incident på banan" eller "föraren kan ha stannat på banan" om inte Race Control uttryckligen säger mer.
:::

## Börja med en avisering {/* #start-with-a-notification */}

Använd [blueprinten Incident Notifications](/blueprints/incident-notifications) för att ange en mottagare och behåll dess försiktiga standardinställningar. Offentlig livetiming stöder bekräftade varningar; ytterligare autentisering krävs inte för grundflödet.

## Vad funktionen upptäcker {/* #what-it-detects */}

F1 Sensor letar efter signaler om stillastående bilar och incidenter på banan i offentlig tidtagning, Track Status, Race Control-meddelanden och valfria autentiserade bildata. Samma varning kan motsvara en stillastående bil, snurrning, tekniskt fel, stopp under röd flagg eller någon annan neutral situation på banan.

Bekräftad incidentdetektering fungerar utan F1TV Auth. Valfri [F1TV Auth](/features/f1tv-auth) kan förbättra tidigare kandidatsignaler när extra bildata i realtid finns tillgängliga, och [Track Map](/features/track-map) kan ge valfri positionskontext när den har aktuella positionsdata.

## Vad funktionen inte upptäcker {/* #what-it-does-not-detect */}

Incident Detection klassificerar inte kraschers allvarlighetsgrad, sjukvårdsinsatser, skador, skuld eller straff. Den ersätter inte heller officiella Race Control-meddelanden.

Träningssessioner innehåller naturligt långsam körning, depåarbete, installationsvarv och testprocedurer, så träningsvarningar bör förbli försiktiga.

## Tillförlitlighet och faser {/* #confidence-and-phases */}

<FlowSteps label="Incidentens livscykel" steps={[
  {title: 'Möjlig', description: 'En tidig kandidatsignal behöver fler belägg.'},
  {title: 'Bekräftad', description: 'Beläggen stöder en vanlig neutral varning; uppdateringar kan tillföra sammanhang.'},
  {title: 'Avslutad', description: 'Den aktiva incidenten verkar vara över.'},
]} />

Dessa etiketter beskriver tillförlitlighet och livscykel, inte kraschens allvarlighetsgrad. En uppdatering tillför information till en befintlig incident.

| Fas | Betydelse |
| --- | --- |
| `candidate` | Tidig möjlig incident. Användbar för avancerade kontrollpaneler eller uttryckligen aktiverade varningar |
| `confirmed` | Tillräckligt starka belägg för en vanlig användaravisering |
| `updated` | Ny information för samma `incident_id`, till exempel högre tillförlitlighet |
| `cleared` | Incidenten verkar vara över |

| Tillförlitlighet | Betydelse |
| --- | --- |
| `low` | Svag eller tidig signal, normalt inte avsedd för användaraviseringar |
| `medium` | Rimlig kandidat för en stillastående bil eller incident |
| `high` | Starkt sammanhang från stillastående tidtagning, Track Status, Safety Car, röd flagg, Race Control eller aktuellt Track Map-stöd |

## Entiteter och händelser {/* #entities-and-events */}

| Gränssnitt | Syfte |
| --- | --- |
| `binary_sensor.f1_on_track_incident` | Slås på medan minst en bekräftad incident är aktiv |
| `binary_sensor.f1_possible_on_track_incident` | Slås på för kandidatincidenter samt bekräftade eller uppdaterade incidenter |
| Händelsen `f1_sensor_incident` | Fullständig livscykelhändelse för aviseringar och automationer |
| Enhetsutlösare | Gränssnittsvänliga utlösare för ändringar i möjliga och bekräftade incidenter |

Enhetsutlösare omfattar:

- `possible_on_track_incident_detected`
- `possible_on_track_incident_cleared`
- `on_track_incident_detected`
- `on_track_incident_cleared`

Använd [händelsen `f1_sensor_incident`](/entities/events#on-track-incident) när du behöver en avisering per incidentuppdatering. Använd de binära sensorerna när du bara behöver ett aktivt tillstånd för kontrollpaneler, lampor eller enkla villkor.

## Offentligt livebeteende utan F1TV Auth {/* #public-live-behavior-without-f1tv-auth */}

Utan F1TV Auth kan F1 Sensor fortfarande upptäcka bekräftade varningar om sannolikt stillastående bilar och incidenter på banan från offentlig livetiming. Det använder offentligt tidtagningstillstånd, Track Status och Race Control-kontext.

Detta är det rekommenderade grundbeteendet för de flesta användare eftersom det inte beror på tokenvärden eller extra autentiserade livedata.

## Förbättringar med F1TV Auth {/* #improvements-with-f1tv-auth */}

När F1TV Auth är konfigurerad och extra bildata i realtid finns tillgängliga kan F1 Sensor skapa tidigare `candidate`-signaler från långsam eller stillastående bilrörelse. Kandidaterna jämförs med sammanhang från gul flagg, Virtual Safety Car, Safety Car eller röd flagg.

Kandidater är tidigare och mindre säkra än bekräftade varningar. Låt kandidataviseringar kräva ett aktivt val och vara försiktiga, särskilt under träningssessioner.

## Positionskontext från Track Map {/* #track-map-location-context */}

När Track Map-data från live eller repris finns kan incidenthändelser innehålla valfri positionskontext, till exempel en kort beskrivning, ungefärlig bandel, depågatestatus och om positionen är aktuell eller inaktuell.

En ungefärlig bandel är en av tre lika långa delar av kartkonturen, inte en officiell tidtagningssektor. Händelsen tillhandahåller `approximate_track_third` och `sector_basis`; det äldre fältet `sector` och signalerna `track_map_sector_*` finns kvar som kompatibilitetsalias för geometribaserade tredjedelar. Inaktuella eller tvetydiga positionsdata och geometri som uttryckligen tillhör en annan bana ger ingen aktuell ungefärlig bandel i beskrivningen. Råa positionskoordinater ingår inte i incidenthändelser.

Positionskontext kan förbättra tillförlitligheten eller undertrycka uppenbara falska positiva signaler från depågatan när data är tillräckligt aktuella. Den krävs inte för incidentdetektering.

## Blueprint för aviseringar {/* #notification-blueprint */}

[Blueprinten Incident Notifications](/blueprints/incident-notifications) är den rekommenderade utgångspunkten för aviseringar. Standardinställningarna är försiktiga:

- Faser: `confirmed` och `updated`
- Tillförlitlighet: `medium` och `high`
- Sessioner: Race, Sprint och Qualifying
- Träning: utesluten som standard
- Kandidatvarningar: uteslutna som standard

Aktivera kandidat- eller träningsaviseringar först när du förstår den högre risken för störande varningar.

## Bra formuleringar i automationer {/* #good-automation-wording */}

Använd neutrala formuleringar i automationer:

```text
Possible on-track incident: GAS may have stopped
```

Undvik formuleringar som hävdar en krasch om inte Race Control uttryckligen använder det ordet.

## Begränsningar {/* #limitations */}

- Incident Detection arbetar efter bästa förmåga och beror på livedata eller reprisdata från källan.
- Den kan missa incidenter om tidtagning eller Race Control-data är fördröjda eller ofullständiga.
- Den kan ge falska positiva signaler under långsam körning, depåsekvenser, röda flaggor, tester eller sökning i repriser.
- Kandidatvarningar från extra bildata i realtid kräver F1TV Auth under livesessioner.
- Positionskontext kräver aktuella Track Map-data, antingen live med F1TV Auth eller från Replay Mode när arkiverade data finns.

## Relaterade sidor {/* #related-pages */}

- [Incidenthändelser](/entities/events#on-track-incident)
- [Livedataentiteter](/entities/on-track-incident)
- [Blueprinten Incident Notifications](/blueprints/incident-notifications)
- [Automationsexempel](/automation#possible-on-track-incident-notification)
- [F1TV Auth](/features/f1tv-auth)
- [Track Map](/features/track-map)
