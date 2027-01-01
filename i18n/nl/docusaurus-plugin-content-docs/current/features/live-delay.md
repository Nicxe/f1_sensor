---
id: live-delay
title: "Live Delay: stem de live vertraging af op je tv"
sidebar_label: Live Delay
description: "Meet en stel Live Delay in zodat dashboard-updates en automatiseringen je uitzending volgen."
---

import {DelayDemo} from '@site/src/components/Docs';

Als vlaggen of lichten veranderen voordat je ze op tv ziet, stel dan **Live Delay** in voor die F1 Sensor-installatie. Dit beïnvloedt live dashboards en automatiseringen. Gebruik voor opnames [terugspoelen in replay](/features/replay-seeking).

## Kies een bediening {/* #choose-a-control */}

- **Ken je de vertraging?** Voer deze in seconden in op het [Systeem-apparaat](#option-1---manual-delay-adjustment).
- **Kijk je al naar een race?** Gebruik [Kalibreren met tv](#optional-controls-in-the-f1-sensor-card) en kies **Rondesynchronisatie (race/sprint)**.
- **Gebruik je een aangepast dashboard?** Gebruik de [kalibratiehulpen](#option-2---guided-calibration).

[Bekijk het voorbeeld van tv-synchronisatie op YouTube (01:55)](https://www.youtube.com/watch?v=R72LXKdiNxA&t=115s).

## Optie 1 - Handmatige vertraging aanpassen {/* #option-1---manual-delay-adjustment */}

Gebruik een waarde van 0 tot 300 seconden. Oudere installaties kunnen andere helper-ID's hebben. Behoud je bestaande entiteiten.

1. Open het apparaat **Systeem** onder F1 Sensor.
2. Zoek `number.f1_live_delay` en voer je vertraging in seconden in.
3. Vergelijk een trackvlag of een verandering in de sessieklok met de uitzending.
4. Pas de waarde aan of gebruik begeleide kalibratie als de twee nog steeds niet overeenkomen.

Een hogere waarde zorgt ervoor dat live gegevens later in Home Assistant binnenkomen.

![Handmatige live vertraging](/img/live_delay_manual.png)

Als de timing nog steeds verschuift, meet dan opnieuw na het wijzigen van streams of apparaten.
:::tip
Gebruik een referentie die zowel in de timing als in de uitzending zichtbaar is, zoals de start van de sessie of een voltooide ronde. Een omroep kan een vertraagde of bewerkte grafische weergave tonen, dus controleer het resultaat na kalibratie opnieuw.
:::

## Incidentmeldingen en notificaties {/* #incident-alerts-and-notifications */}

Live Delay geldt ook voor live Track Map-updates en waarschijnlijk voor incidentupdates op de baan. Dit betekent dat de Track Map-kaart, `f1_sensor_incident` gebeurtenissen, de binaire sensoren On-track Incident en Possible On-track Incident, en notificatie-blueprints kunnen worden vertraagd om overeen te komen met wat je op tv ziet.

De live-analysemodule van de kaart volgt dezelfde Live Delay.

Gebruik dit wanneer je wilt dat een mogelijke melding voor een stilgevallen auto tegelijk met de beelden op tv binnenkomt in plaats van ervoor.

:::info
Replay Mode wacht niet op Live Delay. Replay-weergave en replay Track Map-gegevens worden direct getoond volgens de replaybediening.
:::


---


## Optie 2 - Begeleide kalibratie {/* #option-2---guided-calibration */}


Begeleide kalibratie meet de tijd tot je op de overeenkomknop drukt. Kies eerst een referentie, activeer de kalibratie en match vervolgens precies datzelfde moment op je tv.

Het gebruikt deze helper-entiteiten:

| Entiteit | Doel |
| --- | --- |
| `switch.f1_delay_calibration` | Kalibratie activeren en de timer starten |
| `button.f1_delay_calibration_match` | Druk wanneer tv is bijgehaald om de vertraging vast te leggen |
| `select.f1_live_delay_reference` | Kies wanneer de timer start |

![Live Delay-kalibratiebediening in Home Assistant](/img/live_delay_auto.png)

### Entiteitsverwijzing {/* #entity-reference */}

De [referentie voor Live Delay](/reference/live-delay-controls) bevat kalibratiestatussen, tijdstempels en attributen voor aangepaste dashboards. Volg de onderstaande stappen voor normale kalibratie.

### Optionele bedieningselementen in de F1 Sensor-kaart {/* #optional-controls-in-the-f1-sensor-card */}

Je kunt deze bedieningselementen ook rechtstreeks in de F1 Sensor-kaart gebruiken:

1. Bewerk de kaart en open **Layout and shared focus**.
2. Schakel **Show Live Delay and global spoiler controls** in en sla de kaart op.
3. Open **Viewing settings** en vervolgens **Calibrate with TV**.
4. Kies **Calibration reference** en selecteer **Start calibration**.
5. Wacht tot de referentie is vastgelegd. Selecteer **Match TV and save delay** wanneer dat moment op je tv verschijnt.

De kaart toont de gemeten vertraging en, voor lap sync, de voltooide ronde en het volgende rondennummer waarop je op tv moet letten. **Cancel calibration** behoudt de bestaande vertraging. Het sluiten van het paneel of weg navigeren annuleert de meting van de integratie niet.

De referentie en opgeslagen vertraging gelden voor de geselecteerde F1-installatie en de bijbehorende automatiseringen. Een voorbeeld of vastgezette kaart kan deze niet wijzigen. Stop en wis een geselecteerde replay voordat je live data kalibreert. Wanneer spoilerbescherming de referentiedetails verbergt, is overeenkomen niet beschikbaar; annuleren blijft beschikbaar in een verbonden, niet-vastgezette kaart.

Voor handmatige aanpassing voer je **Delay in seconds** in en selecteer je **Apply live delay**. Alleen typen wijzigt de integratie niet. Handmatige aanpassing is niet beschikbaar terwijl kalibratie actief is.

### Kies de kalibratiereferentie {/* #choose-the-calibration-reference */}

Gebruik `select.f1_live_delay_reference` om te kiezen wanneer de kalibratietimer start:

- **Session live** - De timer start bij lights out (races) of wanneer pit exit opengaat (training/kwalificatie). Dit is de meest nauwkeurige optie.
- **Lap sync (race/sprint)** - De timer start wanneer de volgende ronde wordt voltooid tijdens de race. Hiermee kun je op elk moment tijdens de race synchroniseren, niet alleen aan het begin.
:::tip[Lap sync voor kalibratie midden in de race]
Als je midden in de race op een uitzending afstemt, of als je eerste synchronisatie is weggedreven, kun je met lap sync opnieuw kalibreren zonder te wachten op de volgende sessie. Het werkt op elk moment tijdens een race of sprint.
:::

### Stap 1 - Zet de kalibratie klaar {/* #step-1---arm-the-calibration */}

Zet de schakelaar `switch.f1_delay_calibration` **aan** om de kalibratiemodus te starten.

Wat er daarna gebeurt, hangt af van de gekozen referentie:

**Session live referentie:**
- Als de sessie nog niet live is, wacht de integratie
- Wanneer lights out plaatsvindt (race) of pit exit opengaat (training/kwalificatie), start de timer automatisch
- Als de sessie al live is, begint de timing onmiddellijk. Dit herstelt het eerdere startmoment niet: als je die referentie hebt gemist, annuleer dan de kalibratie en gebruik **Lap sync (race/sprint)** voor een nieuw, zichtbaar moment.

**Lap sync-referentie (race/sprint):**
- De integratie wacht tot de volgende ronde is voltooid
- Wanneer een ronde is voltooid, start de timer en wordt getoond welke ronde is vastgelegd (bijvoorbeeld "Ronde 22 voltooid")
- De timer vergrendelt zich op die specifieke ronde. Als je een andere ronde nodig hebt, annuleer dan en zet opnieuw klaar
- Alleen beschikbaar tijdens race- en sprintsessies

### Stap 2 - Laat overeenkomen met de tv-uitzending {/* #step-2---match-the-tv-broadcast */}

Wanneer je het referentiepunt op je tv ziet, druk je op `button.f1_delay_calibration_match`. De verstreken tijd wordt gemeten en het resultaat wordt weggeschreven naar `number.f1_live_delay`.

**Met Session live-referentie:** Druk wanneer je lights out ziet (race) of wanneer pit exit opengaat (training/kwalificatie).

**Met lap sync-referentie:** Druk wanneer je de vastgelegde ronde voltooid ziet op je tv. Het statusbericht vertelt je precies welke ronde je moet zoeken.

:::info[Tv-rondengrafieken en vastgelegde ronden]
Lap sync legt de ronde vast die net is voltooid. Wanneer de live timing bijvoorbeeld naar ronde 53 gaat, registreert de kalibratiestatus `Lap 52 completed`, omdat ronde 53 net is begonnen.

Op de meeste tv-grafieken verschijnt datzelfde moment als de rondenteller die naar ronde 53 verandert. Beschouw `Lap 52 completed` en `lap 53 started` als hetzelfde referentiepunt en druk dan op `button.f1_delay_calibration_match` wanneer je uitzending die verandering bereikt. Als je uitzending dat moment al is gepasseerd, annuleer dan en zet lap sync opnieuw klaar of wacht op de volgende ronde.
:::

:::info[Wanneer gaat de sessie live?]

**Training en kwalificatie**
De sessie begint wanneer de pituitgang groen wordt. F1 TV toont meestal een aftelling naar dit moment.

**Kwalificatie**
Kalibratie is alleen nodig voor de start van **Q1**.

**Race (sessie live)**
De sessie begint wanneer alle vijf lichten uitgaan en de race start. Dit is **niet** de formatieronde.

**Race (ronde synchroniseren)**
De timer start wanneer de volgende ronde is voltooid. Je kunt dit op elk moment tijdens de race activeren. Wanneer de rondeteller een ronde verder gaat, start de timer en geeft de status aan welke ronde is geregistreerd. Druk op de knop wanneer je op tv ziet dat diezelfde ronde is voltooid.
:::

---

## Typische uitzendvertragingen {/* #typical-broadcast-delays */}

De vertraging hangt af van de provider, het apparaat en de buffering. Probeer het voorbeeld hieronder om te zien hoe een vertraging een vlagwijziging beïnvloedt, en meet daarna je eigen uitzending.

<DelayDemo />
