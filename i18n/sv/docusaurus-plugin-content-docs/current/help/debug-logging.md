---
id: debug-logging
title: Samla användbara felsökningsloggar
description: Återskapa ett F1 Sensor-problem, ladda ned felsökningsloggar och ta med den kontext som behövs för utredningen.
---

Fånga ett tillfälle då problemet uppstår. Ange versionerna av Home Assistant och F1 Sensor, vad du förväntade dig och vad som hände. För live- och replayproblem anger du sessionen och tiden då du såg problemet.

:::warning
Dela aldrig F1TV-tokenvärden, fullständiga `Authorization`-huvuden, cookies, callback-adresser, nonce-värden eller webbläsarsessionsdata i ett ärende, en skärmbild, ett loggutdrag eller en diskussion.
Dölj hemligheter innan du delar loggar.
:::

## Aktivera felsökningsloggning {/* #enable-debug-logging */}

Börja i Home Assistant med den berörda installationen.

1. Öppna **Inställningar**.
2. Gå till **Enheter och tjänster**.
3. Öppna **F1 Sensor**.
4. Välj trepunktsmenyn.
5. Välj **Aktivera felsökningsloggning**.

Återskapa problemet efter att loggningen aktiverats, innan du stänger av den igen.

:::tip
När du stänger av felsökningsloggningen i samma meny laddar Home Assistant automatiskt ned en felsökningsloggfil.
Bifoga filen i ärendet efter att du tagit bort eventuella hemligheter.
:::

## Återskapa problemet {/* #reproduce-the-problem */}

Med felsökningsloggning aktiverad:

1. Återskapa problemet du testar eller rapporterar.
2. Notera ungefär när det inträffade.
3. Notera den installerade F1 Sensor-versionen.
4. Notera om integrationen använder publik livetiming, livetiming med F1TV Auth, Replay Mode eller Developer mode med en replaydump.
5. Notera tillståndet för `sensor.f1_f1tv_token_status` om problemet gäller liveautentisering.
6. Om den finns, notera tillstånd och attribut för `sensor.f1_live_timing_mode` när livetiming berörs.

Detaljerna gör det lättare att koppla loggrader till det beteende du såg.

## Rapporter om incidentdetektering {/* #incident-detection-reports */}

För falska positiva eller uteblivna rapporter om incidenter på banan tar du med samma grundläggande loggpaket samt:

1. Sessionstyp och sessionsnamn.
2. Berörd förare eller bilnummer.
3. Ungefärlig verklig tid och, om relevant, sändningstid.
4. Aktuellt tillstånd för `sensor.f1_track_status`.
5. Senaste Race Control-meddelandet kring incidenten.
6. Händelsedata för `f1_sensor_incident` med relevant `incident_id`, om en händelse utlöstes.
7. Om Live Delay, Replay Mode, No Spoiler Mode eller F1TV Auth var aktivt.
8. Om Track Map visade bilpositioner från live eller replay.
9. Track Map-kortets status, källa och indikator för inaktuella data om de var synliga.
10. Om incidenthändelsen innehöll `location` och om `location.stale` var `true` eller `false`.

Ta inte med F1TV-tokenvärden, auktoriseringshuvuden, webbläsarsessionsdata eller stora telemetridumpar.

### Incidentkontroller i beta {/* #beta-incident-checks */}

<details>
<summary>Ytterligare kontroller när du testar incidentdetektering</summary>

När du testar detektering av sannolika incidenter på banan fokuserar du på om formuleringar, säkerhetsgrad och timing är rimliga ur användarens perspektiv.

Notera för varje rapport:

1. Sessionstyp: Race, Sprint, Qualifying, Practice eller Testing.
2. Förare eller bilnummer.
3. Om varningen var `candidate`, `confirmed`, `updated` eller `cleared`.
4. Säkerhetsgrad: `low`, `medium` eller `high`.
5. Track Status- och Race Control-kontext vid tillfället.
6. Om föraren var i depån, lämnade depån eller stod stilla på banan.
7. Om Live Delay, Replay Mode, No Spoiler Mode eller F1TV Auth var aktivt.
8. Om Track Map hade bilpositioner från live eller replay.
9. Track Maps status, källa och markering för inaktuella data om de var synliga.
10. Händelsedata för `f1_sensor_incident` med relevant `incident_id`, inklusive `location` när den finns.

Använd neutralt språk i rapporterna. Funktionen ska upptäcka sannolikt stillastående bilar och incidenter på banan, inte garanterade krascher.

</details>

## Aktivera felsökningsloggning med YAML {/* #enable-debug-logging-with-yaml */}

Använd YAML bara om gränssnittsalternativet saknas, om loggningen behöver börja när Home Assistant startar eller om du ombeds behålla loggningen aktiverad över en omstart.

Lägg till detta i Home Assistants `configuration.yaml`:

```yaml
logger:
  default: warning
  logs:
    custom_components.f1_sensor: debug
```

Starta om Home Assistant efter att du ändrat logger-konfigurationen.

:::tip
Aktivera felsökningsloggning innan du återskapar problemet.
Loggar är mest användbara när de omfattar hela förloppet från konfiguration, omladdning eller den åtgärd som misslyckades.
:::

## Hitta råloggar {/* #find-raw-logs */}

Använd Home Assistants råloggar om du behöver kopiera ett mindre loggutdrag manuellt.

1. Öppna **Inställningar**.
2. Gå till **System**.
3. Öppna **Loggar**.
4. Välj trepunktsmenyn uppe till höger.
5. Välj **Visa råloggar**.
6. Kopiera relevanta rader kring tiden då problemet inträffade.

![Visa råloggar](/img/raw_logs.png)

## Vad du ska ta med i ett ärende {/* #what-to-include-in-an-issue */}

När du skapar ett GitHub-ärende tar du med:

1. F1 Sensor-versionen.
2. Din Home Assistant-version.
3. Om du använder en betarelease.
4. Om du använder publik livetiming, livetiming med F1TV Auth, Replay Mode eller Developer mode med en replaydump.
5. Vad du förväntade dig skulle hända.
6. Vad som faktiskt hände.
7. Tillstånd och attribut för `sensor.f1_live_timing_mode` när den är relevant och finns.
8. Tillståndet för `sensor.f1_f1tv_token_status` när det är relevant.
9. Track Maps status, källa och markering för inaktuella data när det är relevant.
10. Relevanta felsökningsloggar med hemligheter borttagna.

Ladda ned integrationsdiagnostik från F1 Sensor-menyn om du ombeds göra det. [Diagnostikentiteter](/entities/diagnostics) och den nedladdade diagnostikfilen har olika syften; ta med det som efterfrågas. Använd [Få hjälp](/help/contact) för att välja var du ska rapportera.

## Stäng av felsökningsloggning {/* #disable-debug-logging */}

Felsökningsloggning kan skapa stora mängder loggdata.
Stäng av den när du är klar med testningen.

Om du aktiverade loggningen i gränssnittet återvänder du till **Inställningar** → **Enheter och tjänster**, öppnar **F1 Sensor**, väljer trepunktsmenyn och sedan **Inaktivera felsökningsloggning**.
Home Assistant laddar ned felsökningsloggfilen när loggningen stängs av.

Om du aktiverade loggningen med YAML tar du bort posten `custom_components.f1_sensor: debug` från `configuration.yaml` och startar sedan om Home Assistant.
