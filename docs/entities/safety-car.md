---
id: safety-car
title: "Safety Car"
description: "React when either a Safety Car or Virtual Safety Car is active."
keywords: ["binary_sensor.f1_safety_car"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

React when either a Safety Car or Virtual Safety Car is active.

<EntityMeta id="safety-car" />

<span id="state-and-attributes"></span>

## State

- `on` when track status is `SC` or `VSC`.
- `off` when a current track status confirms that neither is active.
- `unknown` between scheduled sessions.

**Example**
```text
on
```

## Attributes

| Attribute | Type | Description |
| --- | --- | --- |
| `track_status` | string | Normalized track status (`CLEAR`, `YELLOW`, `VSC`, `SC`, `RED`) |

## Related references

<span id="next-steps"></span>

<RelatedReferences id="safety-car" />
