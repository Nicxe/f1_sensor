---
id: marshal-flags
title: Flaggor från funktionärssektorer vid återuppspelning
description: Följ lokala gula flaggor per funktionärssektor under en återuppspelning som stöds.
keywords: [sensor.f1_marshal_flags, double yellow, marshal sector, WLED]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Använd lokala gula flaggor för att tända enskilda delar av en banmodell under återuppspelning. För banstatus i realtid, använd [Track Status](/entities/track-status).

<EntityMeta id="marshal-flags" />

Aktivera **Replay marshal flags** på F1 Sensors systemenhet **innan du laddar en session**. Sensorn är inaktiverad som standard. Aktivering kan ladda om integrationen och stoppa en pågående återuppspelning. Standard-ID:t är `sensor.f1_marshal_flags`.

Sensorn omfattar [alla helger med kartmarkeringar](/features/track-map#yellow-flags-in-replay). Den rapporterar även sektornummer för Jeddah 2025 samt Shanghai, Suzuka, Miami, Monaco, Hungaroring, Madrid och Yas Marina 2026. Den fungerar utan kartkort eller bilpositioner. Den tar inte emot flaggor i realtid.

## Tillstånd {/* #state */}

- `active` betyder att minst en lokal gul eller dubbelgul flagga rapporteras.
- `clear` betyder att inga lokala gula flaggor är aktiva. Andra begränsningar på banan kan fortfarande gälla.
- `unknown` betyder att aktuella flaggor inte kan verifieras. Det gäller bland annat vid spolning, stoppad uppspelning och sessioner som inte stöds.

**Exempel**

Under träningen i São Paulo kan två sektorer vara aktiva samtidigt.

```yaml
state: active
attributes:
  source: replay
  season: 2026
  circuit_key: "14"
  session_key: "11405"
  binding: "2026/14/11405"
  sectors:
    "12": YELLOW
    "13": DOUBLE YELLOW
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `source` | sträng | Alltid `replay` i denna pilot |
| `season` | tal | Valt år |
| `circuit_key` | sträng | Banidentifierare |
| `session_key` | sträng | Identifierare för den inspelade sessionen |
| `binding` | sträng | År, bana och session åtskilda med snedstreck |
| `sectors` | objekt | Fullständig uppsättning aktiva funktionärssektorer och flaggor |

När ingen session är kopplad är år och identifierare null och sektoruppsättningen tom. Vid paus behålls den senast verifierade observationen.

## Exempel för två WLED-segment {/* #example-for-two-wled-segments */}

Välj sektorer och segment som passar din ljusslinga. För São Paulo-exemplet ovan kan en mappning i din automation se ut så här.

```yaml
binding: "2026/14/11405"
sector_to_segment:
  "12": 7
  "13": 3
```

Exemplet visar bara mappningen. F1 Sensor tillhandahåller signalen och din automation styr belysningen.

1. Läs sensorn när automationen startar eller laddas om. En varning kan redan vara aktiv.
2. Använd en tillståndsutlösare utan filter för `from` eller `to`. Då fångas ändringar av `sectors` även när tillståndet förblir `active`.
3. Kontrollera att `binding` matchar den valda inspelningen. Läs den senaste fullständiga sektoruppsättningen före varje uppdatering. Här visar segment 7 gult och segment 3 dubbelgult. När sektor 13 blir fri stänger du av effekten på segment 3 och låter segment 7 förbli gult.
4. Ta bort effekten från båda mappade segmenten vid `clear`, `unknown`, förlust av sensorn eller en koppling som inte matchar. Låt övriga segment vara.

En långsam ljuskälla kan missa korta förändringar. Efter ett avbrott tillämpar du den aktuella uppsättningen igen. Om arkiverade flaggdata skiljer sig från den granskade inspelningen förblir sensorn `unknown` och resten av återuppspelningen kan fortsätta.

## Relaterade referenser {/* #related-references */}

<RelatedReferences id="marshal-flags" />
