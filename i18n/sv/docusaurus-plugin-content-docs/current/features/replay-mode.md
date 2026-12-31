---
id: replay-mode
title: Titta på en session med Replay Mode
sidebar_label: Replay Mode
description: Ladda en avslutad Formula 1-session, synkronisera den med din inspelning och styr uppspelningen i kontrollpanelen.
---

import {Figure} from '@site/src/components/Docs';

Spela upp arkiverad tidtagning tillsammans med din egen videoinspelning. Kontrollpanelen, lamporna och aviseringarna kan följa den inspelade sessionen.

## Innan du börjar {/* #before-you-start */}

- Anslut ett Formula 1-konto via [konfiguration av F1TV-åtkomst](/help/f1tv-auth-setup). Ett gratiskonto fungerade för de testade arkivresurserna; varje session behöver fortfarande publicerade filer.
- Ha en egen videoinspelning eller repristjänst. F1 Sensor tillhandahåller tidtagningsdata, inte tillgång till videorepriser på F1 TV.
- Om du ska titta senare slår du på [No Spoiler Mode](/features/no-spoiler-mode) **innan livesessionen börjar**. Behåll det på tills du vill visa aktuella resultat.
- Använd vanligt Replay Mode. En lokal dump, utvecklarversion och betalt F1 TV-abonnemang krävs inte för det testade tidtagningsarkivet.

:::warning[Tillbakaspolning kan upprepa åtgärder]
Tillbakaspolning kan spela upp historiska tillståndsändringar och händelser igen. Reprisdrivna automationer, lampor, incidentvarningar och aviseringar kan avsiktligt köras igen.
:::

## Vad du kan förvänta dig {/* #what-to-expect */}

Redigera ditt **F1 Sensor**-kort och välj **Add module → Replay** för att samla reglagen. Du kan också använda entiteterna nedan på **System**-enheten. Behåll dina befintliga ID:n om de skiljer sig från exemplen.

<Figure src="/img/cards/examples/replay-choose.png" width={660} height={250} alt="Replay-modulen visar No replay loaded med inaktiva uppspelningsreglage och Choose replay nedanför." caption="Expandera Choose replay för att välja en inspelning. Uppspelningsreglagen blir tillgängliga efter laddning." />

[Se reprisexemplet på YouTube (01:38)](https://www.youtube.com/watch?v=R72LXKdiNxA&t=98s).

## Använda Replay Mode {/* #using-replay-mode */}

### Steg 1 – Välj en session {/* #step-1---select-a-session */}

1. För att använda det förvalda året trycker du på `button.f1_replay_refresh` för att ladda dess sessioner. För att använda ett annat år väljer du det med `select.f1_replay_year`; då laddas det årets sessioner.
2. Använd `select.f1_replay_session` för att välja en session från året.

Listan laddas vid behov för att undvika onödiga arkivförfrågningar. Efter laddning visar den avslutade sessioner från det valda året, med den senaste först.
:::info[Datatillgång]
Formula 1 styr arkivpubliceringen. En avslutad session kanske inte är tillgänglig direkt; uppdatera sessionslistan senare om den saknas.
:::

### Steg 2 – Välj startreferens {/* #step-2---choose-the-start-reference */}

Använd `select.f1_replay_start_reference` för att välja var uppspelningen börjar:

- **Formation start (race/sprint)** – Uppspelningen börjar från formationsvarvet. Detta är standard och rekommenderas för lopp och sprint, eftersom du kan fokusera på starten i stället för att trycka på en knapp när startljusen slocknar.
- **Session live** – Uppspelningen börjar när startljusen slocknar (lopp) eller depåutfarten öppnar (träning/kval). Det är det mest exakta alternativet men kräver att du trycker på spela vid exakt rätt ögonblick.
:::info
Alternativet för formationsstart gäller bara lopp och sprintsessioner. För träning och kval börjar uppspelningen alltid när sessionen blev live.
:::
:::tip[Formationsvarvets tidpunkt]
Formationsvarvets startpunkt är uppskattad. Om arkivet inte har en användbar tidigare formationsmarkör börjar uppspelningen i stället vid Session live-referensen. Jämför den laddade starten med din inspelning och justera uppspelningen vid behov.
:::

### Steg 3 – Ladda sessionen {/* #step-3---load-the-session */}

Tryck på `button.f1_replay_load` för att ladda ned sessionsdata.

Vänta tills `sensor.f1_replay_status` visar att sessionen är klar. Om nedladdningen misslyckas [kontrollerar du arkivet och kontot](/help/overview#a-replay-session-is-missing).

### Steg 4 – Synkronisera med din sändning {/* #step-4---sync-with-your-broadcast */}

Starta sessionen på TV:n eller strömningstjänsten. När du ser sessionen börja trycker du på `button.f1_replay_play` eller använder `media_player.f1_replay_player` i exakt det ögonblicket.

**För lopp och sprint** (med formationsstart som referens): Tryck på spela när formationsvarvet börjar.

**För lopp och sprint med Session live:** tryck på spela när startljusen slocknar.

**För träning och kval:** tryck på spela när sessionen blir live när depåutfarten öppnar.

Jämför sessionsklockan eller varvnumret med din inspelning. Justera tidslinjen om de börjar avvika.

### Steg 5 – Styr uppspelningen {/* #step-5---control-playback */}

Om du pausar TV:n pausar du reprisen för att behålla synkroniseringen. När du fortsätter återupptar du reprisen.

- **Pausa** – Tryck på `button.f1_replay_pause` eller pausa `media_player.f1_replay_player`
- **Återuppta** – Tryck på `button.f1_replay_play` eller spela `media_player.f1_replay_player`
- **Sök med tidslinjen** – Dra tidslinjen i Replay-modulen i F1 Sensor-kortet och släpp vid målpositionen
- **Bakåt 30 sekunder** – Tryck på `button.f1_replay_back_30` för att flytta reprisen 30 sekunder bakåt
- **Framåt 30 sekunder** – Tryck på `button.f1_replay_forward_30` för att flytta reprisen 30 sekunder framåt
- **Stoppa** – Tryck på `button.f1_replay_stop` för att avsluta uppspelningen och återgå till viloläge

<Figure src="/img/cards/examples/replay-controls.png" width={660} height={567} alt="Pausad Abu Dhabi-repris med tidslinje, 30-sekundersreglage och varvväljare." caption="Reprisen är 51 minuter och 51 sekunder från den valda starten. Använd tidslinjen för ett stort hopp eller 30-sekundersknapparna för en liten korrigering." />

---

## Reglage för sökning i repriser {/* #replay-seek-controls */}

Använd [tidslinjen, 30-sekundersknapparna eller verifierade varv- och kvalmarkörer](/features/replay-seeking) för att matcha din inspelning. Tillbakaspolning kan spela upp historiska händelser och aviseringar igen.

<span id="dragging-the-playbar" />

<span id="how-the-30-second-buttons-work" />

<span id="syncing-to-a-lap-or-qualifying-part" />

<span id="what-to-expect-1" />

<span id="best-way-to-use-it" />

[Läs hela sökbeteendet och de praktiska synkroniseringsstegen](/features/replay-seeking#replay-seek-controls).

## Efter laddning eller sökning {/* #replay-improvements */}

Laddning och sökning återställer sessionens samlade tidtagningstillstånd. Stora hopp kan fortfarande kort visa `seeking`; vänta tills åtgärden är klar innan du skickar ett nytt kommando. En tidigare visad session kan behöva laddas ned igen.

Väljarna, uppspelningsknapparna och mediaspelaren är fortfarande reglagen för Replay Mode. Du behöver inte skapa om dem efter en uppdatering. Tillbakaspolning kan fortfarande avge samma historiska händelser igen, så tänk på aviseringsbeteendet som beskrivs ovan.

En laddad repris ger även jämförelser av valda varv i [Replay telemetry](/features/weekend-analysis#compare-replay-laps). Att bläddra i [Historical archive](/features/historical-results) är en separat åtgärd: den visar resultatlistor och laddar eller startar inte en repris.

### Arkivkontroller och sparade sessioner {/* #archive-checks-and-saved-sessions */}

Före uppspelning jämför F1 Sensor arkivets sessions- och tävlingsidentifierare med ditt val. En motstridig identifierare stoppar laddningen innan några arkiverade sensoruppdateringar eller aviseringar levereras. Välj en annan session eller försök igen när arkivet har korrigerats. Saknade identifierare lämnar arkivet overifierat; matchande identifierare garanterar inte att varje tidtagningsvärde är korrekt.

Förflutna arkivtider använder millisekundprecision. Bråkdelar av sekunder tolkas konsekvent, finare precision trunkeras och ogiltiga tidsstämplar hoppas över i stället för att bli sessionens början. Varaktigheter kan överstiga 24 timmar.

En sparad session från en inkompatibel tidsstämpelparser laddas ned igen när du laddar den. Om nedladdningen misslyckas förblir uppspelning otillgänglig och du kan försöka igen senare. En ersättare blir användbar först när dess filer har byggts och kontrollerats. Kompatibla sparade sessioner återanvänds och förbättringar som bara gäller index kräver ingen ny nedladdning.

## När du ska använda Developer mode {/* #replay-mode-vs-developer-mode */}

Använd Replay Mode för att titta på en avslutad session. [Developer mode](/help/developer-mode#developer-mode-vs-replay-mode) är till för upprepningsbara tester med en lokal dump; det startar när integrationen laddas, saknar paus- och sökreglage och är dolt i vanliga versioner.

## Replay Mode jämfört med live F1TV Auth {/* #replay-mode-vs-live-f1tv-auth */}

Offentlig livetiming fungerar utan token. [F1TV Auth](/features/f1tv-auth) används både för extra livefunktioner under en verklig livesession och för att ladda ned Replay Mode-data efter att sessionen avslutats.

Det innebär att Replay Mode ibland kan visa data som offentlig livetiming inte visade under livesessionen. Till exempel kan Pit Stops, Team Radio, Championship Prediction, Track Map och positionskontext för incidenter fungera i repriser när arkivet innehåller de data som behövs.

Antal depåstopp och detaljerade stopposter är separata saker. De sparade lopparkiven från Singapore och USA innehåller stillastående tider och depågatetider som saknades i de utvalda livefönstren för USA:s `PitStopSeries`-leverans. Det garanterar inte varje arkiv eller omedelbar publicering efter en session. En misslyckad nedladdning efter sessionen bevisar inte ensam att kontot saknar liveåtkomst. Replay använder arkiverade detaljerade stopposter; liveflödets reservkälla för depågatetid fyller inte ett saknat reprisarkiv. Se [Pit Stops](/entities/pit-stops) för betydelsen av antal och tidsfält som kan vara null.

## Vad Replay Mode kan spela upp {/* #what-replay-mode-can-replay */}

| Data | Reprisbeteende |
| --- | --- |
| Offentlig livetiming | Sessionsstatus, banstatus, Race Control, väder, förartider, däck och topp tre kan spelas upp när de finns i arkivet |
| Pit Stops | Fungerar när reprisarkivet innehåller depåstoppsdata |
| Team Radio | Fungerar när reprisarkivet innehåller teamradioklipp |
| Championship Prediction | Fungerar när reprisarkivet innehåller prognosdata |
| Formation Start | Fungerar för lopp och sprintsessioner när reprisdata stöder det |
| Track Map | Efter bästa förmåga när reprisarkivet innehåller bilpositionsdata |
| Incident Detection | Fungerar från uppspelad offentlig tidtagning och kan använda positionskontext från reprisens Track Map när sådan finns |

Replay Track Map arbetar efter bästa förmåga. Om den laddade sessionen inte innehåller användbara bilpositionsdata väntar [Track Map](/features/track-map)-kortet i stället för att visa missvisande bilpositioner.

---

## Entiteter {/* #entities */}

Replay Mode lägger till flera kontrollentiteter i Home Assistant.

### Konfigurationsentiteter {/* #configuration-entities */}

Den [fullständiga kontrollistan](/reference/replay-controls#configuration-entities) innehåller väljare för år, session och startreferens samt knappar för laddning, uppspelning, paus, stopp, sökning och uppdatering.

### Mediaspelare {/* #media-player */}

Använd `media_player.f1_replay_player` för standardfunktionerna spela, pausa, stoppa, söka och positionsföljning. Den kan styras av kompatibla mediaspelare, kontrollpaneler och fjärrkontroller. Se [tillstånd och attribut](/reference/replay-controls#media-player-entity).

### Statussensor {/* #status-sensor */}

| Entitet | Syfte |
| --- | --- |
| `sensor.f1_replay_status` | Visar aktuellt repristillstånd och förlopp |

### Kontrollpanelskort {/* #dashboard-card */}

Lägg till modulen **Replay** i [F1 Sensor-kortet](/cards/modular). Den samlar Replay Mode-väljarna, reglage för laddning/uppspelning/paus/stopp, synkronisering av varv eller kvaldel, dragbar tidslinje, 30-sekunders sökknappar, uppdateringsknapp och förloppsvisning i en modul. Lägg till **Replay telemetry** när du också vill jämföra inspelade förarvarv.

---

## Reprisens marshal-flaggor {/* #replay-marshal-flags */}

För sektorlampor aktiverar du **Replay marshal flags** på System-enheten **innan du laddar en session**. Den är inaktiverad som standard. Aktivering kan ladda om integrationen och stoppa uppspelningen. Den fungerar bara för inspelningar som stöds.

<span id="example-for-two-wled-segments" />

[Kontrollera täckning och sensorfält](/entities/marshal-flags) eller [koppla flaggor till WLED-segment](/entities/marshal-flags#example-for-two-wled-segments).

<span id="media-player-entity" />
<span id="replay-status-sensor" />

## Exempel: Synkronisera med Apple TV {/* #example-sync-with-apple-tv */}

Använd [blueprinten Replay Sync](/blueprints/replay-sync) efter manuell synkronisering eller kopiera [det fullständiga Apple TV-alternativet i YAML](/blueprints/replay-sync#yaml-alternative). Den följer uppspelning och paus, inte uppspelningsposition eller sökning på TV:n.

## Ytterligare entiteter i Replay Mode {/* #additional-entities-in-replay-mode */}

Replay Mode skickar stödd arkiverad tidtagning genom integrationens liveentiteter. Det kan omfatta data som offentlig livetiming inte ger. Aktiverade entiteter kan uppdateras när arkivet innehåller nödvändiga data, och vissa kan även uppdateras live med valfri [F1TV Auth](/features/f1tv-auth).

| Entitet | Beskrivning |
| --- | --- |
| `sensor.f1_pitstops` | Depåstoppshändelser och tidtagning per bil |
| `sensor.f1_championship_prediction_drivers` | Prognostiserad ställning i förarmästerskapet |
| `sensor.f1_championship_prediction_teams` | Prognostiserad ställning i konstruktörsmästerskapet |
| `binary_sensor.f1_formation_start` | Detektering av formationsstart för lopp och sprintsessioner |

Aktiverade entiteter kan förbli registrerade innan uppspelningen börjar. Utanför Replay Mode beror tillgängligheten på livesessionen, valfri F1TV Auth och publicerade data. Se [tillgänglighetsmatrisen](/features/f1tv-auth#availability-matrix).

[Track map-modulen](/features/track-map) är ingen vanlig entitet. Den kan visa bilpositioner i repriser när reprisarkivet innehåller nödvändiga positionsdata.

För fullständiga uppgifter om varje entitet, se [referensen för livedata](/entities/live-data).

---

## Begränsningar {/* #limitations */}

- Medan repris är aktiv tar integrationen inte emot livedata. Stoppa reprisen för att återgå till liveläge.
- Replay ersätter inte varje entitet med historiska data. Framför allt behåller [Starting Grid](/entities/starting-grid) kontexten för aktuell eller kommande helg i stället för att skrivas över av en äldre repris.
- Funktionen för kalibrering av livefördröjning är avstängd under repris.
- Långa sökningar kan kort visa repristillståndet `seeking` medan integrationen återställer rätt sessionstillstånd.
- Tillbakaspolning kan spela upp historiska händelser igen, så reprisdrivna automationer och aviseringar kan köras igen.
- Track Maps positionskontext i repriser arbetar efter bästa förmåga och kan saknas för sessioner utan användbara bilpositionsdata.
- Replay Mode skyddar inte i sig mot spoilers. Använd [No Spoiler Mode](/features/no-spoiler-mode) för att hålla kontrollpanelen fryst tills du är redo att titta.
