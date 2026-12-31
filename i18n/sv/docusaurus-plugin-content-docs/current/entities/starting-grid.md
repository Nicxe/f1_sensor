---
id: starting-grid
title: "Startgrid"
description: "Kontrollera om startordningen för nästa sprint eller Grand Prix är preliminär eller bekräftad."
keywords: ["sensor.f1_starting_grid", "grid order pole position"]
---

import {EntityMeta, RelatedReferences, FlowSteps} from '@site/src/components/Docs';

Kontrollera om startordningen för nästa sprint eller Grand Prix är preliminär eller bekräftad.

<EntityMeta id="starting-grid" />

<span id="state-and-attributes"></span>

Aktuell helgs startgrid för nästa relevanta sprint eller lopp. Sensorn förhindrar att gamla startgridsdata från tidigare helger visas som aktuella och rensar startgriden när den tillhörande starten inte längre är relevant.

Under en vanlig tävlingshelg bygger sensorn loppets startgrid från kvalet. Under en sprinthelg bygger den först sprintens startgrid från Sprint Qualifying, rensar den efter sprinten och bygger sedan loppets startgrid från kvalet.

## Tillstånd {/* #state */}

Möjliga värden är `waiting_for_sprint_qualifying`, `waiting_for_qualifying`, `collecting`, `provisional`, `confirmed`, `unavailable`, `completed`.

| Värde | Beskrivning |
| --- | --- |
| `waiting_for_sprint_qualifying` | En sprinthelg pågår eller är sannolik, och sensorn väntar på Sprint Qualifying innan den kan bygga sprintens startgrid. `grid` är tom. |
| `waiting_for_qualifying` | Sensorn väntar på kvalet innan den kan bygga loppets startgrid. Detta används under vanliga helger före kvalet och under sprinthelger efter att sprinten avslutats. `grid` är tom. |
| `collecting` | Sprint Qualifying, kval, sprint eller lopp pågår och sensorn samlar tidtagnings- eller startpositionsdata. `grid` kan fortfarande vara tom tills tillräckligt med data har kommit. |
| `provisional` | En preliminär startgrid har byggts från kvalets tidtagningsdata. Den följer kvalordningen och kan fortfarande ändras på grund av startplatsstraff, depåstarter eller andra officiella uppdateringar. |
| `confirmed` | Startgriden har bekräftats från livetidtagningens startpositionsdata för sprinten eller loppet. Detta är den bästa tillgängliga källan och kan visa förändringar från den ursprungliga kvalordningen. |
| `unavailable` | Liveflödet tilldelar samma startposition till flera förare och deras startordning kan ännu inte verifieras. `grid` är tom i stället för att visa en missvisande bekräftad ordning. |
| `completed` | Loppet har avslutats eller fastställts och ingen aktiv startgrid exponeras. `grid` är tom. Under sprinthelger går sensorn efter sprinten tillbaka till `waiting_for_qualifying` i stället för `completed`, eftersom loppets startgrid fortfarande återstår. |

**Exempel**
```text
confirmed
```

### Startgridens sammanhang och källa {/* #grid-context-and-source */}

`grid_context` förklarar vilken start startgriden gäller:

| Värde | Beskrivning |
| --- | --- |
| `sprint` | Den aktiva startgriden gäller sprinten |
| `race` | Den aktiva startgriden gäller loppet |
| `none` | Ingen aktiv startgrid ska visas |

`source` förklarar var aktuell startgrid kommer från:

| Värde | Beskrivning |
| --- | --- |
| `live_timing_qualifying` | En preliminär startgrid byggd från kvalets livetidtagning |
| `live_timing_archive` | En preliminär startgrid återställd från Formula 1:s statiska livetidtagningsarkiv efter kval eller Sprint Qualifying |
| `live_timing_gridpos` | En bekräftad startgrid byggd från livetidtagningens startpositionsdata före sprinten eller loppet |
| `null` | Ingen aktiv startgrid finns för närvarande |

:::info
Arkivdata används bara så länge en relevant kommande sprint eller ett lopp återstår. Efter att loppet avslutats förblir sensorn `completed` och återställer inte historiska startgridsdata för helgen.
:::

### Helgens förlopp {/* #weekend-flow */}

Stegen visar den vanliga ordningen. Tillståndstabellen ovan innehåller väntande, insamlande och otillgängliga tillstånd och är den fullständiga referensen för att tolka entiteten.

<FlowSteps label="Översikt över en vanlig helg" steps={[
  {title: 'Kval', description: 'Vänta på kvalet och samla sedan in dess tider.'},
  {title: 'Preliminär startgrid', description: 'Bygg loppets startgrid från kvalordningen.'},
  {title: 'Bekräftad startgrid', description: 'Använd entydiga startpositionsdata för loppet när de kommer.'},
  {title: 'Loppet avslutat', description: 'Rensa aktiv startgrid efter att loppet avslutats.'},
]} />

Under en vanlig helg är det förväntade flödet `waiting_for_qualifying` → `collecting` → `provisional` → `confirmed` → `completed`.

Under en sprinthelg är det förväntade flödet `waiting_for_sprint_qualifying` → `collecting` → `provisional` → `confirmed` för sprinten. Efter sprinten rensas sprintens startgrid och sensorn går till `waiting_for_qualifying` för loppets startgrid. Efter loppet går sensorn till `completed`.

När en ny tävlingshelg upptäcks rensar sensorn föregående startgrid, återställer förarraderna och börjar vänta på relevant kvalsession. Replay Mode ersätter eller rensar inte livesensorn Startgrid, så återuppspelning av en äldre session skriver inte över aktuell eller kommande helgs startgrid.

Om Home Assistant ansluter första gången efter att en sprint eller ett lopp har startat och liveflödet innehåller dubbla startpositioner kontrollerar sensorn sessionens tidtagningshistorik före start en gång. Den återgår till `confirmed` endast när historiken löser dubbletten. Om historiken är otillgänglig eller otillräcklig förblir sensorn `unavailable` tills liveflödet ger en entydig startgrid.

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `status` | sträng | Samma värde som sensortillståndet |
| `grid_context` | sträng | `sprint`, `race` eller `none`, beroende på vilken start startgriden gäller |
| `weekend_key` | sträng | Helgidentifierare som begränsar återställda data till aktuell tävlingshelg |
| `weekend_format` | sträng | `normal`, `sprint` eller `unknown` |
| `meeting_name` | sträng | Tävlingshelgens namn |
| `session_key` | sträng | Källsessionens identifierare när tillgänglig |
| `source_session_name` | sträng | Session som användes för att bygga aktuell startgrid, till exempel `Sprint Qualifying`, `Qualifying`, `Sprint` eller `Race` |
| `target_session_name` | sträng | Session som startgriden gäller, till exempel `Sprint` eller `Race` |
| `source` | sträng | `live_timing_qualifying`, `live_timing_archive`, `live_timing_gridpos` eller `null` |
| `source_updated_at` | sträng | ISO-8601-tidsstämpel för senaste källuppdatering |
| `cleared_at` | sträng | ISO-8601-tidsstämpel när startgriden rensades |
| `cleared_reason` | sträng | Orsak till att startgriden rensades, till exempel `new_weekend`, `sprint_completed`, `race_completed` eller `ambiguous_grid_position` |
| `grid_count` | tal | Antal förare i startgriden |
| `grid` | lista | Ordnade rader i startgriden |

### Poster i `grid` {/* #grid-entries */}

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| `grid_position` | tal | Startposition |
| `qualifying_position` | tal | Ursprunglig kvalposition |
| `racing_number` | sträng | Bilnummer |
| `tla` | sträng | Förarens TLA |
| `driver_name` | sträng | Förarnamn |
| `team_name` | sträng | Stallnamn |
| `team_color` | sträng | Stallfärg |
| `qualifying_time` | sträng | Bästa kvaltid som används för startraden |
| `qualifying_time_secs` | tal | Bästa kvaltid i sekunder |
| `qualifying_segment` | sträng | Q/SQ-segment, till exempel `Q3` eller `SQ3` |
| `qualifying_lap` | tal | Varvnummer för kvaltiden |
| `segment_times` | lista | Segmenttider som användes för att härleda raden |
| `grid_delta` | tal | Skillnad mellan startposition och kvalposition |
| `changed_from_qualifying` | booleskt värde | Sant när straff eller startgridsuppdateringar flyttade föraren |
| `source` | sträng | Källa för denna startrad |
| `grid_context` | sträng | `sprint` eller `race` |

:::info
Startgriden är preliminär när den byggs från kvaltider och bekräftad när slutliga startgridsdata blir tillgängliga. Attributet `grid` är markerat som oregistrerat för att undvika att stora datamängder från tävlingshelgen lagras i Home Assistants Recorder.
:::

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="starting-grid" />
