---
id: first-dashboard
title: "Je eerste dashboard"
description: "Voeg de F1 Sensor-kaart toe en controleer je configuratie tussen Formule 1-sessies."
---

import {Figure} from '@site/src/components/Docs';

Begin met de voorinstelling **Raceweekend**. Die toont de volgende Grand Prix, het circuit, de countdown, het schema van het weekend en het beschikbare weer, zodat je het dashboard kunt controleren voordat een live sessie begint.

## Voordat je begint {/* #before-you-start */}

[Installeer en configureer F1 Sensor](/getting-started/installation). De kaart wordt meegeleverd met de integratie en hoeft niet apart via Marketplace of HACS te worden gedownload.

## Voeg je eerste kaart toe {/* #add-your-first-card */}

1. Open een Home Assistant-dashboard dat je kunt bewerken.
2. Selecteer **Dashboard bewerken → Kaart toevoegen**.
3. Zoek naar **F1 Sensor** en selecteer de kaart.
4. De kiezer opent op **Bouw je eigen**. Kies **Raceweekend**.
5. Selecteer de bedoelde F1 Sensor-installatie als Home Assistant er meer dan één toont.
6. Controleer de preview, sla de kaart op en rond het bewerken van het dashboard af.

Je zou de volgende Grand Prix, het circuit, de countdown en de beschikbare tijden van het weekend moeten zien. Het weer verschijnt wanneer de ondersteunende gegevens beschikbaar zijn.

<Figure src="/img/getting-started/card-template-picker.png" alt="De sjabloonkiezer van F1 Sensor in Home Assistant met Race weekend en vijf andere startsjablonen." caption="Kies Race weekend in de sjabloonkiezer van Home Assistant." />

<details>
<summary>Bekijk een voorbeeld van de werkende preview</summary>

<Figure src="/img/getting-started/race-weekend-preview.png" alt="Deel van het voorbeeld van Race weekend met Actual data geselecteerd en de Grand Prix, het circuit en de aftelklok in beeld." caption="Actual data in een voorbeeld in Home Assistant op 3 november 2026. De datums en de aftelklok weerspiegelen de dag waarop de afbeelding is gemaakt." />

</details>

### YAML-alternatief {/* #yaml-alternative */}

Plak dit in een **Handmatige** kaart.

```yaml
type: custom:f1-sensor-card
```

Deze YAML begint met de Race weekend-modules. Open de visuele editor opnieuw om een andere preset te kiezen, modules toe te voegen of het uiterlijk aan te passen.

De modulaire kaart haalt zijn gegevens automatisch op. Je hoeft overeenkomende sensoren voor de volgende race, het weer of de timing niet in te schakelen alleen voor de modules; laat die entiteiten staan wanneer andere kaarten, sjablonen of automatiseringen ze gebruiken.

## Live timing toevoegen {/* #add-live-timing */}

[Schakel live timing](/features/live-timing) in en voeg een tweede kaart toe met **Volg de sessie**. Deze combineert Overzicht, Timing en Race Control. Gebruik **Preview data → Sample data** in de editor om het tussen sessies uit te proberen. Sla je wijzigingen op wanneer de indeling er goed uitziet.

[Controleer de accountvereisten](/features/f1tv-auth#availability-matrix) voordat je live auto's, pitdetails, telemetrie of radioclips toevoegt.

## Als de kaart niet verschijnt {/* #if-the-card-does-not-appear */}

Start Home Assistant opnieuw op na installeren of bijwerken en herlaad daarna de browser. Als je eerder de losse resource of een verouderd kaarttype gebruikte, volg dan [kaartinstallatie](/cards/installation) en [kaartmigratie](/cards/modular-migration). Als de kaart opent maar een module leeg is, gebruik dan [probleemoplossing](/help/overview).

## Maak het van jou {/* #make-it-yours */}

- [Ontdek de F1 Sensor-kaart](/cards/cards-overview)
- [Bouw een aangepaste module-indeling](/cards/modular)
- [Stem timing af op je tv](/features/live-delay)
- [Laat je verlichting reageren op baanvlaggen](/blueprints/track-status-light)
