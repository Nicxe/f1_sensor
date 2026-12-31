---
id: fia-decision-documents
title: "FIA Decision Documents"
description: "Find the latest FIA decision and open published documents for the weekend."
keywords: ["sensor.f1_fia_documents"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Find the latest FIA decision and open published documents for the weekend.

<EntityMeta id="fia-decision-documents" />

<span id="state-and-attributes"></span>

:::info[Document availability]
The available documents and their fields depend on what the FIA publishes for each weekend.
:::

Collects FIA decisions and official documents for the current race weekend.

## State

- Integer: latest document number (e.g., 27 for "Doc 27"), or `0` when none are available.

**Example**
```text
27
```

## Attributes

| Attribute | Type | Description |
| --- | --- | --- |
| `name` | string | Document title (e.g., "Doc 27 - Penalty Decision") |
| `url` | string | URL to the FIA document |
| `published` | string | ISO‑8601 timestamp when the document was published |
| `documents` | list | Rolling list of up to 100 documents for the current weekend |
| `race` | object | Compact race context for the document set |

### `documents` entries

| Field | Type | Description |
| --- | --- | --- |
| `name` | string | Document title |
| `url` | string | URL to the FIA document |
| `published` | string | ISO-8601 timestamp when available |
| `document_number` | number | FIA document number when it can be parsed from the title |

### `race` object

| Field | Type | Description |
| --- | --- | --- |
| `season` | string | Season year |
| `round` | string | Round number |
| `race_name` | string | Grand Prix name |
| `race_date` | string | Race date |
| `race_time` | string | Race start time |
| `circuit_name` | string | Circuit name |
| `locality` | string | Circuit locality |
| `country` | string | Circuit country |

The sensor maintains a history of up to 100 documents. When a new race weekend starts, detected by FIA "Document 1", the history is reset. The state prefers the highest parsed FIA document number so the sensor does not move backwards when the FIA page publishes older or incomplete metadata.

## Related references

<span id="next-steps"></span>

<RelatedReferences id="fia-decision-documents" />
