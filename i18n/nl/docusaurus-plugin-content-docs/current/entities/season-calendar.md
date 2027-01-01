---
id: season-calendar
title: "Seizoenskalender"
description: "Toon sessies met gepubliceerde starttijden in de Home Assistant-kalender."
keywords: ["calendar.f1_season_calendar"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Toon sessies met gepubliceerde starttijden in de Home Assistant-kalender.

<EntityMeta id="season-calendar" />

<span id="state-and-attributes"></span>

De kalender verschijnt in het Home Assistant-kalenderpaneel en toont elke sessie als een afzonderlijke gebeurtenis: Training 1, Training 2, Training 3, Kwalificatie, Sprintkwalificatie, Sprint en Race. Welke sessies worden getoond, hangt af van de weekendindeling.

Sessies verschijnen zodra hun starttijd is gepubliceerd. Als alleen een datum bekend is, maakt de integratie in deze kalender noch een gebeurtenis om middernacht, noch een gebeurtenis voor de hele dag aan. Je kunt de datum nog steeds zien in het schema van de kaart met **Starttijd niet gepubliceerd**. Dit voorkomt dat kalenderautomatiseringen op een verzonnen tijdstip starten. Een expliciet gepubliceerde middernacht wordt ondersteund.

Wanneer een tijd wordt gepubliceerd of verplaatst, werkt de normale kalenderverversing de gebeurtenis bij met dezelfde sessie-identiteit. De specifieke voorlopige opener van 2027 die wordt weergegeven door [Volgende race](/entities/next-race) voegt geen voorlopige gebeurtenis toe aan deze kalender.

## Status {/* #state */}

- `on` wanneer een sessie momenteel bezig is; anders `off`.

## Kenmerken {/* #attributes */}

Elke kalendergebeurtenis biedt deze velden.

| Veld | Beschrijving |
| --- | --- |
| samenvatting | Naam van de sessie, bijvoorbeeld "Monaco Grand Prix - Kwalificatie" |
| beschrijving | Context van de ronde, bijvoorbeeld "Ronde 7 van het Formule 1-seizoen 2025" |
| locatie | Naam van het circuit, stad en land |
| start | Starttijd van de sessie (UTC) |
| einde | Geschatte eindtijd van de sessie (UTC) |

**Geschatte sessieduur**

| Sessie | Duur |
| --- | --- |
| Training 1 | 60 min |
| Training 2 | 60 min |
| Training 3 | 60 min |
| Kwalificatie | 60 min |
| Sprintkwalificatie | 45 min |
| Sprint | 35 min |
| Race | 120 min |
:::info
De eindtijden van sessies worden geschat op basis van standaard sessieduren. Werkelijke sessies kunnen korter of langer duren door rode vlaggen of vertragingen.
:::

**Voorbeeld van automatisering**

Schakel in de automatiseringseditor over naar YAML en gebruik dit voorbeeld om 30 minuten voor elke sessie een herinnering te sturen.

```yaml
alias: F1 - Session Starting Soon
description: "Show sessions with published start times in the Home Assistant calendar."
trigger:
  - platform: calendar
    event: start
    entity_id: calendar.f1_season_calendar
    offset: "-00:30:00"
action:
  - action: persistent_notification.create
    data:
      title: "F1 Session Starting Soon"
      message: "{{ trigger.calendar_event.summary }} starts in 30 minutes"
mode: single
```
:::tip
De kalenderentiteit vormt een aanvulling op `sensor.f1_current_season`. Gebruik de sensor wanneer je racegegevens nodig hebt in sjablonen en attributen. Gebruik de kalender wanneer je een visueel schema of op kalender gebaseerde automatiseringen wilt.
:::

## Gerelateerde verwijzingen {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="season-calendar" />
