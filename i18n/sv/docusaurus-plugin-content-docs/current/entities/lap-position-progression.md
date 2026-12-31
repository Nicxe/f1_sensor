---
id: lap-position-progression
title: "Positionsutveckling per varv"
description: "Hitta avslutade sessioner och kontrollera om positionsdata för varje varv kan läsas in."
keywords: ["sensor.f1_lap_position_progression"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Hitta avslutade sessioner och kontrollera om positionsdata för varje varv kan läsas in.

<EntityMeta id="lap-position-progression" />

<span id="state-and-attributes"></span>

Lättviktiga sessionsmetadata efter racet för det medföljande diagrammet över varvpositioner.

## Tillstånd {/* #state */}

  - Heltal: antalet sessioner i attributen. Det omfattar racesessioner som kan läsas in vid behov och sprintsessioner som uttryckligen markerats som `unsupported`.

**Exempel**
```text
18
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `season` | sträng | Säsongens år |
| `source` | sträng | Datakälla, för närvarande `jolpica` |
| `updated_at` | sträng | Koordinatorns senaste uppdatering som tidsstämpel enligt ISO-8601 |
| `data_mode` | sträng | `metadata`; diagramdata läses in vid behov i stället för att lagras i tillståndsattribut |
| `session_data_api` | sträng | `websocket` |
| `session_data_type` | sträng | WebSocket-kommandotyp som det medföljande kortet använder: `f1_sensor/lap_position/session` |
| `sessions` | lista | Metadata för race- och sprintsessioner under aktuell säsong |

### Poster i `sessions` {/* #sessions-entries */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `key` | sträng | Stabil sessionsnyckel som `race:2026:1` eller `sprint:2026:5` |
| `type` | sträng | `race` eller `sprint` |
| `status` | sträng | Metadatastatus. Huvudrace med resultatdata använder `available`; sprintsessioner utan varvdata använder `unsupported` |
| `source` | sträng | Källdetalj som `jolpica_laps` eller `jolpica_sprint_results` |
| `reason` | sträng | Förklaring för sessioner med `unsupported` |
| `season` | sträng | Säsongens år |
| `round` | sträng | Omgångens nummer |
| `race_name` | sträng | Grand Prix-namn |
| `date` | sträng | Sessionsdatum (YYYY-MM-DD) |
| `total_laps` | tal | `null` i metadata; fylls bara i diagramdata som hämtas vid behov |
| `driver_count` | tal | Antal klassificerade förare när det finns i resultatmetadata |

Huvudracets varvpositioner kommer från Jolpicas varvtider, men lagras inte i sensorns attribut. Det medföljande kortet begär ett valt race i taget från integrationens backend via Home Assistants WebSocket-API, så att Home Assistant inte behöver skicka en hel säsongs varvpositioner i `hass.states`.

Sprintsessioner kan ingå i modellen så att dashboardens val motsvarar säsongen, men de markeras `unsupported` eftersom Jolpica tillhandahåller sprintresultat, inte positioner varv för varv i sprinten.

:::info[Hantering i Recorder]
Attributet `sessions` innehåller avsiktligt bara metadata och undantas från Home Assistant Recorder av integrationen. Färdiga förarpositioner för diagram levereras vid behov till kortet och lagras inte som entitetens tillståndsattribut.
:::

:::tip[Diagram över varvpositioner]
Använd modulen **Historical archive** i [F1 Sensor-kortet](/cards/cards-overview) med vyn **Lap position** för att visa ett inbyggt positionsdiagram efter racet utan att installera ett annat diagramkort.
:::

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="lap-position-progression" />
