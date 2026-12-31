---
id: replay-seeking
title: Synkronisera och sök i en repris
sidebar_label: Reprissynkronisering
description: Använd reprisens tidslinje, 30-sekundersknappar och verifierade varv- eller kvalmarkörer med kontroll över hur händelser hanteras.
toc_max_heading_level: 3
---

Ladda en session i [Replay Mode](/features/replay-mode). Dra i tidslinjen för ett stort hopp, använd 30-sekundersknapparna för små korrigeringar eller välj en verifierad markör.

## Reglage för sökning i repriser {/* #replay-seek-controls */}
:::warning[Reprishändelser kan köras igen]
Tillbakaspolning kan utlösa samma lampor, aviseringar och incidentvarningar igen. Kontrollera dina automationer innan du söker.
:::

### Dra i tidslinjen {/* #dragging-the-playbar */}

Replay-modulen i F1 Sensor-kortet visar en dragbar tidslinje när `media_player.f1_replay_player` stöder sökning. Dra reglaget för att förhandsvisa målpositionen och släpp sedan för att hoppa dit.

Kortet skickar sökkommandot först när du släpper reglaget. Det skickar inte ett tjänsteanrop för varje dragrörelse, så kontrollpanelen förblir responsiv medan du väljer målpunkt.

Under en sökning kan reprisstatusen kort visa `seeking`. Längre hopp, särskilt med tillgängliga Track Map-data, kan ta lite längre tid medan Replay Mode återställer rätt sessionstillstånd.

### Så fungerar 30-sekundersknapparna {/* #how-the-30-second-buttons-work */}

Knapparna **Back 30 seconds** och **Forward 30 seconds** är fortfarande användbara för små justeringar när TV:n eller den strömmade reprisen ligger lite före eller efter Home Assistant.

När du trycker på **Forward 30 seconds** hoppar Replay Mode inte bara till en ny position och ignorerar det som hände däremellan. Det tillämpar först händelserna inom 30-sekundersfönstret och fortsätter sedan från den nya positionen.

Det innebär att viktiga tillståndsändringar fortfarande hamnar rätt. Om en röd flagga, Race Control-uppdatering, ändring av sessionsklockan eller någon annan följd händelse inträffar under dessa 30 sekunder får de relaterade entiteterna ändå rätt tillstånd efter hoppet.

När du trycker på **Back 30 seconds** återställer Replay Mode repristillståndet för den nya positionen och fortsätter därifrån.

### Synkronisera till ett varv eller en kvaldel {/* #syncing-to-a-lap-or-qualifying-part */}

Modulen **Replay** kan hoppa direkt till en registrerad tidtagningsmarkör. Välj varvet som börjar i din sändning eller välj Q1, Q2, Q3, SQ1, SQ2 eller SQ3 och tryck sedan på **Sync replay to point**.

Markörer för lopp och sprint använder början av varje varv. Markörer för kval och sprintkval använder den första sessionsstarten för varje del, så en omstart efter en röd flagga ersätter inte den ursprungliga markören. Reglaget förblir dolt när arkivet inte innehåller någon verifierad markör för den laddade sessionen.

Hoppet använder samma sökbeteende som tidslinjen. Om reprisen är pausad förblir den pausad efter hoppet. Om den spelas återupptas uppspelningen när repristillståndet har återställts.

### Vad du kan förvänta dig {/* #what-to-expect */}

- Tidslinjen finns i Replay-modulen i F1 Sensor-kortet när reprisens mediaspelare stöder sökning
- Tidslinjen skickar `media_player.media_seek` först när du släpper reglaget
- 30-sekundersknapparna finns kvar för snabba manuella justeringar
- Lopp, sprint, kval och sprintkval kan visa verifierade synkroniseringspunkter i Replay-modulen
- Funktionen ska förenkla manuell synkronisering, inte garantera perfekt synkronisering med varje TV-bolag
- Tillbakaspolning kan spela upp samma historiska händelse igen, vilket innebär att automationer och aviseringar avsiktligt kan utlösas igen

### Bästa sättet att använda funktionen {/* #best-way-to-use-it */}

Om TV:n eller den strömmade reprisen är lite ur synk pausar du Replay Mode och använder tidslinjen eller 30-sekundersknapparna tills det som visas på skärmen åter stämmer med dina Home Assistant-entiteter. Sessionsklockan, banstatusen eller det senaste Race Control-meddelandet är praktiska referenspunkter.
:::info
Sökreglagen är utformade för att bevara det synliga repristillståndet efter hoppet. Om en session har mycket Track Map-data kan du ändå se en kort `seeking`-period innan uppspelningen återupptas.
:::

---

## Reprispositioner och tillstånd {/* #replay-positions-and-states */}

För mediaspelaråtgärder, relativa uppspelningspositioner, `seeking` och statusfält, se [referensen för reprisreglage](/reference/replay-controls#playback-position-and-seeking).

## Fortsätt {/* #continue */}

- [Ladda och titta på en session](/features/replay-mode#using-replay-mode)
- [Följ uppspelning och paus på din TV](/blueprints/replay-sync)
- [Håll aktuella resultat dolda](/features/no-spoiler-mode)
