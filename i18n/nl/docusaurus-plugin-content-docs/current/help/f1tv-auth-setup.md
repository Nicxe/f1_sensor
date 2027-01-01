---
id: f1tv-auth-setup
title: "Optionele F1TV-toegang verbinden"
sidebar_label: "Koppeling en vernieuwing"
description: "Koppel de Token Helper met Home Assistant, verifieer de toegang en vernieuw een aflopende live-timingtoken."
---

Gebruik deze gids als je opnieuw moet koppelen, een aflopende token moet controleren of geweigerde toegang moet diagnosticeren. Om te beslissen of je wilt verbinden, [controleer de functielijst](/features/f1tv-auth#availability-matrix).

## Vereisten {/* #prerequisites */}

- Installeer F1 Sensor en zorg dat je Formule 1-account klaar is.
- Installeer de [F1TV Token Helper](https://chromewebstore.google.com/detail/f1tv-token-helper-beta/bbpgdcjohdjcechlffloekhpgdbjoafh) in Chrome of een andere Chromium-browser.
- Controleer de [live- en archiefmachtigingen](/features/f1tv-auth#subscription-requirement) voor je functie. Alleen een geslaagde koppeling kan de toegang niet bevestigen.

Als je een probleem moet melden, [schakel foutopsporingslogboekregistratie in](/help/debug-logging) voordat je het probleem reproduceert. Controleer het logboek op privégegevens voordat je het deelt.

## Hoe het werkt {/* #how-it-works */}

Openbare live timing werkt zonder koppeling. De Token Helper leest een kortstondige autorisatiewaarde uit je eigen Formule 1-browsersessie en stuurt deze alleen naar je eigen Home Assistant-koppelingscallback. Home Assistant vraagt niet om je Formule 1-gebruikersnaam of -wachtwoord.

Extra live functies vereisen geschikte accountrechten en gepubliceerde gegevens; koppeling ontgrendelt niet elke feed. Controleer na de installatie de openbare timing, de tokengezondheid en de specifieke functie die je wilt.

## Beschikbaarheid {/* #availability */}

Begin met de [beschikbaarheidsmatrix](/features/f1tv-auth#availability-matrix). Als koppeling slaagt maar een functie ontbreekt, controleer dan de machtigingen van het account en of de sessie de feed publiceert. Een succesvolle download van een replay bevestigt alleen toegang tot die opname.

## Incidentdetectie en F1TV Auth {/* #incident-detection-and-f1tv-auth */}

Bevestigde waarschuwingen werken met openbare live timing. Geauthenticeerde autogegevens kunnen eerdere kandidaatsignalen verbeteren en Track Map kan locatiecontext toevoegen. Zie [Incident Detection](/features/incident-detection) voordat je vroege waarschuwingen inschakelt.


## Stap 1 - Begin de koppeling vanuit Home Assistant {/* #step-1---start-pairing-from-home-assistant */}

In Home Assistant:

1. Open **Settings**.
2. Ga naar **Apparaten en services**.
3. Open **F1 Sensor**.
4. Selecteer **Opnieuw configureren**.
5. Selecteer **Verbind F1TV-toegang met Token Helper**.
6. Selecteer **Website openen** wanneer Home Assistant de externe stap toont.

Home Assistant opent de [koppelingspagina van de F1TV Token Helper](/help/f1tv-token-helper).
Laat dat tabblad open en actief voordat je de extensie opent.

Koppelingssessies zijn kortstondig.
Als de helper zegt dat de koppeling is verlopen, ga dan terug naar Home Assistant en start de koppeling opnieuw.

## Stap 2 - F1TV-toegang naar Home Assistant verzenden {/* #step-2---send-f1tv-access-to-home-assistant */}

Gebruik de helper in dezelfde browser waarin je je aanmeldt bij Formula 1:

1. Laat de koppelingspagina het actieve tabblad blijven.
2. Open het pop-upvenster van de extensie **F1TV Token Helper**.
3. Als de helper zegt dat er geen token beschikbaar is, selecteer **Aanmelden** en meld je aan bij Formula 1.
4. Ga terug naar het oorspronkelijke koppelings-tabblad, open de helper opnieuw en selecteer **Ophalen**.
5. Wanneer de helper klaar is, selecteer **Versturen naar Home Assistant**.

De helper slaat alleen de koppelingssessie van Home Assistant tijdelijk op terwijl je je aanmeldt.
Het slaat de F1TV-token niet permanent op.

Home Assistant zou de koppeling moeten afronden, de live timing-autorisatiewaarde moeten opslaan en de integratie opnieuw moeten laden.

## Stap 3 - Begrijp de levensduur van tokens {/* #step-3---understand-token-lifetime */}

F1TV-tokens zijn kortstondig.
Ze zijn meestal maar een paar dagen geldig. F1 Sensor probeert ze automatisch te vernieuwen tijdens hun laatste 24 uur, met gebruik van de sessie die al in het opgeslagen token is opgenomen. Home Assistant probeert ook vernieuwing als het start met een verlopen token en een bruikbare sessie. Je kunt je browser na het koppelen sluiten. Vernieuwing gebeurt naar beste vermogen; het garandeert geen permanente aanmelding of ononderbroken toegang.

De onderliggende Formula 1-sessie heeft een waargenomen levensduur van ongeveer 30 dagen vanaf de oorspronkelijke aanmelding. Automatische tokenvernieuwing verlengt die deadline niet, en Formula 1 kan de sessie eerder intrekken. Wanneer de sessie verloopt of wordt geweigerd, gebruik dan de Home Assistant-reparatie of Token Helper om je opnieuw aan te melden en opnieuw te verbinden. Tokens zonder bruikbare sessie vereisen handmatige vernieuwing.

Tijdelijke verbindingsfouten worden opnieuw geprobeerd met steeds langere vertragingen. Het monitoren van tokenverloop gaat door terwijl Home Assistant opnieuw probeert, zodat een mislukte aanvraag een verlopen token niet verbergt.

De integratie biedt twee helper-sensoren zodat je de gezondheid van het token vanuit Home Assistant kunt controleren:

```text
sensor.f1_f1tv_token_status
sensor.f1_f1tv_token_expires_at
```

Gebruik `sensor.f1_f1tv_token_status` om te zien of het token lokaal correct is opgebouwd en niet verlopen, binnenkort verloopt, verlopen is, ongeldig is of geweigerd is. Een lokaal correct opgebouwd token is niet bewezen authentiek totdat Formula 1 het accepteert tijdens een upstream-verzoek. Een geldige status bevestigt niet elke accountmachtiging en bewijst ook niet dat een bepaalde live feed data publiceert.
Gebruik `sensor.f1_f1tv_token_expires_at` om te zien wanneer het huidige token verloopt.

De integratie biedt ook twee helperknoppen wanneer F1TV-toegang beschikbaar is:

```text
button.f1_refresh_f1tv_access
button.f1_clear_f1tv_access
```

Gebruik `button.f1_refresh_f1tv_access` om vernieuwing aan te vragen. Als een nieuwe browseraanmelding nodig is, opent het de bestaande koppelingsmelding van Token Helper. Tijdelijke fouten worden automatisch opnieuw geprobeerd zonder dat je opnieuw hoeft aan te melden.
Gebruik `button.f1_clear_f1tv_access` om het opgeslagen token te verwijderen en terug te keren naar openbare live timing. Replay Mode en Formula 1-archiefmedia blijven niet beschikbaar totdat de toegang opnieuw is verbonden.

Het opgeslagen token maakt deel uit van de Home Assistant-configuratievermelding en wordt normaal gesproken opgenomen in Home Assistant-back-ups. Beschouw gedeelde back-ups als inloggegevens. Als je vermoedt dat er sprake is van blootstelling, wis dan het opgeslagen token en trek de Formula 1-browsersessie in voordat je opnieuw koppelt.

Wanneer het token verloopt of wordt geweigerd, zou openbare live timing moeten blijven werken.
Replay Mode en Formula 1-archiefmedia vereisen geaccepteerde accounttoegang. Extra livegegevens vereisen ook passende accountmachtigingen en gepubliceerde updates.

## Stap 4 - Controleer eerst de openbare fallback {/* #step-4---verify-public-fallback-first */}

Voordat je vertrouwt op extra accounttoegang, controleer je of openbare live timing nog steeds werkt.

Controleer tijdens een actieve Formula 1-sessie of relevante openbare live-entiteiten actuele updates ontvangen, zoals:

```text
sensor.f1_track_status
sensor.f1_session_status
sensor.f1_race_control
sensor.f1_driver_positions
```

Controleer daarna de tokenstatussensor en je gekozen extra functie. Kijk voor Track Map naar verse auto-posities tijdens baanactiviteit; een geaccepteerd token alleen is niet genoeg. Sommige feeds publiceren alleen wanneer een gebeurtenis plaatsvindt of tijdens een geschikte sessie, dus een rustige oefensessie-feed is geen bewijs van een authenticatieprobleem.

## Problemen oplossen {/* #troubleshooting */}

### De helper toont geen Home Assistant-koppeling {/* #the-helper-does-not-show-home-assistant-pairing */}

Laat de koppelingspagina het actieve tabblad blijven en open de helper opnieuw.
Als dat niet werkt, kopieer de volledige browser-URL van de koppelingspagina, open **Pairing link** in de helper, plak de URL en selecteer **Connect**.

### De helper opent, maar alleen handmatige export is beschikbaar {/* #the-helper-opens-but-only-manual-export-is-available */}

Zorg ervoor dat je **Connect F1TV access with Token Helper** vanuit Home Assistant hebt gestart voordat je de helper opent.

### Home Assistant wijst de koppeling af {/* #home-assistant-rejects-the-pairing */}

Start een nieuwe koppelingssessie in Home Assistant.
De oude sessie is mogelijk verlopen, al gebruikt, of aangemaakt voordat Home Assistant opnieuw werd gestart.

### De token is geldig, maar een extra functie heeft geen gegevens {/* #the-token-is-valid-but-an-extra-feature-has-no-data */}

Een geldige tokentoestand controleert de lokale gezondheid van de token. Formula 1 moet de token ook accepteren, je account moet toegang hebben tot de vereiste feed, en die feed moet gegevens voor de sessie publiceren.

Vergelijk de functie met de [beschikbaarheidsmatrix](/features/f1tv-auth#availability-matrix). Live autotelemetrie en posities ontbraken bij het geteste gratis account, terwijl openbare timing en live radiometadata wel werkten. De [vergelijking van livegegevens met datum](/features/f1tv-access-evidence#what-the-live-checks-establish) legt de ontvangen voorspellingsgegevens en ontbrekende `PitStopSeries` details vast.

Controleer voor Pit Stops aantallen en detailrecords afzonderlijk. Een gemeld aantal kan worden bijgewerkt terwijl stoptijden onbekend blijven; bandenstints vullen die ontbrekende tijden niet aan. Een later archief kan detailrecords bevatten, zelfs wanneer live levering dat niet deed. Zie [Pit Stops](/entities/pit-stops) voordat je ontbrekende details als een tokenfout beschouwt. Het mislukken van een archiefaanvraag bewijst ook niet of een live feed beschikbaar is.

### Publieke live timing werkt niet meer {/* #public-live-timing-stops-working */}

Dat is een bug.
F1TV-authenticatiefouten mogen alleen de extra F1TV-geauthenticeerde live functies downgraden.
Publieke live timing moet zonder token blijven werken.
