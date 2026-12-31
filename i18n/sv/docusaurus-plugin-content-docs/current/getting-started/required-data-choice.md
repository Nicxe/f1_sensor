---
id: required-data-choice
title: Uppgradera till automatiska kortdata
sidebar_label: Kortdata efter en uppdatering
description: Befintliga F1 Sensor-installationer fortsätter fungera när kortdata blir automatiska och sensorvalen förblir valfria.
---

Efter uppdateringen startar F1 Sensor normalt med dina befintliga sensorval, inställningar och autentisering. Det modulära F1 Sensor-kortet hämtar automatiskt de data som modulerna behöver. Du behöver inte bekräfta ett uppgraderingsval eller välja kortdata.

## Läs informationsmeddelandet {/* #read-the-information-notification */}

Ett engångsmeddelande som kan stängas förklarar automatiska kortdata och länkar till integrationsinställningarna. Integrationen fortsätter samla in och uppdatera data normalt medan meddelandet visas.

![Stängbart informationsmeddelande om automatiska kortdata i Home Assistant](/img/features/card-data-automatic-notification.png)

Att stänga det, även med **Avvisa alla**, ändrar inte konfigurationen. Meddelandet återkommer inte efter 24 timmar, omladdning eller omstart. Nya installationer bekräftar sina vanliga inställningar och får inte detta uppgraderingsmeddelande.

## Minska antalet sensorer om du vill {/* #optionally-reduce-sensors */}

1. Öppna **Inställningar → Enheter och tjänster → F1 Sensor**.
2. Välj din installation och **Konfigurera**.
3. Ändra **Enabled sensors** om du vill ha färre entiteter i Home Assistant.
4. Granska och bekräfta eventuella borttagna sensorer.

![Sensorinställningar utan separat val av kortdata](/img/features/card-data-automatic-settings.png)

Bilderna visar en utvecklingsinstallation av Home Assistant.

Behåll sensorer som används av mallar, automationer, standardkort och äldre F1-kort. Om du tar bort dem kan dessa sluta fungera. Det modulära kortet kan fortsätta läsa sina data direkt.

Vanlig inaktivering av entiteter i Home Assistant bevarar registermetadata. Om en sensor tas bort genom integrationens val kan registerposten tas bort; när den återskapas kan egna namn eller entitets-ID:n ändras. Se [Automatiska kortdata och valfria sensorer](/features/card-data-and-sensors).

## Befintlig åtkomst och skydd {/* #existing-access-and-protection */}

Automatiska kortdata aktiverar inte livetiming eller autentiserad åtkomst. Dina liveinställningar, F1TV-åtkomst, No Spoiler Mode, Live Delay och replayregler gäller fortfarande. Insamlingen följer de befintliga sessionsfönstren.
