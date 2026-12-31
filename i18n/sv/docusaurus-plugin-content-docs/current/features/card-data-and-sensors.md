---
id: card-data-and-sensors
title: Automatiska kortdata och valfria sensorer
sidebar_label: Kortdata och sensorer
description: Lägg till moduler i F1 Sensor-kortet utan att välja datakällor eller skapa motsvarande Home Assistant-sensorer.
---

[F1 Sensor-kortet](/cards/modular) hämtar automatiskt data för de moduler du lägger till. Du kan använda det utan motsvarande datasensorer. Integrationsinställningarna har ingen checklista för kortdata.

## Välj moduler och sensorer oberoende av varandra {/* #choose-modules-and-sensors-independently */}

Välj önskade moduler i kortredigeraren. F1 Sensor delar deras datakällor och cache mellan kort och Home Assistant-sensorer.

Använd **Inställningar → Enheter och tjänster → F1 Sensor → Konfigurera → Enabled sensors** för att välja de entiteter du vill ha i Home Assistant. Valen används av automationer, mallar, standardkort och äldre F1-kort. De begränsar inte vilka data det modulära kortet får tillgång till.

Nya installationer behåller det befintliga standardurvalet av sensorer. Befintliga installationer behåller sina sensorval efter uppdatering. Du kan om du vill behålla ett mindre urval, till exempel Race week, sessionsstatus, banstatus, Safety car och tävlingens varvräknare.

## Behåll entiteter för automationer {/* #keep-automation-entities */}

Behåll varje entitet som används av en automation, mall eller ett äldre dashboardkort markerad. Direkta kortdata återskapar inte en borttagen entitet. Dokumentationens standard-ID:n är exempel: använd dina faktiska register-ID:n.

Att inaktivera en entitet i Home Assistant bevarar dess registermetadata. Att ta bort den genom integrationens sensorval kan ta bort registerposten. Om den återskapas senare kan ett eget namn eller entitets-ID ändras. En granskning listar borttagna sensorer och kräver bekräftelse innan ett minskat urval sparas.

## Insamling efter behov {/* #collection-follows-need */}

Statiska källor hämtas när en aktiv sensor eller kortmodul behöver dem och återanvänder befintlig cache. Flera kort delar samma källor. När det sista kortet stängs släpps dess behovsstyrda lyssnare om ingen annan konsument behöver dem.

Nödvändig sessionshistorik, inklusive timing, Race Control och Team Radio, fortsätter samlas in inom integrationens befintliga sessionsfönster när livetiming är aktiverat. Du kan öppna dashboarden senare utan att göra ett separat dataval. Data som källan aldrig levererade kan inte återskapas.

## Tillgänglighet och skydd {/* #availability-and-protection */}

Livedata kräver att livetiming är aktiverat. Autentiserade funktioner kräver giltig F1TV-åtkomst. Att välja en modul aktiverar aldrig dessa inställningar automatiskt. Se [Datatillgänglighet](/features/f1tv-auth).

No Spoiler Mode, Live Delay och replayregler gäller även direkta data. När data blockeras eller inte är tillgängliga läser kortet inte i tysthet ett gammalt sensorvärde i stället.

## Uppdatera en befintlig installation {/* #updating-an-existing-installation */}

Uppdateringar startar normalt med dina befintliga sensorval. Ett stängbart engångsmeddelande förklarar automatiska kortdata och de valfria sensorinställningarna. Inget konfigurationsval krävs. Se [Uppgradering till automatiska kortdata](/getting-started/required-data-choice).

## Data utan sensorer för mästerskapsställning {/* #data-without-standings-sensors */}

Utvecklingsinstansen nedan visar publicerad förarställning medan båda ställningssensorerna är inaktiverade i Home Assistant och saknas i tillståndsmaskinen. [Förhandsvisningen av konstruktörer](/img/features/card-data-automatic-constructors.png) använder **Actual data** under samma förhållanden.

![Förarställning som läses direkt medan ställningssensorerna är inaktiverade](/img/features/card-data-automatic-standings.png)
