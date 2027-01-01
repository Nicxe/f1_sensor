---
id: replay-seeking
title: "Een replay afstemmen en zoeken"
sidebar_label: "Replay-synchronisatie"
description: "Gebruik de replay-afspeelbalk, knoppen van 30 seconden en geverifieerde ronde- of kwalificatiemarkeringen zonder het overzicht op het evenementgedrag te verliezen."
toc_max_heading_level: 3
---

Laad een sessie in [Replay Mode](/features/replay-mode). Sleep de afspeelbalk voor een grote sprong, gebruik de knoppen van 30 seconden voor kleine correcties of kies een geverifieerde markering.

## Replay-zoekbesturing {/* #replay-seek-controls */}
:::warning[Replay-gebeurtenissen kunnen opnieuw worden uitgevoerd]
Terugspoelen kan dezelfde lichten, meldingen en incidentwaarschuwingen opnieuw activeren. Controleer je automatiseringen voordat je gaat zoeken.
:::

### De afspeelbalk slepen {/* #dragging-the-playbar */}

De Replay-module in de F1 Sensor-kaart toont een sleepbare afspeelbalk wanneer `media_player.f1_replay_player` zoeken ondersteunt. Sleep de hendel om een voorbeeld van de doelpositie te zien en laat hem vervolgens los om te zoeken.

De kaart verstuurt de zoekopdracht alleen wanneer je de hendel loslaat. Er wordt niet bij elke sleepbeweging een servicecall verzonden, zodat het dashboard responsief blijft terwijl je het doelpunt kiest.

Tijdens een zoekactie kan de replaystatus kort `seeking` weergeven. Grotere sprongen, vooral met beschikbare Track Map-data, kunnen iets langer duren terwijl Replay Mode de juiste sessiestatus herstelt.

### Hoe de knoppen van 30 seconden werken {/* #how-the-30-second-buttons-work */}

De knoppen **30 seconden terug** en **30 seconden vooruit** blijven handig voor kleine aanpassingen wanneer je tv- of streamingreplay iets voor- of achterloopt op Home Assistant.

Wanneer je op **30 seconden vooruit** drukt, springt Replay Mode niet simpelweg naar een nieuwe positie en negeert wat er tussendoor gebeurde. Eerst worden de gebeurtenissen binnen dat venster van 30 seconden toegepast, daarna gaat het verder vanaf de nieuwe positie.

Dat betekent dat belangrijke statuswijzigingen nog steeds correct worden toegepast. Als er binnen die 30 seconden een rode vlag, een update van Race Control, een wijziging van de sessieklok of een andere gevolgde gebeurtenis plaatsvindt, komen de gerelateerde entiteiten na de sprong nog steeds in de juiste status terecht.

Wanneer je op **30 seconden terug** drukt, herstelt Replay Mode de replaystatus voor de nieuwe positie en gaat vervolgens vanaf daar verder.

### Synchroniseren met een ronde of kwalificatiedeel {/* #syncing-to-a-lap-or-qualifying-part */}

De **Replay**-module kan direct naar een opgenomen timingmarkering springen. Kies de ronde die op je uitzending begint, of kies Q1, Q2, Q3, SQ1, SQ2 of SQ3 en druk vervolgens op **Replay synchroniseren naar punt**.

Race- en sprintmarkeringen gebruiken het begin van elke ronde. Markeringen voor kwalificatie en sprintkwalificatie gebruiken voor elk deel het eerste sessiebegin, zodat een herstart na een rode vlag de oorspronkelijke markering niet vervangt. De bediening blijft verborgen wanneer het archief geen geverifieerde markering bevat voor de geladen sessie.

De sprong gebruikt hetzelfde replay-zoekgedrag als de afspeelbalk. Als replay gepauzeerd is, blijft die na de sprong gepauzeerd. Als die afspeelt, wordt het afspelen hervat nadat de replaystatus is hersteld.

### Wat je kunt verwachten {/* #what-to-expect */}

- De afspeelbalk is beschikbaar in de Replay-module in de F1 Sensor-kaart wanneer de replay-mediaspeler zoeken ondersteunt
- De afspeelbalk verstuurt `media_player.media_seek` pas nadat je de schuifregelaar loslaat
- De knoppen van 30 seconden blijven beschikbaar voor snelle handmatige aanpassingen
- Race-, sprint-, kwalificatie- en sprintkwalificatiesessies kunnen geverifieerde synchronisatiepunten tonen in de Replay-module
- De functie is bedoeld om handmatig bijwerken eenvoudiger te maken, niet om perfecte synchronisatie met elke omroep te garanderen
- Terugspoelen kan dezelfde historische gebeurtenis opnieuw afspelen, waardoor automatiseringen en meldingen opnieuw kunnen worden geactiveerd, zoals bedoeld

### De beste manier om het te gebruiken {/* #best-way-to-use-it */}

Als je tv- of streamingreplay iets uit sync is, pauzeer dan Replay Mode en gebruik de afspeelbalk of de knoppen van 30 seconden totdat de actie op het scherm weer overeenkomt met je Home Assistant-entiteiten. Een praktisch referentiepunt is de sessieklok, de baanstatus of het nieuwste bericht van Race Control.
:::info
Zoekbesturing is ontworpen om de zichtbare replaystatus na de sprong te behouden. Als een sessie veel Track Map-data bevat, zie je mogelijk nog steeds een korte `seeking` periode voordat het afspelen wordt hervat.
:::

---

## Replay-posities en statussen {/* #replay-positions-and-states */}

Voor media player-acties, relatieve afspeelposities, `seeking` en statusvelden, zie de [handleiding voor de afspeelbediening](/reference/replay-controls#playback-position-and-seeking).

## Verder {/* #continue */}

- [Een sessie laden en bekijken](/features/replay-mode#using-replay-mode)
- [Volg het afspelen en pauzeren van je tv](/blueprints/replay-sync)
- [Houd de huidige resultaten verborgen](/features/no-spoiler-mode)
