---
id: formation-start
title: "Formationsstart"
description: "Starta en automation när signalen för formationsstart blir tillgänglig i livetiming eller replay."
keywords: ["binary_sensor.f1_formation_start"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Starta en automation när signalen för formationsstart blir tillgänglig i livetiming eller replay.

<EntityMeta id="formation-start" />

<span id="state-and-attributes"></span>

:::info[Replay Mode eller livetiming med F1TV Auth]
Entiteten förblir registrerad i Home Assistant. Den uppdateras i [Replay Mode](/features/replay-mode) och kan uppdateras live när ditt [F1TV Auth-konto](/features/f1tv-auth) får den biltelemetri som krävs. En giltig token garanterar inte i sig det dataflödet. Vid FP1-jämförelsen den 23 oktober 2026 kom livetelemetri bara med det testade betalkontot; formationsstartens beteende under race eller sprint behöver fortfarande verifieras separat för respektive session.
:::

Visar när proceduren för formationsstart är redo. Kan användas för att utlösa automationer vid racestart under replay eller autentiserade livesessioner.

## Tillstånd {/* #state */}

- `on` när proceduren för formationsstart är redo.
- `off` när aktuella data visar att proceduren inte är redo.
- `unknown` mellan schemalagda sessioner.

**Exempel**
```text
on
```

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `status` | sträng | Aktuell status (t.ex. "ready", "waiting", "active") |
| `scheduled_start` | sträng | Schemalagd starttid enligt ISO‑8601 |
| `formation_start` | sträng | Tidsstämpel enligt ISO‑8601 när formationsstarten faktiskt skedde |
| `delta_seconds` | tal | Sekunder mellan schemalagd och faktisk start |
| `source` | sträng | Hur uppgiften togs fram |
| `session_type` | sträng | Sessionstyp (t.ex. "Race", "Sprint") |
| `session_name` | sträng | Sessionens namn |
| `error` | sträng | Felmeddelande om ett problem uppstod |
:::info[INFO]
Tillgängligt under race- och sprintsessioner i Replay Mode samt under livetiming med F1TV Auth när nödvändiga extra livedata finns.
:::

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="formation-start" />
