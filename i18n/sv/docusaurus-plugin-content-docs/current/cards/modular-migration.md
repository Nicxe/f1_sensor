---
id: modular-migration
title: Byt till F1 Sensor-kortet
sidebar_label: Migrera äldre kort
description: Ersätt utfasade dashboardkort med en enda funktion och hitta det arkiverade kortpaketet.
toc_max_heading_level: 2
---

F1 Sensor 7.0 levererar ett dashboardkort, `custom:f1-sensor-card`. En uppgradering lämnar din sparade dashboardkonfiguration kvar. En dashboardruta som fortfarande använder en utfasad korttyp visar att ett anpassat element saknas om du inte installerar det kortet separat.

<span id="convert-an-existing-card" />
<span id="read-the-conversion-review" />
<span id="restore-or-export-the-original" />

## Före uppgraderingen {/* #before-upgrading */}

Säkerhetskopiera dashboarden. Om din installerade version fortfarande erbjuder **Review conversion** i den gamla kortredigeraren, duplicera kortet och konvertera kopian. Granska ändrade inställningar och egna entitetskällor, spara modulkortet och jämför båda rutorna innan du tar bort originalet. Redan konverterade kort använder `custom:f1-sensor-card` och kan behållas som de är.

<span id="build-the-replacement-manually" />
<span id="finish-the-new-configuration" />

## Efter uppgraderingen {/* #after-upgrading */}

Lägg till ett **F1 Sensor**-kort bredvid den gamla rutan. Välj närmaste [förval](/cards/modular#start-with-a-preset) och välj modulerna nedan. Kontrollera installation, kolumner, förarfilter och utseende innan du sparar. Behåll den gamla rutans YAML tills du har jämfört resultatet.

För att fortsätta använda de utfasade korten följer du instruktionerna för manuell installation i det [frysta fristående arkivet](https://github.com/Nicxe/f1-sensor-live-data-card). Dess README listar testade versioner och resursadress. Arkivet har inget löpande underhåll eller någon garanti för kompatibilitet med framtida versioner.

<span id="understand-what-the-converter-creates" />

## Välj ersättningsmoduler {/* #choose-replacement-modules */}

| Tidigare kort | Föreslagna moduler |
| --- | --- |
| Weekend Hub | Overview, Session timeline, Strategy analysis, Battles and position changes, Replay telemetry |
| Next Race | Overview, Schedule, aktuellt väder och prognos vid loppstart |
| Race Weather | Aktuellt väder och prognos vid loppstart |
| Season Calendar | Schedule med hela säsongen vald |
| Live Session | Overview och banväder |
| Timing för träning, kval eller lopp | Timing, med Pit stops tillagt för loppvyn |
| Starting Grid | Results i startgridsläge |
| Race Control | Race Control |
| FIA Documents | FIA documents |
| Investigations eller Track Limits | Incidents i motsvarande vy |
| Tyre Statistics | Tyres i statistikläge |
| Pit Stops | Pit stops och Tyres |
| Driver Lap Times | Timing med avståndskontroller |
| Results | Results och Historical archive |
| Session Archive eller Lap Position Progression | Historical archive i motsvarande vy |
| Förar- eller konstruktörsmästerskap | Championship för förare eller team |
| Season Progression | Season progression |
| Replay Control | Replay |
| Track Map | Track map |
