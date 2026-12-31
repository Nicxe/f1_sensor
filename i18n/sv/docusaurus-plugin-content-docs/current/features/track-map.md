---
id: track-map
title: Följ bilar på Track Map
sidebar_label: Track Map
description: Förstå tillgängligheten för Track Map, lägg till kortet och åtgärda väntande eller inaktuella positionsdata.
---

import {Figure} from '@site/src/components/Docs';

Följ bilar runt banan med modulen **Track map**. Livepositioner kräver kontoåtkomst. För en repris måste arkivet innehålla positionsdata.

## Tillgänglighet {/* #availability */}

| Läge | Tillgänglighet |
| --- | --- |
| Offentlig livetiming | Inte tillgängligt under livesessioner |
| Livetiming med F1TV Auth | Kräver kontobehörighet för bilpositioner i realtid och användbara positionsdata från den aktiva sessionen |
| Replay Mode | Efter bästa förmåga när reprisarkivet innehåller bilpositionsdata |

Live Track Map beror på [F1TV Auth](/features/f1tv-auth) och kontots livedatabehörigheter. Under USA:s FP1 den 23 oktober 2026 kom livepositioner med det testade betalkontot men inte med det testade gratiskontot i fem jämförelsefönster. En giltig token garanterar inte ensam livepositioner. Observationen fastställer inte kraven för varje abonnemang.

Replay Track Map kan fungera med ett kostnadsfritt Formula 1-konto när arkivet för den avslutade sessionen innehåller användbara bilpositioner. Arkivåtkomst och åtkomst till livepositioner är separata saker.

Under livesessioner följer Track Map den konfigurerade [Live Delay](/features/live-delay). Det håller bilmarkörerna i linje med övriga moduler och med fördröjda TV- eller strömningssändningar. Replay Track Map fördröjs inte.

## Lägg till Track map-modulen {/* #add-the-track-map-module */}

Redigera ett **F1 Sensor**-kort och välj **Add module > Track map**. Börja med automatiskt val av integrationspost och justera sedan förarbeteckningar, fokus, kartorientering, varvprogression och presentation av banstatus under **Module options**.

För ett kort som bara innehåller kartan:

```yaml
type: custom:f1-sensor-card
version: 3
title: F1 Track Map
modules:
  - type: map
    id: map-1
```

Modulen använder den F1 Sensor-installation som valts för kortet. Den kan ärva det gemensamma förarfokuset eller använda ett oberoende fokus.

## Vad du kan förvänta dig {/* #what-to-expect */}

Kortet visar en bankontur, förarmarkörer, valfri varvprogression och banstatuskontext. Om sessionen inte ger användbara bilpositioner väntar kortet i stället för att visa missvisande positioner.

<Figure src="/img/cards/examples/replay-track-map.png" width={502} height={720} alt="Kartan visar PIA på varv 35 av 58. Listan nedanför identifierar bil 81 som på banan." caption="Abu Dhabi-repris med förarfokus inställt på Filter. Byt till Highlight för att behålla de andra bilarna synliga." />

Om Formula 1 publicerar en ogiltig positionsbild, till exempel en bild som placerar alla bilar på banan på samma nollkoordinater, markerar kortet positionsdata som otillgängliga och behåller de senast användbara markörerna som inaktuella i stället för att flytta alla bilar till fel plats. Det återhämtar sig automatiskt när giltiga positioner återkommer.

Banor som stöds kan snabbt visa en karta. För nyare banor eller banor som inte stöds kan reprisdata behöva tillräckligt många användbara positionsuppdateringar innan kartan kan ritas.

<details>
<summary>Varför ser jag banan men inga bilar?</summary>

<Figure src="/img/cards/examples/track-map-empty.png" width={550} height={675} alt="Abu Dhabi-banan syns med noll förare och inga markörer." caption="Efter att reprisen stoppas kan konturen finnas kvar. Kontrollera att en aktiv session har positionsdata och rensa eventuella förarfilter." />

</details>

## Valfria banmarkeringar {/* #optional-circuit-markings */}

Visa valfritt start/mål, kurvor, sektorer, fartfälla samt granskade aktiverings- eller detekteringspunkter. Dessa lager är experimentella och beror på bana, säsong och geometri. Befintliga kort får inga markeringar förrän du väljer ett lager.

[Välj lager och läs hela täcknings- och källkatalogen](/features/track-map-markings).

## Gula flaggor i repriser {/* #yellow-flags-in-replay */}

Välj **Show marshal flags (replay pilot)** under **Module options** för att visa lokala gula flaggor. Alternativet är avstängt som standard. En enkel gul linje betyder gul flagg. En dubbel bärnstensfärgad linje betyder dubbel gul flagg. Listan under kartan visar numren på berörda marshal-sektorer.

Markeringarna uppskattar intervallen mellan numrerade ljuspaneler. Marshal-sektorer är separata från de tre tidtagningssektorerna. Piloten omfattar dessa Grand Prix-helger.

- **2025** – Sakhir (Bahrain)
- **2026** – Melbourne, Montréal, Spielberg, Silverstone, Spa-Francorchamps, Monza, Baku, Singapore, Austin, Mexico City, São Paulo, Las Vegas och Lusail

Du kan slå på lagret under uppspelning eller när reprisen är pausad. Kartan visar flaggorna vid aktuell uppspelningsposition när inspelningen har kontrollerats. Sökning återskapar dem vid den nya positionen.

**Marshal flags unavailable** betyder att kortet inte kan verifiera de aktuella flaggorna. Det kan hända när arkivet har ändrats sedan granskningen. På en granskad statisk karta kan flaggor visas även utan bilmarkörer. Livesessioner har inget marshal-överlägg.

För automationer aktiverar du [sensorn Replay marshal flags](/features/replay-mode#replay-marshal-flags) innan du laddar en session.

<span id="add-the-track-map-card" />
<span id="card-options" />

## Statusmeddelanden {/* #status-messages */}

| Status | Betydelse |
| --- | --- |
| `Live` | Kortet tar emot Track Map-data i realtid |
| `Replay` | Replay Mode spelar upp Track Map-data |
| `Waiting` | En session har laddats men inga bilpositioner finns ännu |
| `Stale` | De senaste livepositionsdata är för gamla för att lita på |
| `No position data` | Reprisens positionsdata är otillgängliga vid denna punkt i den laddade sessionen |
| `No geometry` | Bilpositioner finns men kartkonturen är inte klar |
| `No session` | Ingen live- eller reprissession är laddad för Track Map |
| `Not loaded` | Kortet har ännu inte fått någon Track Map-ögonblicksbild |

Om bilpositionsdata saknas, är inaktuella eller ofullständiga väntar kortet i stället för att visa missvisande bilpositioner.

## Positionskontext för incidenter {/* #incident-location-context */}

När Track Map-data är tillräckligt aktuella kan [Incident Detection](/features/incident-detection) använda dem som valfri positionskontext. Det kan lägga till en neutral positionssammanfattning i `f1_sensor_incident`-händelser, till exempel status på banan, en ungefärlig bandel, inaktuellt tillstånd eller depågatekontext.

Den ungefärliga bandelen delar kartkonturen i tre lika långa delar. Den är inte en officiell tidtagnings- eller marshal-sektor och är separat från granskade banmarkeringar. Inaktuella positioner, depågatekontext och lika närliggande delar med motstridiga tredjedelar ger ingen aktuell ungefärlig bandel. Tillförlitlighet för en bils status på banan fastställer ingen officiell sektor.

En känd skillnad mellan sessionens bana eller layout och konturens undertrycker också den ungefärliga bandelen. Där ingen granskad layoutmappning finns beskriver en visad tredjedel den valda konturen; den verifierar inte konturen mot den historiska säsongen.

För befintliga automationer behåller `sector` och signaler som `track_map_sector_2` sin tidigare geometribaserade betydelse. Nya konsumenter kan läsa `approximate_track_third` och `sector_basis: geometry_third`; en okänd tredjedel är `null`.

Track Map krävs inte för incidentdetektering. Offentliga bekräftade incidentvarningar fortsätter att fungera utan F1TV Auth och utan Track Map.

## Felsökning {/* #troubleshooting */}

### Bilar visas inte under en livesession {/* #cars-do-not-show-during-a-live-session */}

Live Track Map kräver [F1TV Auth](/features/f1tv-auth), kontobehörighet för livepositioner och publicerade positionsdata. Kontrollera `sensor.f1_f1tv_token_status` och sedan Track Map-kortets status. En `valid` token kan fortfarande tillhöra ett konto som inte får livepositioner; upprepad parkoppling är inte ensam ett test av dessa behörigheter. Om diagnostikentiteten finns kan `sensor.f1_live_timing_mode` också hjälpa till att bekräfta att livetiming är aktiv.

### Repris visar en karta men live gör det inte {/* #replay-shows-a-map-but-live-does-not */}

Replay Mode kan använda arkiverade bilpositionsdata efter sessionen. Det betyder inte att samma data finns från offentlig livetiming. Live Track Map behöver fortfarande F1TV Auth och kontobehörighet för livepositioner.

### Kortet visar Stale {/* #the-card-says-stale */}

Den senaste livepositionsuppdateringen är äldre än Track Maps aktualitetsfönster. Det kan hända när Formula 1 slutar publicera positionsuppdateringar, sessionen är inaktiv eller den sparade token slutar fungera.

### Kortet visar No geometry {/* #the-card-says-no-geometry */}

Kortet har bilpositionsdata men kan ännu inte rita kartkonturen. Det är vanligare på nyare banor eller banor som inte stöds, särskilt innan tillräckligt med reprisdata finns.

## Begränsningar {/* #limitations */}

- Live Track Map kräver en aktiv F1-session med användbara positionsdata, fungerande F1TV Auth och kontobehörighet för livepositioner.
- Replay Track Map arbetar efter bästa förmåga och beror på arkiverade sessionsdata.
- Kartkonturen kan vara otillgänglig för okända banor tills tillräckligt med reprisdata finns.
- Track Map är en modul i F1 Sensors kontrollpanelskort, inte en vanlig Home Assistant-entitet.
- Banmarkeringar finns för Singapore och Silverstone 2025; 17 banor har granskade evenemangskartdata för 2026 och fem till har en tydligt märkt 2025-baslinje. Las Vegas annoteras inte förrän dess motstridiga kurvreferenser kan förenas. Madrings FIA Overtake-detekteringspunkt anges bara som “Entry T22” utan uppmätt avstånd och utelämnas därför. Andra säsonger och layouter saknar granskade markeringar, även om kartkonturen och bilpositionerna finns. Se [hela markeringskatalogen och källorna](/features/track-map-markings).

## Valfri demonstration {/* #optional-demonstration */}

[Se Track Map i introduktionen på YouTube (00:48)](https://www.youtube.com/watch?v=R72LXKdiNxA&t=48s).

[Öppna den befintliga Track Map-animationen](/img/track_map_card.gif) om du vill se markörernas rörelse. De skriftliga instruktionerna beskriver konfigurationen utan animation.

## Relaterade sidor {/* #related-pages */}

- [F1TV Auth](/features/f1tv-auth)
- [Replay Mode](/features/replay-mode)
- [Incidentdetektering](/features/incident-detection)
- [F1 Sensor-kortet](/cards/cards-overview)
- [Diagnostik](/entities/diagnostics)
