---
id: live-data
title: "Entiteter för livedata"
description: "Hitta entiteter för F1-sessioner, förare, bana och tävlingsledning med länkar till fullständiga referenser."
---

import {EntityCatalog} from '@site/src/components/Docs';

Slå upp enskilda livesensorer för mallar och automationer. För att visa tidtagningstabellen på din dashboard, [konfigurera Live Timing](/features/live-timing).

## Tillgänglighetsmodell {/* #availability-model */}

De flesta liveentiteter kräver **Enable live F1 API** i [konfigurationen](/getting-started/add-integration). När schemat bekräftar ett uppehåll mellan sessioner eller säsongens slut visar liveobservationer som banväder, flaggor och varvräknare `unknown`. Home Assistant räknar dessa entiteter som tillgängliga i Integration Health. Driver List behåller senast kända data för grafiken på din dashboard.

Under en livesession gör en förväntad källa som slutar svara att berörda observationer blir `unavailable`. Referenserna för enskilda entiteter beskriver åtkomstkrav och vilka sessioner som ger mätvärden. Använd `has_value(entity_id)` för automationer som behöver ett användbart värde. Följ faserna i Session Status för en åtgärd vid sessionsslut. En automation som bara bevakar `unavailable` utlöses inte längre vid ett bekräftat schemalagt uppehåll.

| Dataläge | Vad du kan förvänta dig |
| --- | --- |
| Offentlig livetidtagning | Sessionsstatus, banstatus, Safety Car, tävlingsledning, väder, förartider, däck, topp tre och bekräftad incidentdetektering |
| Valfri F1TV Auth | Ytterligare livedata beror på om din token godtas, kontots behörigheter och de dataströmmar som publiceras för sessionen |
| Replay Mode | Data från avslutade sessioner spelas upp genom samma entiteter när de finns i arkivet |

[F1TV-tillgänglighet](/features/f1tv-auth) jämför anonym åtkomst, gratiskonto och betalkonto. En giltig token garanterar inte tillgång till alla extra liveflöden. [Track Map](/features/track-map) är en dashboardfunktion, inte en vanlig Home Assistant-entitet. Det inofficiella API:et för livetidtagning kan ändras utan förvarning.

## Referens: uppräknade värden {/* #reference-enum-values */}

Se [banflaggor, sessionsfaser, däckblandningar och tidtagningslägen](/reference/values) i referensen för tillståndsvärden.

:::info[Entitets-ID:n och visningsnamn]
Länkarna använder standard-ID:n för entiteter. Visningsnamn kan översättas, och äldre eller omdöpta entiteter kan ha andra ID:n. Välj entiteten från din installation när du kopierar ett exempel.
:::

## Entitetsöversikt {/* #entities-summary */}

Sök efter namn, standard-ID eller attribut. Öppna ett resultat för fullständig information om tillstånd, fält, exempel och begränsningar.

<EntityCatalog scope="live">
<span id="session-status"></span>
<span id="current-session"></span>
<span id="session-time-elapsed"></span>
<span id="session-time-remaining"></span>
<span id="race-three-hour-limit"></span>
<span id="track-status"></span>
<span id="safety-car"></span>
<span id="on-track-incident"></span>
<span id="possible-on-track-incident"></span>
<span id="race-lap"></span>
<span id="track-weather"></span>
<span id="session-rain-risk"></span>
<span id="driver-list"></span>
<span id="pit-stops"></span>
<span id="team-radio"></span>
<span id="current-tyres"></span>
<span id="tyre-statistics"></span>
<span id="favorite-driver"></span>
<span id="driver-positions"></span>
<span id="starting-grid"></span>
<span id="grid-context-and-source"></span>
<span id="weekend-flow"></span>
<span id="top-three"></span>
<span id="race-control"></span>
<span id="track-limits"></span>
<span id="investigations"></span>
<span id="championship-prediction-drivers"></span>
<span id="championship-prediction-teams"></span>
<span id="formation-start"></span>
<span id="overtake-mode"></span>
<span id="straight-mode"></span>
</EntityCatalog>

## Bläddra bland alla referensämnen {/* #browse-all-reference-topics */}

Den [fullständiga referenskatalogen](/reference/overview) innehåller alla datakällor, händelsedata, enhetsutlösare och uppspelningskontroller.
