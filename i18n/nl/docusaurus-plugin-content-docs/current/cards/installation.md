---
id: installation
title: "Installeer en update de F1 Sensor-kaart"
sidebar_label: "Installatie en updates"
description: "Laad de meegeleverde dashboardkaart van F1 Sensor en los de browserbron ervan op."
---

De dashboardkaart van **F1 Sensor** wordt meegeleverd met de integratie. Je hebt geen aparte Marketplace- of HACS-dashboardrepository nodig.

## Installeer de kaart {/* #install-the-card */}

1. [Installeer of werk F1 Sensor](/getting-started/installation) bij.
2. Start Home Assistant opnieuw op zodat de integratie zijn dashboardbron kan registreren.
3. Open een dashboard en selecteer **Dashboard bewerken > Kaart toevoegen**.
4. Zoek naar **F1 Sensor** en selecteer de kaart.
5. Kies een preset, bekijk de voorbeeldweergave en sla op.

De integratie registreert `/local/f1-sensor-live-data-card/register.js?v=...` als een JavaScript-module. Met één F1 Sensor-installatie selecteert de kaart deze automatisch.

## Werk de kaart bij {/* #update-the-card */}

Werk de F1 Sensor-integratie bij, start Home Assistant opnieuw op en herlaad het dashboard. Als de editor of kaart er nog steeds ouder uitziet, vernieuw de browser dan geforceerd en controleer op dubbele resources voordat je de kaartconfiguratie wijzigt.

:::tip[Houd één beheerde resource aan]
De huidige kaart en de ondersteunende bestanden worden samen geleverd. Behoud de door de integratie beheerde resource en verwijder verouderde kopieën van een eerdere zelfstandige kaartinstallatie. Als je ook het bevroren legacy-pakket gebruikt, houd dan de aparte resource aan zoals beschreven in de [archiefinstructies](https://github.com/Nicxe/f1-sensor-live-data-card).
:::

## Verwijder een zelfstandige resource {/* #remove-a-standalone-resource */}

Controleer of de meegeleverde **F1 Sensor**-kaart opent voordat je een oude zelfstandige resource verwijdert.

1. Werk F1 Sensor bij, start Home Assistant opnieuw op en voeg een nieuwe **F1 Sensor**-kaart toe.
2. Controleer of de kaart wordt weergegeven en of de visuele editor opent.
3. Verwijder in Marketplace (of HACS op oudere Home Assistant-versies) de oude dashboardrepository **F1 Sensor Live Data Card** als deze nog geïnstalleerd is.
4. Open **Instellingen > Dashboards**, open het menu met de drie puntjes en selecteer **Resources**.
5. Verwijder verouderde vermeldingen zoals `/local/f1-sensor-live-data-card.js` of `/hacsfiles/f1-sensor-live-data-card/...`.
6. Behoud de door de integratie beheerde `/local/f1-sensor-live-data-card/register.js?v=...` JavaScript-module.
7. Start Home Assistant opnieuw op of herlaad de dashboardresources en vernieuw daarna de browser geforceerd.

:::warning[Oude zelfstandige resources gedetecteerd]
Deze reparatie betekent dat Home Assistant een verouderde resource-URL heeft gevonden. Dat betekent niet dat de F1 Sensor-integratie of de entiteiten ervan verwijderd moeten worden.
:::

## Controles voor het laden van de kaart {/* #card-loading-checks */}

| Wat je ziet | Controleer vervolgens |
| --- | --- |
| **F1 Sensor** ontbreekt in de keuzelijst | Controleer of de integratie is geladen, start Home Assistant opnieuw op en herlaad de browser. |
| **Aangepast element bestaat niet** | Controleer of de beheerde resource bestaat en het type **JavaScript Module** gebruikt. Verwijder dubbele zelfstandige URL's. |
| De editor ziet er na een update nog steeds ouder uit | Vernieuw de browser geforceerd en controleer vervolgens op een gecachte of dubbele resource. |
| De kaart vraagt je om een installatie te kiezen | Open de visuele editor en selecteer de bedoelde F1 Sensor-installatie. |
| Een module geeft aan dat gegevens niet beschikbaar zijn | Controleer de geselecteerde installatie, live-instelling, sessie en vereiste accounttoegang. Modulair kaartgegevens worden automatisch opgehaald; hiervoor is de bijbehorende sensor niet nodig. |
| Elke F1-module mislukt na een update | Noteer de integratieversie en browserfout en schakel daarna [debuglogging](/help/debug-logging) in. |

Verwijder geen werkende integratie om een probleem met een browserresource op te lossen. De integratie, de entiteiten ervan en de JavaScript van het dashboard zijn afzonderlijke onderdelen van de installatie.

## Handmatige fallback voor resources {/* #manual-resource-fallback */}

<details>
<summary>Alleen gebruiken wanneer automatische resourceregistratie niet beschikbaar is</summary>

Schakel **Installeer de F1 Sensor-dashboardkaart** in en laad de integratie opnieuw. Hiermee wordt de volledige kaart gekopieerd naar `config/www/f1-sensor-live-data-card/` en daar `localization/available-locales.json` gegenereerd, ook wanneer Home Assistant resource-URL's in YAML beheert. Controleer dat het gegenereerde bestand bestaat voordat je de resource toevoegt.

Als je YAML-resource rechtstreeks naar `f1-sensor-live-data-card.js` verwijst, vervang die URL dan door de onderstaande `register.js`-URL. Het [bevroren zelfstandige pakket](https://github.com/Nicxe/f1-sensor-live-data-card) gebruikt zijn eigen aparte map.

Voeg deze resource toe onder **Instellingen > Dashboards > Resources**:

| Veld | Waarde |
| --- | --- |
| URL | `/local/f1-sensor-live-data-card/register.js` |
| Resourcetype | **JavaScript-module** |

Voor een door YAML beheerde bronnenlijst:

```yaml
lovelace:
  resources:
    - url: /local/f1-sensor-live-data-card/register.js
      type: module
```

Laad de dashboardbronnen opnieuw en vernieuw de browser nadat je een update hebt gekopieerd.

</details>

## Volgende stappen {/* #next-steps */}

- [De kaart toevoegen en configureren](/cards/cards-overview)
- [Een aangepaste kaart bouwen](/cards/modular)
- [Overstappen van een verouderde kaart](/cards/modular-migration)
