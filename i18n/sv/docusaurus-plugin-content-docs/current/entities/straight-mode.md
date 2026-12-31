---
id: straight-mode
title: "Straight Mode"
description: "Kontrollera om aktiv aerodynamik är tillåten i de angivna Straight Mode-zonerna."
keywords: ["sensor.f1_straight_mode"]
---

import {EntityMeta, RelatedReferences} from '@site/src/components/Docs';

Kontrollera om aktiv aerodynamik är tillåten i de angivna Straight Mode-zonerna.

Förarna väljer själva när vingarna aktiveras. Den här sensorn rapporterar bara om det är tillåtet.

<EntityMeta id="straight-mode" />

<span id="state-and-attributes"></span>

## Tillstånd {/* #state */}

| Värde | När det visas |
| --- | --- |
| `normal_grip` | Straight Mode för normalt grepp är tillåtet i de angivna zonerna. |
| `low_grip` | Endast partiell aktivering är tillåten i de angivna zonerna för lågt grepp. |
| `disabled` | Straight Mode är uttryckligen avstängt eller integrationen har bekräftat att tävlingen saknar aktiveringszoner. |
| `unknown` | Ett schemalagt uppehåll är bekräftat eller ett fungerande livedataflöde har ännu inte bekräftat tillåtelsen. |
| `unavailable` | Det förväntade livedataflödet kan inte nås eller replay kan inte fastställa tillåtelsen. |

Ett uttryckligt Straight Mode-meddelande sätter tillståndet direkt, även i replay från försäsongen. Annars använder sensorn verifierade zoner för tävlingen tillsammans med Race Controls deklarerade grepp. Zontäckningen gäller den specifika tävlingen och säsongen. Utan en bekräftad greppdeklaration eller lämplig karta räcker en torr bana i sig inte för att bekräfta tillåtelsen. Själva greppdeklarationen finns i attributet `track_grip` för [Sessionsstatus](/entities/session-status).

**Exempel**

Vid Monacos Grand Prix 2026 visar sensorn `disabled` eftersom tävlingen inte hade några Straight Mode-zoner. Overtake Mode kunde ändå vara aktiverat. [Formula 1:s förklaring om Monaco](https://www.formula1.com/en/latest/article/explained-why-active-aero-will-not-be-used-at-the-monaco-grand-prix.4nLtpjM9ZTUbPBQLmeAbj4)

## Attribut {/* #attributes */}

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| `overtake_enabled` | booleskt värde eller null | [Overtake Mode](/entities/overtake-mode) tillåtelse för samma session, när den är känd. |
| `restored` | booleskt värde | Finns och är true när sensorn använder ett värde som återställts för samma session. |

## Relaterade referenser {/* #related-references */}

<span id="next-steps"></span>

<RelatedReferences id="straight-mode" />
