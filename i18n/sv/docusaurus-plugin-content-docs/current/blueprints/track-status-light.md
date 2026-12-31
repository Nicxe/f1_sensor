---
id: track-status-light
title: Låt en lampa följa banflaggorna
sidebar_label: Track Status Light
description: Importera Track Status-blueprinten, välj en RGB-lampa och konfigurera sessions- och närvarovillkor.
---

import {FlagLegend} from '@site/src/components/Docs';

<span id="track-status-light" />

Använd en RGB-lampa för att se aktuell flagga medan du tittar. Som standard visas fri bana i grönt. Gulflagg och Virtual Safety Car delar gult. Rödflagg och Safety Car delar rött.

## Krav {/* #requirements */}

- Aktivera livedata och välj [Track Status](/entities/track-status) och [Session Status](/entities/session-status).
- Välj en RGB-lampa eller ljusgrupp i Home Assistant.
- För valfria [WLED](https://kno.wled.ge/)-spellistor eller förval, exponera motsvarande entiteter i Home Assistant. Du kan också exponera kontroller för palett, intensitet och hastighet.

## Första fungerande installationen {/* #first-working-setup */}

1. [Importera blueprinten](#import-the-blueprint) och skapa en automation från den.
2. Välj dina Session Status- och Track Status-entiteter.
3. Välj en RGB-lampa. Behåll standardfärger och sessionsfaser för första testet.
4. Spara och verifiera sedan beteendet under en lämplig session eller kontrollerad replay. Granska villkor för närvaro, TV och tysta timmar innan automationen blir del av vardagsinstallationen.

Om lampan ändras före TV-bilden, [synka Live Delay med din sändning](/features/live-delay).

<FlagLegend />

För en anpassad installation, välj beteendet du vill ändra.

- [Källor och aktiva faser](#step-2--data-sources)
- [Ljusbeteende](#step-4--light-behavior), [flaggfärger](#step-6--flag-colors) och [larm](#step-7--alert-behavior)
- [Villkor för närvaro, TV och tysta timmar](#step-9--activation-conditions-optional)
- [WLED-spellistor och förval](#step-5--wled-advanced-optional)
- [Återställning efter sessionen](#step-10--session-end-behavior-optional) och [notifieringar](#step-11--notifications-optional)

## Importera blueprinten {/* #import-the-blueprint */}

[![Öppna din Home Assistant-instans och visa importdialogen med blueprinten förifylld.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fraw.githubusercontent.com%2FNicxe%2Ff1_sensor%2Fmain%2Fblueprints%2Ff1_track_status.yaml)

Eller gå till **Inställningar > Automationer och scener > Blueprints** och importera manuellt med adressen:

```text
https://raw.githubusercontent.com/Nicxe/f1_sensor/main/blueprints/f1_track_status.yaml
```

För att uppdatera en befintlig kopia, välj **Importera blueprint igen** i **Inställningar > Automationer och scener > Blueprints**. Uppdatering av F1 Sensor-integrationen uppdaterar inte tidigare importerade blueprints.

---


## Installation steg för steg {/* #step-by-step-setup */}

## Skapa automationen {/* #step-1--create-an-automation-from-the-blueprint */}

1. Gå till **Inställningar > Automationer och scener > Blueprints**
2. Hitta **F1 Sensor - Track Status Light (Modern)**
3. Klicka på **Skapa automation**

---

## Datakällor {/* #step-2--data-sources */}

Koppla blueprinten till rätt F1 Sensor-entiteter.
:::info[Hitta rätt entiteter]
Använd dokumentationens standard-`entity_id` när du söker, till exempel `sensor.f1_track_status`, `sensor.f1_session_status` och `sensor.f1_current_session`.

Visningsnamn kan vara översatta i Home Assistant. Om du har uppgraderat från en äldre version och redan har ett annat register-ID fortsätter du välja din befintliga entitet i stället för att döpa om den för att matcha dokumentationen.
:::

| Inställning | Beskrivning |
| --- | --- |
| **Session Status Sensor** | Välj `*_session_status`-sensorn. Den avgör när automationen är aktiv |
| **Track Status Sensor** | Välj `*_track_status`-sensorn. Den styr ljusfärgen |
| **Active Session Phases** | Lampan uppdateras bara när sessionen är i någon av dessa faser. Standard är `live` och `suspended` |
:::info[Sessionsfaser]
Sessionen går genom en följd av faser under en tävling. Under `pre`, `break`, `finished`, `finalised` och `ended` uppdateras inte lampan om du inte inkluderar faserna i den aktiva listan. Se [Session Status-värden](/entities/session-status) för hela listan.
:::

---

## Valfri sessionsavgränsning {/* #step-3--session-scope-optional */}

Begränsa automationen till särskilda sessionstyper, exempelvis bara lopp och kval medan träning ignoreras.

| Inställning | Beskrivning |
| --- | --- |
| **Enable Current Session Filter** | När aktiverat uppdateras lampan bara under valda sessionstyper. Avstängt som standard |
| **Current Session Sensor** | Välj `*_current_session`-sensorn. Krävs när filtret är aktiverat |
| **Allowed Current Sessions** | Vilka sessionstyper som ska aktivera lampan. Standard är alla sessioner |
:::info
När filtret är aktiverat kontrollerar automationen [Current Session](/entities/current-session)-sensorn för att avgöra om den ska köras. Om sessionstypen inte finns i tillåten lista blockeras ljusuppdateringar helt för sessionen.

Under avbrott eller paus kan Current Session med värdet `unknown` använda sin senaste sessionsetikett när behållna sessionsdetaljer matchar Session Status. En otillgänglig sensor eller detaljer från en annan session håller ljusuppdateringar blockerade. Behåll `suspended` i **Active Session Phases** för att följa röda flaggor under avbrott.
:::

---

## Ljusbeteende {/* #step-4--light-behavior */}

| Inställning | Beskrivning |
| --- | --- |
| **Light Entity** | Välj RGB-lampan eller gruppentiteten som ska följa banstatus |
| **Brightness** | Ljusstyrka i procent när lampan tänds. Standard är `100%` |
| **Transition Time** | Hur lång tid färgändringar tar i sekunder. Standard är `1s` |
| **Snapshot Light At Session Start** | Sparar aktuellt ljustillstånd när sessionen går in i aktiva faser. Används för att återställa lampan till läget före loppet när sessionen slutar. Standard är `on` |
| **Snapshot Before Alerts** | Sparar ljustillståndet före en YELLOW-, RED-, SC- eller VSC-uppdatering. Används för att återställa lampan när ett larm upphör. Standard är `on` |
:::info[Om ögonblicksbilder]
Ögonblicksbilder är tillfälliga scener som lagras i Home Assistant under sessionen. De låter blueprinten återställa lampan till exakt dess utseende före en incident – exempelvis din vanliga vardagsrumsscen när gulflaggen upphör. De tas bort automatiskt när sessionen slutar, om du inte stänger av **Delete Runtime Scenes On Session End** i slutinställningarna.
:::

---


## Flaggfärger {/* #step-6--flag-colors */}

Ange RGB-färg för varje banstatus. Inställningarna är hopfällda som standard och har lämpliga standardvärden.

| Banstatus | Standardfärg | När den visas |
| --- | --- | --- |
| **CLEAR** | Grön `[0, 255, 0]` | Normala tävlingsförhållanden |
| **YELLOW** | Gul `[255, 255, 0]` | Försiktighet, fara på banan |
| **RED** | Röd `[255, 0, 0]` | Sessionen stoppad |
| **VSC** | Gul `[255, 255, 0]` | Virtual Safety Car aktiverad |
| **SC** | Röd `[255, 0, 0]` | Safety Car ute |

---

## Larmbeteende {/* #step-7--alert-behavior */}

Konfigurera hur lampan beter sig vid flagglarm. YELLOW och RED delar en uppsättning alternativ, medan SC och VSC delar en annan. Alla inställningar i avsnittet är hopfällda som standard.

**Flash Interval** styr tiden mellan tända och släckta pulser i alla blinklägen.

### YELLOW och RED {/* #yellow-and-red */}

| Inställning | Beskrivning |
| --- | --- |
| **YELLOW/RED Mode** | Lampans beteende när YELLOW eller RED är aktiv |
| **YELLOW/RED Flash Duration** | Hur länge lampan blinkar innan den växlar till beteendet efter blinkning. Används bara i tidsbegränsat läge. Standard är `10s` |
| **YELLOW/RED After Timed Flash** | Vad lampan gör när tidsbegränsad blinkning slutar |

### SC och VSC {/* #sc-and-vsc */}

| Inställning | Beskrivning |
| --- | --- |
| **SC/VSC Mode** | Lampans beteende när SC eller VSC är aktiv |
| **SC/VSC Flash Duration** | Hur länge lampan blinkar innan den växlar till beteendet efter blinkning. Används bara i tidsbegränsat läge. Standard är `10s` |
| **SC/VSC After Timed Flash** | Vad lampan gör när tidsbegränsad blinkning slutar |

**Tillgängliga lägen:**

| Läge | Beteende |
| --- | --- |
| Steady color only | Lampan växlar till flaggfärgen utan att blinka |
| Flash for a duration then continue | Lampan blinkar under angiven tid och växlar sedan till inställningen efter blinkning |
| Flash continuously until status changes | Lampan fortsätter blinka tills banstatus ändras till något annat |

**Alternativ efter tidsbegränsad blinkning:**

| Alternativ | Beteende |
| --- | --- |
| Keep steady color | Lampan stannar på flaggfärgen |
| Restore pre-alert scene | Lampan återgår till tillståndet före larmet (kräver att **Snapshot Before Alerts** är aktiverat) |

---

## När banan blir fri {/* #step-8--clear-behavior */}

Konfigurera vad lampan gör när banstatus återgår till CLEAR. Avsnittet är hopfällt som standard.

| Inställning | Beskrivning |
| --- | --- |
| **CLEAR Mode** | Hur lampan reagerar när CLEAR tas emot |
| **CLEAR Restore Delay** | Hur länge lampan visar CLEAR-färgen före återställning. Används bara i läget för fördröjd återställning. Standard är `5s` |

**Tillgängliga lägen:**

| Läge | Beteende |
| --- | --- |
| Keep CLEAR color | Lampan växlar till CLEAR-färgen och stannar där |
| Restore pre-alert scene immediately | Lampan återgår till tillståndet före larmet och hoppar helt över CLEAR-färgen |
| CLEAR color then restore after delay | Lampan visar CLEAR-färgen kort och återgår sedan till tillståndet före larmet efter angiven fördröjning |
:::info
Återställningsalternativen kräver att **Snapshot Before Alerts** är aktiverat i avsnittet för ljusbeteende.
:::

---

## Valfria aktiveringsvillkor {/* #step-9--activation-conditions-optional */}

Alla angivna villkor måste uppfyllas innan lampan uppdateras. Alla är avstängda som standard.

| Inställning | Beskrivning |
| --- | --- |
| **Presence Devices** | Välj en eller flera enhetsspårare. Minst en måste vara hemma för att lampan ska uppdateras |
| **Media Player Gate** | Välj en mediespelare. Lampan uppdateras bara när spelaren är på, i vila eller spelar |
| **Enable Do Not Disturb Window** | Blockera ljusuppdateringar under ett särskilt tidsfönster |
| **DND Start Time** | När DND-fönstret börjar. Standard är `23:00` |
| **DND End Time** | När DND-fönstret slutar. Standard är `07:00`. Fönster över midnatt (till exempel 23:00–07:00) stöds |

---

## Valfritt beteende efter sessionen {/* #step-10--session-end-behavior-optional */}

Konfigurera vad som händer med lampan när sessionen lämnar de aktiva faserna. Avsnittet är hopfällt som standard.

| Inställning | Beskrivning |
| --- | --- |
| **End Delay** | Vänta så här många minuter efter sessionsslut innan slutåtgärden utförs. Standard är `0` |
| **End Action** | Vad som ska göras efter fördröjningen |
| **Neutral Color** | Färg som används när End Action är **Set neutral color**. Standard är vit |
| **Delete Runtime Scenes On Session End** | Tar bort tillfälliga scener för läget före lopp och larm från Home Assistant efter slutåtgärden. Standard är `on` |

**Alternativ för slutåtgärd:**

| Alternativ | Beteende |
| --- | --- |
| Keep current light state | Lampan stannar precis som den var när sessionen slutade |
| Turn off light | Lampan släcks |
| Set neutral color | Lampan växlar till en neutral färg som du väljer |
| Restore pre-race scene | Lampan återgår till tillståndet vid sessionsstart (kräver att **Snapshot Light At Session Start** är aktiverat) |

---

## Valfria notifieringar {/* #step-11--notifications-optional */}

Blueprinten kan också skicka notifieringar vid banstatusändringar och sessionsslut. Avsnittet är hopfällt och avstängt som standard.

| Inställning | Beskrivning |
| --- | --- |
| **Enable Notifications** | Huvudbrytare för alla notifieringsåtgärder |
| **Notify on Track Status Updates** | Skicka en notifiering varje gång banstatus ändras |
| **Notify on Session End** | Skicka en notifiering när sessionen lämnar aktiva faser |
| **Notification Actions** | Lägg till en eller flera Home Assistant-åtgärder för leverans |

**Tillgängliga mallvariabler i notifieringsåtgärder:**

| Variabel | Beskrivning |
| --- | --- |
| `{{ notification_title }}` | Färdig titel (`F1 Track Status` eller `F1 Session Ended`) |
| `{{ notification_message }}` | Färdigt meddelande som beskriver ändringen |
| `{{ notification_track_state }}` | Aktuell banstatus med versaler |
| `{{ notification_session_phase }}` | Aktuell sessionsfas med gemener |

---

## Valfri WLED-styrning {/* #step-5--wled-advanced-optional */}

Om lampan är en WLED-enhet kan du koppla bantillstånd direkt till WLED-spellistor eller förval i stället för vanliga RGB-färger. Det ger full kontroll över animationer, segment och paletter för varje flaggtillstånd. Avsnittet är hopfällt som standard.
:::info
WLED Advanced-läget gäller bara en enskild ljusentitet. Om ljusmålet är en grupp används vanligt ljusbeteende i stället.
:::

| Inställning | Beskrivning |
| --- | --- |
| **Enable WLED Advanced Mode** | Huvudbrytare för WLED-spellistor och förval. Avstängt som standard |
| **WLED Playlist Entity** | Valfritt. Välj WLED-spellistans `select`-entitet från samma enhet som mållampan |
| **WLED Preset Entity** | Valfritt. Välj WLED-förvalets `select`-entitet från samma enhet som mållampan |
| **WLED Palette Entity** | Valfri tillhörande `select`-entitet, bara för ögonblicksbild och återställning |
| **WLED Intensity Entity** | Valfri tillhörande `number`-entitet, bara för ögonblicksbild och återställning |
| **WLED Speed Entity** | Valfri tillhörande `number`-entitet, bara för ögonblicksbild och återställning |

Du kan konfigurera en spellisteentitet, en förvalsentitet eller båda. När båda är konfigurerade för samma bantillstånd har spellistan företräde framför förvalet.

### Spellistor och förval per tillstånd {/* #per-state-playlists-and-presets */}

Varje bantillstånd kan tilldelas en WLED-spellista och/eller ett förval efter namn. Namnet måste exakt matcha en befintlig spellista eller ett förval på WLED-enheten. Lämna ett fält tomt för att falla tillbaka på det andra alternativet eller normalt färg- och blinkbeteende för tillståndet.

| Inställning | Beskrivning |
| --- | --- |
| **Playlist — CLEAR** | Spellista som aktiveras när banan är fri |
| **Preset — CLEAR** | Förval som aktiveras när banan är fri (om ingen spellista är angiven) |
| **Playlist — YELLOW** | Spellista som aktiveras vid gul flagga |
| **Preset — YELLOW** | Förval som aktiveras vid gul flagga (om ingen spellista är angiven) |
| **Playlist — RED** | Spellista som aktiveras vid röd flagga |
| **Preset — RED** | Förval som aktiveras vid röd flagga (om ingen spellista är angiven) |
| **Playlist — VSC** | Spellista som aktiveras när Virtual Safety Car används |
| **Preset — VSC** | Förval som aktiveras när Virtual Safety Car används (om ingen spellista är angiven) |
| **Playlist — SC** | Spellista som aktiveras när Safety Car används |
| **Preset — SC** | Förval som aktiveras när Safety Car används (om ingen spellista är angiven) |
| **Playlist — Finished / Checkered Flag** | Spellista som visas när sessionen övergår till finished, före slutåtgärden |
| **Preset — Finished / Checkered Flag** | Förval som visas när sessionen övergår till finished, före slutåtgärden (om ingen spellista är angiven) |
| **Playlist — Session End Neutral** | Spellista som används när sessionens slutåtgärd är **Set neutral color** |
| **Preset — Session End Neutral** | Förval som används när sessionens slutåtgärd är **Set neutral color** (om ingen spellista är angiven) |
:::tip
Skapa först spellistor och förval i WLED:s webbgränssnitt och ange sedan exakt matchande namn i blueprinten. Både spellistor och förval kan innehålla egna effekter, färgpaletter, segmentlayouter och ljusstyrka – allt WLED stöder.
:::

---

## Testning {/* #testing */}

En tillståndsändring kan styra riktiga lampor och utlösa andra automationer. Använd en isolerad testinstallation med en testlampa eller vänta på en lämplig livesession. Kontrollera blinkinställningarna innan du börjar.

1. Hitta valda Session Status- och Track Status-entiteter under **Utvecklarverktyg → Tillstånd**. Anteckna deras ursprungliga tillstånd och attribut.
2. Sätt Session Status till en aktiv fas som `live`. Se till att närvaro-, medie-, tids- och övriga villkor tillåter automationen att köras.
3. Ändra Track Status från `CLEAR` till `YELLOW`. Med standardfärger bör lampan ändras från grön till gul. Kontrollera automationsspårningen om inget händer.
4. Återställ testentiteterna till ursprungliga tillstånd. Nästa integrationsuppdatering kan också ersätta ett manuellt tillstånd.

:::info
Giltiga banstatusvärden: `CLEAR`, `YELLOW`, `VSC`, `SC`, `RED`

Giltiga sessionsfasvärden: `pre`, `live`, `suspended`, `break`, `finished`, `finalised`, `ended`
:::

---

## Beteende {/* #behavior */}

Tre tillståndsutlösare bevakar banuppdatering, inträde i en aktiv sessionsfas och utträde ur aktiva faser. Under en aktiv fas följer lampan banstatus när konfigurerade villkor tillåter det.

När sessionen går in i aktiva faser sparas en valfri ögonblicksbild av ljustillståndet. Före varje YELLOW-, RED-, SC- eller VSC-uppdatering tas en annan valfri ögonblicksbild. De låter automationen återställa lampans tidigare tillstånd, antingen när ett larm upphör eller när sessionen slutar.

YELLOW, RED, SC och VSC stöder vardera tre lägen: fast färg, tidsbegränsad blinkning (blinka under viss tid och fortsätt sedan med fast färg eller återställning) eller kontinuerlig blinkning tills status ändras till något annat.

När CLEAR kommer kan lampan visa färgen för fri bana, återställa direkt till tillståndet före larmet eller visa färgen kort före återställning.

När WLED Advanced är aktiverat och en giltig spellista eller ett förval är konfigurerat för aktuell banstatus aktiveras det direkt på WLED-enheten i stället för vanlig färg- och blinklogik. När både spellista och förval är konfigurerade för samma tillstånd har spellistan företräde. Tillstånd utan spellista eller förval faller tillbaka på vanligt RGB-beteende. Tillhörande entiteter för palett, intensitet och hastighet inkluderas i ögonblicksbilder och återställningar så att hela WLED-tillståndet bevaras.

När sessionen övergår till finished och en WLED-spellista eller ett förval för avslut är konfigurerat aktiveras det kort före slutåtgärden. När sessionen lämnar aktiva faser körs konfigurerad slutåtgärd efter valfri fördröjning. Om en WLED-spellista eller ett förval för sessionsslut är konfigurerat och slutåtgärden är **Set neutral color** används det i stället för den neutrala färgen. Tillfälliga scener tas bort vid sessionsslut om **Delete Runtime Scenes On Session End** är aktiverat.

---

## Relaterat {/* #related */}

- [Track Status-sensor](/entities/track-status)
- [Session Status-sensor](/entities/session-status)
- [Live Delay](/features/live-delay)
- [Race Control Notifications-blueprint](/blueprints/race-control-notifications)
