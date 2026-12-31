---
id: modular-accessibility
title: Gör F1 Sensor-kortet lättare att läsa och använda
sidebar_label: Tillgänglighet
description: Ställ in läsbara timingsignaler, tangentbordsåtkomst, kontrast, rörelse och kompakta layouter i F1 Sensor-kortet.
toc_max_heading_level: 2
---

F1 Sensor-kortet kombinerar timingfärger med symboler eller text och håller viktiga etiketter tillgängliga för hjälpmedel. Använd den visuella redigeraren för att anpassa kortet till din skärm och inmatningsmetod.

## Börja med en läsbar layout {/* #start-with-a-readable-layout */}

1. Välj ett förval som ligger nära den information du behöver.
2. Placera de viktigaste fälten först under **Content and columns**.
3. Ta bort sekundära kolumner i stället för att förlita dig på vågrät rullning.
4. Öppna **Appearance** och välj en bekväm informationstäthet.
5. Kontrollera resultatet i både de ljusa och mörka Home Assistant-teman du använder.

På en telefon passar ett fokuserat timingkort bättre än en fullbred datortabell. En modul som är dold under en viss sessionsfas finns kvar i den sparade konfigurationen och återkommer när fasen gäller.

## Låt betydelsen vara oberoende av färg {/* #keep-meaning-independent-of-color */}

Öppna **Accessibility and timing colors** för att anpassa paletten och de kompletterande signalerna. Standardtillstånden använder både färg och en särskild form:

| Tillstånd | Kompletterande signal |
| --- | --- |
| Snabbast totalt | Romb |
| Personbästa | Cirkel |
| Registrerad tid | Kvadrat |
| Återställd minisektor eller saknad status | Neutralt block |
| Okänd minisektorstatus | Neutralt block med markering för okänd status |
| Snabbare varvdifferens | Nedåtriktad triangel och negativt värde |
| Långsammare varvdifferens | Uppåtriktad triangel och positivt värde |

Välj inte egna färger som är svåra att skilja åt i ditt aktiva tema. Behåll symboler eller text aktiverade när timingstatus är viktig. Positionspilar beskriver en positionsjämförelse, inte om ett varv var snabbare.

Minisektorremsor använder samma betydelser för romb, cirkel och kvadrat som annan timingstatus. Statusförklaringen visar att blocken inte innehåller minisektortider. Gult betyder en registrerad status från leverantören. Det fastställer inte att segmentet var långsammare än på föregående varv. Okända och särskilda källkoder förblir neutrala så att en obekräftad färg aldrig blir den enda förklaringen.

## Använd tangentbord eller kontaktstyrning {/* #use-a-keyboard-or-switch-input */}

Använd <kbd>Tab</kbd> och <kbd>Shift</kbd>+<kbd>Tab</kbd> för att gå mellan interaktiva kontroller. Använd <kbd>Enter</kbd> eller <kbd>Space</kbd> för att aktivera en fokuserad knapp, växlingskontroll eller expanderbar del. Redigerarens flikar, modulkontroller och omordningsknappar följer tangentbordsordningen.

Modulrubriker och tabellhuvuden som är visuellt dolda behåller tillgängliga namn. Diagram erbjuder en alternativ datatabell så att värdena inte bara finns som grafik.

## Minska rörelse och öka kontrast {/* #reduce-motion-and-increase-contrast */}

Kortet följer webbläsarens eller operativsystemets inställning för minskad rörelse. Home Assistants lägen för tvingade färger och hög kontrast håller kontroller och fokusindikatorer synliga. Förstorad webbläsartext kan öka kortets höjd. Kontrollera att dashboardsektionen runt kortet tillåter det att växa i stället för att klippa innehållet.

## Kontrollera dina egna enheter {/* #check-your-own-devices */}

Innan du förlitar dig på kortet under en livesession, testa den sparade dashboarden med den skärmläsare, zoomnivå, det tema och den inmatningsmetod du normalt använder. Testa också stående och liggande läge i Companion App. Ange exakt enhet, operativsystem, Home Assistant-version, tema, kortmodul och förväntat resultat när något inte går att använda.

Se [timingfärger, former och varvjämförelser](/cards/timing#read-timing-colors-and-symbols) för timingens exakta betydelse och [rapportera ett problem](/help/contact) för supportkanaler.
