---
id: custom-card-by
title: "Community-kaarten van Boredmthfkr"
description: "Pas een community-dashboard aan met button-card, aangepaste lettertypen en een gedeelde asset-helper."
---

import Link from '@docusaurus/Link';


Bouw een standen-dashboard met **custom:button-card**, een gedeelde afbeeldingshelper en je eigen lettertype. Dit ingezonden recept is van **Boredmthfkr**; de volledige YAML hieronder behoudt het ontwerp van de auteur.

Voor vragen over deze opzet, gebruik de [oorspronkelijke Home Assistant-forumbespreking](https://community.home-assistant.io/t/formula-1-racing-sensor/880842). Dank aan Boredmthfkr voor het delen ervan.

:::info[Community-recept]
Dit is een voorbeeld van een dashboard van derden. Controleer entity-ID's, huidige afbeeldings-URL's en button-card-compatibiliteit in je eigen opzet. Voor de meegeleverde kaart met onderhouden configuratiebegeleiding, begin met de [F1 Sensor-kaart](/cards/cards-overview).
:::

## Volledige bestanden downloaden {/* #download-complete-files */}

Deze bestanden bevatten de exacte fragmenten die hieronder worden getoond, met het oorspronkelijke kaartontwerp van Boredmthfkr behouden. Elk bestand hoort op een andere plek; het zijn niet samen één Home Assistant-configuratie.

| Bestand | Waar je het gebruikt |
| --- | --- |
| <Link href="pathname:///downloads/community/boredmthfkr/templates.yaml" target="_self" download="templates.yaml">Templatesjabloon-helper YAML downloaden</Link> | Voeg de helper samen in `/config/templates.yaml` en neem hem daarna op onder `template:` zoals hieronder uitgelegd. Behoud eventuele bestaande sjablonen. |
| <Link href="pathname:///downloads/community/boredmthfkr/drivers-standings-card.yaml" target="_self" download="drivers-standings-card.yaml">Drivers Standings-kaart YAML downloaden</Link> | Plak in een **Handmatig** dashboardkaart. Dit is een kaartconfiguratie, geen `configuration.yaml`. |
| <Link href="pathname:///downloads/community/boredmthfkr/constructors-standings-card.yaml" target="_self" download="constructors-standings-card.yaml">Constructors Standings-kaart YAML downloaden</Link> | Plak in een aparte **Handmatig** dashboardkaart. |
| <Link href="pathname:///downloads/community/boredmthfkr/myfont.css" target="_self" download="myfont.css">Lettertype-stylesheet downloaden</Link> | Opslaan als `/config/www/fonts/myfont.css` en registreer de stylesheet zoals hieronder beschreven. Lever je eigen gelicentieerde lettertypebestand aan. |

Volg de vereisten en stappen hieronder voordat je de bestanden gebruikt. De download schakelt de vereiste sensoren niet in en installeert button-card, afbeeldingen of lettertypen niet.

## Vereisten {/* #prerequisites */}

- Kies een weblettertype waarvoor je toestemming hebt om het te gebruiken
- Maak een template-helper voor de ‘ontbrekende’ info, zoals teamlogo's en foto's van auto's
- Custom:button-card geïnstalleerd ( [https://github.com/custom-cards/button-card](https://github.com/custom-cards/button-card) )

## Stappen {/* #steps */}

### Installeer F1-lettertype om te gebruiken {/* #install-f1-font-to-use */}

Kies een gelicentieerd `.woff2`-lettertype en plaats het in `/config/www/fonts/`. Het voorbeeld noemt het `f1regular.woff2`; wijzig de bestandsnaam en familienaam zodat ze bij je lettertype passen. Het lettertype is optioneel: je kunt in de kaartstijlen ook een systeemslettertype gebruiken.

Maak in dezelfde map `myfont.css` aan met de volgende inhoud:

```css
@font-face {
    font-family: 'f1regular';
    src: url('/local/fonts/f1regular.woff2') format('woff2');
    }
```

Open **Instellingen > Dashboards > Bronnen** via het menu met de drie puntjes. Voeg een **Stylesheet**-bron toe met URL `/local/fonts/myfont.css`.


![Bronnen-lettertypen](/img/dashboard_resources_fonts.png)

Ververs je browser nadat je de bron hebt toegevoegd. Als het oude lettertype blijft staan, wis dan de browsercache voor Home Assistant en laad opnieuw.

### Maak een template-helper voor de ‘ontbrekende’ info {/* #create-a-template-helper-for-the-missing-info */}

De gedeelde `sensor.f1_assets`-helper bevat de teamlogo- en auto-afbeeldings-URL’s die door dit community-ontwerp worden gebruikt. Bewaar deze seizoensgebonden assets op één plek en controleer de links voordat je de kaarten gebruikt.

<details>
<summary>Opmerkingen over assets van de oorspronkelijke auteur</summary>

Deze helper wordt door de kaarten gebruikt om de auto-afbeeldingen en teamlogo’s op te halen die niet door de integratie worden geleverd. Mijn nieuwste versie van de kaarten haalt deze gegevens hier vandaan. Waarom? Omdat ik consistentie wil en maar één plek wil waar ik vóór een seizoen wijzigingen hoef aan te brengen. Links naar afbeeldingen en logo’s worden genomen van de officiële F1-website ( [https://www.formula1.com/](https://www.formula1.com/) ). Ik ben gewoon gaan zoeken naar teams en heb de links naar de logo’s en auto’s gekopieerd. Ik merkte dat sommige logo’s qua kleur een beetje botsen met de teamkleur, waardoor ze niet goed worden weergegeven en een zwart-witlogo beter geschikt is. Ook merkte ik dat sommige logo’s “white” in hun naam hadden, wat betekent dat je het logo kunt “aanpassen” door “white” vóór de extensie .wepb toe te voegen en je het logo in zwart-wit krijgt. Er kunnen daar nog meer kleuren zijn, maar die heb ik verder niet nodig. Ook merkte ik, terwijl ik dit aan het schrijven ben, dat de afbeeldingen van de auto’s “right” in hun naam hebben. Ik heb het nu geprobeerd en als je “right” vervangt door “left”, zie je de afbeelding van de andere kant van de auto. Cool, toch? Gebruik dit naar wens.

</details>

#### Voorbeelden: {/* #examples */}

Ferrari-auto gezien van rechts: [https://media.formula1.com/image/upload/c\_lfill,w\_3392/q\_auto/v1740000000/common/f1/2025/ferrari/2025ferraricarright.webp](https://media.formula1.com/image/upload/c_lfill,w_3392/q_auto/v1740000000/common/f1/2025/ferrari/2025ferraricarright.webp)
Ferrari-auto gezien van links:
[https://media.formula1.com/image/upload/c\_lfill,w\_3392/q\_auto/v1740000000/common/f1/2025/ferrari/2025ferraricarleft.webp](https://media.formula1.com/image/upload/c_lfill,w_3392/q_auto/v1740000000/common/f1/2025/ferrari/2025ferraricarleft.webp)
Origineel Ferrary-logo: [https://media.formula1.com/image/upload/c\_fit,h\_64/q\_auto/v1740000000/common/f1/2025/ferrari/2025ferrarilogo.webp](https://media.formula1.com/image/upload/c_fit,h_64/q_auto/v1740000000/common/f1/2025/ferrari/2025ferrarilogo.webp)
Zwart-wit Ferrari-logo:
[https://media.formula1.com/image/upload/c\_fit,h\_64/q\_auto/v1740000000/common/f1/2025/ferrari/2025ferrarilogowhite.webp](https://media.formula1.com/image/upload/c_fit,h_64/q_auto/v1740000000/common/f1/2025/ferrari/2025ferrarilogowhite.webp)

Voor de templatesensoren definieer ik ze in een apart bestand, ik gebruik **configuration.yaml niet**
In mijn **configuration.yaml** heb ik de volgende regel toegevoegd:

```yaml
template: !include templates.yaml
```

Ik heb een bestand **templates.yaml** in de **config**-map in HA.
Hier heb ik de volgende regels toegevoegd:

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
:::tip[Laad de templates-helper]
Na het samenvoegen van de templateconfiguratie, controleer de configuratie en herlaad de template-entiteiten. Bevestig dat `sensor.f1_assets` bestaat voordat je de kaarten toevoegt. Als je configuratie een herstart vereist voor de nieuwe include, herstart dan Home Assistant na de configuratiecontrole.
:::

---
## De kaarten {/* #the-cards */}

Deze voorbeelden gebruiken sensor-entiteiten; laat Driver standings, Constructor standings en Driver List geselecteerd, samen met de asset-helper die je hebt gemaakt. De automatische gegevens van de meegeleverde kaart leveren geen attributen aan templates van de button-card van derden.

Aanpassingen kun je naar wens doen. Ik ben uitgekomen op deze versie van de kaarten die ik prettig vind en die ook responsief is op mobiel/tablet. Als er in de sensoren een teamkleur ontbreekt, valt die terug op grijs en bij coureurs, als de headshot-link niet aanwezig is in de sensor.f1\_driver\_list, valt die ook terug op het pictogram mdi:racing-helmet
Het lettertype kan naar eigen voorkeur worden aangepast. Vervang gewoon alle **f1regular** door de naam die je in het css-bestand voor de lettertypen hebt gebruikt, onder **font-family**.
Hier zijn de codes.

### Kaart voor het coureursklassement {/* #drivers-standings-card */}

![Coureursklassement](/img/Drivers_standings_card.png)

<details>
<summary>Toon YAML van de kaart voor het coureursklassement</summary>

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

### Kaart voor het constructeursklassement {/* #constructors-standings-card */}

![Constructeursklassement](/img/constructors_standings_card.png)

<details>
<summary>Toon kaart-YAML</summary>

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

Geniet ervan\!
