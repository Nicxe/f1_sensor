---
id: modular-accessibility
title: "Maak de F1 Sensor-kaart gemakkelijker leesbaar en te bedienen"
sidebar_label: "Toegankelijkheid"
description: "Configureer leesbare timingsignalen, toetsenbordtoegang, contrast, beweging en compacte indelingen in de F1 Sensor-kaart."
toc_max_heading_level: 2
---

De F1 Sensor-kaart combineert timingkleuren met symbolen of tekst en houdt belangrijke
labels beschikbaar voor ondersteunende technologie. Gebruik de visuele editor om de kaart
aan te passen aan je scherm en invoermethode.

## Begin met een leesbare indeling {/* #start-with-a-readable-layout */}

1. Kies een preset die dicht bij de informatie ligt die je nodig hebt.
2. Zet de belangrijkste velden eerst onder **Inhoud en kolommen**.
3. Verwijder secundaire kolommen in plaats van te vertrouwen op horizontaal scrollen.
4. Open **Weergave** en kies een comfortabele informatiedichtheid.
5. Controleer het resultaat in zowel het lichte als het donkere Home Assistant-thema dat je gebruikt.

Geef op een telefoon de voorkeur aan een gerichte timingkaart boven een volledige tabel met desktopbreedte. Een
module die verborgen is voor een sessiefase blijft in de opgeslagen configuratie staan en keert terug
wanneer die fase van toepassing is.

## Behoud betekenis los van kleur {/* #keep-meaning-independent-of-color */}

Open **Toegankelijkheid en timingkleuren** om het palet en de bijbehorende
signalen aan te passen. De standaardstatussen gebruiken zowel kleur als een duidelijke vorm:

| Status | Aanvullend signaal |
| --- | --- |
| Algehele snelste | Ruit |
| Persoonlijk record | Cirkel |
| Geregistreerde tijd | Vierkant |
| Minisectorreset of ontbrekende status | Neutraal blok |
| Niet-herkende minisectorstatus | Neutrale blok met een onbekende markering |
| Snellere rondeverschil | Pijl omlaag en negatieve waarde |
| Langzamere rondeverschil | Pijl omhoog en positieve waarde |

Kies geen aangepaste kleuren die moeilijk van elkaar te onderscheiden zijn in je actieve
thema. Laat symbolen of tekst ingeschakeld wanneer de timingstatus van belang is. Positioneer pijlen
beschrijven een positievergelijking; ze beschrijven niet of een ronde sneller was.

Minisectorstroken gebruiken dezelfde betekenis voor ruit, cirkel en vierkant als andere timing
status. De statuslegenda legt uit dat de blokken geen minisector-tijden bevatten.
Geel betekent een geregistreerde providerstatus; het betekent niet dat het segment
langzamer was dan de voorafgaande ronde. Onbekende en speciale broncodes blijven neutraal
zodat een ongeverifieerde kleur nooit de enige uitleg wordt.

## Gebruik een toetsenbord of schakelaarinvoer {/* #use-a-keyboard-or-switch-input */}

Gebruik <kbd>Tab</kbd> en <kbd>Shift</kbd>+<kbd>Tab</kbd> om door interactieve
bedieningen te bewegen. Gebruik <kbd>Enter</kbd> of <kbd>Space</kbd> om een gefocuste knop te activeren,
schakelaar of uitklapgedeelte. De editor toont zijn tabbladen, modulebedieningen en volgorde
knoppen in toetsenbordvolgorde.

Verborgen visuele modulekoppen en tabelkoppen behouden toegankelijke namen. Grafieken
bieden een alternatieve datatabel, zodat hun waarden niet alleen beschikbaar zijn als een
grafiek.

## Beperk beweging en verhoog contrast {/* #reduce-motion-and-increase-contrast */}

De kaart volgt de voorkeur van de browser of het besturingssysteem voor beperkte beweging.
Home Assistant-modi met geforceerde kleuren en hoog contrast houden bedieningselementen en focus
indicatoren zichtbaar. Door de tekst in de browser te vergroten kan de kaart hoger worden; controleer of
de omringende dashboardsectie de kaart laat meegroeien in plaats van af te snijden
die.

## Controleer je eigen apparaten {/* #check-your-own-devices */}

Voordat je op de kaart vertrouwt tijdens een live sessie, test je het opgeslagen dashboard met
de schermlezer, zoomniveau, het thema en de invoermethode die je normaal gebruikt. Test ook
staand en liggend in de Companion App. Meld het exacte apparaat,
besturingssysteem, Home Assistant-versie, thema, kaartmodule en verwacht resultaat
wanneer iets niet bruikbaar is.

Zie [timingkleuren, vormen en rondevergelijkingen](/cards/timing#read-timing-colors-and-symbols) voor exacte timingsemantiek en [melding
van een probleem](/help/contact) voor ondersteuningskanalen.
