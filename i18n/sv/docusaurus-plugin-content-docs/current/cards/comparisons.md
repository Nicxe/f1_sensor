---
id: comparisons
title: Jämförelser mellan team och förare
description: Jämför teamkamrater, team och depåservice med publicerade resultat för valda deltävlingar.
---

import {Figure} from '@site/src/components/Docs';

Jämför teamkamrater, team och depåservice med publicerade resultat för valda deltävlingar. Använd **Teammate duels** för förare i samma team eller **Team statistics** för jämförelser mellan team. Kortet begär egna resultat även när den valfria Teammate duels-sensorn är avstängd.

Redigera ett **F1 Sensor**-kort, välj **Add module** och välj modulen nedan. Kontrollera förhandsvisningen och spara kortet när du är klar.

## Modulen för teamkamratdueller {/* #teammate-duels-module */}

Välj teamnamnet på dashboarden för att byta förarpar utan att redigera kortet. Varje alternativ visar teamet och båda förarna. Om ett team ändrar föraruppställning har varje par sina egna resultat.

Välj **Teammate duels** i den visuella redigeraren och öppna **Module options**.

1. Ställ **View** på **Comparison** för staplar och värden sida vid sida, eller **Table** för rader och kolumner. Kortet öppnas direkt i den vyn.
2. Välj **Last selected pair** under **Open with** för att återuppta på denna enhet. Välj **Preset driver pair** och ange **Driver pair** för att alltid börja med samma par.
3. Behåll **Show driver pair selector** aktiverat för att byta par på dashboarden. När det stängs av döljs **Open with** och förvalet används.

<details>
<summary>Visa jämförelsen mellan Alpines förare 2026</summary>

<Figure src="/img/cards/examples/teammate-duels.png" width={720} height={499} alt="Alpines förarväljare visas ovanför ställningen mellan Colapinto och Gasly och ett rutnät med 23 Grand Prix." caption="Ställningen omfattar 19 av 23 lopp. De fyra rutorna med kryss visar vilka deltävlingar som inte ingår i jämförelsen." />

</details>

Nya moduler i den visuella redigeraren börjar med **Comparison** och **Last selected pair**. Befintliga moduler behåller **Table** och sitt sparade par. Utan tidigare val, eller om det senaste paret saknas, visas det första tillgängliga paret. Ett saknat förval visar i stället ett meddelande.

Webbläsaren minns det senaste paret separat för varje Home Assistant-användare, F1 Sensor-installation, dashboardvy, modul och säsong. Redigerarens förhandsvisning lämnar det oförändrat. Om webbläsarlagring är blockerad kan du fortfarande byta par medan kortet är öppet.

Välj och ordna fälten under **Content and columns**. Standardfälten är **Head-to-head score** och **Round details**. Du kan välja enbart **Qualifying** innan de första Grand Prix-resultaten kommer.

| Fält | Vad du kan jämföra |
| --- | --- |
| Head-to-head score | Hur ofta respektive teamkamrat slutade före när båda hade ett klassificerat GP-resultat. |
| Round details | De två GP-klassificeringarna och skälet till att en deltävling uteslöts. |
| GP statistics | Poäng, segrar, pallplatser, poängplaceringar, genomsnittlig start- och slutposition, nettopositionsförändringar och snabbaste varv. |
| Qualifying | Kvalresultat, genomsnittlig position, förstaplatser, registrerade Q2- och Q3-tider och mediandifferens i sekunder och procent. |
| Sprint | Sprintloppsresultat, poäng, pallplatser och brutna lopp. Sprintkval är separat. |
| DNF and race status | Brutna GP-lopp, uteblivna starter, diskvalificeringar, oklassificerade resultat och osäkra statusar. |
| [Pit service](#pit-service) | Välj enskilda mått för servicen varje bil fick, inklusive en separat depåstoppsduell. |

I **Comparison** visar antalet under ställningen hur många gemensamma Grand Prix som räknades i duellen. Öppna **More statistics** för övriga mått och antal inkluderade eller uteslutna sessioner. Fetstil visar det bättre resultatet, inklusive färre brutna lopp. Ett streck betyder att värdet saknas.

Med **Round details** aktiverat visar **GP by GP** varje gemensamt Grand Prix med deltävlingens nummer och koden för föraren som slutade före. En streckad ruta med **×** markerar ett uteslutet lopp. Välj **Show round details** i någon av vyerna för att se varför en deltävling uteslöts.

Kval använder publicerade positioner före startgridstraff. Saknad Q1-tid eller motstridig position kan utesluta en jämförelse. Q2- och Q3-antalen kräver registrerad tid. En förare kan nå Q3 utan att sätta tid där.

För varje räknad kvalsession jämför kortet det sista segment där båda förarna satte en tid. Procentvärdet använder den snabbare av dessa två tider som referens. Kortet visar medianen för varje mått separat. Om de två medianerna gynnar olika förare har varje värde sin egen förarkod.

En förare som bryter sent kan fortfarande vara klassificerad. Detta GP kan räknas både i duellställningen och förarens DNF-total. Ett tvetydigt brutet lopp med noll slutförda varv räknas som okänd status eftersom resultatet ensamt inte kan bekräfta en start.

Kortet begär bara resultat för valda fält. Andra kort delar resultaten, även när den [valfria GP-sensorn](/entities/teammate-duels) är avstängd. Kval- och sprintställning hålls åtskilda från GP-ställningen.

<details>
  <summary>YAML-exempel med de sex resultatavsnitten i Comparison</summary>

Ge varje modul ett eget `preference_id` när du kopierar exemplet. Den visuella redigeraren skapar ett automatiskt.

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

## Modulen för teamstatistik {/* #team-statistics-module */}

Lägg till **Team statistics** för att följa en konstruktör under aktuell säsong. Varje resultat räknas till teamet föraren representerade den helgen. Ett förarbyte bevarar teamets historik.

1. Börja med **Season overview**, **Race status** eller ett annat förval under **Choose statistics**. Öppna **Content and columns** för att välja och ordna enskilda mått.
2. Lämna **Team layout** på **Automatic** under **Module options**. Välj ett team för en profil, två eller tre för jämförelse sida vid sida, eller fyra eller fler för en sorterbar tabell. Lämna alla team omarkerade för att visa hela tabellen.
3. Välj **Full season**, de senaste 3, 5 eller 10 helgerna eller ett intervall av deltävlingar. Du kan också visa förarnas bidrag och öppna deltävlingens detaljer för att kontrollera båda bilarnas resultat.

<details>
<summary>Jämför McLaren och Ferrari under de fem sista helgerna 2026</summary>

<Figure src="/img/cards/examples/team-statistics.png" width={679} height={720} alt="McLaren och Ferrari sida vid sida för deltävling 19–23, med GP-poäng per deltävling under totalerna." caption="Ställ Period på Last 5 weekends för att jämföra samma deltävlingar. Använd raderna under Recent GP points för att kontrollera enskilda lopp." />

</details>

Välj **Pit stop performance** för [depåservicemåtten](#pit-service), eller välj något av dem separat.

Modulen använder publicerade Jolpica-resultat. Varje period omfattar samma slutförda Grand Prix för varje team. Kval- och sprintresultat läggs till helgen när GP-resultaten kommer. Formtabellen visar bara GP-poäng.

| Mått | Så läser du det |
| --- | --- |
| Points | **Full season** använder [konstruktörsställningen](/entities/constructor-standings) för position och poäng. En kortare period summerar GP- och sprintpoäng från valda helger. |
| Podiums | Varje bil bland de tre främsta räknas en gång. En dubbelseger ger teamet två pallplatser och en dubbel pallplats. |
| Retirements | En klassificerad bil kan fortfarande ha DNF. Uteblivna starter, diskvalificeringar och osäkra starter har separata antal. |
| Finish rate | Andelen bilar som gick i mål bland dem som registrerats som i mål eller brutna. |
| Qualifying | Q2- och Q3-antalen kräver registrerad tid. Genomsnittligt avstånd använder varje bils sista tidtagna segment gemensamt med den snabbaste kvalföraren. |

Ett streck betyder att värdet saknas. Om ett schemalagt sprintresultat saknas kan du exempelvis fortfarande se GP-poängen. Den sammanlagda helgtotalen visar ett streck.

<details>
  <summary>Jämför McLaren och Ferrari under de fem senaste helgerna</summary>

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

## Depåservice {/* #pit-service */}

Öppna **Content and columns** i **Teammate duels** eller **Team statistics**. Välj bara önskade mått och ordna dem som du vill. Befintliga kort behåller sina inställningar. Bara en synlig modul med ett valt depåstoppsmått begär tider. De två modulerna delar [historikarkivets](/features/historical-results) cache mellan besök och omstarter.

[DHL InMotion](https://inmotion.dhl/en/formula-1/fastest-pit-stop-award) mäter hur länge bilen står stilla. Ett långt stopp kan omfatta annat arbete eller ett straff. En bil som tillbringar längre tid i depårutan har fått längre service, vilket säger lite om förarens prestation. DHL-poäng är separata från mästerskapspoäng.

- **Teamkamrater** delar ett urval av lopp där båda bilarna hade tidtagna stopp för teamet. Den lägre medianstopptiden vinner depåstoppsduellen i varje GP. Lika medianer ger ingen bil en seger. GP-ställningen ändras inte. Välj snabbaste, median, långsammaste eller total stillastående tid, tidtagna stopp, stopp per GP, antal under 3 s eller minst 5 s, DHL-poäng, snabbaste stopp i fältet och genomsnittligt första stoppvarv. En bil med okänt stoppvarv hoppar över det loppet i genomsnittet för första stoppvarv.
- **Team** använder vald period. Val av två eller tre team begränsar urvalet till lopp med stopp för varje valt team. Andra val använder varje teams tillgängliga lopp. Jämför snabbaste, median och långsammaste tider, tidtagna stopp, täckta GP, stopp under 2 s, andelar under 3 s och minst 5 s, snabbaste stopp i fältet och DHL-poäng. **Both cars under 3 s** räknar lopp där varje bil fick minst ett sådant stopp, bland lopp med tider för båda.
- **Jämnhet och form** visar tidsvariation. **Pit stop variation** är medianen av de absoluta avvikelserna från teamets median, med minst två stopp. **Gap to field median** tar medianen av skillnaderna per lopp mellan teamets och fältets medianer. Negativt är snabbare. **Median stop by round** visar varje GP i vald period, inklusive luckor.

Varje tidtaget stopp väger lika i periodens median, inklusive stopp som ger noll poäng. En seger för snabbaste stopp kräver en tydlig vinnare i hela fältet. Två teamkamrater som delar snabbaste tid ger en teamseger och ingen individuell seger. Saknade poäng lämnar poängtotalen tom. Kontrollera urvalsstorleken innan du jämför totaler.

Första inläsningen kan ta upp till en minut. Kortet kan visa publicerade tider på tävlingsdagen. När det är synligt kontrollerar det automatiskt uppdateringar när den gemensamma cachen löper ut och försöker igen efter tillfälliga fel. Du kan också välja **Check for updated results**. Kortet skiljer opublicerade, otillgängliga och omatchade lopp från sparade resultat. Ett streck betyder att ingen användbar mätning finns.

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

## Relaterade guider {/* #related-guides */}

[Hitta en annan modul](/cards/cards-overview#find-a-module) · [Ändra layouten](/cards/layout) · [Kontrollera saknade data](/help/overview#no-live-updates)
