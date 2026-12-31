---
id: pit-stops
title: "Depåstopp"
description: "Jämför rapporterade depåbesök med tillgängliga stillastående tider och depågatstider."
keywords: ["sensor.f1_pitstops", "pit stops pit lane pit count"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Jämför rapporterade depåbesök med tillgängliga stillastående tider och depågatstider.

På en dashboard kan du [visa depåbesök och stopptider](/cards/pit-stops) utan att exponera denna sensor.

<EntityMeta id="pit-stops" />

<span id="state-and-attributes"></span>

:::info[Replay Mode eller livetidtagning med F1TV Auth]
Denna entitet förblir registrerad i Home Assistant. Den uppdateras i [Replay Mode](/features/replay-mode) och kan uppdateras under livesessioner när [F1TV Auth](/features/f1tv-auth) har en giltig token och depåstoppsdata finns i realtid.

Räknare och detaljerade stopp är separata. Offentlig tidtagning kan innehålla depåräknare per förare även när det detaljerade stoppflödet saknas. Entiteten Depåstopp och kortets dataset följer fortfarande tillgänglighetsreglerna för Replay Mode eller autentiserad liveåtkomst; räknare från offentliga källor aktiverar dem inte ensamma utan ansluten åtkomst. En godkänd token garanterar inte varje detaljfält. Se [jämförelsen av kontotillgänglighet](/features/f1tv-auth#availability-matrix).
:::

Rapporterade depåräknare och tillgängliga stopposter från F1 Live Timing, grupperade per bil.

## Tillstånd {/* #state */}

- Heltal: totalt rapporterat antal depåbesök för aktuell session. En depåinfart kan öka antalet innan en tidtagen stoppost finns.
- `unknown` under ett schemalagt uppehåll eller när en fungerande, behörig livekälla ännu inte har levererat depådata.
- Ett rapporterat antal på `0` är giltigt.
- `unavailable`: live- eller återuppspelningskällan uppfyller för närvarande inte entitetens tillgänglighetskrav.

**Exempel**
```text
7
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `cars` | objekt | Mappning av startnummer till rapporterade antal och tillgängliga stopposter |
| `last_update` | sträng eller null | ISO-8601-tid när Home Assistant senast levererade detta dataset, inklusive uppdateringar av enbart räknare; inte tiden för en depåhändelse |

### Poster i `cars` (med startnummer som nyckel) {/* #cars-entries-keyed-by-racing-number */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `tla` | sträng eller null | Förarkod (TLA), när tillgänglig |
| `name` | sträng eller null | Förarnamn, när tillgängligt |
| `team` | sträng eller null | Stallnamn, när tillgängligt |
| `count` | tal | Rapporterat antal depåbesök, eller antalet sparade detaljposter om det är större; inte antalet verifierade stillastående servicebesök |
| `stops` | lista | Tillgängliga stopposter; högst de tio senaste posterna per bil sparas |

### Poster i `stops` {/* #stops-entries */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `lap` | tal eller null | Stoppvarv från källan; härleds inte från aktuellt varv eller depåräknare |
| `timestamp` | sträng eller null | Tidsstämpel för stoppet från källan, när tillgänglig |
| `pit_stop_time` | tal eller null | Stillastående tid i sekunder, när källan anger den |
| `pit_lane_time` | tal eller null | Total tid genom depågatan i sekunder, när tillgänglig |
| `pit_delta` | tal eller null | Uppskattad varvtidsförlust i sekunder, när tillräcklig varvhistorik finns |
| `source` | sträng | `PitStopSeries` för en detaljerad källpost, eller `PitLaneTimeCollection` för reservlösningen med depågatstid i realtid |

## Antal utan stoppdetaljer {/* #counts-without-stop-details */}

Ett positivt antal och en tom `stops`-lista är giltiga tillsammans. En bil kan till exempel ha `count: 2` och `stops: []` när tidtagningen rapporterar två depåbesök men inga användbara detaljposter för stoppen har kommit. Antalet tillhandahåller inte de saknade varven eller tiderna.

Antalet kan också omfatta ett sista depåbesök som slutar med brutet lopp. Under USA:s lopp den 25 oktober 2026 rapporterade det senast färdiga datasetet 34 depåbesök medan det senare detaljarkivet innehöll 32 tidtagna stopposter. Två bilar hade varsin extra depåinfart och stannade kvar i depån efter att ha brutit. Räknaren och detaljsumman beskriver olika källobservationer.

Däckstinter och Strategy-analys använder separata tidtagningsdata. En ny stint eller känd däckblandning fastställer inte ett stopps stillastående tid.

## Depågatstid under livesessioner {/* #pit-lane-time-during-live-sessions */}

När ansluten åtkomst är aktiv begär F1 Sensor också liveflödet för depågatans varaktighet via den befintliga delade anslutningen. En användbar post behöver både ett stoppvarv och en positiv varaktighet. Den kan lägga till en stoppost med `lap` och `pit_lane_time` även när det detaljerade stoppflödet saknas. Dess `source` är `PitLaneTimeCollection`; `timestamp` och `pit_stop_time` förblir `null` eftersom dessa data inte innehåller dem.

Liveflödet tar bort sina tillfälliga rader kort efter publicering. F1 Sensor behåller den observerade stopposten och ignorerar upprepade leveranser för samma bil och varv. Om en detaljerad `PitStopSeries`-post senare kommer för bilen och varvet prioriteras den och tillhandahåller de fält den faktiskt innehåller.

Reservlösningen behåller högst en observation efter bästa förmåga per bil och varv eftersom flödet saknar stabil stoppidentifierare. Den kan inte skilja mellan flera besök på samma varv eller återskapa tidigare stopp som aldrig observerades. Ett återanslutet flöde är inte en fullständig stopphistorik. Vanligt Replay Mode använder arkiverade detaljerade stopposter; det hämtar inte detta extra liveflöde för att fylla ett ofullständigt arkiv.

## Förstå de tre tidsfälten {/* #understand-the-three-time-fields */}

**Stillastående tid** (`pit_stop_time`) mäter den stillastående delen av stoppet. **Depågatstid** (`pit_lane_time`) omfattar passagen genom depågatan. Fälten är inte utbytbara, och en okänd tid förblir `null` i stället för `0`.

**Uppskattad förlust** (`pit_delta`) jämför det längre av stoppvarvet och följande varv med en referensvarvtid. Referensen är medianen av tillgängliga tider från de tre varven före stoppet. Om dessa tider saknas används det andra till fjärde varvet efter stoppet. Beräkningen väntar på följande varv och en användbar referens, så den kan komma efter stoppet eller förbli `null`.

Uppskattningen använder varvtider i stället för en officiell mätning av depåförlust. Trafik, däckprestanda och Safety Car-förhållanden kan påverka den. Saknade stopposter kan inte återskapas från enbart antalet.

## Täckning i realtid och återuppspelning {/* #live-and-replay-coverage */}

Under de undersökta tidsfönstren från USA:s lopp den 25 oktober 2026 uppdaterades rapporterade antal via Home Assistant medan det prenumererade detaljflödet `PitStopSeries` inte levererade data. Båda testade konton tog emot offentlig tidtagning, och andra extra flöden fungerade med betalkontot. Detta fastställer varken varför detaljflödet saknades eller någon abonnemangsregel för alla konton.

De sparade lopparkiven för Singapore och USA innehåller 25 respektive 32 detaljerade stopposter. Tolkningskontroller läste alla 57 poster korrekt utan dubbletter vid upprepad inmatning. Arkivdata kan därför ge fält som saknades i den observerade liveleveransen; det bevisar inte att fälten fanns i realtid eller att varje arkivfil är åtkomlig.

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="pit-stops" />
