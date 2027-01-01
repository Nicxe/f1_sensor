---
id: fia-decision-documents
title: "FIA-beslissingsdocumenten"
description: "Vind de nieuwste FIA-beslissing en open gepubliceerde documenten voor het weekend."
keywords: ["sensor.f1_fia_documents"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Vind de nieuwste FIA-beslissing en open gepubliceerde documenten voor het weekend.

<EntityMeta id="fia-decision-documents" />

<span id="state-and-attributes"></span>

:::info[Beschikbaarheid van documenten]
De beschikbare documenten en hun velden zijn afhankelijk van wat de FIA per weekend publiceert.
:::

Verzamelt FIA-beslissingen en officiële documenten voor het huidige raceweekend.

## Status {/* #state */}

- Geheel getal: het nummer van het meest recente document (bijv. 27 voor "Doc 27"), of `0` als er geen beschikbaar zijn.

**Voorbeeld**
```text
27
```

## Attributen {/* #attributes */}

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| `name` | string | Documenttitel (bijv. "Doc 27 - Penalty Decision") |
| `url` | string | URL naar het FIA-document |
| `published` | string | ISO-8601-tijdstempel waarop het document werd gepubliceerd |
| `documents` | lijst | Doorlopende lijst van maximaal 100 documenten voor het huidige weekend |
| `race` | object | Compacte racecontext voor de documentset |

### `documents` invoer {/* #documents-entries */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `name` | string | Documenttitel |
| `url` | string | URL naar het FIA-document |
| `published` | string | ISO-8601-tijdstempel wanneer beschikbaar |
| `document_number` | getal | FIA-documentnummer wanneer dit uit de titel kan worden geparseerd |

### `race` object {/* #race-object */}

| Veld | Type | Beschrijving |
| --- | --- | --- |
| `season` | string | Seizoensjaar |
| `round` | string | Rondenummer |
| `race_name` | string | Naam van de Grand Prix |
| `race_date` | string | Racedatum |
| `race_time` | string | Starttijd van de race |
| `circuit_name` | string | Naam van het circuit |
| `locality` | string | Ligging van het circuit |
| `country` | string | Land van het circuit |

De sensor houdt een geschiedenis bij van maximaal 100 documenten. Wanneer een nieuw raceweekend begint, gedetecteerd door FIA "Document 1", wordt de geschiedenis gereset. De status geeft de voorkeur aan het hoogste geparseerde FIA-documentnummer, zodat de sensor niet achteruitgaat wanneer de FIA-pagina oudere of onvolledige metadata publiceert.

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="fia-decision-documents" />
