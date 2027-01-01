---
id: diagnostics
title: "Diagnostiek"
description: "Controleer de gezondheid van de verbinding, replay en F1TV-token, en begrijp de gedownloade diagnostische samenvatting."
---

Controleer de verbinding, de replaystatus of de accountgezondheid voordat je logs verzamelt. Begin met het symptoom dat je kunt zien.

## Begin met het symptoom {/* #start-with-the-symptom */}

| Symptoom | Controleer eerst |
| --- | --- |
| Live-entiteiten zijn niet beschikbaar | Is er een sessie actief en zijn livegegevens ingeschakeld? Zie [live beschikbaarheid](/entities/live-data#availability-model) |
| Extra F1TV-gegevens zijn gestopt | [Tokenstatus](#f1tv-token-status), daarna [F1TV-configuratie](/help/f1tv-auth-setup) |
| Replay wordt geladen of blijft hangen | [Replaystatus](#replay-status) en de `download_error` of `index_error` |
| Trackmap heeft geen auto's | [Trackmap-diagnostiek](#track-map-diagnostics) en de zichtbare status van de kaart |
| Een incidentmelding was onverwacht | [Incidentdiagnostiek](#incident-detection-diagnostics), sessietijd en het relevante evenement |

## Diagnostiek downloaden {/* #download-diagnostics */}

Open **Instellingen > Apparaten en diensten > F1 Sensor** en gebruik vervolgens het menu van de integratievermelding om diagnostiek te downloaden. Het bestand bevat een compacte runtime-samenvatting; dit verschilt van de entiteitsattributen hieronder.

Sommige diagnostische entiteiten worden alleen gemaakt wanneer een functie of ontwikkelinterface is ingeschakeld. Als een entiteit ontbreekt, gebruik dan de gedownloade diagnostiek en [debuglogs](/help/debug-logging).

Diagnostiek moet tokens, autorisatieheaders, cookies, koppelings-URL's, noncewaarden en gedetailleerde gegevens over autobewegingen uitsluiten. Controleer het bestand voordat je het deelt in een issue.

## Samenvatting van entiteiten {/* #entities-summary */}

| Entiteit | Info |
| --- | --- |
| [sensor.f1_live_timing_mode](#live-timing-mode) | Huidige live timingmodus (`idle`, `live`, `replay`) en activiteit van livegegevens, indien aanwezig |
| [binary_sensor.f1_live_timing_online](#live-timing-online) | Indicator voor live timingverbinding, indien aanwezig |
| [sensor.f1_replay_status](#replay-status) | Replaystatus en voortgang |
| [sensor.f1_f1tv_token_status](#f1tv-token-status) | Geredigeerde status van de gezondheid van de F1TV-token |
| [sensor.f1_f1tv_token_expires_at](#f1tv-token-expires-at) | Vervaltijd voor de opgeslagen F1TV live timing-token |

---

## Live Timing-modus {/* #live-timing-mode */}

`sensor.f1_live_timing_mode` - Diagnostische sensor die laat zien welke timingmodus de integratie momenteel gebruikt. Deze entiteit kan in normale releases verborgen zijn.

**Status (enum)**
- Een van: `idle`, `live`, `replay`.

**Attributen**

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| reason | string | Waarom de huidige live timingstatus actief is (best effort) |
| window | string | Huidig label van het live-timingvenster (best effort) |
| schedule_source | string | Hoe het live schema is opgelost (best effort) |
| index_http_status | number | HTTP-statuscode van de laatste fetch van de schema-index (best effort) |
| fallback_active | boolean | True als het schema een fallbackbron gebruikt (best effort) |
| last_schedule_error | string | Foutdetails van de laatste poging om het schema op te halen (best effort) |
| heartbeat_age_s | number | Seconden sinds het laatste heartbeat-frame (best effort) |
| activity_age_s | number | Seconden sinds de laatste livegegevensactiviteit (best effort) |

Normale gebruikers hebben meestal alleen de sensortoestand, tokenstatus en of publieke live timing nog werkt nodig. Beheerders kunnen om extra geavanceerde attributen vragen bij het oplossen van een specifiek probleem.

---

## Live Timing Online {/* #live-timing-online */}

`binary_sensor.f1_live_timing_online` - Diagnostische connectiviteitsindicator voor het live-timingtransport. Deze entiteit kan in normale releases verborgen zijn.

**Status (aan/uit)**
- `on` wanneer replay actief is, of wanneer een live-timingvenster actief is en recente livegegevensactiviteit wordt gedetecteerd.
- `off` wanneer buiten het live-timingvenster of wanneer livegegevens inactief lijken.

**Attributen**

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| mode | string | Een van `idle`, `live`, `replay` |
| reason | string | Waarom de huidige live-timingstatus actief is (best effort) |
| online_threshold_s | number | Maximale leeftijd in seconden voordat live timing als offline wordt beschouwd |
| heartbeat_age_s | number | Seconden sinds het laatste heartbeat-frame (best effort) |
| activity_age_s | number | Seconden sinds de laatste livegegevensactiviteit (best effort) |
| effective_age_s | number | Leeftijdswaarde gebruikt voor de onlinecontrole (best effort) |

---

## Track Map Diagnostiek {/* #track-map-diagnostics */}

Gedownloade diagnostiek bevat `runtime.track_map` wanneer Track Map-runtimegegevens bestaan.

| Veld | Type | Beschrijving |
| --- | --- | --- |
| bron | string | Huidige bron, zoals `live` of `replay` |
| status | string | Runtime-status, zoals `active`, `no_session`, `no_position_data`, `stale`, of `closed` |
| replay_state | string | Herhaalstatus, wanneer de Herhaalmodus actief is |
| circuit_short_name | string | Menselijk leesbare korte circuitnaam, indien bekend |
| circuit_id | string | Circuit-id gebruikt door F1 Sensor, wanneer gekoppeld |
| point_count | number | Aantal beschikbare kaartpunten |
| rotatie | number | Kaartrotatie in graden, indien beschikbaar |
| approval_status | string | Kaartgoedkeuringsstatus, indien bekend |
| driver_count | number | Aantal coureurs dat momenteel aanwezig is in de Track Map-snapshot |
| verouderd | boolean | Waar wanneer live positiedata ouder is dan het versheidsvenster van de Track Map |

Deze velden helpen verklaren waarom de [Track Map](/features/track-map)-kaart `Live`, `Replay`, `Waiting`, `Stale`, `No geometry`, `No session` of `Not loaded` toont.

---

## Diagnostiek voor incidentdetectie {/* #incident-detection-diagnostics */}

Wanneer incidentdetectie beschikbaar is, bevat het gedownloade diagnostische bestand een `runtime.incident_detection`-samenvatting.

**Velden**

| Veld | Type | Beschrijving |
| --- | --- | --- |
| active_count | number | Aantal momenteel actieve incidentrecords |
| highest_confidence | string | Hoogste actieve betrouwbaarheid, zoals `medium` of `high` |
| latest_incident_id | string | Stabiele id voor de meest recente incidentupdate |
| latest_driver_number | string | Autonummer voor de laatste incidentupdate |
| latest_driver_tla | string | Afkorting van de coureur voor de laatste incidentupdate |
| latest_reason | string | Neutrale redencode voor de laatste update |
| latest_phase | string | Laatste incidentfase |
| session_type | string | Kleine lettertype sessietype, zoals `race`, `sprint`, `qualifying`, of `practice` |
| session_name | string | Menselijk leesbare sessienaam |
| data_quality | string | Databronkwaliteit, zoals `live`, `replay`, of `bootstrap` |
| latest_location | object | Optionele samenvatting van de nieuwste Track Map-locatie |
| beschikbaar | boolean | Of de incidentcoördinator momenteel beschikbaar is |

:::info
Diagnostics tonen opzettelijk alleen aantallen en de nieuwste metagegevens. Gebruik het [`f1_sensor_incident` event](/entities/events#on-track-incident) wanneer je de volledige gebeurtenisgegevens nodig hebt voor automatiseringen of probleemoplossing.
:::

---

## Terugspoelstatus {/* #replay-status */}

`sensor.f1_replay_status` rapporteert `idle`, `selected`, `loading`, `ready`, `playing`, `paused`, of `seeking`. Controleer `download_error` wanneer een laadactie mislukt en `index_error` wanneer de sessielijst niet kan worden geladen.

De volledige staat- en attributentabel staat in [afspeelbediening](/reference/replay-controls#replay-status-sensor). Afspeelpositie en duur zijn relatief ten opzichte van de geselecteerde referentie voor het afspeelstartpunt.

## F1TV-tokentoestand {/* #f1tv-token-status */}

`sensor.f1_f1tv_token_status` - Afgeschermde status voor de optionele F1TV live timing-token.

:::info
F1TV Auth is optioneel. Openbare live timing blijft werken zonder token. Alleen extra live-authfuncties zijn afhankelijk van deze status.
:::

**Status (enum)**
- Een van: `not_configured`, `valid`, `expiring_soon`, `expired`, `invalid`, `rejected`.

| Waarde | Beschrijving |
| --- | --- |
| `not_configured` | Er is geen F1TV live timing-token gekoppeld |
| `valid` | Het opgeslagen token is lokaal correct gevormd en niet verlopen; acceptatie door de server is met deze status alleen nog niet bewezen |
| `expiring_soon` | Het opgeslagen token is nog niet verlopen, maar moet binnenkort worden vervangen; toegang tot de server hangt nog steeds af van Formula 1 |
| `expired` | Het opgeslagen token is verlopen |
| `invalid` | Het opgeslagen token kon niet worden geparseerd of gevalideerd |
| `rejected` | Formula 1 heeft het opgeslagen token geweigerd |

De lokale tokencontrole verifieert niet de authenticiteit. Formula 1 moet het token accepteren tijdens een verzoek voordat geauthenticeerde livegegevens kunnen worden gebruikt. Openbare live timing blijft zonder dit token beschikbaar.

Tokengezondheid, accountrechten en de huidige gegevenslevering zijn afzonderlijke controles. Een gratis account kan een geldig, geaccepteerd token hebben en Team Radio-metagegevens of gearchiveerde gegevens van een voltooide sessie ontvangen, terwijl er geen live telemetry of autoposities worden ontvangen. Zie een stille stream niet alleen als geweigerde inloggegevens. Zie [accounttoegang en beschikbaarheid van livegegevens](/features/f1tv-auth).

In gedownloade diagnostics beschrijven aangevraagde of actieve live-streamlijsten abonnementen, niet bevestigde aflevering. Controleer voor streams die in de activiteitenoverzicht staan het aantal ontvangen frames en de leeftijd van de nieuwste gegevens; een weggelaten stream betekent niet dat er geen levering was. Een directe dataset gemarkeerd als `ready` betekent dat de projectie ervan kan worden gelezen, niet dat elke onderliggende feed aanwezig is. Een eerste snapshot of een oplopende ontvangstteller alleen bewijst nog geen verse live-inhoud; vergelijk zinvolle wijzigingen voor de huidige sessie. Een stream kan ook stil zijn omdat de sessie deze niet publiceert.

**Attributen**

| Attribuut | Type | Beschrijving |
| --- | --- | --- |
| auth_configured | boolean | True wanneer een token is opgeslagen |
| used_for_live_timing | boolean | True wanneer het token is geselecteerd voor geauthenticeerde live-abonnementen; dit bevestigt niet dat van elke gevraagde feed ontvangst is bevestigd |
| expires_at | string | ISO-8601-vervaltijdstempel, of `null` |
| reden | string | Gemaskeerde reden wanneer het token ongeldig, verlopen of geweigerd is |

---

## F1TV-token verloopt op {/* #f1tv-token-expires-at */}

`sensor.f1_f1tv_token_expires_at` - Tijdstempelsensor die aangeeft wanneer het opgeslagen F1TV-live timing-token verloopt.

**Status**
- Tijdstempel, of `unknown` wanneer er geen geldige vervaldatum beschikbaar is.

**Attributen**

Deze sensor toont dezelfde gemaskeerde attributen als [F1TV Token Status](#f1tv-token-status): `auth_configured`, `used_for_live_timing`, `expires_at` en `reason`.

:::tip
Gebruik `sensor.f1_f1tv_token_status` voor automatiseringen die ongeldige of geweigerde tokens moeten detecteren. Gebruik deze tijdstempelsensor wanneer je herinneringen wilt voordat het token verloopt.
:::
