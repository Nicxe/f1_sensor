---
id: f1tv-auth
title: "Beschikbaarheid van gegevens en F1TV-toegang"
keywords: [no F1TV account, live timing permissions, free account, subscription, token]
sidebar_label: "F1TV-toegang en gegevens"
description: "Vergelijk openbare live timing met geverifieerde live-, archiefmedia en Replay Mode voordat je F1TV-toegang verbindt."
---

Je kunt schema's, vlaggen en openbare timing volgen zonder een F1TV-account. Verbind een Formula 1-account voor Replay Mode of extra livefeeds.

## Beschikbaarheidstabel {/* #availability-matrix */}

| Je wilt | Accounttoegang | Wat je kunt verwachten |
| --- | --- | --- |
| Schema's, klassementen en openbare live timing | Geen token | Sessiestatus, vlaggen, Race Control, weer, rijderstiming, banden en bevestigde incidentmeldingen |
| Extra livefuncties | Verbonden toegang plus toestemming voor de feed | Track Map, Pit Stops, Team Radio, Championship Prediction en extra telemetrie hangen af van het account en gepubliceerde sessiegegevens |
| Opgenomen timing met Replay Mode | Geaccepteerde Formula 1-accounttoegang | Een gratis account werkte voor de geteste archiefbronnen; bestanden en dekking verschillen per sessie |
| Gepubliceerde historische classificaties | Geen F1TV-auth | Gebruik [Historisch archief](/features/historical-results); het start Replay Mode niet |

Voor de verschillen tussen gratis en betaalde accounts, [bekijk de gedateerde observaties](/features/f1tv-access-evidence#availability-matrix). Dekking varieert per sessie en abonnement.

## Een account koppelen {/* #connect-an-account */}

1. Installeer de [F1TV Token Helper](https://chromewebstore.google.com/detail/f1tv-token-helper-beta/bbpgdcjohdjcechlffloekhpgdbjoafh) in een Chromium-browser.
2. Selecteer in **Instellingen → Apparaten & diensten → F1 Sensor → Opnieuw configureren** **F1TV-toegang koppelen met Token Helper** en vervolgens **Website openen**.
3. Laat het oorspronkelijke koppelingsvenster actief en open de extensie. Meld je aan bij Formula 1 als daarom wordt gevraagd. Ga terug naar dat venster, selecteer **Ophalen** en vervolgens **Verzenden naar Home Assistant**.
4. Controleer na het opnieuw laden van de integratie `sensor.f1_f1tv_token_status` en probeer de functie in een geschikte sessie. Als de koppeling verloopt, [start het koppelen opnieuw vanuit Home Assistant](/help/f1tv-auth-setup#step-1---start-pairing-from-home-assistant).

Deel nooit tokens, callback-URL's of screenshots van het koppelen. De helper stuurt de autorisatiewaarde naar je eigen Home Assistant-instantie.

### Wat de live controles vaststellen {/* #what-the-live-checks-establish */}

[Lees de volledige live observaties](/features/f1tv-access-evidence#what-the-live-checks-establish), inclusief stille feeds, geteste vensters, radiometadata en gedeeltelijke pit-timing. Een geaccepteerde token alleen bewijst nooit dat een bepaalde feed beschikbaar is.

## Hoe F1TV Auth live timing verandert {/* #how-f1tv-auth-changes-live-timing */}

Openbare live timing blijft werken wanneer toegang ontbreekt, verlopen, ongeldig of geweigerd is. Gekoppelde toegang voegt verzoeken toe voor extra live feeds en voor het ontdekken, downloaden, telemetry en Team Radio-media van het Formula 1-archief. Je account heeft nog steeds toestemming nodig en de sessie moet geschikte gegevens publiceren.

## Wat kan ik bekijken zonder een F1TV-account? {/* #what-works-without-f1tv-auth */}

Openbare live timing omvat de normale live functies die de meeste dashboards en automatiseringen gebruiken:

| Openbare live gegevens | Voorbeelden |
| --- | --- |
| Sessie-status | Huidige sessie, sessiestatus, sessieklokken, aantal ronden |
| Baan en racecontrole | Baanstatus, Safety Car, berichten van Race Control, baanlimieten, onderzoeken |
| Weer | Live weer langs het circuit tijdens actieve sessies |
| Rijders-timing | Rijderslijst, classificatie, timing-appgegevens, banden, bandstatistieken, top drie |
| Incidentdetectie | Bevestigde waarschuwingen voor waarschijnlijk stilgevallen auto's of incidenten op de baan vanuit de context van openbare timing, baanstatus en racecontrole |

Een stille eventgestuurde feed betekent op zichzelf niet dat authenticatie is mislukt. Zie de [observaties van de openbare feed](/features/f1tv-access-evidence#public-feed-observations) voor de geteste sessielimieten.

## Wat F1TV Auth kan toevoegen tijdens live sessies {/* #what-f1tv-auth-can-add-during-live-sessions */}

Naast de extra feeds in de tabel kan geauthenticeerde autogegevens de [formatie-start](/entities/formation-start) verfijnen en helpen bij het identificeren van [eerder mogelijke incidenten](/features/incident-detection).

## Account- en toegangsvereisten {/* #subscription-requirement */}

Een gratis Formula 1-account had toegang tot de geteste timingarchieven, inclusief bronnen voor Replay Mode. Live posities van auto's en telemetry kwamen alleen met het geteste betaalde account binnen. Deze bevindingen tonen niet elk abonnement aan en garanderen niet elk archiefbestand. [Lees de gedateerde account- en archiefcontroles](/features/f1tv-access-evidence#archive-access-checks).

Timingarchieven bieden geen toegang tot F1 TV-videoreplay. Formula 1 kan toestemmingen of publicatie wijzigen op zijn onofficiële timing-API.

:::info[Als een functie leeg blijft]
Controleer de token lokaal en bevestig vervolgens dat Formula 1 deze accepteert. Het account moet toestemming hebben voor de feed en de sessie moet de gegevens publiceren.
:::

## Token Helper en vernieuwing {/* #token-helper-and-renewal */}

Home Assistant vraagt niet om je Formula 1-wachtwoord. F1 Sensor probeert de token tijdens de laatste 24 uur te vernieuwen, zelfs als je browser gesloten is. Tijdelijke fouten worden opnieuw geprobeerd. Je moet opnieuw koppelen wanneer de onderliggende sessie verloopt, wordt ingetrokken of ontbreekt in de token.

[Controleer de vervaldatum, vernieuw of wis de toegang](/help/f1tv-auth-setup#step-3---understand-token-lifetime) met de statussensoren en bedieningselementen. De waargenomen sessieduur van ongeveer 30 dagen wordt gemeten vanaf het inloggen.

## Privacy en veiligheid {/* #privacy-and-safety */}

F1 Sensor slaat alleen de autorisatiewaarde op die nodig is voor live timing. Diagnostiek en openbare bugrapporten mogen nooit tokens, volledige `Authorization` headers, cookies, callback-URL's, nonce-waarden of browsersessiegegevens bevatten.

De opgeslagen autorisatiewaarde maakt deel uit van de Home Assistant-configuratie-item en gaat normaal gesproken mee in Home Assistant-back-ups. Behandel een back-up als met inloggegevens. Gebruik `button.f1_clear_f1tv_access` om de opgeslagen waarde te verwijderen en de Formula 1-browsersessie in te trekken als je vermoedt dat deze is blootgesteld.

Gedownloade diagnostiek kan geredacteerde tokengezondheid en live timing-activiteit bevatten. Deze mogen geen geheimen of telemetry met hoge frequentie bevatten.

## Beperkingen {/* #limitations */}

- Live informatie over de race van de coureur en voorspellingsgegevens kwamen tijdens een race binnen met het geteste betaalde account. Eén enkele voorspeldingssnapshot kan niet vaststellen hoe vaak voorspellingen veranderen.
- Pit-tellingen, pitstraatduur en stilstandstijd hebben afzonderlijke dekking. Live stilstandstijd blijft onbevestigd.
- Replay Mode gebruikt dezelfde opgeslagen autorisatie als geauthenticeerde livefuncties. Toegang tot een archief en toestemming om een live feed te ontvangen zijn afzonderlijk.

## Gerelateerde pagina's {/* #related-pages */}

- [Trackkaart](/features/track-map)
- [Incidentdetectie](/features/incident-detection)
- [Replay Mode](/features/replay-mode)
- [F1TV Token Helper](/help/f1tv-token-helper)
- [F1TV-authenticatie instellen](/help/f1tv-auth-setup)
- [Diagnostiek](/entities/diagnostics)
