---
id: incident-notifications
title: "Incidentmeldingen"
description: "Stel gefilterde Home Assistant-meldingen in voor waarschijnlijk stilstaande auto's en bevestigde incidentupdates."
---

Ontvang meldingen voor waarschijnlijk stilstaande auto's en incidenten op de baan zonder YAML te schrijven. De blueprint luistert naar `f1_sensor_incident`-gebeurtenissen en gebruikt conservatieve standaardinstellingen, zodat normaal oefenen en vroege kandidaatsignalen geen storende meldingen veroorzaken.

Zie voor het volledige gedrag van de functie [Incident Detection](/features/incident-detection).

:::warning[Geen crashdetectie]
Deze meldingen betekenen dat F1 Sensor een waarschijnlijk stilstaande auto of een incident op de baan heeft gedetecteerd. Ze garanderen niet dat er een crash is gebeurd.
:::

:::tip[Synchroniseer met je tv]
Om ervoor te zorgen dat meldingen op het juiste moment aankomen, configureer je [Live Delay](/features/live-delay) zodat deze overeenkomt met je uitzendvertraging.
:::

---

## Vereisten {/* #requirements */}

- F1 Sensor-integratie geïnstalleerd met live data ingeschakeld
- Minstens één meldingsdienst beschikbaar in Home Assistant
- De `f1_sensor_incident`-gebeurtenis die beschikbaar is tijdens live- of replay-sessies

---

## Eerste werkende melding {/* #first-working-notification */}

1. Importeer de blueprint en maak een automatisering aan.
2. Configureer één meldingsdienst of notify-entiteit als doel.
3. Houd voor je eerste configuratie de standaardfilters voor gemiddelde/hoge betrouwbaarheid, Race/Sprint/Kwalificatie en uitgeschakeld voor kandidaten aan.
4. Sla op en controleer daarna de automatiseringstrace na een overeenkomende incidentgebeurtenis. Er wordt geen melding verwacht voordat een gebeurtenis de filters heeft doorstaan.

Optionele voorwaarden voor aanwezigheid, tv en stille uren worden na de kernconfiguratie uitgelegd.

## Importeer de blueprint {/* #import-the-blueprint */}

[![Open je Home Assistant-instantie en toon het dialoogvenster voor het importeren van een blueprint met een specifieke blueprint al ingevuld.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fraw.githubusercontent.com%2FNicxe%2Ff1_sensor%2Fmain%2Fblueprints%2Ff1_incident_notifications.yaml)

Of ga naar **Instellingen > Automatiseringen & scènes > Blueprints** en importeer handmatig via de URL:

```text
https://raw.githubusercontent.com/Nicxe/f1_sensor/main/blueprints/f1_incident_notifications.yaml
```

---


## Stapsgewijze configuratie {/* #step-by-step-setup */}

### Stap 1 - Maak een automatisering aan vanuit de blueprint {/* #step-1---create-an-automation-from-the-blueprint */}

1. Ga naar **Instellingen > Automatiseringen & scènes > Blueprints**
2. Zoek **F1 Sensor - Incident Notifications**
3. Klik op **Automatisering maken**

### Stap 2 - Kies meldingsdoelen {/* #step-2---choose-notification-targets */}

Configureer ten minste één doel in de sectie **Meldingsdoelen**.

| Instelling | Voorbeeld | Beschrijving |
| --- | --- | --- |
| **Meldingsservices** | `notify.mobile_app_your_phone` | Voer een of meer servicenamen in, gescheiden door komma's of puntkomma's |
| **Meld entiteitsdoelen** | `notify.your_device` | Selecteer een of meer meldingsentiteiten die ondersteunen `notify.send_message` |

Je kunt beide methoden gebruiken of ze combineren. De automatisering verstuurt niets totdat ten minste één meldingsdoel is geconfigureerd.

### Stap 3 - Filters controleren {/* #step-3---review-filters */}

De standaardfilters zijn bewust conservatief.

| Instelling | Standaard | Beschrijving |
| --- | --- | --- |
| **Minimale betrouwbaarheid** | Gemiddeld | Melding voor incidenten met gemiddelde en hoge betrouwbaarheid |
| **Sessietypen** | Race, Sprint, Kwalificatie | Sluit Training, Testen en Onbekende sessies uit |
| **Meld kandidaat-gebeurtenissen** | Uit | Negeer eerdere en minder zekere kandidaat-gebeurtenissen |
| **Melden wanneer opgelost** | Uit | Stuur geen aparte update wanneer het incident is opgelost |
| **Titelvoorvoegsel** | `F1 Incident Alert` | Stel de meldingstitel in die vóór het betrouwbaarheidsniveau wordt weergegeven |

Trainingssessies kunnen installatierondes, werkzaamheden in de garage, langzaam rijden en testprocedures bevatten. Schakel Training alleen in als je meer meldingen acceptabel vindt, of vereis `high` betrouwbaarheid voor Training.

Als je kandidaat-gebeurtenissen inschakelt, kunnen sommige meldingen afkomstig zijn van F1TV Auth-autobewegingsgegevens die zijn gecorreleerd met gele vlag, Virtual Safety Car, Safety Car of rode vlag-context. Houd deze meldingen conservatief, omdat ze eerder zijn dan bevestigde publieke timing of bewijs van Race Control.

Wanneer locatiegegevens van de Track Map beschikbaar zijn, kan de gebeurtenis een optionele locatietoelichting bevatten, zoals `on track, approximate track section 2 of 3`. Deze secties verdelen de kaartomtrek in derde delen; het zijn geen officiële tijdssectoren. De blueprint kan die toelichting in de meldingstekst opnemen, maar Track Map en F1TV Auth zijn niet vereist voor de basisstroom van incidentmeldingen.

Publieke bevestigde incidentmeldingen werken zonder F1TV Auth. F1TV Auth kan kandidaatsignalen verbeteren, en Track Map kan de locatiecontext verbeteren wanneer er actuele positi gegevens bestaan.

Ondersteunde meldingsservices ontvangen een stabiele tag op basis van `incident_id`. Hierdoor kunnen latere updates de bestaande melding vervangen in plaats van een duplicaat te maken.

### Stap 4 - Activeervoorwaarden toevoegen {/* #step-4---add-activation-conditions */}

Activeervoorwaarden zijn optioneel. Laat ze leeg als incidentmeldingen altijd de bovenstaande filters moeten gebruiken.

| Instelling | Standaard | Beschrijving |
| --- | --- | --- |
| **Aanwezigheidsapparaten** | Leeg | Als dit is geconfigureerd, moet ten minste één geselecteerde apparaattracker zijn `home` |
| **Media Player Gate** | Leeg | Als geconfigureerd is, moet de geselecteerde mediaspeler `on`, `idle` of `playing` |
| **Schakel venster Niet storen in** | Uit | Blokkeert incidentmeldingen tijdens het geconfigureerde tijdvenster |
| **Starttijd DND** | `23:00:00` | Begin van het stille venster |
| **Eindtijd DND** | `07:00:00` | Einde van het stille venster |
| **Activatievoorwaarde** | Leeg | Extra Home Assistant-voorwaarden die moeten worden voldaan voordat een melding wordt verzonden |

Gebruik activatievoorwaarden wanneer je alleen incidentmeldingen wilt terwijl iemand thuis is, terwijl een Formula 1-scherm actief is, of buiten de stille uren.

## Controleer je automatisering {/* #check-your-automation */}

Sla de automatisering op, bevestig dat deze is ingeschakeld en bekijk de trace na een overeenkomend incident. Een stille meldingstarget is normaal zolang geen gebeurtenis door de vertrouwens- en sessiefilters komt. Je kunt het [incidentgebeurtenispakket](/entities/events#on-track-incident) onafhankelijk van de meldingsactie controleren.

## Meldingsformulering {/* #notification-wording */}

Blueprintberichten gebruiken neutrale formuleringen zoals:

```text
Possible on-track incident: GAS stopped
Session: Race
Location: on track, sector 2
```

Vermijd formuleringen zoals "crash", tenzij Race Control die term expliciet gebruikt in het bericht dat je verstuurt.

---

## Gerelateerd {/* #related */}

- [On-track Incident-binaire sensor](/entities/on-track-incident)
- [Incidentdetectie](/features/incident-detection)
- [Incidentgebeurtenissen](/entities/events#on-track-incident)
- [Race Control-meldingen](/blueprints/race-control-notifications)
- [Live Delay](/features/live-delay)
