---
id: custom-card-by
title: Communitykort av Boredmthfkr
description: Anpassa en dashboard från communityn med button-card, egna typsnitt och en gemensam hjälpentitet för bilder.
---

import Link from '@docusaurus/Link';

Bygg en dashboard för mästerskapsställningen med **custom:button-card**, en gemensam bildhjälpentitet och ett eget typsnitt. Det här bidraget kommer från **Boredmthfkr**; den fullständiga YAML-koden nedan bevarar upphovspersonens design.

Använd den [ursprungliga diskussionen i Home Assistant-forumet](https://community.home-assistant.io/t/formula-1-racing-sensor/880842) för frågor om denna konfiguration. Tack till Boredmthfkr för bidraget.

:::info[Exempel från communityn]
Det här är ett dashboardexempel från tredje part. Kontrollera entitets-ID:n, aktuella bildadresser och kompatibiliteten med button-card i din egen installation. För det medföljande kortet med underhållen konfigurationsvägledning börjar du med [F1 Sensor-kortet](/cards/cards-overview).
:::

## Ladda ned fullständiga filer {/* #download-complete-files */}

Filerna innehåller exakt de kodavsnitt som visas nedan, med Boredmthfkrs ursprungliga kortdesign bevarad. Varje fil hör hemma på en egen plats; de är inte en gemensam Home Assistant-konfiguration.

| Fil | Var den ska användas |
| --- | --- |
| <Link href="pathname:///downloads/community/boredmthfkr/templates.yaml" target="_self" download="templates.yaml">Ladda ned hjälpentitetens YAML</Link> | Slå ihop hjälpentiteten med `/config/templates.yaml` och inkludera den sedan under `template:` enligt beskrivningen nedan. Behåll befintliga mallar. |
| <Link href="pathname:///downloads/community/boredmthfkr/drivers-standings-card.yaml" target="_self" download="drivers-standings-card.yaml">Ladda ned YAML för förarmästerskapskortet</Link> | Klistra in i ett **Manuellt** dashboardkort. Detta är en kortkonfiguration, inte `configuration.yaml`. |
| <Link href="pathname:///downloads/community/boredmthfkr/constructors-standings-card.yaml" target="_self" download="constructors-standings-card.yaml">Ladda ned YAML för konstruktörsmästerskapskortet</Link> | Klistra in i ett separat **Manuellt** dashboardkort. |
| <Link href="pathname:///downloads/community/boredmthfkr/myfont.css" target="_self" download="myfont.css">Ladda ned typsnittets stilmall</Link> | Spara som `/config/www/fonts/myfont.css` och registrera stilmallen enligt beskrivningen nedan. Tillhandahåll en egen licensierad typsnittsfil. |

Följ förutsättningarna och installationsstegen nedan innan du använder filerna. Nedladdningen aktiverar inte de nödvändiga sensorerna och installerar inte button-card, bilder eller typsnitt.

## Förutsättningar {/* #prerequisites */}

- Välj ett webbtypsnitt som du har rätt att använda
- Skapa en mallbaserad hjälpentitet för den information som saknas, till exempel teamlogotyper och bilbilder
- Custom:button-card installerat ( [https://github.com/custom-cards/button-card](https://github.com/custom-cards/button-card) )

## Steg {/* #steps */}

### Installera ett F1-typsnitt {/* #install-f1-font-to-use */}

Välj ett licensierat `.woff2`-typsnitt och lägg det i `/config/www/fonts/`. I exemplet heter det `f1regular.woff2`; ändra filnamn och familjenamn så att de stämmer med ditt typsnitt. Typsnittet är valfritt: du kan också använda ett systemtypsnitt i kortets stilar.

Skapa `myfont.css` i samma mapp med följande innehåll:

```css
@font-face {
    font-family: 'f1regular';
    src: url('/local/fonts/f1regular.woff2') format('woff2');
    }
```

Öppna **Inställningar > Dashboards > Resurser** via menyn med tre punkter. Lägg till en resurs av typen **Stilmall** med adressen `/local/fonts/myfont.css`.

![Typsnitt bland resurser](/img/dashboard_resources_fonts.png)

Ladda om webbläsaren när resursen har lagts till. Om det gamla typsnittet finns kvar rensar du webbläsarens cache för Home Assistant och laddar om igen.

### Skapa en mallbaserad hjälpentitet för informationen som saknas {/* #create-a-template-helper-for-the-missing-info */}

Den gemensamma hjälpentiteten `sensor.f1_assets` innehåller adresserna till teamlogotyper och bilbilder som används i den här communitydesignen. Samla säsongens bildresurser på ett ställe och kontrollera länkarna innan du använder korten.

<details>
<summary>Upphovspersonens ursprungliga anteckningar om bildresurser</summary>

Den här hjälpentiteten används av korten för att hämta bilbilder och teamlogotyper som inte tillhandahålls av integrationen. Min senaste version av korten hämtar dessa data härifrån. Varför? Jag vill ha enhetlighet och bara ett ställe att ändra på inför en säsong. Länkarna till bilder och logotyper kommer från den officiella F1-webbplatsen ( [https://www.formula1.com/](https://www.formula1.com/) ). Jag letade upp teamen och kopierade länkarna till logotyperna och bilarna. Jag märkte att färgerna i vissa logotyper krockar med teamets färg, så att de inte visas bra och en svartvit logotyp passar bättre. Jag såg också att vissa logotyper hade ”white” i namnet, vilket innebär att du kan ”manipulera” logotypen genom att lägga till ”white” före filändelsen .wepb och få den i svartvitt. Det kan finnas fler färger, men jag behöver dem inte och har därför inte letat vidare. Medan jag skriver detta ser jag också att bilbilderna har ”right” i namnet. Jag provade att ersätta ”right” med ”left” och fick då bilden av bilens andra sida. Visst är det smidigt? Använd detta som du vill.

</details>

#### Exempel: {/* #examples */}

Ferraribil sedd från höger: [https://media.formula1.com/image/upload/c_lfill,w_3392/q_auto/v1740000000/common/f1/2025/ferrari/2025ferraricarright.webp](https://media.formula1.com/image/upload/c_lfill,w_3392/q_auto/v1740000000/common/f1/2025/ferrari/2025ferraricarright.webp)
Ferraribil sedd från vänster:
[https://media.formula1.com/image/upload/c_lfill,w_3392/q_auto/v1740000000/common/f1/2025/ferrari/2025ferraricarleft.webp](https://media.formula1.com/image/upload/c_lfill,w_3392/q_auto/v1740000000/common/f1/2025/ferrari/2025ferraricarleft.webp)
Ursprunglig Ferrari-logotyp: [https://media.formula1.com/image/upload/c_fit,h_64/q_auto/v1740000000/common/f1/2025/ferrari/2025ferrarilogo.webp](https://media.formula1.com/image/upload/c_fit,h_64/q_auto/v1740000000/common/f1/2025/ferrari/2025ferrarilogo.webp)
Svartvit Ferrari-logotyp:
[https://media.formula1.com/image/upload/c_fit,h_64/q_auto/v1740000000/common/f1/2025/ferrari/2025ferrarilogowhite.webp](https://media.formula1.com/image/upload/c_fit,h_64/q_auto/v1740000000/common/f1/2025/ferrari/2025ferrarilogowhite.webp)

Jag definierar mallsensorerna i en separat fil, inte i **configuration.yaml**.
I min **configuration.yaml** har jag lagt till följande rad:

```yaml
template: !include templates.yaml
```

Jag har en fil som heter **templates.yaml** i mappen **config** i HA.
Där lade jag till följande rader:

```yaml
### F1 assets ###

sensor:
  - default_entity_id: sensor.f1_assets
    name: F1 Assets
    unique_id: f1_asset_lookup_table
    state: "ready"
    attributes:
      team_logos: >
        {
          "McLaren": "https://media.formula1.com/image/upload/c_fit,h_64/q_auto/v1740000000/common/f1/2026/mclaren/2026mclarenlogo.webp",
          "Mercedes": "https://media.formula1.com/image/upload/c_fit,h_64/q_auto/v1740000000/common/f1/2026/mercedes/2026mercedeslogowhite.webp",
          "Red Bull": "https://media.formula1.com/image/upload/c_fit,h_64/q_auto/v1740000000/common/f1/2026/redbullracing/2026redbullracinglogo.webp",
          "Ferrari": "https://media.formula1.com/image/upload/c_fit,h_64/q_auto/v1740000000/common/f1/2026/ferrari/2026ferrarilogo.webp",
          "Williams": "https://media.formula1.com/image/upload/c_fit,h_64/q_auto/v1740000000/common/f1/2026/williams/2026williamslogo.webp",
          "RB F1 Team": "https://media.formula1.com/image/upload/c_fit,h_64/q_auto/v1740000000/common/f1/2026/racingbulls/2026racingbullslogowhite.webp",
          "Aston Martin": "https://media.formula1.com/image/upload/c_fit,h_64/q_auto/v1740000000/common/f1/2026/astonmartin/2026astonmartinlogowhite.webp",
          "Haas F1 Team": "https://media.formula1.com/image/upload/c_fit,h_64/q_auto/v1740000000/common/f1/2026/haas/2026haaslogo.webp",
          "Audi": "https://media.formula1.com/image/upload/c_fit,h_64/q_auto/v1740000000/common/f1/2026/audi/2026audilogo.webp",
          "Alpine F1 Team": "https://media.formula1.com/image/upload/c_fit,h_64/q_auto/v1740000000/common/f1/2026/alpine/2026alpinelogo.webp",
          "Cadillac F1 Team": "https://media.formula1.com/image/upload/c_fit,h_64/q_auto/v1740000000/common/f1/2026/cadillac/2026cadillaclogo.webp"
        }
      car_images: >
        {
          "McLaren": "https://media.formula1.com/image/upload/c_lfill,w_3392/q_auto/v1740000000/common/f1/2026/mclaren/2026mclarencarright.webp",
          "Mercedes": "https://media.formula1.com/image/upload/c_lfill,w_3392/q_auto/v1740000000/common/f1/2026/mercedes/2026mercedescarright.webp",
          "Red Bull": "https://media.formula1.com/image/upload/c_lfill,w_3392/q_auto/v1740000000/common/f1/2026/redbullracing/2026redbullracingcarright.webp",
          "Ferrari": "https://media.formula1.com/image/upload/c_lfill,w_3392/q_auto/v1740000000/common/f1/2026/ferrari/2026ferraricarright.webp",
          "Williams": "https://media.formula1.com/image/upload/c_lfill,w_3392/q_auto/v1740000000/common/f1/2026/williams/2026williamscarright.webp",
          "RB F1 Team": "https://media.formula1.com/image/upload/c_lfill,w_3392/q_auto/v1740000000/common/f1/2026/racingbulls/2026racingbullscarright.webp",
          "Aston Martin": "https://media.formula1.com/image/upload/c_lfill,w_3392/q_auto/v1740000000/common/f1/2026/astonmartin/2026astonmartincarright.webp",
          "Haas F1 Team": "https://media.formula1.com/image/upload/c_lfill,w_3392/q_auto/v1740000000/common/f1/2026/haas/2026haascarright.webp",
          "Audi": "https://media.formula1.com/image/upload/c_lfill,w_3392/q_auto/v1740000000/common/f1/2026/audi/2026audicarright.webp",
          "Alpine F1 Team": "https://media.formula1.com/image/upload/c_lfill,w_3392/q_auto/v1740000000/common/f1/2026/alpine/2026alpinecarright.webp",
          "Cadillac F1 Team": "https://media.formula1.com/image/upload/c_lfill,w_3392/q_auto/v1740000000/common/f1/2026/cadillac/2026cadillaccarright.webp"
        }
```
:::tip[Ladda hjälpentiteten]
När mallkonfigurationen har slagits ihop kontrollerar du konfigurationen och laddar om mallentiteterna. Kontrollera att `sensor.f1_assets` finns innan du lägger till korten. Om din installation kräver en omstart för den nya inkluderingen startar du om Home Assistant efter konfigurationskontrollen.
:::

---
## Korten {/* #the-cards */}

Exemplen använder sensorentiteter. Behåll Driver standings, Constructor standings och Driver List valda, tillsammans med bildhjälpentiteten som du skapade. Det medföljande kortets automatiska data ger inte attribut till mallar för button-card från tredje part.

Du kan anpassa korten som du vill. Jag landade i den här versionen som jag gillar och som också anpassar sig till mobil och surfplatta. Om en teamfärg saknas i sensorerna används grått. För förare används ikonen mdi:racing-helmet om porträttlänken saknas i sensor.f1_driver_list.
Du kan också anpassa typsnittet. Ersätt alla förekomster av **f1regular** med namnet som du använde i typsnittets CSS-fil under **font-family**.
Här är koden.

### Kort för förarmästerskapet {/* #drivers-standings-card */}

![Förarmästerskapet](/img/Drivers_standings_card.png)

<details>
<summary>Visa YAML för förarmästerskapskortet</summary>

```yaml
type: custom:button-card
entity: sensor.f1_driver_standings
show_name: false
show_state: false
show_icon: false
layout: custom
styles:
  grid:
    - grid-template-areas: |
        "header"
        "results"
    - row-gap: 12px
  card:
    - padding: 12px
    - border-radius: 8px
    - background: linear-gradient(135deg, rgba(30, 30, 30, 0.8), rgba(10, 10, 10, 0.8))
    - color: white
    - box-shadow: 0px 4px 10px rgba(0,0,0,0.3)
  custom_fields:
    header:
      - font-size: 20px
      - font-weight: 600
      - text-align: center
      - padding-bottom: 6px
      - border-bottom: 1px solid rgba(255,255,255,0.2)
      - cursor: default
      - font-family: f1regular
    results:
      - font-size: 14px
      - line-height: 1.6
      - display: flex
      - flex-direction: column
      - gap: 6px
      - font-family: f1regular
      - overflow-y: auto
      - max-height: 600px
custom_fields:
  header: |
    [[[
      return `
        <div style="width: 100%; text-align: center;">
          <div style="display: inline-flex; align-items: center; gap: 8px;">
            <span style="font-weight: 600; font-family: 'f1regular';">🏁 DRIVERS STANDINGS</span>
          </div>
        </div>
      `;
    ]]]
  results: |
    [[[
      const results = entity.attributes?.driver_standings || [];
      const displayResults = results.slice(0, 25);

      // Build team color map from driver list
      const getTeamColors = () => {
        const driverList = states['sensor.f1_driver_list']?.attributes?.drivers || [];
        const colorMap = {};
        driverList.forEach(d => {
          if (d.team && d.team_color) {
            colorMap[d.team] = d.team_color;
          }
        });
        return colorMap;
      };

      const getDriverData = () => {
        const driverList = states['sensor.f1_driver_list']?.attributes?.drivers || [];
        const dataMap = {};
        driverList.forEach(d => {
          if (d.tla) {
            dataMap[d.tla] = {
              color: d.team_color,
              headshot: d.headshot_small,
              racing_number: d.racing_number,
              team: d.team
            };
          }
        });
        return dataMap;
      };

      // Get team logos from sensor.f1_assets
      const getTeamLogos = () => {
        console.log('=== F1 ASSETS DEBUG ===');

        // List all f1-related sensors to help debug
        const allF1Sensors = Object.keys(states).filter(e => e.includes('f1'));
        console.log('All F1 sensors found:', allF1Sensors.join(', '));

        const assetsEntity = states['sensor.f1_assets'];
        console.log('Entity exists:', !!assetsEntity);

        if (assetsEntity && assetsEntity.attributes && assetsEntity.attributes.team_logos) {
          const rawData = assetsEntity.attributes.team_logos;
          const dataType = typeof rawData;

          console.log('Data type:', dataType);
          console.log('Raw data:', JSON.stringify(rawData).substring(0, 200) + '...');

          try {
            // Check if it's already an object
            if (dataType === 'object') {
              console.log('✓ team_logos is already an object - using directly');
              console.log('Teams found:', Object.keys(rawData).join(', '));
              return rawData;
            }
            // Otherwise parse as JSON
            const parsed = JSON.parse(rawData);
            console.log('✓ Parsed successfully');
            console.log('Teams found:', Object.keys(parsed).join(', '));
            return parsed;
          } catch (e) {
            console.error('✗ Error parsing team_logos:', e.message);
            return {};
          }
        }
        console.log('✗ sensor.f1_assets not found or missing team_logos');
        return {};
      };

      const teamColors = getTeamColors();
      const teamLogos = getTeamLogos();
      const driverData = getDriverData();
      const FALLBACK_COLOR = '#888';
      const FALLBACK_ICON = 'mdi:racing-helmet';

      const FONT_STYLE = "font-family: 'f1regular';";

      // Detect mobile screen
      const isMobile = window.innerWidth <= 768;

      // Responsive sizing
      const IMG_SIZE = isMobile ? '35px' : '45px';
      const ICON_SIZE = isMobile ? '35px' : '45px';
      const POS_FONT = isMobile ? '24px' : '30px';
      const NAME_FONT = isMobile ? '11px' : '13px';
      const TEAM_FONT = isMobile ? '9px' : '10px';
      const PTS_FONT = isMobile ? '14px' : '18px';
      const PTS_LABEL_FONT = isMobile ? '8px' : '10px';
      const GAP = isMobile ? '4px' : '8px';
      const PADDING = isMobile ? '1px 4px' : '1px 6px';
      const POS_WIDTH = isMobile ? '30px' : '40px';
      const BADGE_FONT = isMobile ? '12px' : '15px';

      return displayResults.map((r, idx) => {
        const pos = r.position !== undefined ? r.position : (r.positionText || '-');

        const code = r.Driver?.code;
        const name = `${r.Driver?.givenName || ''} ${r.Driver?.familyName || ''}`.trim();
        const team = r.Constructors?.[0]?.name || '';
        const points = r.points || '0';

        const driverSpecificData = driverData[code] || {};
        const color = driverSpecificData.color || teamColors[team] || FALLBACK_COLOR;
        const teamLogoUrl = teamLogos[team] || '';
        const headshotUrl = driverSpecificData.headshot;
        const racingNumber = driverSpecificData.racing_number || '';

        const bgColor = color.length === 7 ? color + '1A' : color;
        const posTextColor = color === FALLBACK_COLOR ? 'white' : color;

        let headshotTag;
        if (headshotUrl) {
          headshotTag = `
            <div style="position: relative; width: ${IMG_SIZE}; height: ${IMG_SIZE};">
              <img src="${headshotUrl}" style="width: 100%; height: 100%; border-radius: 50%; object-fit: cover;">
              ${racingNumber ? `
                <div style="
                  position: absolute;
                  bottom: -2px;
                  right: -2px;
                  color: ${color};
                  font-size: ${BADGE_FONT};
                  font-weight: 900;
                  text-shadow:
                    -1px -1px 0 #000,
                    1px -1px 0 #000,
                    -1px 1px 0 #000,
                    1px 1px 0 #000,
                    0 0 3px rgba(0,0,0,0.8);
                ">${racingNumber}</div>
              ` : ''}
            </div>
          `;
        } else {
          headshotTag = `
            <div style="
              display: flex;
              align-items: center;
              justify-content: center;
              width: ${IMG_SIZE};
              height: ${IMG_SIZE};
              border-radius: 50%;
              background: rgba(255, 255, 255, 0);
              line-height: 1;
            ">
              <ha-icon icon="${FALLBACK_ICON}" style="--mdc-icon-size: ${ICON_SIZE}; color: ${posTextColor};"></ha-icon>
            </div>
          `;
        }

        const logoTag = teamLogoUrl
            ? `<img src="${teamLogoUrl}" style="width: ${IMG_SIZE}; height: auto; max-height: ${ICON_SIZE};">`
            : '';

        return `
          <div style="
            display: grid;
            grid-template-columns: ${POS_WIDTH} 1fr auto;
            column-gap: 2px;
            align-items: center;
            background: ${bgColor};
            padding: ${PADDING};
            border-radius: 6px;
            ${FONT_STYLE}
          ">

            <div style="
              font-size: ${POS_FONT};
              font-weight: 900;
              color: ${posTextColor};
              text-align: center;
              ${FONT_STYLE}
            ">
              ${pos}
            </div>

            <div style="display: flex; align-items: center; gap: ${GAP};">

              <div style="
                display: flex;
                align-items: center;
                height: 30px;
                gap: 2px;
                padding-right: 2px;
              ">
                ${headshotTag}
                ${logoTag}
              </div>

              <div style="display: flex; flex-direction: column; line-height: 1.2;">
                <div style="color: var(--primary-text-color); font-weight: 600; font-size: ${NAME_FONT};">${code} - ${name}</div>
                <div style="font-size: ${TEAM_FONT}; color: rgba(255, 255, 255, 0.8);">${team}</div>
              </div>

            </div>

            <div style="
              font-size: ${PTS_FONT};
              font-weight: 900;
              color: var(--primary-text-color);
              text-align: right;
              ${FONT_STYLE}
            ">
              ${points} <span style="font-size: ${PTS_LABEL_FONT}; font-weight: 600;">PTS</span>
            </div>

          </div>
        `;
      }).join('');
    ]]]
```

</details>

### Kort för konstruktörsmästerskapet {/* #constructors-standings-card */}

![Konstruktörsmästerskapet](/img/constructors_standings_card.png)

<details>
<summary>Visa kortets YAML</summary>

```yaml
type: custom:button-card
entity: sensor.f1_constructor_standings
show_name: false
show_state: false
show_icon: false
layout: custom
styles:
  grid:
    - grid-template-areas: |
        "header"
        "results"
    - row-gap: 12px
  card:
    - padding: 12px
    - border-radius: 8px
    - background: linear-gradient(135deg, rgba(30, 30, 30, 0.8), rgba(10, 10, 10, 0.8))
    - color: white
    - box-shadow: 0px 4px 10px rgba(0,0,0,0.3)
  custom_fields:
    header:
      - font-size: 20px
      - font-weight: 600
      - text-align: center
      - padding-bottom: 6px
      - border-bottom: 1px solid rgba(255,255,255,0.2)
      - cursor: default
      - font-family: f1regular
    results:
      - font-size: 14px
      - line-height: 1.6
      - display: flex
      - flex-direction: column
      - gap: 6px
      - font-family: f1regular
      - overflow-y: auto
      - max-height: 600px
custom_fields:
  header: |
    [[[
      return `
        <div style="width: 100%; text-align: center;">
          <div style="display: inline-flex; align-items: center; gap: 8px;">
            <span style="font-weight: 600; font-family: 'f1regular';">🔧 CONSTRUCTORS STANDINGS</span>
          </div>
        </div>
      `;
    ]]]
  results: |
    [[[
      const results = entity.attributes?.constructor_standings || [];
      const displayResults = results.slice(0, 25);

      const FALLBACK_COLOR = '#888';
      const FONT_STYLE = "font-family: 'f1regular';";

      // Build team color map from driver list
      const getTeamColors = () => {
        const driverList = states['sensor.f1_driver_list']?.attributes?.drivers || [];
        const colorMap = {};
        driverList.forEach(d => {
          if (d.team && d.team_color) {
            colorMap[d.team] = d.team_color;
          }
        });
        console.log('Team colors loaded:', Object.keys(colorMap).length);
        console.log('Available teams:', Object.keys(colorMap).join(', '));
        return colorMap;
      };

      // Map API team names to driver list team names
      const normalizeTeamName = (apiTeamName) => {
        const mappings = {
          "Red Bull": "Red Bull Racing",
          "Sauber": "Kick Sauber",
          "RB F1 Team": "Racing Bulls",
          "Alpine F1 Team": "Alpine"
        };
        return mappings[apiTeamName] || apiTeamName;
      };

      // Get assets from sensor.f1_assets
      const getAssets = () => {
        console.log('=== F1 CONSTRUCTOR ASSETS DEBUG ===');

        const assetsEntity = states['sensor.f1_assets'];
        console.log('Entity exists:', !!assetsEntity);

        if (!assetsEntity || !assetsEntity.attributes) {
          console.log('✗ sensor.f1_assets not found');
          return { teamLogos: {}, carImages: {} };
        }

        const result = { teamLogos: {}, carImages: {} };

        // Get team logos
        if (assetsEntity.attributes.team_logos) {
          const rawLogos = assetsEntity.attributes.team_logos;
          try {
            result.teamLogos = typeof rawLogos === 'object' ? rawLogos : JSON.parse(rawLogos);
            console.log('✓ Team logos loaded:', Object.keys(result.teamLogos).length);
          } catch (e) {
            console.error('✗ Error parsing team_logos:', e.message);
          }
        }

        // Get car images
        if (assetsEntity.attributes.car_images) {
          const rawCars = assetsEntity.attributes.car_images;
          try {
            result.carImages = typeof rawCars === 'object' ? rawCars : JSON.parse(rawCars);
            console.log('✓ Car images loaded:', Object.keys(result.carImages).length);
          } catch (e) {
            console.error('✗ Error parsing car_images:', e.message);
          }
        }

        console.log('======================================');
        return result;
      };

      const { teamLogos, carImages } = getAssets();
      const teamColors = getTeamColors();

      // Detect mobile screen
      const isMobile = window.innerWidth <= 768;

      // Responsive sizing
      const LOGO_SIZE = isMobile ? '35px' : '45px';
      const CAR_IMG_WIDTH = isMobile ? '80px' : '130px';
      const POS_FONT = isMobile ? '24px' : '30px';
      const NAME_FONT = isMobile ? '11px' : '13px';
      const WINS_FONT = isMobile ? '9px' : '10px';
      const PTS_FONT = isMobile ? '16px' : '20px';
      const PTS_LABEL_FONT = isMobile ? '8px' : '10px';
      const GAP = isMobile ? '4px' : '8px';
      const PADDING = isMobile ? '1px 4px' : '1px 6px';
      const POS_WIDTH = isMobile ? '30px' : '40px';

      return displayResults.map((r) => {
        const pos = r.position !== undefined ? r.position : (r.positionText || '-');

        const apiTeamName = r.Constructor?.name || 'Unknown';
        const normalizedName = normalizeTeamName(apiTeamName);
        const points = r.points || '0';

        // Use normalized name for colors, API name for assets
        const color = teamColors[normalizedName] || FALLBACK_COLOR;
        const carImageUrl = carImages[apiTeamName] || '';
        const teamLogoUrl = teamLogos[apiTeamName] || '';

        const bgColor = color.length === 7 ? color + '1A' : color;
        const posTextColor = color === FALLBACK_COLOR ? 'white' : color;

        const carImageTag = carImageUrl
            ? `<img src="${carImageUrl}" style="width: ${CAR_IMG_WIDTH}; height: auto; max-height: ${LOGO_SIZE}; object-fit: cover;">`
            : '';

        const logoTag = teamLogoUrl
            ? `<img src="${teamLogoUrl}" style="width: ${LOGO_SIZE}; height: auto; max-height: ${LOGO_SIZE};">`
            : '';

        return `
          <div style="
            display: grid;
            grid-template-columns: ${POS_WIDTH} 1fr auto;
            column-gap: 2px;
            align-items: center;
            background: ${bgColor};
            padding: ${PADDING};
            border-radius: 6px;
            ${FONT_STYLE}
          ">

            <div style="
              font-size: ${POS_FONT};
              font-weight: 900;
              color: ${posTextColor};
              text-align: center;
              ${FONT_STYLE}
            ">
              ${pos}
            </div>

            <div style="display: flex; align-items: center; gap: ${GAP};">

              <div style="
                display: flex;
                align-items: center;
                height: 30px;
                gap: 2px;
                padding-right: 2px;
              ">
                ${logoTag}
              </div>

              <div style="
                display: flex;
                flex-direction: column;
                line-height: 1.2;
                align-items: center;
                flex-grow: 1;
              ">
                <div style="color: var(--primary-text-color); font-weight: 600; font-size: ${NAME_FONT};">${apiTeamName}</div>
                <div style="font-size: ${WINS_FONT}; color: rgba(255, 255, 255, 0.8);">Wins: ${r.wins}</div>
              </div>

            </div>

            <div style="
              display: flex;
              align-items: center;
              justify-content: flex-end;
              gap: ${GAP};
              font-size: ${PTS_FONT};
              font-weight: 900;
              color: var(--primary-text-color);
              ${FONT_STYLE}
            ">

              ${carImageTag}

              <div>
                ${points} <span style="font-size: ${PTS_LABEL_FONT}; font-weight: 600;">PTS</span>
              </div>
            </div>

          </div>
        `;
      }).join('');
    ]]]
```

</details>

Mycket nöje!
