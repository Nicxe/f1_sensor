---
id: fia-decision-documents
title: "FIA:s beslutsdokument"
description: "Hitta det senaste FIA-beslutet och öppna publicerade dokument för helgen."
keywords: ["sensor.f1_fia_documents"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Hitta det senaste FIA-beslutet och öppna publicerade dokument för helgen.

<EntityMeta id="fia-decision-documents" />

<span id="state-and-attributes"></span>

:::info[Dokumentens tillgänglighet]
Tillgängliga dokument och deras fält beror på vad FIA publicerar för varje helg.
:::

Samlar FIA-beslut och officiella dokument för den aktuella tävlingshelgen.

## Tillstånd {/* #state */}

- Heltal: senaste dokumentnummer (t.ex. 27 för "Doc 27"), eller `0` när inga finns.

**Exempel**
```text
27
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `name` | sträng | Dokumenttitel (t.ex. "Doc 27 - Penalty Decision") |
| `url` | sträng | URL till FIA-dokumentet |
| `published` | sträng | Tidsstämpel enligt ISO‑8601 när dokumentet publicerades |
| `documents` | lista | Löpande lista med upp till 100 dokument för aktuell helg |
| `race` | objekt | Kompakt racesammanhang för dokumentsamlingen |

### Poster i `documents` {/* #documents-entries */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `name` | sträng | Dokumenttitel |
| `url` | sträng | URL till FIA-dokumentet |
| `published` | sträng | Tidsstämpel enligt ISO-8601 när den finns |
| `document_number` | tal | FIA-dokumentnummer när det kan utläsas ur titeln |

### Objektet `race` {/* #race-object */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `season` | sträng | Säsongens år |
| `round` | sträng | Omgångens nummer |
| `race_name` | sträng | Grand Prix-namn |
| `race_date` | sträng | Racedatum |
| `race_time` | sträng | Racets starttid |
| `circuit_name` | sträng | Bannamn |
| `locality` | sträng | Banans ort |
| `country` | sträng | Banans land |

Sensorn behåller en historik med upp till 100 dokument. När en ny tävlingshelg börjar, identifierad genom FIA:s "Document 1", nollställs historiken. Tillståndet prioriterar det högsta utläsbara FIA-dokumentnumret så att sensorn inte går bakåt när FIA-sidan publicerar äldre eller ofullständiga metadata.

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="fia-decision-documents" />
