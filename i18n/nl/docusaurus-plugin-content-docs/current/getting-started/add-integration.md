---
id: add-integration
title: "F1 Sensor configureren"
description: "Kies je gegevens, schakel live functies in en vind de entiteiten die door F1 Sensor zijn aangemaakt."
---

Begin met de meegeleverde dashboardkaart. Schakel live timing in als je een sessie wilt volgen of je lampen wilt laten reageren op vlaggen.

## Open de installatie {/* #manual-configuration */}

Als het formulier al open is, ga dan direct naar de instellingen hieronder. Anders selecteer je na [installatie](/getting-started/installation) **Instellingen → Apparaten en diensten → Integratie toevoegen → F1 Sensor** of [open de configuratie in Home Assistant](https://my.home-assistant.io/redirect/config_flow_start?domain=f1_sensor).

## Kies modules en sensoren afzonderlijk {/* #choose-modules-and-sensors-separately */}

Voeg modules toe in de kaarteditor van **F1 Sensor**. De kaart vraagt automatisch om zijn gegevens. Selecteer **Ingeschakelde sensoren** voor alles wat je gebruikt in automatiseringen, sjablonen, standaardkaarten of oudere dashboards.

Behoud je huidige keuzes bij het upgraden. Het verwijderen van een selectie kan de registratievermelding verwijderen en bestaande automatiseringen beïnvloeden. [Lees de upgradenotitie](/getting-started/required-data-choice) voordat je de lijst verkleint.

## Configuratiekeuzes {/* #configuration-choices */}

Wijzig deze keuzes later in **Instellingen → Apparaten en diensten → F1 Sensor**. Gebruik **Opnieuw configureren** voor live instellingen.

| Instelling | Wat te kiezen |
| --- | --- |
| **Apparaatnaam** | Behoud de standaardinstelling, tenzij je meerdere F1 Sensor-instanties gebruikt |
| **Installeer de dashboardkaart van F1 Sensor** | Laat dit aan om de kaart beschikbaar te maken in de dashboardeditor |
| **Ingeschakelde sensoren** | Selecteer de statische, live en hulpeenheden die je Home Assistant wilt laten maken |
| **Live F1 API inschakelen** | Standaard uitgeschakeld. Schakel dit in voor live sessiestatus, baanstatus, Safety Car, Race Control, weer, timing, banden en incidentmeldingen |
| **Eerste dag van de raceweek** | Standaard maandag. Kies wanneer `binary_sensor.f1_race_week` moet worden ingeschakeld voor je dashboards en automatiseringen |
| **Koppel F1TV-toegang met Token Helper** | Optioneel. Koppel accounttoegang voor Replay Mode, Formula 1-timingarchieven of extra live functies zoals Track Map, Pit Stops, Team Radio, Championship Prediction en eerdere incidentkandidaten |

## Live gegevens instellen {/* #live-data-setup */}

[Publieke live timing](/features/live-timing) werkt zonder koppeling. De live-instelling geldt voor zowel het dashboard als de entiteiten die je selecteert. Om overeen te komen met een tv-uitzending, stel je een initiële vertraging in en [kalibreer je die terwijl je kijkt](/features/live-delay).

Controleer [accountvereisten](/features/f1tv-auth#availability-matrix) voor extra feeds. [Replay Mode](/features/replay-mode) gebruikt gearchiveerde timingbestanden. Een opname kan gegevens bevatten die het account live niet kon ontvangen.

## Controleer je installatie {/* #check-your-setup */}

1. Voeg de [dashboardvoorinstelling voor het raceweekend](/getting-started/first-dashboard) toe. Schedule-informatie is nuttig tussen sessies.
2. Als je de entiteit Volgende race hebt geselecteerd, open dan het apparaat **Race** en controleer de race-naam en planningseigenschappen.
3. Als je live data hebt ingeschakeld, is een inactieve live-status tussen sessies normaal. Gebruik [het overzicht van beschikbare gegevens](/features/f1tv-auth) voordat je wachten als een configuratiefout beschouwt.
4. Controleer voor een automatisering of de vereiste entiteiten zijn geselecteerd en gebruik daarna een [apparaattrigger of blueprint](/automation).

## Apparaatstructuur {/* #device-structure */}

Vind de zes F1 Sensor-apparaten onder **Instellingen → Apparaten & diensten → Apparaten**.

| Apparaat | Wat het bevat |
| --- | --- |
| **Race** | Info over de volgende race, rondetijd, indicator voor raceweek, seizoenskalender |
| **Kampioenschap** | Stand van coureurs en constructeurs, puntenverloop, kampioenschapsvoorspellingen* |
| **Sessie** | Sessiestatus, baanstaat, safety car, weer, timing-sensoren, startgrid, formatiestart*, inhaalmodus, rechte-stukkenmodus |
| **Coureurs** | Coureurslijst, banden, bandstatistieken, coureursposities, favoriete coureur, pitstops*, teamradio* |
| **Officials** | Berichten van de wedstrijdleiding, FIA-documenten, baanlimieten, onderzoeken |
| **Systeem** | Live Delay, kalibratiebediening, afspeelbediening, connectiviteit voor live timing, status en bediening van F1TV-token |

*Entiteiten met een sterretje zijn afhankelijk van [Replay Mode](/features/replay-mode) of optionele [F1TV Auth](/features/f1tv-auth), afhankelijk van of je historische afspeelgegevens of extra live timinggegevens gebruikt.

Zie [beschikbare apparaat-triggers](/reference/device-triggers) om een apparaat te kiezen in de automatiseringseditor.
Voor apparaatwijzigingen in oudere releases, zie [een bestaande configuratie upgraden](/getting-started/release-channels#upgrading-an-existing-setup).

## Vind je entiteiten {/* #find-your-entities */}

In deze documentatie wordt altijd verwezen naar de standaard `entity_id`, bijvoorbeeld `sensor.f1_track_status` of `binary_sensor.f1_safety_car`.

Weergavenamen in Home Assistant kunnen gelokaliseerd zijn, en oudere installaties kunnen al andere registratie-ID's hebben. Wanneer je in Home Assistant zoekt, zoek dan op `f1_` of controleer in plaats daarvan de `entity_id` van de entiteit in de entiteitsinstellingen, in plaats van alleen op de weergavenaam te vertrouwen.
