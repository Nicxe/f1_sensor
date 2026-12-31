---
id: first-dashboard
title: Din första dashboard
description: Lägg till F1 Sensor-kortet och kontrollera din installation mellan Formel 1-sessionerna.
---

import {Figure} from '@site/src/components/Docs';

Börja med förvalet **Race weekend**. Det visar nästa Grand Prix, bana, nedräkning, helgschema och tillgängligt väder så att du kan kontrollera dashboarden innan en livesession börjar.

## Innan du börjar {/* #before-you-start */}

[Installera och konfigurera F1 Sensor](/getting-started/installation). Kortet följer med integrationen och kräver ingen separat nedladdning av ett dashboardkort från Marketplace eller HACS.

## Lägg till ditt första kort {/* #add-your-first-card */}

1. Öppna en Home Assistant-dashboard som du kan redigera.
2. Välj **Redigera dashboard → Lägg till kort**.
3. Sök efter **F1 Sensor** och välj kortet.
4. Väljaren öppnas på **Build your own**. Välj **Race weekend**.
5. Välj avsedd F1 Sensor-installation om Home Assistant visar fler än en.
6. Granska förhandsvisningen, spara kortet och avsluta redigeringen av dashboarden.

Du bör se nästa Grand Prix, bana, nedräkning och tillgängliga tider för helgen. Vädret visas när underliggande data finns tillgängliga.

<Figure src="/img/getting-started/card-template-picker.png" alt="F1 Sensors mallväljare i Home Assistant med Race weekend och fem andra startmallar" caption="Välj Race weekend i Home Assistants mallväljare." />

<details>
<summary>Se ett exempel på en fungerande förhandsvisning</summary>

<Figure src="/img/getting-started/race-weekend-preview.png" alt="Utsnitt av förhandsvisningen Race weekend inställd på Actual data, med Grand Prix, bana och nedräkning" caption="Verkliga data i en Home Assistant-förhandsvisning den 3 november 2026. Datum och nedräkning visar förhållandena när bilden togs." />

</details>

### YAML-alternativ {/* #yaml-alternative */}

Klistra in detta i ett **Manuellt** kort.

```yaml
type: custom:f1-sensor-card
```

Denna YAML börjar med modulerna i Race weekend. Öppna den visuella redigeraren igen för att välja ett annat förval, lägga till moduler eller ändra utseendet.

Det modulära kortet hämtar sina data automatiskt. Du behöver inte aktivera motsvarande sensorer för Next race, väder eller timing enbart för modulerna; behåll dessa entiteter när andra kort, mallar eller automationer använder dem.

## Lägg till livetiming {/* #add-live-timing */}

[Aktivera livetiming](/features/live-timing) och lägg till ett andra kort med **Follow the session**. Det kombinerar Overview, Timing och Race Control. Använd **Preview data → Sample data** i redigeraren för att prova mellan sessioner. Spara ändringarna när layouten ser rätt ut.

[Kontrollera kontokraven](/features/f1tv-auth#availability-matrix) innan du lägger till livebilar, depådetaljer, telemetri eller radioklipp.

## Om kortet inte visas {/* #if-the-card-does-not-appear */}

Starta om Home Assistant efter installation eller uppdatering och ladda sedan om webbläsaren. Om du tidigare använde den fristående resursen eller en utfasad korttyp följer du [kortinstallationen](/cards/installation) och [kortmigreringen](/cards/modular-migration). Om kortet öppnas men en modul är tom använder du [felsökningen](/help/overview).

## Anpassa dashboarden {/* #make-it-yours */}

- [Utforska F1 Sensor-kortet](/cards/cards-overview)
- [Bygg en egen modullayout](/cards/modular)
- [Synka timing med din TV](/features/live-delay)
- [Låt lamporna reagera på banflaggor](/blueprints/track-status-light)
