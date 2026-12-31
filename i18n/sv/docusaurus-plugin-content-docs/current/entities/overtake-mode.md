---
id: overtake-mode
title: "Overtake Mode"
description: "Kontrollera om Overtake Mode är tillåtet på hela banan under en livesession eller replay."
keywords: ["binary_sensor.f1_overtake_mode"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Kontrollera om Overtake Mode är tillåtet på hela banan under en livesession eller replay.

Varje förares rätt att använda extra elektrisk effekt och faktiska användning är separata från tillåtelsen för hela banan.

<EntityMeta id="overtake-mode" />

<span id="state-and-attributes"></span>

## Tillstånd {/* #state */}

| Värde | När det visas |
| --- | --- |
| `on` | Race Control har aktiverat Overtake. |
| `off` | Race Control har stängt av Overtake, en fysisk Safety Car har skickats ut under ett race eller en sprint, eller en officiell deklaration om lågt grepp stänger av Overtake enligt reglerna för sessionen. |
| `unknown` | Ett schemalagt uppehåll är bekräftat eller ett fungerande livedataflöde har ännu inte bekräftat tillåtelsen. |
| `unavailable` | Det förväntade livedataflödet kan inte nås eller replay kan inte fastställa tillståndet. |

Efter en fysisk Safety Car väntar sensorn på ett nytt `OVERTAKE ENABLED`-meddelande. En grön flagga eller återgång till normalt grepp ger inte i sig tillåtelse. En Virtual Safety Car i sig lämnar det senast bekräftade Overtake-tillståndet oförändrat. För sessioner 2026 gäller begränsningen vid lågt grepp från och med Österrikes Grand Prix. [FIA:s sportreglemente, artikel B7.2.2](https://www.fia.com/system/files/documents/fia_2026_f1_regulations_-_section_b_sporting_-_iss_07_-_2026-06-25.pdf)

**Exempel**

Vid Kinas Grand Prix 2026 kom Safety Car ut på varv 10. Sensorn visar `off` tills Race Control aktiverar Overtake på varv 14.

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `straight_mode` | sträng eller null | Bekräftad tillåtelse för [Straight Mode](/entities/straight-mode) under samma session, när den är känd. |
| `restored` | booleskt värde | Finns och är true när sensorn använder ett värde som återställts för samma session. |

Efter en omstart väntar integrationen på sessionens identitet innan sparade livedata används. Vid byte av session rensas föregående värde.

Replay följer sessionens inspelade meddelanden och tillämpliga regler. En lucka i arkivet kan göra att en ändring inte rapporteras.

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="overtake-mode" />
