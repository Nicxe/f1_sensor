---
id: track-status-light
title: "Laat een lamp de trackvlaggen volgen"
sidebar_label: Track Status Light
description: "Importeer de Track Status-blueprint, kies een RGB-lamp en configureer sessie- en aanwezigheidsvoorwaarden."
---

import {FlagLegend} from '@site/src/components/Docs';

<span id="track-status-light" />

Gebruik een RGB-lamp om de huidige vlag te zien terwijl je kijkt. Standaard is helder racen groen. Gele vlaggen en Virtual Safety Car delen geel. Rode vlaggen en Safety Car delen rood.

## Vereisten {/* #requirements */}

- Schakel live data in en selecteer [Track Status](/entities/track-status) en [Session Status](/entities/session-status).
- Kies een RGB-lamp of lichtgroep in Home Assistant.
- Voor optionele [WLED](https://kno.wled.ge/)-afspeellijsten of voorinstellingen, stel de overeenkomende entiteiten bloot in Home Assistant. Je kunt ook bedieningselementen voor palet, intensiteit en snelheid blootstellen.

## Eerste werkende opstelling {/* #first-working-setup */}

1. [Importeer de blueprint](#import-the-blueprint) en maak er een automatisering van.
2. Selecteer je Session Status- en Track Status-entiteiten.
3. Kies een RGB-lamp. Houd de standaardkleuren en sessiefasen aan voor de eerste test.
4. Sla op en controleer daarna het gedrag tijdens een geschikte sessie of gecontroleerde replay. Controleer aanwezigheid, tv- en stille-urenvoorwaarden voordat je de automatisering toevoegt aan je dagelijkse opstelling.

Als de lamp eerder verandert dan het tv-beeld, [kom Live Delay overeen met je uitzending](/features/live-delay).

<FlagLegend />

Kies voor een aangepaste opstelling het gedrag dat je wilt wijzigen.

- [Bronnen en actieve fasen](#step-2--data-sources)
- [Lichtgedrag](#step-4--light-behavior), [vlagkleuren](#step-6--flag-colors) en [waarschuwingen](#step-7--alert-behavior)
- [Aanwezigheids-, tv- en stille-urenvoorwaarden](#step-9--activation-conditions-optional)
- [WLED-afspeellijsten en voorinstellingen](#step-5--wled-advanced-optional)
- [Herstel aan het einde van de sessie](#step-10--session-end-behavior-optional) en [meldingen](#step-11--notifications-optional)

## De blueprint importeren {/* #import-the-blueprint */}

[![Open je Home Assistant-instantie en toon het dialoogvenster voor het importeren van een blueprint met een specifieke blueprint vooraf ingevuld.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fraw.githubusercontent.com%2FNicxe%2Ff1_sensor%2Fmain%2Fblueprints%2Ff1_track_status.yaml)

Of ga naar **Instellingen > Automatiseringen & scènes > Blueprints** en importeer handmatig via de URL:

```text
https://raw.githubusercontent.com/Nicxe/f1_sensor/main/blueprints/f1_track_status.yaml
```

Selecteer **Blueprint opnieuw importeren** in **Instellingen > Automatiseringen & scènes > Blueprints** om een bestaande kopie bij te werken. Het bijwerken van de F1 Sensor-integratie werkt eerder geïmporteerde blueprints niet bij.

---


## Stapsgewijze configuratie {/* #step-by-step-setup */}

## Maak de automatisering aan {/* #step-1--create-an-automation-from-the-blueprint */}

1. Ga naar **Instellingen > Automatiseringen & scènes > Blueprints**
2. Zoek **F1 Sensor - Track Status Light (Modern)**
3. Klik op **Automatisering maken**

---

## Gegevensbronnen {/* #step-2--data-sources */}

Koppel de blueprint aan de juiste F1 Sensor-entiteiten.
:::info[De juiste entiteiten vinden]
Gebruik de standaard `entity_id` uit de documentatie wanneer je zoekt, bijvoorbeeld `sensor.f1_track_status`, `sensor.f1_session_status` en `sensor.f1_current_session`.

Weergavenamen kunnen in Home Assistant worden vertaald. Als je hebt geüpgraded vanaf een oudere release en al een andere registry-id hebt, blijf dan je bestaande entiteit selecteren in plaats van te proberen deze te hernoemen zodat hij overeenkomt met de documentatie.
:::

| Instelling | Beschrijving |
| --- | --- |
| **Sessie-statussensor** | Selecteer de `*_session_status` sensor. Dit bepaalt wanneer de automatisering actief is |
| **Trackstatussensor** | Selecteer de `*_track_status` sensor. Deze stuurt de lichtkleur aan |
| **Actieve sessiefasen** | Het licht wordt alleen bijgewerkt wanneer de sessie zich in een van deze fasen bevindt. Standaard `live` en `suspended` |
:::info[Sessiefasen]
De sessie doorloopt tijdens een evenement een reeks fasen. Tijdens `pre`, `break`, `finished`, `finalised` en `ended` wordt het licht niet bijgewerkt, tenzij je die fasen opneemt in de actieve lijst. Zie [Session Status-waarden](/entities/session-status) voor de volledige lijst.
:::

---

## Optionele sessie-omvang {/* #step-3--session-scope-optional */}

Beperk de automatisering tot specifieke sessietypen, bijvoorbeeld alleen tijdens Race en Kwalificatie, terwijl je Practice-sessies negeert.

| Instelling | Beschrijving |
| --- | --- |
| **Filter voor huidige sessie inschakelen** | Wanneer ingeschakeld, wordt het licht alleen bijgewerkt tijdens de geselecteerde sessietypen. Standaard uitgeschakeld |
| **Sensor huidige sessie** | Selecteer de `*_current_session` sensor. Vereist wanneer het filter is ingeschakeld |
| **Toegestane huidige sessies** | Welke sessietypen het licht moeten activeren. Standaard alle sessies |
:::info
Wanneer dit filter is ingeschakeld, controleert de automatisering de [Sensor huidige sessie](/entities/current-session) om te bepalen of deze moet worden uitgevoerd. Als het sessietype niet in de toegestane lijst staat, worden lichtupdates voor die sessie volledig onderdrukt.

Tijdens een onderbreking of pauze kan een `unknown` huidige sessie zijn laatste sessielabel gebruiken wanneer de bewaarde sessiedetails overeenkomen met Session Status. Een onbeschikbare sensor of details van een andere sessie zorgen ervoor dat lichtupdates geblokkeerd blijven. Houd `suspended` in **Actieve sessiefasen** om rode vlaggen tijdens onderbrekingen te volgen.
:::

---

## Lichtgedrag {/* #step-4--light-behavior */}

| Instelling | Beschrijving |
| --- | --- |
| **Lichtentiteit** | Selecteer de RGB-lamp of groepentiteit die de trackstatus moet volgen |
| **Helderheid** | Helderheidspercentage wanneer het licht aangaat. Standaard `100%` |
| **Overgangstijd** | Hoe lang kleurveranderingen duren in seconden. Standaard `1s` |
| **Licht vastleggen bij sessiestart** | Slaat de huidige lichtstatus op wanneer de sessie actieve fasen ingaat. Wordt gebruikt om het licht aan het einde van de sessie terug te zetten naar de staat van vóór de race. Standaard `on` |
| **Vastleggen vóór waarschuwingen** | Slaat de lichtstatus op vóór een YELLOW-, RED-, SC- of VSC-update. Wordt gebruikt om het licht te herstellen nadat een waarschuwing is opgeheven. Standaard `on` |
:::info[Over snapshots]
Snapshots zijn tijdelijke scènes die in Home Assistant worden opgeslagen voor de duur van de sessie. Ze stellen de blueprint in staat om je licht exact terug te zetten naar hoe het eruitzag vóór een incident — bijvoorbeeld terug naar je normale woonkamer-scène zodra een gele vlag wordt opgeheven. Ze worden automatisch verwijderd wanneer de sessie eindigt, tenzij je **Delete Runtime Scenes On Session End** uitschakelt in de instellingen voor het einde van de sessie.
:::

---


## Vlagkleuren {/* #step-6--flag-colors */}

Stel de RGB-kleur voor elke baanstatus in. Deze instellingen zijn standaard ingeklapt en worden geleverd met verstandige standaardwaarden.

| Baanstatus | Standaardkleur | Wanneer het verschijnt |
| --- | --- | --- |
| **VRIJ** | Groen `[0, 255, 0]` | Normale raceomstandigheden |
| **GEEL** | Geel `[255, 255, 0]` | Waarschuwing, gevaar op de baan |
| **ROOD** | Rood `[255, 0, 0]` | Sessie gestopt |
| **VSC** | Geel `[255, 255, 0]` | Virtuele Safety Car ingezet |
| **SC** | Rood `[255, 0, 0]` | Safety Car ingezet |

---

## Waarschuwingsgedrag {/* #step-7--alert-behavior */}

Configureer hoe het licht zich gedraagt tijdens vlagwaarschuwingen. YELLOW en RED delen één set opties, terwijl SC en VSC een andere set delen. Alle instellingen in dit gedeelte zijn standaard ingeklapt.

**Flash Interval** bepaalt de tijd tussen aan- en uitpulsen voor elke knippermodus.

### YELLOW en RED {/* #yellow-and-red */}

| Instelling | Beschrijving |
| --- | --- |
| **YELLOW/RED-modus** | Hoe het licht zich gedraagt wanneer YELLOW of RED actief is |
| **YELLOW/RED-knipperduur** | Hoe lang het licht knippert voordat het overschakelt naar het gedrag na het knipperen. Alleen gebruikt in de getimede modus. Standaard ingesteld op `10s` |
| **YELLOW/RED na getimede knippering** | Wat het licht doet nadat het getimede knipperen eindigt |

### SC en VSC {/* #sc-and-vsc */}

| Instelling | Beschrijving |
| --- | --- |
| **SC/VSC-modus** | Hoe het licht zich gedraagt wanneer SC of VSC actief is |
| **SC/VSC-knipperduur** | Hoe lang het licht knippert voordat het overschakelt naar het gedrag na het knipperen. Alleen gebruikt in de getimede modus. Standaard ingesteld op `10s` |
| **SC/VSC na getimede knippering** | Wat het licht doet nadat het getimede knipperen eindigt |

**Beschikbare modi:**

| Modus | Gedrag |
| --- | --- |
| Alleen vaste kleur | Licht schakelt over naar de vlagkleur zonder te knipperen |
| Knipperen gedurende een bepaalde tijd en daarna doorgaan | Licht knippert gedurende de geconfigureerde tijd en schakelt daarna over naar de instelling na het knipperen |
| Blijf continu knipperen totdat de status verandert | Licht blijft knipperen totdat de trackstatus verandert |

**Na opties voor tijdgebonden knipperen:**

| Optie | Gedrag |
| --- | --- |
| Vaste kleur behouden | Licht blijft op de vlagkleur |
| Herstel de scène vóór de waarschuwing | Licht wordt hersteld naar de toestand waarin het verkeerde voordat de waarschuwing begon (vereist dat **Snapshot Before Alerts** is ingeschakeld) |

---

## Wanneer de track weer vrij is {/* #step-8--clear-behavior */}

Configureer wat het licht doet wanneer de trackstatus terugkeert naar CLEAR. Deze sectie is standaard samengevouwen.

| Instelling | Beschrijving |
| --- | --- |
| **CLEAR-modus** | Hoe het licht reageert wanneer CLEAR wordt ontvangen |
| **CLEAR-herstelvertraging** | Hoe lang het licht de CLEAR-kleur weergeeft voordat het wordt hersteld. Alleen gebruikt in de uitgestelde herstelmodus. Standaard ingesteld op `5s` |

**Beschikbare modi:**

| Modus | Gedrag |
| --- | --- |
| CLEAR-kleur behouden | Licht schakelt over naar de CLEAR-kleur en blijft daar |
| Herstel de scène vóór de waarschuwing onmiddellijk | Licht wordt hersteld naar de toestand waarin het verkeerde vóór de waarschuwing, waarbij de CLEAR-kleur volledig wordt overgeslagen |
| CLEAR-kleur en daarna herstellen na vertraging | Licht toont kort de CLEAR-kleur en herstelt daarna naar de toestand vóór de waarschuwing na de geconfigureerde vertraging |
:::info
De herstelopties vereisen dat **Snapshot Before Alerts** is ingeschakeld in de sectie Lichtgedrag.
:::

---

## Optionele activeringsvoorwaarden {/* #step-9--activation-conditions-optional */}

Deze optionele voorwaarden moeten allemaal slagen voordat het licht wordt bijgewerkt. Standaard zijn ze allemaal uitgeschakeld.

| Instelling | Beschrijving |
| --- | --- |
| **Aanwezigheidsapparaten** | Selecteer een of meer apparaattrackers. Ten minste één moet thuis zijn om het licht bij te werken |
| **Mediaplayer-gate** | Selecteer een mediaspeler. Het licht wordt alleen bijgewerkt wanneer de speler aan staat, inactief is of afspeelt |
| **Niet storen-venster inschakelen** | Lichtupdates blokkeren tijdens een specifiek tijdvenster |
| **Begintijd DND** | Wanneer het DND-venster begint. Standaard `23:00` |
| **Eindtijd DND** | Wanneer het DND-venster eindigt. Standaard `07:00`. Vensters die de nacht overspannen (bijv. 23:00–07:00) worden ondersteund |

---

## Optioneel gedrag aan het einde van de sessie {/* #step-10--session-end-behavior-optional */}

Stel in wat er met het licht gebeurt nadat de sessie de actieve fasen verlaat. Deze sectie is standaard samengevouwen.

| Instelling | Beschrijving |
| --- | --- |
| **Vertraging einde** | Wacht dit aantal minuten nadat de sessie eindigt voordat de eindactie wordt toegepast. Standaard `0` |
| **Eindactie** | Wat er na de vertraging moet gebeuren |
| **Neutrale kleur** | Kleur gebruikt wanneer Eindactie is ingesteld op **Set neutrale kleur**. Standaard wit |
| **Runtime-scènes verwijderen bij het einde van de sessie** | Verwijdert de tijdelijke pre-race- en pre-alert-scènes uit Home Assistant nadat de eindactie is uitgevoerd. Standaard `on` |

**Opties voor eindactie:**

| Optie | Gedrag |
| --- | --- |
| Huidige lichtstatus behouden | Het licht blijft precies zoals het was toen de sessie eindigde |
| Licht uitschakelen | Het licht gaat uit |
| Neutrale kleur instellen | Het licht schakelt naar een neutrale kleur naar keuze |
| Pre-race-scène herstellen | Het licht keert terug naar de status waarin het zich bevond toen de sessie begon (vereist dat **Snapshot Light At Session Start** is ingeschakeld) |

---

## Optionele meldingen {/* #step-11--notifications-optional */}

De blueprint kan ook meldingen sturen bij wijzigingen in de trackstatus en bij het einde van de sessie. Deze sectie is standaard samengevouwen en uitgeschakeld.

| Instelling | Beschrijving |
| --- | --- |
| **Meldingen inschakelen** | Hoofdschakelaar voor alle meldingsacties |
| **Melden bij updates van trackstatus** | Stuur een melding elke keer dat de trackstatus verandert |
| **Melden bij einde van sessie** | Stuur een melding wanneer de sessie de actieve fasen verlaat |
| **Meldingsacties** | Voeg een of meer Home Assistant-acties toe voor aflevering |

**Beschikbare sjabloonvariabelen in meldingsacties:**

| Variabele | Beschrijving |
| --- | --- |
| `{{ notification_title }}` | Vooraf samengestelde titel (`F1 Track Status` of `F1 Session Ended`) |
| `{{ notification_message }}` | Vooraf samengesteld bericht dat de wijziging beschrijft |
| `{{ notification_track_state }}` | Huidige trackstatus in hoofdletters |
| `{{ notification_session_phase }}` | Huidige sessiefase in kleine letters |

---

## Optionele WLED-besturing {/* #step-5--wled-advanced-optional */}

Als je lamp een WLED-apparaat is, kun je trackstatussen rechtstreeks toewijzen aan WLED-afspeellijsten of voorinstellingen in plaats van gewone RGB-kleuren te gebruiken. Dit geeft je volledige controle over animaties, segmenten en paletten voor elke vlagstatus. Deze sectie is standaard samengevouwen.
:::info
WLED Geavanceerde modus is alleen van toepassing op één lichtentiteit. Als het lichtdoel een groep is, wordt in plaats daarvan het normale lichtgedrag gebruikt.
:::

| Instelling | Beschrijving |
| --- | --- |
| **WLED Geavanceerde modus inschakelen** | Hoofdschakelaar voor WLED-afspeellijst- en voorinstellingsbesturing. Standaard uitgeschakeld |
| **WLED-afspeellijstentiteit** | Optioneel. Selecteer de WLED-afspeellijst`select`entiteit van hetzelfde apparaat als de doelverlichting |
| **WLED-voorinstellingentiteit** | Optioneel. Selecteer de WLED-voorinstelling`select`entiteit van hetzelfde apparaat als de doelverlichting |
| **WLED-paletentiteit** | Optionele begeleidende `select`-entiteit, alleen gebruikt voor snapshot en herstel |
| **WLED-intensiteitentiteit** | Optionele begeleidende `number`-entiteit, alleen gebruikt voor snapshot en herstel |
| **WLED-snelheidentiteit** | Optionele begeleidende `number`-entiteit, alleen gebruikt voor snapshot en herstel |

Je kunt een afspeellijstentiteit, een voorinstellingentiteit of beide configureren. Wanneer beide zijn geconfigureerd voor dezelfde trackstatus, heeft de afspeellijst voorrang boven de voorinstelling.

### Afspeellijsten en voorinstellingen per status {/* #per-state-playlists-and-presets */}

Aan elke trackstatus kan een WLED-afspeellijst en/of voorinstelling op naam worden toegewezen. De naam moet exact overeenkomen met een bestaande afspeellijst of voorinstelling op het WLED-apparaat. Laat een veld leeg om terug te vallen op de andere optie of het normale kleur- en knippergedrag voor die status.

| Instelling | Beschrijving |
| --- | --- |
| **Afspeellijst — CLEAR** | Afspeellijst geactiveerd wanneer de track vrij is |
| **Voorinstelling — CLEAR** | Voorinstelling geactiveerd wanneer de track vrij is (gebruikt als er geen afspeellijst is ingesteld) |
| **Afspeellijst — YELLOW** | Afspeellijst geactiveerd bij een gele vlag |
| **Voorinstelling — YELLOW** | Voorinstelling geactiveerd bij een gele vlag (gebruikt als er geen afspeellijst is ingesteld) |
| **Playlist — ROOD** | Playlist geactiveerd bij een rode vlag |
| **Voorinstelling — ROOD** | Voorinstelling geactiveerd bij een rode vlag (gebruikt als er geen playlist is ingesteld) |
| **Playlist — VSC** | Playlist geactiveerd wanneer de Virtuele Safety Car wordt ingezet |
| **Voorinstelling — VSC** | Voorinstelling geactiveerd wanneer de Virtuele Safety Car wordt ingezet (gebruikt als er geen playlist is ingesteld) |
| **Playlist — SC** | Playlist geactiveerd wanneer de Safety Car wordt ingezet |
| **Voorinstelling — SC** | Voorinstelling geactiveerd wanneer de Safety Car wordt ingezet (gebruikt als er geen playlist is ingesteld) |
| **Playlist — Voltooid / Geblokte vlag** | Playlist getoond wanneer de sessie overgaat naar voltooid, voordat de eindactie wordt uitgevoerd |
| **Voorinstelling — Voltooid / Geblokte vlag** | Voorinstelling getoond wanneer de sessie overgaat naar voltooid, voordat de eindactie wordt uitgevoerd (gebruikt als er geen playlist is ingesteld) |
| **Playlist — Sessie-einde neutraal** | Playlist gebruikt wanneer de sessie-eindeactie **Set neutral color** |
| **Voorinstelling — Sessie-einde neutraal** | Voorinstelling gebruikt wanneer de sessie-eindeactie **Set neutral color** is (gebruikt als er geen playlist is ingesteld) |
:::tip
Maak eerst je playlists en voorinstellingen aan in de WLED-webinterface en voer daarna in de blueprint exact de overeenkomende naam in. Zowel playlists als voorinstellingen kunnen aangepaste effecten, kleurpaletten, segmentindelingen en helderheid bevatten — alles wat WLED ondersteunt.
:::

---

## Testen {/* #testing */}

Een statuswijziging kan echte lampen aansturen en andere automatiseringen triggeren. Gebruik een geïsoleerde testopstelling met een testlamp, of wacht op een geschikte live-sessie. Controleer eventuele flitsinstellingen voordat je begint.

1. Zoek in **Developer tools → States** de geselecteerde entiteiten voor Sessie-status en Track-status. Noteer hun oorspronkelijke staten en attributen.
2. Stel Sessie-status in op een actieve fase zoals `live`. Zorg ervoor dat aanwezigheid, media, tijd en andere voorwaarden de automatisering laten uitvoeren.
3. Wijzig Track-status van `CLEAR` naar `YELLOW`. Met standaardkleuren zou de lamp van groen naar geel moeten veranderen. Controleer de automatiseringstrace als er niets verandert.
4. Zet de testentiteiten terug naar hun oorspronkelijke staten. De volgende integratie-update kan ook een handmatige status vervangen.

:::info
Geldige waarden voor track-status: `CLEAR`, `YELLOW`, `VSC`, `SC`, `RED`

Geldige waarden voor sessiefase: `pre`, `live`, `suspended`, `break`, `finished`, `finalised`, `ended`
:::

---

## Gedrag {/* #behavior */}

Drie statustriggers bewaken een track-update, het ingaan van een actieve sessiefase en het verlaten van de actieve fasen. Tijdens een actieve fase volgt de lamp de track-status wanneer de geconfigureerde voorwaarden dat toestaan.

Wanneer een sessie actieve fasen ingaat, wordt optioneel een momentopname van de lampstatus opgeslagen. Voor elke YELLOW-, RED-, SC- of VSC-update wordt nog een optionele momentopname gemaakt. Met deze momentopnamen kan de automatisering de lamp herstellen naar de vorige status — ofwel nadat een waarschuwing is opgeheven, of wanneer de sessie eindigt.

YELLOW, RED, SC en VSC ondersteunen elk drie modi: een vaste kleur, flitsen met timer (flits gedurende een ingestelde duur en ga daarna verder met ofwel vast of een herstel), of continu flitsen totdat de status verandert.

Wanneer de status CLEAR binnenkomt, kan de lamp de clear-kleur tonen, direct terugkeren naar de toestand vóór de waarschuwing, of de clear-kleur kort tonen voordat wordt hersteld.

Wanneer WLED Advanced mode is ingeschakeld en voor de huidige trackstatus een geldige playlist of voorinstelling is geconfigureerd, wordt deze direct op het WLED-apparaat geactiveerd in plaats van de normale kleur- en flitslogica te gebruiken. Wanneer zowel een playlist als een voorinstelling voor dezelfde status zijn geconfigureerd, krijgt de playlist voorrang. Staten waarvoor noch een playlist noch een voorinstelling is geconfigureerd, vallen terug op het standaard RGB-gedrag. De bijbehorende entiteiten voor palet, intensiteit en snelheid worden opgenomen in momentopnamen en herstelacties, zodat de volledige WLED-status behouden blijft.

Wanneer de sessie overgaat naar de voltooide fase en er een WLED-afspeellijst of voorinstelling voor voltooiing is geconfigureerd, wordt deze kort geactiveerd voordat de eindactie wordt uitgevoerd. Wanneer de sessie de actieve fasen verlaat, wordt de geconfigureerde eindactie uitgevoerd na een optionele vertraging. Als er een WLED-afspeellijst of voorinstelling voor het einde van de sessie is geconfigureerd en de eindactie **Set neutral color** is, wordt deze gebruikt in plaats van de neutrale kleur. Tijdelijke scènes worden aan het einde van de sessie verwijderd als **Delete Runtime Scenes On Session End** is ingeschakeld.

---

## Gerelateerd {/* #related */}

- [Track Status-sensor](/entities/track-status)
- [Session Status-sensor](/entities/session-status)
- [Live Delay](/features/live-delay)
- [Race Control-meldingen blauwdruk](/blueprints/race-control-notifications)
