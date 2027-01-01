---
id: comparisons
title: "Vergelijkingen van teams en coureurs"
description: "Vergelijk teamgenoten, teams en pitservice met gepubliceerde resultaten voor de rondes die je selecteert."
---

import {Figure} from '@site/src/components/Docs';

Vergelijk teamgenoten, teams en pitservice met gepubliceerde resultaten voor de rondes die je selecteert. Gebruik **Teamduels** voor coureurs van hetzelfde team of **Teamstatistieken** voor een vergelijking tussen teams. De kaart vraagt zijn eigen resultaten op, zelfs wanneer de optionele Teamduels-sensor uit staat.

Bewerk een **F1 Sensor**-kaart, kies **Module toevoegen** en selecteer de onderstaande module. Controleer de preview en sla de kaart op wanneer je klaar bent.

## Module Teamduels {/* #teammate-duels-module */}

Selecteer op het dashboard de teamnaam om van koppel te wisselen zonder de kaart te bewerken. Elke optie toont het team en beide coureurs. Als een team zijn line-up wijzigt, heeft elk koppel zijn eigen resultaten.

Selecteer in de visuele editor **Teamduels** en open **Module-opties**.

1. Stel **Weergave** in op **Vergelijking** voor balken en waarden naast elkaar, of **Tabel** voor rijen en kolommen. De kaart opent rechtstreeks in die weergave.
2. Kies onder **Openen met** voor **Laatst geselecteerd paar** om op dit apparaat verder te gaan. Kies **Vooraf ingesteld coureurspaar** en stel **Coureurspaar** in om elke keer met hetzelfde paar te starten.
3. Laat **Schakelaar voor selectie van coureurspaar tonen** aan om paren op het dashboard te wisselen. Door deze uit te zetten worden **Openen met** verborgen en wordt de voorinstelling gebruikt.

<details>
<summary>Toon de vergelijking van Alpine-teamgenoten voor 2026</summary>

<Figure src="/img/cards/examples/teammate-duels.png" width={720} height={499} alt="Boven de score van Colapinto en Gasly en een overzicht van 23 Grands Prix staat de coureurskeuze voor Alpine." caption="De score telt 19 van de 23 races mee. De vier vakjes met een kruis geven aan welke races buiten de vergelijking vallen." />

</details>

Nieuwe modules in de visuele editor beginnen met **Vergelijking** en **Laatst geselecteerd paar**. Bestaande modules behouden **Tabel** en hun opgeslagen paar. Zonder eerdere keuze of met een niet-beschikbaar laatst paar verschijnt het eerst beschikbare paar. Bij een ontbrekende voorinstelling verschijnt in plaats daarvan een melding.

Je browser onthoudt het laatste paar apart voor elke Home Assistant-gebruiker, F1 Sensor-installatie, dashboardweergave, module en seizoen. De preview in de editor laat dit ongewijzigd. Als browseropslag is geblokkeerd, kun je nog steeds van paar wisselen terwijl de kaart open is.

Kies en herschik onder **Inhoud en kolommen** de velden. De standaardvelden zijn **Onderlinge score** en **Rondegegevens**. Je kunt alleen **Kwalificatie** selecteren voordat de eerste Grand Prix-resultaten binnenkomen.

| Veld | Wat je kunt vergelijken |
| --- | --- |
| Onderlinge score | Hoe vaak elke teamgenoot voor eindigde wanneer beiden een geklasseerd GP-resultaat hadden. |
| Rondegegevens | De twee GP-klasseringen en de reden waarom een ronde is uitgesloten. |
| GP-statistieken | Punten, zeges, podiumplaatsen, puntenfinishes, gemiddelde start- en finishposities, netto positiewijzigingen en snelste ronden. |
| Kwalificatie | Kwalificatieresultaten, gemiddelde positie, eerste plaatsen, geregistreerde Q2- en Q3-tijden en het mediaanverschil in seconden en procenten. |
| Sprint | Sprint-raceresultaten, punten, podiumplaatsen en uitvallers. Sprintkwalificatie staat apart. |
| DNF en racestatus | GP-uitvallers, niet-gestarte deelnemers, diskwalificaties, ongeklasseerde resultaten en onzekere statussen. |
| [Pitservice](#pit-service) | Kies individuele meetwaarden voor de service die elke auto kreeg, inclusief een apart pitstopduel. |

In **Vergelijking** laat het aantal onder de score zien hoeveel gedeelde Grands Prix hebben meegeteld voor het duel. Open **Meer statistieken** voor de andere meetwaarden en het aantal meegetelde of uitgesloten sessies. Vetgedrukte waarden tonen het beste resultaat, inclusief minder uitvallers. Een streepje betekent dat een waarde niet beschikbaar is.

Als **Rondegegevens** is ingeschakeld, toont **GP per GP** elke gedeelde Grand Prix per roudenummer en de code van de coureur die voor eindigde. Een gestippeld vak met **×** markeert een uitgesloten race. Selecteer in beide weergaven **Rondegegevens tonen** om te zien waarom een ronde is uitgesloten.

Kwalificatie gebruikt gepubliceerde posities vóór gridstraffen. Een ontbrekende Q1-tijd of een conflicterende positie kan een vergelijking uitsluiten. De tellingen voor Q2 en Q3 vereisen een geregistreerde tijd. Een coureur kan Q3 bereiken zonder daar een tijd neer te zetten.

Voor elke meegetelde kwalificatiesessie vergelijkt de kaart het laatste segment waarin beide coureurs een tijd neerzetten. Het percentage gebruikt de snelste van die twee tijden als referentie. De kaart toont het mediaan van elke meetwaarde afzonderlijk. Als de twee mediaanwaarden verschillende coureurs bevoordelen, heeft elke waarde zijn eigen coureurcode.

Een coureur die laat uitvalt, kan nog steeds geklasseerd worden. Die GP kan meetellen voor zowel de onderlinge score als het DNF-totaal van de coureur. Een dubbelzinnige uitval met nul voltooide ronden valt onder onbekende status, omdat het resultaat alleen een start niet kan bevestigen.

De kaart vraagt alleen resultaten op voor de geselecteerde velden. Andere kaarten delen die resultaten, zelfs wanneer de [optionele GP-sensor](/entities/teammate-duels) is uitgeschakeld. Kwalificatie- en sprintscores blijven gescheiden van de GP-score.

<details>
  <summary>YAML-voorbeeld met de zes resultatensecties in Vergelijking</summary>

Geef elke module zijn eigen `preference_id` wanneer je dit voorbeeld kopieert. De visuele editor maakt er automatisch één aan.

```yaml
type: custom:f1-sensor-card
modules:
  - type: teammate_duels
    options:
      presentation: comparison
      start_pair: last
      preference_id: weekend-duels
    fields:
      - duel_score
      - duel_gp_stats
      - duel_qualifying
      - duel_sprint
      - duel_dnf
      - duel_rounds
```

</details>

## Module Teamstatistieken {/* #team-statistics-module */}

Voeg **Team statistics** toe om een constructeur gedurende het huidige seizoen te volgen. Elk resultaat telt mee voor het team dat de coureur dat weekend vertegenwoordigde. Een wisseling van coureur laat de record van het team intact.

1. Onder **Choose statistics** begin je met **Season overview**, **Race status** of een andere voorinstelling. Open **Content and columns** om afzonderlijke metingen te selecteren en opnieuw te rangschikken.
2. Onder **Module options** laat je **Team layout** op **Automatic** staan. Selecteer één team voor een profiel, twee of drie voor een vergelijking naast elkaar, of vier of meer voor een sorteertabel. Laat alle teams uitgevinkt om de volledige tabel te tonen.
3. Kies **Full season**, de laatste 3, 5 of 10 weekenden, of een bereik van rondes. Je kunt ook bijdragen van coureurs tonen en rondedetails openen om de resultaten van beide auto's te controleren.

<details>
<summary>Vergelijk McLaren en Ferrari over de laatste vijf weekenden van 2026</summary>

<Figure src="/img/cards/examples/team-statistics.png" width={679} height={720} alt="McLaren en Ferrari naast elkaar voor ronde 19 tot en met 23, met onder de totalen de GP-punten per ronde." caption="Stel Period in op Last 5 weekends om dezelfde rondes te vergelijken. Bekijk de afzonderlijke races onder Recent GP points." />

</details>

Kies **Pit stop performance** voor de [meetwaarden voor pitstops](#pit-service), of selecteer ze afzonderlijk.

De module gebruikt gepubliceerde Jolpica-resultaten. Elke periode omvat dezelfde verreden Grands Prix voor elk team. Kwalificatie- en sprintresultaten worden aan een weekend toegevoegd zodra de GP-resultaten binnenkomen. De vormtabel toont alleen GP-punten.

| Meting | Hoe je dit leest |
| --- | --- |
| Punten | **Full season** gebruikt de [stand van de constructeurs](/entities/constructor-standings) voor positie en punten. Een kortere periode voegt GP- en sprintpunten toe van de geselecteerde weekenden. |
| Podiums | Elke auto in de top drie telt één keer mee. Een 1-2-finish levert het team twee podiumplaatsen en één dubbel podium op. |
| Uitvalbeurten | Een geklasseerde auto kan nog steeds een DNF hebben. Niet gestart, diskwalificaties en onzekere starts hebben afzonderlijke tellingen. |
| Finishpercentage | Het percentage auto's dat finishte onder de auto's die als finisher of uitvaller zijn geregistreerd. |
| Kwalificatie | Voor tellingen in Q2 en Q3 is een geregistreerde tijd vereist. De gemiddelde marge gebruikt van elke auto het laatste getimede segment dat gemeen is met de snelste kwalificatietijd. |

Een streepje betekent dat de waarde niet beschikbaar is. Als bijvoorbeeld een geplande sprintuitslag ontbreekt, kun je nog steeds de GP-punten zien. Het gecombineerde totaal van het weekend toont een streepje.

<details>
  <summary>Vergelijk McLaren en Ferrari over de laatste vijf weekenden</summary>

```yaml
type: custom:f1-sensor-card
modules:
  - type: team_statistics
    fields:
      - team_points
      - team_wins
      - team_podiums
      - team_both_points
      - team_dnf
      - team_finish_rate
    options:
      selected: [mclaren, ferrari]
      period: last_5
      show_rounds: true
```

</details>

## Pitservice {/* #pit-service */}

Open **Content and columns** in **Teammate duels** of **Team statistics**. Selecteer alleen de metingen die je wilt en zet ze in de gewenste volgorde. Bestaande kaarten behouden hun instellingen. Alleen een zichtbare module met een geselecteerde pitstopmeting vraagt tijden op. De twee modules delen de cache van het [historische archief](/features/historical-results) tussen bezoeken en herstarts.

[DHL InMotion](https://inmotion.dhl/en/formula-1/fastest-pit-stop-award) meet hoe lang de auto stilstaat. Een lange stop kan ander werk of een straf omvatten. Een auto die langer in de box staat, heeft langere service ontvangen, wat weinig zegt over de prestaties van de coureur. DHL-punten staan los van kampioenschapspunten.

- **Teamgenoten** delen een steekproef van races waarin beide auto's getimede stops hadden voor dat team. De lagere mediane stoptijd wint het pitstopduel voor elke GP. Gelijke medianen leveren geen winst op voor beide auto's. De GP-score blijft onveranderd. Kies de snelste, mediane, traagste of totale stilstandstijd, getimede stops, stops per GP, aantallen onder 3 s of minstens 5 s, DHL-punten, snelste stops in het veld en gemiddelde eerste-stoplaptijd. Een auto met een onbekende stopronde wordt overgeslagen voor die race bij het gemiddelde van de eerste ronde.
- **Teams** gebruiken de geselecteerde periode. Het selecteren van twee of drie teams beperkt de steekproef tot races met stops voor elk geselecteerd team. Andere selecties gebruiken de beschikbare races van elk team. Vergelijk snelste, mediane en traagste tijden, getimede stops, gedekte GP's, stops onder 2 s, aandelen onder 3 s en minstens 5 s, snelste stops in het veld en DHL-punten. **Beide auto's onder 3 s** telt races waarin elke auto minstens één dergelijke stop kreeg, onder de races met tijden voor beide.
- **Consistentie en vorm** laten zien hoe tijden variëren. **Pit stop variation** is de mediane absolute afwijking van de mediaan van het team, met ten minste twee stops. **Gap to field median** neemt de mediaan van de per-raceverschillen tussen de medianen van het team en het veld. Negatief is sneller. **Median stop by round** toont elke GP in de gekozen periode, inclusief verschillen.

Elke getimede stop telt gelijk mee in de mediane periode, inclusief stops die nul punten waard zijn. Een overwinning op snelste stop vereist één duidelijke winnaar in het veld. Twee teamgenoten die dezelfde snelste tijd delen, verdienen één teamoverwinning en geen individuele overwinning. Ontbrekende punten laten het puntentotaal leeg. Controleer de steekproefgrootte voordat je totalen vergelijkt.

De eerste keer lezen kan tot een minuut duren. De kaart kan gepubliceerde tijden tonen op racedag. Terwijl deze zichtbaar is, controleert de kaart automatisch op updates wanneer de gedeelde cache verloopt en probeert het opnieuw na een tijdelijke fout. Je kunt ook **Check for updated results** kiezen. De kaart onderscheidt niet-gepubliceerde, niet-beschikbare en niet-overeenkomende races van opgeslagen resultaten. Een streepje betekent dat er geen bruikbare meting is.

```yaml
type: custom:f1-sensor-card
modules:
  - type: team_statistics
    fields: [team_pit_median, team_pit_under_three_pct, team_pit_gap, team_pit_form]
    options:
      selected: [mclaren, ferrari]
      period: last_5
      show_form: false
  - type: teammate_duels
    fields: [duel_score, duel_pit_wins, duel_pit_median, duel_pit_five_plus]
    options:
      pair: mclaren/norris/piastri
      presentation: comparison
```

## Gerelateerde handleidingen {/* #related-guides */}

[Vind een andere module](/cards/cards-overview#find-a-module) · [Wijzig de lay-out](/cards/layout) · [Controleer ontbrekende gegevens](/help/overview#no-live-updates)
