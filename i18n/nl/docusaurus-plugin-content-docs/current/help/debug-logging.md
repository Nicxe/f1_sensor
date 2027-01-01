---
id: debug-logging
title: "Nuttige debuglogs verzamelen"
description: "Reproduceer een probleem met F1 Sensor, download debuglogs en voeg de context toe die nodig is voor onderzoek."
---

Leg één keer vast wanneer het probleem optreedt. Vermeld je Home Assistant- en F1 Sensor-versies, wat je verwachtte en wat er gebeurde. Noem bij live- en replayproblemen de sessie en het tijdstip waarop je het probleem zag.

:::warning
Deel nooit F1TV-tokens, volledige `Authorization` headers, cookies, callback-URL's, nonce-waarden of browser-sessiedata in een issue, screenshot, logfragment of discussiepost.
Redigeer geheimen voordat je logs deelt.
:::

## Schakel debuglogging in {/* #enable-debug-logging */}

Start Home Assistant met de getroffen installatie.

1. Open **Instellingen**.
2. Ga naar **Apparaten & diensten**.
3. Open **F1 Sensor**.
4. Selecteer het menu met de drie puntjes.
5. Selecteer **Debuglogging inschakelen**.

Nadat debuglogging is ingeschakeld, reproduceer je het probleem voordat je het weer uitschakelt.

:::tip
Wanneer je debuglogging vanuit hetzelfde menu uitschakelt, downloadt Home Assistant automatisch een debuglogbestand.
Voeg dat bestand toe aan het issue nadat je eventuele geheimen hebt verwijderd.
:::

## Het probleem reproduceren {/* #reproduce-the-problem */}

Met debuglogging ingeschakeld:

1. Reproduceer het probleem dat je test of meldt.
2. Noteer het ongeveer tijdstip waarop het gebeurde.
3. Noteer de geïnstalleerde versie van F1 Sensor.
4. Noteer of de integratie openbare live timing, F1TV Auth live timing, Replay Mode of ontwikkelaarsmodus met een replay-dump gebruikt.
5. Noteer de status van `sensor.f1_f1tv_token_status` als het probleem live-auth betreft.
6. Als die aanwezig is, noteer dan de status en attributen van `sensor.f1_live_timing_mode` wanneer live timing betrokken is.

Deze details maken het eenvoudiger om logregels te koppelen aan het gedrag dat je zag.

## Rapporten over incidentdetectie {/* #incident-detection-reports */}

Voor valse positieven of ontbrekende incidentrapporten op de baan neem je hetzelfde basislogpakket op, plus:

1. Sessietype en sessienaam.
2. Betrokken coureur of racenummer.
3. Geschat tijdstip in de echte wereld en, indien relevant, uitzendtijd.
4. Huidige status van `sensor.f1_track_status`.
5. Het meest recente Race Control-bericht rond het incident.
6. De `f1_sensor_incident`-eventpayload voor de relevante `incident_id`, als er één is geactiveerd.
7. Of Live Delay, Replay Mode, No Spoiler Mode of F1TV Auth actief was.
8. Of de Track Map live of replay-auto-posities toonde.
9. De status van de Track Map-kaart, de bron en de indicator voor veroudering, indien zichtbaar.
10. Of het incidentevent `location` bevatte, en of `location.stale` `true` of `false` was.

Neem geen F1TV-tokens, autorisatieheaders, browsersessiedata of grote telemetriedumps op.

### Beta-controles voor incidenten {/* #beta-incident-checks */}

<details>
<summary>Aanvullende controles bij het testen van incidentdetectie</summary>

Bij het testen van waarschijnlijke incidentdetectie op de baan richt je je op de vraag of de formulering, de zekerheid en de timing logisch zijn vanuit het perspectief van de gebruiker.

Noteer bij elk rapport:

1. Sessietype: Race, Sprint, Kwalificatie, Training of Testen.
2. Coureur of racenummer.
3. Of de waarschuwing `candidate`, `confirmed`, `updated` of `cleared` was.
4. Vertrouwenswaarde: `low`, `medium` of `high`.
5. Volg de status en de racecontrol-context op dat moment.
6. Of de coureur in de pitstraat was, de pitstraat verliet of stil stond op het circuit.
7. Of Live Delay, Replay Mode, No Spoiler Mode of F1TV Auth actief was.
8. Of Track Map live- of replay-autoposities had.
9. De status, bron en verouderde toestand van Track Map, indien zichtbaar.
10. De `f1_sensor_incident` gebeurtenis-payload voor de relevante `incident_id`, inclusief `location` wanneer aanwezig.

Gebruik neutrale taal in meldingen. De functie is bedoeld om waarschijnlijk stilstaande auto’s en incidenten op de baan te detecteren, niet om crashes met zekerheid vast te stellen.

</details>

## Debuglogging inschakelen met YAML {/* #enable-debug-logging-with-yaml */}

Gebruik YAML alleen als de UI-optie niet beschikbaar is, als je wilt dat debuglogging al start tijdens het opstarten van Home Assistant, of als je wordt gevraagd debuglogging ingeschakeld te houden na een herstart.

Voeg dit toe aan je Home Assistant `configuration.yaml`:

```yaml
logger:
  default: warning
  logs:
    custom_components.f1_sensor: debug
```

Start Home Assistant opnieuw op nadat je de loggerconfiguratie hebt gewijzigd.

:::tip
Schakel debuglogging in voordat je het probleem reproduceert.
Logs zijn het nuttigst wanneer ze de volledige reeks bevatten vanaf de setup, herlaadactie of de mislukte actie.
:::

## Ruwe logs vinden {/* #find-raw-logs */}

Gebruik de ruwe logs van Home Assistant als je handmatig een kleiner logfragment wilt kopiëren.

1. Open **Instellingen**.
2. Ga naar **Systeem**.
3. Open **Logs**.
4. Selecteer het drie-puntjesmenu in de rechterbovenhoek.
5. Selecteer **Ruwe logs tonen**.
6. Kopieer de relevante vermeldingen rond het moment waarop het probleem zich voordeed.

![Ruwe logs tonen](/img/raw_logs.png)

## Wat je in een issue moet opnemen {/* #what-to-include-in-an-issue */}

Wanneer je een GitHub-issue aanmaakt, voeg dan toe:

1. De versie van F1 Sensor.
2. Je Home Assistant-versie.
3. Of je een bètaversie gebruikt.
4. Of je openbare live timing, F1TV Auth live timing, Replay Mode of Developer mode met een replay-dump gebruikt.
5. Wat je verwachtte dat er zou gebeuren.
6. Wat er daadwerkelijk gebeurde.
7. De status en attributen van `sensor.f1_live_timing_mode` wanneer relevant en aanwezig.
8. De status van `sensor.f1_f1tv_token_status` wanneer relevant.
9. De status, bron en verouderde toestand van Track Map wanneer relevant.
10. Relevante debugloguitvoer zonder geheimen.

Download integratiediagnostiek uit het F1 Sensor-menu indien gevraagd. [Diagnostische entiteiten](/entities/diagnostics) en het gedownloade diagnostische bestand dienen verschillende doelen; voeg het gevraagde toe. Gebruik [Hulp krijgen](/help/contact) om te kiezen waar je een melding indient.

## Debuglogging uitschakelen {/* #disable-debug-logging */}

Debuglogging kan veel loggegevens genereren.
Schakel het uit wanneer je klaar bent met testen.

Als je debuglogging via de UI hebt ingeschakeld, ga dan terug naar **Instellingen** → **Apparaten en diensten**, open **F1 Sensor**, selecteer het drie-puntjesmenu en selecteer **Debuglogging uitschakelen**.
Home Assistant downloadt het debuglogbestand wanneer debuglogging wordt uitgeschakeld.

Als je debuglogboekregistratie hebt ingeschakeld met YAML, verwijder dan het `custom_components.f1_sensor: debug`-item uit `configuration.yaml` en start Home Assistant vervolgens opnieuw.
