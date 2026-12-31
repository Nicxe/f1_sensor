---
id: diagnostics
title: Diagnostik
description: Kontrollera anslutning, återuppspelning och F1TV-tokenstatus samt förstå den nedladdade diagnostiköversikten.
---

Kontrollera anslutningen, återuppspelningsstatusen eller kontostatusen innan du samlar loggar. Börja med det symptom du ser.

## Börja med symptomet {/* #start-with-the-symptom */}

| Symptom | Kontrollera först |
| --- | --- |
| Liveentiteter är otillgängliga | Pågår en session och är livedata aktiverade? Se [livetillgänglighet](/entities/live-data#availability-model) |
| Extra F1TV-data har upphört | [Tokenstatus](#f1tv-token-status), därefter [F1TV-konfiguration](/help/f1tv-auth-setup) |
| Återuppspelning laddas eller har stannat | [Återuppspelningsstatus](#replay-status) och dess `download_error` eller `index_error` |
| Track Map saknar bilar | [Track Map-diagnostik](#track-map-diagnostics) och kortets synliga status |
| En incidentavisering var oväntad | [Incidentdiagnostik](#incident-detection-diagnostics), sessionstid och relevant händelse |

## Ladda ned diagnostik {/* #download-diagnostics */}

Öppna **Inställningar > Enheter och tjänster > F1 Sensor** och använd integrationspostens meny för att ladda ned diagnostik. Filen innehåller en kompakt sammanfattning av körningen; den skiljer sig från entitetsattributen nedan.

Vissa diagnostikentiteter skapas bara när en funktion eller ett utvecklingsgränssnitt är aktiverat. Om en entitet saknas använder du nedladdad diagnostik och [felsökningsloggar](/help/debug-logging).

Diagnostik ska inte innehålla tokenvärden, auktoriseringshuvuden, cookies, parkopplings-URL:er, nonce-värden eller detaljerade bilrörelsedata. Kontrollera filen innan du delar den i ett ärende.

## Entitetsöversikt {/* #entities-summary */}

| Entitet | Information |
| --- | --- |
| [sensor.f1_live_timing_mode](#live-timing-mode) | Aktuellt livetidtagningsläge (`idle`, `live`, `replay`) och livedataaktivitet, om tillgängligt |
| [binary_sensor.f1_live_timing_online](#live-timing-online) | Anslutningsindikator för livetidtagning, om tillgänglig |
| [sensor.f1_replay_status](#replay-status) | Återuppspelningens tillstånd och förlopp |
| [sensor.f1_f1tv_token_status](#f1tv-token-status) | F1TV-tokenstatus med känsliga uppgifter borttagna |
| [sensor.f1_f1tv_token_expires_at](#f1tv-token-expires-at) | Utgångstid för sparad F1TV-token för livetidtagning |

---

## Livetidtagningsläge {/* #live-timing-mode */}

`sensor.f1_live_timing_mode` – Diagnostiksensor som visar vilket tidtagningsläge integrationen använder. Entiteten kan vara dold i vanliga utgåvor.

**Tillstånd (uppräknade värden)**
- Ett av: `idle`, `live`, `replay`.

**Attribut**

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| reason | sträng | Varför aktuellt livetidtagningsläge är aktivt (efter bästa förmåga) |
| window | sträng | Etikett för aktuellt livetidtagningsfönster (efter bästa förmåga) |
| schedule_source | sträng | Hur liveschemat fastställdes (efter bästa förmåga) |
| index_http_status | tal | HTTP-statuskod för senaste hämtning av schemaindex (efter bästa förmåga) |
| fallback_active | booleskt värde | Sant om schemat använder en reservkälla (efter bästa förmåga) |
| last_schedule_error | sträng | Feldetaljer från senaste schemahämtningsförsöket (efter bästa förmåga) |
| heartbeat_age_s | tal | Sekunder sedan senaste heartbeat-ramen (efter bästa förmåga) |
| activity_age_s | tal | Sekunder sedan senaste livedataaktiviteten (efter bästa förmåga) |

Vanliga användare behöver oftast bara sensortillståndet, tokenstatusen och veta om offentlig livetidtagning fortfarande fungerar. Underhållare kan be om fler avancerade attribut vid felsökning av ett specifikt problem.

---

## Livetidtagning online {/* #live-timing-online */}

`binary_sensor.f1_live_timing_online` – Diagnostisk anslutningsindikator för livetidtagningens transport. Entiteten kan vara dold i vanliga utgåvor.

**Tillstånd (on/off)**
- `on` när återuppspelning är aktiv eller när ett livetidtagningsfönster är aktivt och färsk livedataaktivitet upptäcks.
- `off` utanför livetidtagningsfönstret eller när livedata verkar inaktiva.

**Attribut**

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| mode | sträng | Ett av `idle`, `live`, `replay` |
| reason | sträng | Varför aktuellt livetidtagningsläge är aktivt (efter bästa förmåga) |
| online_threshold_s | tal | Högsta ålder i sekunder innan livetidtagningen betraktas som offline |
| heartbeat_age_s | tal | Sekunder sedan senaste heartbeat-ramen (efter bästa förmåga) |
| activity_age_s | tal | Sekunder sedan senaste livedataaktiviteten (efter bästa förmåga) |
| effective_age_s | tal | Åldersvärde som används vid onlinekontrollen (efter bästa förmåga) |

---

## Track Map-diagnostik {/* #track-map-diagnostics */}

Nedladdad diagnostik innehåller `runtime.track_map` när körningsdata för Track Map finns.

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| source | sträng | Aktuell källa, till exempel `live` eller `replay` |
| status | sträng | Körningsstatus, till exempel `active`, `no_session`, `no_position_data`, `stale` eller `closed` |
| replay_state | sträng | Återuppspelningstillstånd när Replay Mode är aktivt |
| circuit_short_name | sträng | Läsbart kortnamn för banan när känt |
| circuit_id | sträng | Banidentifierare som F1 Sensor använder när matchning finns |
| point_count | tal | Antal tillgängliga kartpunkter |
| rotation | tal | Kartrotation i grader när tillgänglig |
| approval_status | sträng | Kartans godkännandestatus när känd |
| driver_count | tal | Antal förare i aktuell Track Map-ögonblicksbild |
| stale | booleskt värde | Sant när livepositionsdata är äldre än Track Maps färskhetsfönster |

Fälten hjälper till att förklara varför [Track Map-kortet](/features/track-map) visar `Live`, `Replay`, `Waiting`, `Stale`, `No geometry`, `No session` eller `Not loaded`.

---

## Diagnostik för incidentdetektering {/* #incident-detection-diagnostics */}

När incidentdetektering är tillgänglig innehåller den nedladdade diagnostikfilen sammanfattningen `runtime.incident_detection`.

**Fält**

| Fält | Typ | Beskrivning |
| --- | --- | --- |
| active_count | tal | Antal för närvarande aktiva incidentposter |
| highest_confidence | sträng | Högsta aktiva tillförlitlighet, till exempel `medium` eller `high` |
| latest_incident_id | sträng | Stabil identifierare för den senaste incidentuppdateringen |
| latest_driver_number | sträng | Bilnummer för den senaste incidentuppdateringen |
| latest_driver_tla | sträng | Förarförkortning för den senaste incidentuppdateringen |
| latest_reason | sträng | Neutral orsakskod för den senaste uppdateringen |
| latest_phase | sträng | Senaste incidentfasen |
| session_type | sträng | Sessionstyp med gemener, som `race`, `sprint`, `qualifying` eller `practice` |
| session_name | sträng | Läsbart sessionsnamn |
| data_quality | sträng | Datakällans kvalitet, till exempel `live`, `replay` eller `bootstrap` |
| latest_location | objekt | Valfri senaste platssammanfattning från Track Map |
| available | booleskt värde | Om incidentkoordinatorn för närvarande är tillgänglig |

:::info
Diagnostiken visar avsiktligt bara antal och senaste metadata. Använd [händelsen `f1_sensor_incident`](/entities/events#on-track-incident) när du behöver fullständiga händelsedata för automationer eller felsökning.
:::

---

## Återuppspelningsstatus {/* #replay-status */}

`sensor.f1_replay_status` rapporterar `idle`, `selected`, `loading`, `ready`, `playing`, `paused` eller `seeking`. Granska `download_error` när en laddning misslyckas och `index_error` när sessionslistan inte kan laddas.

Den fullständiga tillstånds- och attributtabellen finns i [Återuppspelningskontroller](/reference/replay-controls#replay-status-sensor). Uppspelningsposition och varaktighet är relativa till vald startreferens för uppspelningen.

## F1TV-tokenstatus {/* #f1tv-token-status */}

`sensor.f1_f1tv_token_status` – Status med känsliga uppgifter borttagna för den valfria F1TV-tokenen för livetidtagning.

:::info
F1TV Auth är valfritt. Offentlig livetidtagning fortsätter fungera utan token. Endast extra funktioner för autentiserad liveåtkomst är beroende av denna status.
:::

**Tillstånd (uppräknade värden)**
- Ett av: `not_configured`, `valid`, `expiring_soon`, `expired`, `invalid`, `rejected`.

| Värde | Beskrivning |
| --- | --- |
| `not_configured` | Ingen F1TV-token för livetidtagning har parkopplats |
| `valid` | Den sparade tokenen är lokalt korrekt formaterad och har inte gått ut; enbart detta tillstånd bevisar ännu inte att källan godtar den |
| `expiring_soon` | Den sparade tokenen har inte gått ut men bör snart ersättas; åtkomst till källan beror fortfarande på Formula 1 |
| `expired` | Den sparade tokenen har gått ut |
| `invalid` | Den sparade tokenen kunde inte tolkas eller valideras |
| `rejected` | Formula 1 avvisade den sparade tokenen |

Den lokala tokenkontrollen verifierar inte äkthet. Formula 1 måste godta tokenen under en begäran innan autentiserade livedata kan användas. Offentlig livetidtagning förblir tillgänglig utan den.

Tokenstatus, kontobehörigheter och aktuell dataleverans är separata kontroller. Ett gratiskonto kan ha en giltig, godkänd token och ta emot stallradiometadata eller arkivdata från avslutade sessioner utan att ta emot livetelemetri eller bilpositioner. Tolka inte enbart ett tyst flöde som avvisade inloggningsuppgifter. Se [kontoåtkomst och livetillgänglighet](/features/f1tv-auth).

I nedladdad diagnostik beskriver listor över begärda eller aktiva liveflöden prenumerationer, inte bekräftad leverans. För flöden i aktivitetsöversikten, kontrollera antalet mottagna ramar och åldern på senaste data; ett utelämnat flöde betyder inte noll leverans. Ett direkt dataset markerat `ready` betyder att dess projektion kan läsas, inte att alla bakomliggande flöden finns. En första ögonblicksbild eller en ökande mottagningsräknare fastställer inte ensam färskt liveinnehåll; jämför meningsfulla förändringar för aktuell session. Ett flöde kan också vara tyst eftersom sessionen inte publicerar det.

**Attribut**

| Attribut | Typ | Beskrivning |
| --- | --- | --- |
| auth_configured | booleskt värde | Sant när en token är sparad |
| used_for_live_timing | booleskt värde | Sant när tokenen är vald för autentiserade liveprenumerationer; detta bekräftar inte mottagning av alla begärda flöden |
| expires_at | sträng | ISO-8601-tidsstämpel för utgångstid, eller `null` |
| reason | sträng | Orsak med känsliga uppgifter borttagna när tokenen är ogiltig, utgången eller avvisad |

---

## Utgångstid för F1TV-token {/* #f1tv-token-expires-at */}

`sensor.f1_f1tv_token_expires_at` – Tidsstämpelsensor som visar när sparad F1TV-token för livetidtagning går ut.

**Tillstånd**
- Tidsstämpel, eller `unknown` när ingen giltig utgångstid finns.

**Attribut**

Sensorn exponerar samma attribut med känsliga uppgifter borttagna som [F1TV-tokenstatus](#f1tv-token-status): `auth_configured`, `used_for_live_timing`, `expires_at` och `reason`.

:::tip
Använd `sensor.f1_f1tv_token_status` för automationer som behöver upptäcka ogiltiga eller avvisade tokenvärden. Använd denna tidsstämpelsensor när du vill ha påminnelser innan tokenen går ut.
:::
