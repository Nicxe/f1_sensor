---
id: live-delay
title: "Live Delay: synkronisera med din TV"
sidebar_label: Live Delay
description: Mät och ställ in Live Delay så att kontrollpanelens uppdateringar och automationer följer din sändning.
---

import {DelayDemo} from '@site/src/components/Docs';

Om flaggor eller lampor ändras innan du ser det på TV ställer du in **Live Delay** för den F1 Sensor-installationen. Det påverkar livekontrollpaneler och automationer. För inspelningar använder du [sökning i repriser](/features/replay-seeking).

## Välj ett reglage {/* #choose-a-control */}

- **Vet du tidsskillnaden?** Ange den i sekunder på [System-enheten](#option-1---manual-delay-adjustment).
- **Tittar du redan på ett lopp?** Använd [Calibrate with TV](#optional-controls-in-the-f1-sensor-card) och välj **Lap sync (race/sprint)**.
- **Använder du en egen kontrollpanel?** Använd [kalibreringshjälparna](#option-2---guided-calibration).

[Se exemplet på TV-synkronisering på YouTube (01:55)](https://www.youtube.com/watch?v=R72LXKdiNxA&t=115s).

## Alternativ 1 – Manuell justering av fördröjningen {/* #option-1---manual-delay-adjustment */}

Använd ett värde mellan 0 och 300 sekunder. Äldre installationer kan ha andra ID:n för hjälpare. Behåll dina befintliga entiteter.

1. Öppna **System**-enheten under F1 Sensor.
2. Hitta `number.f1_live_delay` och ange fördröjningen i sekunder.
3. Jämför en banflagga eller ändring av sessionsklockan med sändningen.
4. Justera värdet eller använd guidad kalibrering om de fortfarande inte stämmer överens.

Ett större värde gör att livedata anländer senare till Home Assistant.

![Manuell Live Delay](/img/live_delay_manual.png)

Om tidtagningen fortfarande driver isär mäter du igen efter att ha bytt ström eller enhet.
:::tip
Använd en referens som syns både i tidtagningen och i sändningen, till exempel sessionsstart eller ett avslutat varv. Sändningen kan visa fördröjd eller redigerad grafik, så kontrollera resultatet igen efter kalibreringen.
:::

## Incidentvarningar och aviseringar {/* #incident-alerts-and-notifications */}

Live Delay gäller även liveuppdateringar av Track Map och uppdateringar om sannolika incidenter på banan. Det innebär att Track Map-kortet, `f1_sensor_incident`-händelser, de binära sensorerna On-track Incident och Possible On-track Incident samt aviseringsblueprints kan fördröjas så att de stämmer med det du ser på TV.

Kortets liveanalysmoduler följer samma Live Delay.

Använd detta när du vill att en avisering om en möjlig stillastående bil ska komma samtidigt som TV-bilderna i stället för före dem.

:::info
Replay Mode väntar inte på Live Delay. Reprisuppspelning och Track Map-data för repriser visas direkt enligt reprisreglagen.
:::

---

## Alternativ 2 – Guidad kalibrering {/* #option-2---guided-calibration */}

Guidad kalibrering mäter tiden tills du trycker på matchningsknappen. Välj först en referens, starta kalibreringen och matcha sedan samma ögonblick på din TV.

Den använder dessa hjälpentiteter:

| Entitet | Syfte |
| --- | --- |
| `switch.f1_delay_calibration` | Aktivera kalibrering och starta tidtagaren |
| `button.f1_delay_calibration_match` | Tryck när TV:n kommer ikapp för att spara fördröjningen |
| `select.f1_live_delay_reference` | Välj när tidtagaren ska starta |

![Reglage för kalibrering av Live Delay i Home Assistant](/img/live_delay_auto.png)

### Entitetsreferens {/* #entity-reference */}

[Referensen för Live Delay-reglage](/reference/live-delay-controls) listar kalibreringstillstånd, tidsstämplar och attribut för egna kontrollpaneler. Följ stegen nedan för vanlig kalibrering.

### Valfria reglage i F1 Sensor-kortet {/* #optional-controls-in-the-f1-sensor-card */}

Du kan också använda dessa reglage direkt i F1 Sensor-kortet:

1. Redigera kortet och öppna **Layout and shared focus**.
2. Aktivera **Show Live Delay and global spoiler controls** och spara kortet.
3. Öppna **Viewing settings** och sedan **Calibrate with TV**.
4. Välj **Calibration reference** och tryck på **Start calibration**.
5. Vänta tills referensen registreras. Välj **Match TV and save delay** när det ögonblicket når din TV.

Kortet visar den uppmätta fördröjningen och, vid varvsynkronisering, det avslutade varvet och nästa varvnummer att titta efter på TV. **Cancel calibration** behåller den befintliga fördröjningen. Att stänga panelen eller navigera bort avbryter inte integrationens mätning.

Referensen och den sparade fördröjningen gäller den valda F1-installationen och dess automationer. Ett förhandsvisat eller fryst kort kan inte ändra dem. Stoppa och rensa en vald repris innan du kalibrerar livedata. När spoilerskyddet döljer referensdetaljerna går det inte att matcha; avbrytande är fortfarande tillgängligt i ett anslutet, ofryst kort.

För manuell justering anger du **Delay in seconds** och väljer **Apply live delay**. Att bara skriva ändrar inte integrationen. Manuell justering är inte tillgänglig medan kalibrering pågår.

### Välj kalibreringsreferens {/* #choose-the-calibration-reference */}

Använd `select.f1_live_delay_reference` för att välja när kalibreringstidtagaren ska starta:

- **Session live** – Tidtagaren startar när startljusen slocknar (lopp) eller depåutfarten öppnar (träning/kval). Det här är det mest exakta alternativet.
- **Lap sync (race/sprint)** – Tidtagaren startar när nästa varv avslutas under loppet. Det låter dig synkronisera när som helst under loppet, inte bara vid starten.
:::tip[Varvsynkronisering för kalibrering mitt i loppet]
Om du börjar titta mitt i ett lopp, eller om den första synkroniseringen har börjat avvika, kan du kalibrera om med varvsynkronisering utan att vänta på nästa session. Det fungerar när som helst under ett lopp eller en sprint.
:::

### Steg 1 – Aktivera kalibreringen {/* #step-1---arm-the-calibration */}

Slå **på** `switch.f1_delay_calibration` för att starta kalibreringsläget.

Vad som händer sedan beror på vald referens:

**Referensen Session live:**
- Om sessionen ännu inte är live väntar integrationen
- När startljusen slocknar (lopp) eller depåutfarten öppnar (träning/kval) startar tidtagaren automatiskt
- Om sessionen redan är live startar tidtagningen direkt. Detta återskapar inte den tidigare starttiden: om du missade referensen avbryter du kalibreringen och använder **Lap sync (race/sprint)** för ett nytt, synligt ögonblick.

**Referensen Lap sync (race/sprint):**
- Integrationen väntar tills nästa varv avslutas
- När ett varv avslutas startar tidtagaren och visar vilket varv som registrerades (till exempel "Lap 22 completed")
- Tidtagaren låser sig till just det varvet. Om du behöver ett annat varv avbryter du och aktiverar igen
- Endast tillgängligt under lopp och sprintsessioner

### Steg 2 – Matcha TV-sändningen {/* #step-2---match-the-tv-broadcast */}

När du ser referenspunkten på din TV trycker du på `button.f1_delay_calibration_match`. Tiden som gått mäts och resultatet skrivs till `number.f1_live_delay`.

**Med referensen Session live:** Tryck när du ser startljusen slockna (lopp) eller depåutfarten öppna (träning/kval).

**Med referensen Lap sync:** Tryck när du ser det registrerade varvet avslutas på din TV. Statusmeddelandet talar om exakt vilket varv du ska titta efter.

:::info[TV:ns varvgrafik och registrerade varv]
Varvsynkronisering registrerar varvet som just avslutats. Till exempel registrerar kalibreringsstatusen `Lap 52 completed` när livetimingen går över till varv 53, eftersom varv 53 just har börjat.

I de flesta TV-grafiker syns samma ögonblick som att varvräknaren ändras till varv 53. Behandla `Lap 52 completed` och `lap 53 started` som samma referenspunkt och tryck sedan på `button.f1_delay_calibration_match` när din sändning når den ändringen. Om sändningen redan har passerat ögonblicket avbryter du och aktiverar varvsynkroniseringen igen eller väntar till nästa varv.
:::

:::info[När blir sessionen live?]

**Träning och kval**
Sessionen börjar när depåutfarten blir grön. F1 TV visar vanligtvis en nedräkning till det ögonblicket.

**Kval**
Kalibrering behövs bara vid starten av **Q1**.

**Lopp (Session live)**
Sessionen börjar när alla fem startljus slocknar och loppet börjar. Detta är **inte** formationsvarvet.

**Lopp (Lap sync)**
Tidtagaren startar när nästa varv avslutas. Du kan aktivera den när som helst under loppet. När varvräknaren ändras startar tidtagaren och statusen visar vilket varv som registrerades. Tryck på knappen när du ser samma varv avslutas på TV.
:::

---

## Typiska sändningsfördröjningar {/* #typical-broadcast-delays */}

Tidsskillnaden beror på leverantören, enheten och buffringen. Prova exemplet nedan för att se hur en fördröjning påverkar en flaggändring och mät sedan din egen sändning.

<DelayDemo />
