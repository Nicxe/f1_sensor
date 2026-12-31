---
id: favorite-driver
title: Följ din favoritförare
sidebar_label: Favoritförare
description: Välj en förare en gång och använd förarens position, timing och depåaktivitet i dashboards och automationer.
---

Välj en förare en gång för att följa position och timing. Du kan utlösa en automation när föraren tar en placering, kör in i depån eller bryter.

## Aktivera och välj {/* #enable-and-select */}

1. Öppna **Inställningar → Enheter och tjänster → F1 Sensor → Reconfigure**.
2. Aktivera **Enable live F1 API** och välj **Favorite driver (live)** under **Enabled sensors**.
3. Öppna enheten **Drivers** och hitta `select.f1_favorite_driver`.
4. Välj förarens förkortning med tre bokstäver när förarlistan är tillgänglig.

Funktionen måste väljas aktivt i både nya och befintliga installationer. Valet sparas för denna integrationspost och återställs efter omstart. Välj **No driver** för att rensa det.

## Lägg till på en dashboard {/* #add-it-to-a-dashboard */}

Använd `sensor.f1_favorite_driver` i ett vanligt entitetskort i Home Assistant. Tillståndet är den valda förarens position; attributen tillför timing, däck, depå- och teamdetaljer. Sensorn kan vara otillgänglig tills den valda föraren finns i timingdata.

```yaml
type: entities
entities:
  - select.f1_favorite_driver
  - sensor.f1_favorite_driver
```

Använd dina befintliga entitets-ID:n om Home Assistant har tilldelat andra.

## Favorite Driver eller Focus driver? {/* #favorite-driver-or-focus-driver */}

**Favorite Driver** sparas av integrationen och styr denna sensor och dess automationstriggers. Kortets **Focus driver** är ett val i webbläsarens dashboard som används av moduler som stöder det. Ändring av det ena ändrar inte automatiskt det andra. Använd [delat kortfokus](/cards/shared-options#choose-layout-and-shared-focus) för att samordna webbläsarval eller [förardetaljer i Timing](/cards/timing#compare-driver-details) för att granska förare utan att ändra fokus.

## Reagera på förarens session {/* #react-to-that-drivers-session */}

När du skapar en enhetsautomation på enheten **Drivers** väljer du en Favorite Driver-trigger för vunnen/förlorad position, in-/utkörning i depån eller bruten tävling. Börja med en trigger och en enkel avisering och lägg sedan till dina vanliga villkor för närvaro eller TV.

Triggers följer [Live Delay](/features/live-delay). Uppspelade ändringar kan utlösa åtgärder igen efter tillbakaspolning; behandla dem därför inte som en unik liveavisering.

## Om inga förardata visas {/* #if-no-driver-data-appears */}

Kontrollera att funktionen och livedata är aktiverade, att en förare är vald och att en live- eller replaysession innehåller föraren. Att välja ett namn skapar inte historisk timing som källan inte publicerade.

Se [entitetsreferensen](/entities/favorite-driver) och [enhetstriggers](/reference/device-triggers) för exakta fält och beteenden.
