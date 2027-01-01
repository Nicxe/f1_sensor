---
id: timing
title: "Timing lezen en configureren"
sidebar_label: Timing
description: "Kies timingkolommen, push-laps, kwalificatievergelijkingen en coureurdetails in de F1 Sensor-kaart."
toc_max_heading_level: 3
---

import {Figure} from '@site/src/components/Docs';

Volg rondetijden van een coureur in training, kwalificatie of een race. [Schakel live timing in](/features/live-timing) voor een live sessie of [laad een replay](/features/replay-mode) met timinggegevens.

## De Timing-module toevoegen {/* #add-the-timing-module */}

1. Bewerk een **F1 Sensor**-kaart en kies **Module toevoegen → Timing**. Voor een nieuwe kaart kun je ook kiezen voor **Volg de sessie**.
2. Behoud het sessieprofiel voor je eerste weergave. Gebruik **Inhoud en kolommen** om de velden te wijzigen.
3. Sla de kaart op. Coureurrijen verschijnen zodra de timing binnenkomt. Probeer tussen sessies **Voorbeeldgegevens** in de editor.

<Figure src="/img/cards/examples/replay-timing.png" width={782} height={618} alt="Ronde 40 met zeven coureurs, onderlinge verschillen, laatste en beste rondetijden, bandencompounds en het aantal rondes op de banden." caption="Lees in deze replay de rij van ANT van links naar rechts. To leader toont een achterstand van 4,774 seconden. Ahead toont het verschil van 1,363 seconden met PIA." />

De kaart vraagt timing automatisch op. Je hebt alleen de [Driver Positions-entiteit](/entities/driver-positions) nodig voor gebruik zoals een sjabloon of automatisering.

<details>
<summary>Waarom zie ik Race Control maar geen timingrijen?</summary>

De twee modules ontvangen verschillende gegevens. Controleer de sessie en de geselecteerde coureurs. Probeer tijdens een replay een punt met getimede ronden. Controleer tijdens een live sessie [de timingfeed](/help/overview#no-live-updates).

<Figure src="/img/cards/f1-sensor-replay-session.png" width={309} height={720} alt="Overzicht van de eerste vrije training en berichten van Race Control, met daartussen een lege sectie Timing." caption="Timing behoudt je instellingen terwijl de module op sessiegegevens wacht." />

</details>

## Kolommen kiezen {/* #choose-columns */}

Timing kan een sessieprofiel volgen of je geselecteerde kolommen gebruiken. Als je je eigen timingkolommen kiest, blijven ze als een aangepaste selectie behouden. Een module die aan een coureur is vastgepind, behoudt die coureur wanneer je de algemene focus van de kaart wijzigt.

Kies in **Inhoud en kolommen** **Positie** voor alleen de positie of **Positie + verschil** om gewonnen of verloren plaatsen ten opzichte van de startopstelling voor dezelfde race of sprint op te nemen. Als je de ene kiest, vervangt die de andere op dezelfde kolomlocatie. **Positie** is de standaardinstelling. De verschilwaarde gebruikt ▲ voor gewonnen plaatsen, ▼ voor verloren plaatsen en een streepje voor geen verandering. Bij een ontbrekende verwijzing naar de startpositie verschijnt ook een streepje; de beschrijving legt uit dat de verwijzing niet beschikbaar is. Dezelfde kolomkeuzes zijn beschikbaar in **Coureurgegevens**.

Live vergelijkingen gebruiken de bevestigde startopstelling voor dezelfde race of sprint. Replay gebruikt expliciete startposities die voor die sessie zijn vastgelegd en opnieuw zijn opgebouwd voor de huidige afspeelpositie. Als de opname die verwijzing mist, blijft het verschil onbekend.

## Push-laps volgen {/* #follow-push-laps */}

Open in een **Timing**-module **Module-opties** en kies **Push-laps** om
coureurs te volgen die waarschijnlijk een snelle poging doen tijdens training, kwalificatie of
sprintkwalificatie.

| Instelling | Wat je ziet |
| --- | --- |
| Uit | Je gebruikelijke timingtabel en sortering. Dit is de standaardinstelling. |
| Eerst push-laps | Waarschijnlijke push-laps verschijnen in een groep boven de andere coureurs. De resterende rijen behouden je gekozen sortering. |
| Alleen push-laps | Alleen waarschijnlijke push-laps en hun kort behouden resultaten worden weergegeven. Dupliceer een Timing-module om een apart compact paneel te maken. |

Push-laps worden gesorteerd op voortgang rond de huidige ronde, waarbij de coureur
die het dichtst bij de volgende passage over de finishlijn ligt, eerst komt. De positiekolom toont nog steeds
de classificatie van de coureur. Timing- en minisectorpassages geven een
benaderde volgorde op de baan; het is geen exacte positiemeting. Coureur- en
teamselecties blijven van kracht, en push-laps worden geselecteerd vóór de rijlimiet.

De kaart maakt onderscheid tussen een mogelijke push-lap en een sterkere inschatting van het tempo.
Gemarkeerde pogingen tonen alleen ontvangen sectoren van de huidige poging;
eerdere rondetijden vullen de resterende sectoren niet in.
Nadat een gemarkeerde ronde is voltooid, blijft het resultaat nog kort zichtbaar. Een coureur
die vertraagt of de pits inrijdt, verlaat de actieve groep. Als er geen
huidige pogingen zijn, legt de kaart dit apart uit van ontbrekende timinggegevens.

De kaart baseert de inschatting op actuele timinggegevens en vergelijkbare recente sectortijden.
Daaruit kan de kaart niet afleiden wat de coureur van plan is, hoeveel brandstof er in de auto zit of welk trainingsprogramma de coureur volgt.
Vroege pogingen, veranderend weer en onvolledige gegevens kunnen de beoordeling minder zeker maken.
Een push-lap hoeft geen groene of paarse sector te bevatten.

Live Delay, No Spoiler en replay gelden voor de beoordeling en de weergegeven
tijdsmeting samen. Na het doorspoelen of opnieuw verbinden kan de kaart nieuwe rondegegevens nodig hebben om een coureur te markeren. De push-instelling verandert
de sortering voor race of sprint-race niet.

## Vergelijk een push-lap met de beste kwalificatie-ronde {/* #compare-a-push-lap-with-the-best-qualifying-lap */}

Kies **Push laps first** of **Push laps only**, en schakel daarna **Show difference
to best lap** onder **Push laps** in. Deze optionele instelling is standaard uitgeschakeld
en is alleen van toepassing op kwalificatie en sprintkwalificatie.

De kolommen S1, S2 en S3 tonen een getekend verschil onder elke ontvangen sectortijd.
S1 vergelijkt de eerste sector, S2 vergelijkt de gecombineerde eerste twee sectoren,
en S3 vergelijkt de hele ronde. Zo betekent **−0.008** na S1 dat de coureur
op dat punt 0,008 seconden voor ligt op de referentie. **+0.357** na S2 betekent
dat de coureur na twee sectoren 0,357 seconden achter ligt. Het verschil blijft
ongewijzigd tussen de sectorpassages.

Verschillen gebruiken neutrale tekst met expliciete min- of plustekens. Kleuren voor sectortijden
behouden hun bestaande betekenis: persoonlijk beste, geregistreerde tijd en snelste
overall.

De referentie is de snelste geldige voltooide ronde in het huidige kwalificatiegedeelte,
zoals Q2 of SQ2, over alle coureurs. De coureur en tijd worden onder
het push-label weergegeven. Elke poging behoudt dezelfde referentie tot aan de finish, tenzij
die referentie ongeldig wordt. De volgende poging kan een nieuw verbeterde beste tijd gebruiken.
Dit gebruikt de sectoren van één daadwerkelijke ronde; het combineert geen afzonderlijke sectortijden tot een theoretische ronde. Filteren op coureur en team verandert de
referentie niet.

Het uiteindelijke verschil blijft bij de kort weergegeven voltooide poging.
Ontbrekende referentiesectoren, gecorrigeerde of verwijderde tijden en onvolledige gegevens
na het verbinden of zoeken tonen **—** in plaats van een geschat verschil.
De optie werkt ook met **S1 with minisectors**, **S2 with minisectors** en
**S3 with minisectors**; verschillen worden alleen bijgewerkt op sectorgrenzen.

## Vergelijk trainingstijden {/* #compare-practice-lap-times */}

Voeg in een **Timing**-module **Gap to fastest lap** (`best_lap_gap`) toe aan je
geselecteerde kolommen. Tijdens de training toont het de beste ronde van elke coureur ten opzichte van
de snelste geldige beste ronde van de sessie, bijvoorbeeld `+0.412`. De snelste
tijd toont `0.000`; coureurs zonder geldige beste tijd tonen `—`.

De kaart geeft de voorkeur aan het tijdverschil dat door live timing wordt aangeleverd. Wanneer die niet beschikbaar is, wordt
het verschil berekend uit de huidige geldige beste tijden van de timingbron.
Het selecteren van één coureur of team blijft nog steeds vergelijken met de hele sessie. Verwijderde
of bijgewerkte beste tijden werken de vergelijking bij; oude waargenomen ronden worden niet gebruikt
om een verwijderde tijd te herstellen.

Deze optionele kolom is beschikbaar voor vrije trainingen in live timing en replay. Hij
vervangt geen raceverschillen of het kwalificatieverschil van het huidige onderdeel. Bestaande timingprofielen en opgeslagen kolommen blijven ongewijzigd.

## Coureurdetails vergelijken {/* #compare-driver-details */}

Open **Driver details** in een Timing-module om informatie te kiezen die verschijnt wanneer je een coureur selecteert. Deze keuzes zijn onafhankelijk van **Content and columns**. De eerste detailvelden zijn Beste ronde, Bandenslijtage en Status. Je kunt andere Timing-velden kiezen, waaronder S1-, S2- en S3-minisectoren, zonder ze aan de tabel toe te voegen. Minisectorgegevens worden alleen opgevraagd zolang een geselecteerde coureur die nodig heeft.

Selecteer een coureur om direct onder die coureur in de Timing-tabel een detailrij uit te vouwen. Je kunt meerdere coureurs tegelijk openen, en de details van elke coureur blijven aan hun rij gekoppeld terwijl de volgorde verandert. Selecteer dezelfde coureur opnieuw om die rij te sluiten, of gebruik **Close all driver details** boven de tabel. Je selectie is tijdelijk en hoort bij deze Timing-module. Het verandert de coureursfocus van de kaart niet. Het wijzigen van sessie- of replaycontext wist de selectie.

Velden die al als tabelkolommen worden weergegeven, worden weggelaten uit de detailpanelen. **Recent laps in driver details** kunnen oudere voltooide ronden bevatten zonder de ronden te herhalen die al als tabelkolommen worden getoond. Als de gekozen detailvelden en ronden niets aan de tabel toevoegen, zijn de coureurnamen geen uitklapknoppen. Wis **Show driver details** om ze expliciet uit te schakelen. Ontbrekende waarden blijven ontbrekend; de kaart schat geen minisectortijden.

Gebruik **Show text below times** om het rondenummer, het kwalificatieonderdeel en andere ondersteunende tekst onder timingwaarden te verbergen. Gebruik **Show time status icon** om de pijl, stip of het vierkant in een timingwaarde te verbergen. Deze keuzes gelden onafhankelijk voor Laatste ronde, Beste ronde, sectortijden, gecombineerde sector- en minisectorvelden, kwalificatietijden en rondevergelijkingen in die Timing-module.


## Recente rondekolommen {/* #recent-lap-columns */}

Stel **Recent lap columns** in onder **Module options** van de Timing-module om de nieuwste 1–30 voltooide ronden rechtstreeks in de timingtabel te vergelijken. De standaardwaarde is 0, waardoor deze kolommen verborgen blijven. Elke kolom is gelabeld met zijn rondenummer; een streepje betekent dat er voor die coureur en ronde geen bruikbare tijd beschikbaar is.

## Lees timingkleuren en symbolen {/* #read-timing-colors-and-symbols */}

Open **Accessibility and timing colors** om timingkleuren en de bijbehorende signalen aan te passen. Kleur is slechts één deel van de betekenis.

| Signaal | Betekenis |
| --- | --- |
| Paars en ruit | Snelste algemeen. |
| Groen en cirkel | Persoonlijk record. |
| Geel en vierkant | Een geregistreerde tijd. Geel betekent niet langzamer dan de vorige ronde. |
| Neutrale waarde van de vorige ronde | De waarde hoort bij de eerdere ronde met het label. |
| Pijl omlaag met een negatieve rondedelta | Een snellere ronde dan de genoemde referentieronde. |
| Pijl omhoog met een positieve rondedelta | Een langzamere ronde dan de genoemde referentieronde. |
| Positiepijl | Een positieverandering ten opzichte van de genoemde vergelijking, geen verandering in rondetijd. |

De standaard sectorweergave houdt waarden van dezelfde ronde bij elkaar. De **Latest sectors, with lap labels**-optie kan de meest recent aangeleverde sectoren mixen; de afzonderlijke rondenummers zijn in die weergave belangrijk. Een theoretische ronde is de som van de beste persoonlijke sectoren en kan verschillende ronden combineren.

Ook bij minisectoren zie je dezelfde paarse ruit, groene cirkel en hetzelfde gele vierkant. Geel betekent dat de aanbieder het segment als geregistreerd heeft gemarkeerd zonder een
persoonlijke of algemene beste status. Het bewijst niet dat het segment langzamer was
dan de voorafgaande ronde van de coureur. Reset-, speciale, ontbrekende en niet-herkende bronstatussen blijven neutraal in plaats van een veronderstelde betekenis te krijgen. Zet de
statuslegenda van de Minisectors-module aan wanneer je de uitleg naast de gegevens wilt.

Minisectorstatus is kortstondige dashboardgegevens en kan meerdere keren per
seconde worden bijgewerkt voor alle coureurs. Het wordt alleen geleverd terwijl een zichtbare modulaire kaart het nodig heeft
en wordt niet beschikbaar gemaakt als Home Assistant-sensorstatus. Dit voorkomt het vullen van Recorder
of het verzenden van een complete timingtabel voor elke kleine wijziging. Het betekent ook dat de minisectorstatus bedoeld is voor de F1 Sensor-kaart in plaats van voor op entiteiten gebaseerde automatiseringen.

Aangepaste kleuren kunnen je helpen de timingstatussen van elkaar te onderscheiden. Zorg dat symbolen of tekst beschikbaar blijven en controleer zowel lichte als donkere thema’s. Hoog contrast, minder beweging en leesbare tekstalternatieven maken deel uit van de bedieningselementen van de kaart; geautomatiseerde controles alleen bewijzen niet dat alles compatibel is met elke schermlezer of elk apparaat.

Track Map verplaatst coureurmarkeringen vloeiend tussen opeenvolgende live- of replayposities. De markering springt direct naar de nieuwe positie wanneer minder beweging is ingeschakeld, de sessie verandert, de positie verouderd is of de afstand tussen twee metingen te groot is voor een vloeiende beweging.

Zie [kaarttoegankelijkheid](/cards/modular-accessibility) voor richtlijnen over toetsenbordfocus, contrast en beweging.

## Doorgaan {/* #continue */}

- [Minisectorstatus toevoegen](/cards/minisectors)
- [Een bredere timingweergave ordenen](/cards/layout)
- [Coureur-timingattributen opzoeken](/entities/driver-positions)
- [Live timing afstemmen op je tv](/features/live-delay)
