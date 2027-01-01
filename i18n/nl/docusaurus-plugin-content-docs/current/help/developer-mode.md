---
id: developer-mode
title: "Ontwikkelaarsmodus"
description: "Speel een opgenomen live timingsequentie af voor ontwikkeling en probleemoplossing met een lokale replay-dump."
---

Ontwikkelaarsmodus speelt een lokale opname van live timinggegevens af via F1 Sensor. Gebruik dit om integratiegedrag te reproduceren en te testen met een bekende gegevensreeks, niet om een historische sessie naast een uitzending te bekijken.

:::warning[Alleen voor geavanceerde tests]
Ontwikkelaarsmodus is bedoeld voor beheerders en bijdragers. De bedieningselementen zijn verborgen, tenzij de geïnstalleerde build de ontwikkelaarsinterface expliciet inschakelt.

De meeste gebruikers moeten in plaats daarvan [Replay Mode](/features/replay-mode) gebruiken.
:::

:::info[Naam in Home Assistant]
Deze handleiding noemt de functie **Ontwikkelaarsmodus**. Selecteer in het veld **Operation mode** de waarde met de naam **Development**.
:::

## Wanneer ontwikkelaarsmodus gebruiken {/* #when-to-use-developer-mode */}

Gebruik ontwikkelaarsmodus wanneer je het volgende nodig hebt:

- Een bug reproduceren uit een specifieke opgenomen livesessie
- Dashboards, entiteiten, gebeurtenissen of automatiseringen testen zonder te wachten op een live F1-sessie
- Dezelfde timingsequentie herhalen terwijl je een oplossing valideert
- Ongewone of kortstondige gegevenswijzigingen testen die in een replay-dump bewaard zijn gebleven
- Werken met een dump die door de beheerder voor een specifieke test is aangeleverd

Gebruik ontwikkelaarsmodus niet alleen omdat je later een voltooide race wilt bekijken. Replay Mode is voor die workflow ontworpen en biedt sessieselectie, laden, afspeelbediening en zoeken.

## Voordelen voor ontwikkeling {/* #benefits-for-development */}

Ontwikkelaarsmodus gebruikt de lokale dump als bron voor live timing. Dit biedt ontwikkelingstests verschillende voordelen:

- **Herhaalbare invoer** - Elke run gebruikt dezelfde opgenomen berichten in dezelfde volgorde.
- **Bewaarde timing** - Vertragingen tussen opgenomen berichten worden opnieuw afgespeeld, wat helpt timingafhankelijk gedrag aan het licht te brengen.
- **Geen actieve sessie vereist** - Je kunt live entiteiten op elk moment testen.
- **Gerichte regressietests** - Een dump met een bekend probleem kan na een oplossing opnieuw worden gebruikt.
- **Lokale brongegevens** - De live timingtest is niet afhankelijk van het feit dat Formula 1 momenteel een actieve sessie publiceert.

De rest van de integratie kan nog steeds netwerkgebaseerde planning en statische gegevens gebruiken. Ontwikkelaarsmodus vervangt alleen de live timingverbinding.

## Ontwikkelaarsmodus versus Replay Mode {/* #developer-mode-vs-replay-mode */}

| Vraag | Replay Mode | Ontwikkelaarsmodus |
| --- | --- | --- |
| Wie moet het gebruiken? | Iedereen die een voltooide sessie bekijkt | Beheerders en bijdragers die de integratie testen |
| Waar komen de gegevens vandaan? | Formula 1's geauthenticeerde archief van voltooide sessies | Een lokaal replay-dumpbestand |
| Hoe start het? | Je selecteert, laadt en speelt een sessie af | Het start wanneer de integratie wordt geladen in ontwikkelaarsmodus |
| Kun je pauzeren of vooruit/terug springen? | Ja, met replaybediening en de replay-mediaspeler | Geen afspeelbediening in Developer mode |
| Volgt het een tv-herhaling? | Ja, dit is het beoogde gebruik | Nee, het is bedoeld om opgenomen invoer te reproduceren |
| Behoudt het de opgenomen timing? | Het bouwt gecontroleerde afspeelweergave op uit gearchiveerde sessiestromen | Ja, het gebruikt de timing die in de dump is opgeslagen |
| Herhaalt het automatisch? | Nee, het afspelen eindigt aan het einde van de geselecteerde sessie | Ja, de lokale dump start opnieuw terwijl Developer mode actief blijft |
| Is het beschikbaar in normale releases? | Ja | Verborgen tenzij de ontwikkelaarsinterface is ingeschakeld |

:::info[Afspeelbediening is apart]
De **Replay**-module en `media_player.f1_replay_player` bedienen de normale Replay Mode. Ze pauzeren, spoelen niet vooruit of terug, en stoppen geen lokale Developer mode-dump.
:::

## Vereisten voor replay-dumps {/* #replay-dump-requirements */}

De replay-dump moet een opgenomen live-timingbestand zijn dat F1 Sensor kan lezen.

- Gebruik een dump die is gemaakt tijdens lokale ontwikkeling of is aangeleverd door de maintainer.
- Bewaar het bestand op een locatie die het Home Assistant-proces kan lezen.
- Voer een absoluut bestandspad in, inclusief de bestandsnaam.
- Als Home Assistant in een container draait, moet het pad binnen die container bestaan.
- Houd gevoelige of privégegevens uit ingecheckte testdumps.

Een volledige opname kan meerdere uren duren om af te spelen, omdat Developer mode de opgenomen vertraging tussen berichten behoudt. De dump begint meestal met een `pre` sessiefase voordat de sessie verandert in `live`.

## Developer mode inschakelen {/* #enable-developer-mode */}

### Stap 1 - Bevestig dat de bedieningselementen beschikbaar zijn {/* #step-1---confirm-the-controls-are-available */}

1. Installeer de developer-build of lokale build die door de maintainer is opgegeven.
2. Open **Instellingen**.
3. Ga naar **Apparaten & diensten**.
4. Open **F1 Sensor**.
5. Selecteer **Configureren**.
6. Controleer of **Bedrijfsmodus** en **Replay dump-pad** worden weergegeven.

Als deze velden niet worden weergegeven, biedt de geïnstalleerde build geen Developer mode aan.

### Stap 2 - Selecteer de replay-dump {/* #step-2---select-the-replay-dump */}

1. Stel **Bedrijfsmodus** in op **Ontwikkeling**.
2. Voer het absolute bestandspad in bij **Replay dump-pad**.
3. Verzend het formulier.

Home Assistant controleert of het pad naar een bestand verwijst voordat de configuratie wordt opgeslagen. Daarna herlaadt de integratie en begint automatisch met het lezen van de dump.

![Configuratie van Developer mode](/img/dev_mode.png)

### Stap 3 - Controleer de gegevensbron {/* #step-3---verify-the-data-source */}

Controleer de Home Assistant-logboeken op:

```text
Starting F1 Sensor in development replay mode
```

Je kunt ook integratiediagnostiek downloaden en bevestigen dat `operation_mode` `development` is.

:::warning[Live timing wordt vervangen]
Zolang de Ontwikkelaarsmodus actief is, gebruikt F1 Sensor niet de normale openbare of met F1TV geauthenticeerde live-timingverbinding. Zet **Operation mode** weer op **Live** wanneer je klaar bent met testen.
:::

## Terug naar Live-modus {/* #return-to-live-mode */}

1. Open **Instellingen → Apparaten en diensten → F1 Sensor → Configureren**.
2. Zet **Operation mode** op **Live**.
3. Verzend het formulier.

De integratie wordt opnieuw geladen, wist het ingestelde dump-pad en keert terug naar de normale afhandeling van live-sessies.

## Beperkingen {/* #limitations */}

- Ontwikkelaarsmodus is verborgen in builds waarin de ontwikkelaarsinterface niet is ingeschakeld.
- Het afspelen start automatisch en biedt geen pauze, vooruitspoelen of sessieselectie.
- De dump wordt herhaald zolang de Ontwikkelaarsmodus actief blijft.
- Beschikbare entiteiten en gegevens zijn afhankelijk van de streams die in de dump zijn opgenomen.
- F1TV Auth wordt niet gebruikt voor live timing terwijl de Ontwikkelaarsmodus actief is.
- Een eerder geconfigureerde dump die wordt verplaatst of verwijderd, kan ervoor zorgen dat het opstarten terugvalt op normale live timing.
- Automatiseringen en meldingen kunnen elke keer worden uitgevoerd wanneer overeenkomende gebeurtenissen zich herhalen.

## Gerelateerde pagina's {/* #related-pages */}

- [Replay Mode](/features/replay-mode)
- [Bètatesten](/help/beta-tester)
- [Foutopsporingslogboek en logboeken](/help/debug-logging)
- [Releasekanalen](/getting-started/release-channels)
