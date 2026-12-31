---
id: add-integration
title: Konfigurera F1 Sensor
description: Välj data, aktivera livefunktioner och hitta entiteterna som F1 Sensor skapar.
---

Börja med det medföljande dashboardkortet. Aktivera livetiming om du vill följa en session eller låta lamporna reagera på flaggor.

## Öppna konfigurationen {/* #manual-configuration */}

Om formuläret redan är öppet går du direkt till inställningarna nedan. Annars väljer du efter [installationen](/getting-started/installation) **Inställningar → Enheter och tjänster → Lägg till integration → F1 Sensor** eller [öppnar konfigurationen i Home Assistant](https://my.home-assistant.io/redirect/config_flow_start?domain=f1_sensor).

## Välj moduler och sensorer separat {/* #choose-modules-and-sensors-separately */}

Lägg till moduler i kortredigeraren för **F1 Sensor**. Kortet begär sina data automatiskt. Välj **Enabled sensors** för sådant du använder i automationer, mallar, standardkort eller äldre dashboards.

Behåll dina nuvarande val vid uppgradering. Om du tar bort ett val kan dess registerpost raderas och befintliga automationer påverkas. [Läs uppgraderingsinformationen](/getting-started/required-data-choice) innan du minskar listan.

## Konfigurationsval {/* #configuration-choices */}

Du kan ändra valen senare under **Inställningar → Enheter och tjänster → F1 Sensor**. Använd **Reconfigure** för liveinställningar.

| Inställning | Vad du bör välja |
| --- | --- |
| **Device name** | Behåll standardvärdet om du inte har flera F1 Sensor-installationer |
| **Install the F1 Sensor dashboard card** | Låt detta vara aktiverat så att kortet finns i dashboardredigeraren |
| **Enabled sensors** | Välj vilka statiska entiteter, liveentiteter och hjälpentiteter Home Assistant ska skapa |
| **Enable live F1 API** | Av som standard. Aktivera för livesessionsstatus, banstatus, Safety Car, Race Control, väder, timing, däck och incidentvarningar |
| **First day of race week** | Måndag som standard. Välj när `binary_sensor.f1_race_week` ska aktiveras för dina dashboards och automationer |
| **Connect F1TV access with Token Helper** | Valfritt. Anslut kontoåtkomst för Replay Mode, Formel 1:s timingarkiv eller extra livefunktioner som Track Map, Pit Stops, Team Radio, Championship Prediction och tidigare incidentkandidater |

## Konfigurera livedata {/* #live-data-setup */}

[Publik livetiming](/features/live-timing) fungerar utan parkoppling. Liveinställningen gäller både dashboarden och de entiteter du väljer. För att matcha en TV-sändning anger du en inledande fördröjning och [kalibrerar den medan du tittar](/features/live-delay).

Kontrollera [kontokraven](/features/f1tv-auth#availability-matrix) för extra dataflöden. [Replay Mode](/features/replay-mode) använder arkiverade timingfiler. En inspelning kan innehålla data som kontot inte kunde ta emot live.

## Kontrollera din konfiguration {/* #check-your-setup */}

1. Lägg till [dashboardförvalet Race weekend](/getting-started/first-dashboard). Schemainformation är användbar mellan sessioner.
2. Om du valde entiteten Next race öppnar du enheten **Race** och kontrollerar tävlingsnamn och schemaattribut.
3. Om du aktiverade livedata är ett inaktivt livetillstånd mellan sessioner normalt. Läs om [datatillgänglighet](/features/f1tv-auth) innan du tolkar väntan som ett konfigurationsfel.
4. För en automation kontrollerar du att dess nödvändiga entiteter är valda och använder sedan en [enhetstrigger eller blueprint](/automation).

## Enhetsstruktur {/* #device-structure */}

De sex F1 Sensor-enheterna finns under **Inställningar → Enheter och tjänster → Enheter**.

| Enhet | Innehåll |
| --- | --- |
| **Race** | Information om nästa tävling, lokal tid på banan, tävlingsveckoindikator, säsongskalender |
| **Championship** | Förar- och konstruktörsställning, poängutveckling, mästerskapsprognoser* |
| **Session** | Sessionsstatus, banstatus, safety car, väder, timingsensorer, startfält, formationsstart*, overtake mode, straight mode |
| **Drivers** | Förarlista, däck, däckstatistik, förarpositioner, favoritförare, depåstopp*, teamradio* |
| **Officials** | Race Control-meddelanden, FIA-dokument, bangränser, utredningar |
| **System** | Live Delay, kalibreringsreglage, replayreglage, anslutning för livetiming, F1TV-tokenstatus och reglage |

*Entiteter markerade med en asterisk kräver antingen [Replay Mode](/features/replay-mode) eller valfri [F1TV Auth](/features/f1tv-auth), beroende på om du använder historiska replaydata eller extra livetimingdata.

Se [tillgängliga enhetstriggers](/reference/device-triggers) för att välja en enhet i automationsredigeraren.
För enhetsändringar i äldre versioner, se [uppgradering av en befintlig installation](/getting-started/release-channels#upgrading-an-existing-setup).

## Hitta dina entiteter {/* #find-your-entities */}

Dokumentationen hänvisar alltid till standardvärdet för `entity_id`, till exempel `sensor.f1_track_status` eller `binary_sensor.f1_safety_car`.

Visningsnamn i Home Assistant kan vara översatta, och äldre installationer kan redan ha andra register-ID:n. Sök efter `f1_` i Home Assistant eller kontrollera entitetens `entity_id` i entitetsinställningarna i stället för att enbart förlita dig på visningsnamnet.
