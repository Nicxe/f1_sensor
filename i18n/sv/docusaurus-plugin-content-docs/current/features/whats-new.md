---
id: whats-new
title: Nyheter
description: Utforska F1 Sensor 7.0 med Next race, teamkamratjämförelser, historiska resultat, reprisflaggor och podiumautomationer.
---

I F1 Sensor 7.0 kan du räkna ned till nästa session, jämföra teamkamrater och utforska tidigare lopp från ett enda kontrollpanelskort. Du kan också följa lokala gula flaggor i repriser och utlösa en automation när Grand Prix-podiet publiceras.

Kontrollera din installerade version och [dokumentationskanal](/getting-started/release-channels#documentation-previews) innan du provar dessa funktioner.

Efter att du uppdaterat F1 Sensor startar du om Home Assistant och laddar om kontrollpanelen för att ladda motsvarande kortfiler. Se [installation och uppdatering av kort](/cards/installation) om kortet eller ett alternativ saknas.

## Nyheter i 7.0 {/* #whats-new-in-70 */}

### Planera nästa tävlingshelg {/* #plan-the-next-race-weekend */}

Öppna **Module options** i **Overview** och ställ in **Overview mode** på **Next race**. Mellan sessionerna kan du se nedräkningen, helgformatet, schemat och varvantal. Utforska senaste vinnarna och snabbaste varven samt loppvarvrekorden för Sakhir och Monza 2027.

Logga in på Formula 1 i integrationen för att se den preliminära eller bekräftade första startledet när en sprint- eller Grand Prix-startuppställning finns. Din sparade layout återkommer när sessionen börjar. Se [Next race mellan sessioner](/cards/weekend#next-race-between-sessions).

### Jämför förare och team {/* #compare-drivers-and-teams */}

- [Teammate duels](/cards/comparisons#teammate-duels-module) låter dig jämföra två förare i vyn **Comparison** eller **Table**. Se Grand Prix- och sprintresultat, brutna lopp och kvalavstånd i sekunder och procent.
- [Team statistics](/cards/comparisons#team-statistics-module) följer en konstruktörs säsong genom förarbyten.
- [Pit service](/cards/comparisons#pit-service) låter dig jämföra stillastående stopptider i båda modulerna. Se vilken teamkamrat som hade lägre medianstopptid vid varje Grand Prix.

### Utforska tidigare sessioner {/* #explore-past-sessions */}

Lägg till [kolumnen Best lap](/features/historical-results#add-the-archive-module) i en Grand Prix-resultatlista i **Historical archive** för att se varje förares snabbaste varv. Du kan också bläddra bland [tränings- och sprintkvalresultat](/features/historical-results#practice-and-sprint-qualifying) eller jämföra [depåstopp per team](/features/historical-results#pit-stops-by-team) över en säsong.

### Följ flaggor och automatisera podiumuppdateringar {/* #follow-flags-and-automate-podium-updates */}

- Aktivera [Replay marshal flags](/features/replay-mode#replay-marshal-flags) innan du laddar en inspelning för att se vilka sektorer som har lokala gula eller dubbla gula flaggor.
- Aktivera **Last Race Results** och använd [Grand Prix-podiumhändelsen](/entities/events#grand-prix-podium) för att utlösa en automation när alla tre podiumplatser har publicerats.

### Styr när moduler visas {/* #control-when-modules-appear */}

Nya **NOT**-grupper visar en modul bara när inget av villkoren matchar. Sparade grupper behåller sitt ursprungliga beteende. Se [Synlighetsvillkor](/cards/shared-options#show-modules-conditionally) för att välja hur gruppen fungerar.

## Börja med ett kort {/* #start-with-one-card */}

Lägg till **F1 Sensor** från Home Assistants kortväljare och välj en av sex förinställningar:

| Du vill … | Börja med |
| --- | --- |
| Planera nästa tävling | **Race weekend** |
| Jämföra aktuellt väder och prognos | **Weather comparison** |
| Följa träning, kval, sprint eller lopp | **Follow the session** |
| Hålla en förare i fokus | **My driver** |
| Granska resultat och mästerskapets utveckling | **Results and championship** |
| Välja varje modul själv | **Build your own** |

Förinställningar är redigerbara utgångspunkter. Alla använder `custom:f1-sensor-card` och samma redigerare.

## Kombinera moduler {/* #combine-20-modules */}

Använd [modulguiden](/cards/cards-overview#find-a-module) för att jämföra moduler för planering, tidtagning, repris och analys och kontrollera deras datakrav.

Moduler kan flyttas, dupliceras, inaktiveras eller begränsas till valda sessionsfaser. De kan ärva kortets fokus på förare, team och session eller behålla oberoende val.

## Konfigurera innehåll och presentation tillsammans {/* #configure-content-and-presentation-together */}

Den visuella redigeraren omfattar nu:

- modulfält, filter och presentation
- delade eller låsta live-, repris- och arkivsessioner
- staplade layouter eller flikar
- visuella stilarna F1, Home Assistant och Minimal
- täthet, typografi, logotyper, flaggor, teamfärger och däckvisning
- tidtagningsfärger med form- eller textsignaler
- beteende vid otillgängliga data, behållna mätvärden och Freeze view
- återanvändbara mallar och fullständig JSON-export/import

Se [Bygg ditt F1 Sensor-kort](/cards/modular) för hela arbetsflödet, [specifika modulguider](/cards/modular#choose-the-information-you-want) för detaljerat beteende och [gemensamma inställningar](/cards/shared-options) för exakta reglage som gäller hela kortet.

## Flytta en befintlig kontrollpanel {/* #move-an-existing-dashboard */}

Korttyperna med ett enda användningsområde har tagits bort från integrationen. Se [Byt till F1 Sensor-kortet](/cards/modular-migration) för att ersätta en ruta eller hitta det arkiverade paketet.

## Välj medvetet mellan arkiv, repris och analys {/* #use-archive-replay-and-analysis-deliberately */}

| Behov | Använd |
| --- | --- |
| Bläddra i en publicerad historisk resultatlista | Historical archive |
| Spela upp en inspelad session genom F1-entiteter | Replay |
| Jämföra inspelade förarvarv | Replay telemetry |
| Undersöka belägg för tempo och depåcykler | Strategy analysis |
| Granska upptäckta sessionshändelser | Session timeline |
| Undersöka tät körning och positionsändringar | Battles and position changes |

Val i Historical archive startar inte Replay Mode. Replay och Live Delay förblir gemensamma integrationsreglage snarare än oberoende spelare i varje kort.

## Känn till databegränsningarna {/* #know-the-data-limits */}

Offentlig tidtagning, valfria F1TV-data, historiska leverantörer och reprisarkiv har olika täckning. Saknad information visas som otillgänglig i stället för att gissas. Ett resultat kan finnas utan varvutveckling eller telemetri, och en livekarta kräver fortfarande användbara bilpositionsdata.

Om något inte visas bekräftar du att F1 Sensor och kortresursen är aktuella och kontrollerar sedan vald installation, modulens förklaring och aktiverade integrationsfunktioner. Följ [felsökningen](/help/overview) för nästa kontroller.
