---
id: marshal-flags
title: "Marshalvlaggen voor herhaling"
description: "Volg lokale gele vlaggen per marshalsector tijdens een ondersteunde herhaling."
keywords: [sensor.f1_marshal_flags, double yellow, marshal sector, WLED]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Gebruik lokale gele vlaggen om tijdens een herhaling afzonderlijke secties van een circuitdisplay te verlichten. Gebruik voor live baanstatus [Track Status](/entities/track-status).

<EntityMeta id="marshal-flags" />

Schakel **Replay marshal flags** in op het F1 Sensor-systeemapparaat **vóór het laden van een sessie**. De sensor is standaard uitgeschakeld. Inschakelen kan de integratie opnieuw laden en een bestaande herhaling stoppen. De standaard entiteits-ID is `sensor.f1_marshal_flags`.

De sensor dekt [alle weekenden met markeringen op de kaart](/features/track-map#yellow-flags-in-replay). Hij meldt ook sectornummers voor Jeddah in 2025 en Shanghai, Suzuka, Miami, Monaco, de Hungaroring, Madrid en Yas Marina in 2026. Het werkt zonder kaartkaart of auto-posities. Het ontvangt geen live vlaggen.

## Status {/* #state */}

- `active` betekent dat ten minste één lokale gele vlag of dubbele gele vlag wordt gerapporteerd.
- `clear` betekent dat er geen lokale gele vlaggen actief zijn. Andere baanschikkingen kunnen nog steeds van toepassing zijn.
- `unknown` betekent dat de huidige vlaggen niet kunnen worden geverifieerd. Dit omvat zoeken, gestopte weergave en niet-ondersteunde sessies.

**Voorbeeld**

Tijdens de vrije training in São Paulo kunnen twee sectoren tegelijk actief zijn.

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

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `source` | string | Altijd `replay` in deze pilot |
| `season` | number | Geselecteerd jaar |
| `circuit_key` | string | Circuit-ID |
| `session_key` | string | Opgenomen sessie-ID |
| `binding` | string | Jaar, circuit en sessie gescheiden door schuine strepen |
| `sectors` | object | Complete set van actieve marshalsector-nummers en vlaggen |

Wanneer er geen sessie is gekoppeld, zijn het jaar en de identificaties null en is de sectorverzameling leeg. Een pauze behoudt de laatst geverifieerde waarneming.

## Voorbeeld voor twee WLED-segmenten {/* #example-for-two-wled-segments */}

Kies de sectoren en segmenten die overeenkomen met je strip. Voor het voorbeeld van São Paulo hierboven kan een mapping in je automatisering er als volgt uitzien.

```yaml
binding: "2026/14/11405"
sector_to_segment:
  "12": 7
  "13": 3
```

Dit voorbeeld toont alleen de mapping. F1 Sensor levert het signaal en je automatisering bedient de lampen.

1. Lees de sensor wanneer de automatisering start of opnieuw wordt geladen. Er kan al een waarschuwing actief zijn.
2. Gebruik een statustrigger zonder `from`- of `to`-filter. Dit vangt wijzigingen in `sectors` op terwijl de status `active` blijft.
3. Controleer of `binding` overeenkomt met de geselecteerde opname. Lees vóór elke update de nieuwste volledige sectorset. Hier toont segment 7 geel en segment 3 dubbel geel. Wanneer sector 13 wordt vrijgegeven, schakel dan het effect op segment 3 uit en laat segment 7 geel.
4. Verwijder het effect van beide gekoppelde segmenten bij `clear`, `unknown`, verlies van de sensor of een mismatch in de koppeling. Laat niet-gerelateerde segmenten met rust.

Een trage verlichting kan korte veranderingen missen. Pas na een onderbreking de huidige set opnieuw toe. Als de gearchiveerde vlaggegevens afwijken van de beoordeelde opname, blijft de sensor `unknown` en kan de rest van de herhaling doorgaan.

## Gerelateerde verwijzingen {/* #related-references */}

<RelatedReferences id="marshal-flags" />
