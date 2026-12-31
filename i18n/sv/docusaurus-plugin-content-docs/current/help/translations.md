---
id: translations
title: Översätt F1 Sensor
description: Översätt F1 Sensor i Weblate eller finansiera ett AI-assisterat första utkast så att du kan fokusera på granskning och språklig förbättring.
---

F1 Sensors översättningar underhålls i Hosted Weblate. Du kan översätta direkt i webbläsaren, förbättra ett befintligt språk eller finansiera ett AI-assisterat första utkast och lägga tiden på granskning och förbättring.

## Välj hur du vill hjälpa till {/* #choose-how-to-help */}

Du behöver inte sponsra F1 Sensor för att bidra med en översättning. Välj det sätt som passar dig:

- **Översätt i Weblate** när du själv vill skriva eller granska texten.
- **Använd en AI-assisterad start** när ett språk behöver ett första utkast eller har många oöversatta strängar och du hellre fokuserar på naturliga formuleringar och terminologi.

Båda vägarna använder samma gemensamma översättningsflöde. Engelska förblir källspråk, och ofullständiga översättningar använder engelska tills översatt text finns.

## Översätt i Weblate {/* #translate-in-weblate */}

1. Öppna [F1 Sensor-projektet i Hosted Weblate](https://hosted.weblate.org/engage/f1-sensor/).
2. Välj språket du vill översätta eller granska.
3. Välj en komponent och öppna dess oöversatta eller föreslagna strängar.
4. Översätt betydelsen i den engelska källtexten i stället för att kopiera ordföljden.
5. Spara arbetet i Weblate och fortsätt med nästa sträng.

Om ditt språk eller din regionala variant inte finns med [startar du en GitHub-diskussion](https://github.com/Nicxe/f1_sensor/discussions/new?category=general). Ange språkets namn och språkkod om du känner till den, till exempel `pt-BR` för portugisiska (Brasilien).

:::tip
Du kan också förbättra ett språk som redan finns. Rättningar av terminologi, ton och regionala formuleringar är lika värdefulla som att översätta en ny sträng.
:::

## Få ett AI-assisterat första utkast {/* #get-an-ai-assisted-first-pass */}

Den valfria AI-assisterade vägen låter en extern översättningstjänst göra det första stora arbetet. Den kan skapa ett första utkast för ett nytt språk eller fylla en större lucka i ett befintligt. En människa som kan språket kan sedan lägga tid på det som kräver omdöme: naturliga formuleringar, Formel 1-terminologi, Home Assistant-uttryck och regionalt språkbruk.

Engångssponsringen hjälper till att täcka kostnaden för det externa översättnings-API:t. Den gör inte AI-resultatet slutgiltigt och tar inte bort behovet av communitygranskning.

### Begär en AI-assisterad översättning {/* #request-an-ai-assisted-translation */}

1. Öppna [F1 Sensors GitHub Sponsors-sida](https://github.com/sponsors/Nicxe).
2. Välj **One-time** och sedan **Add or complete a language for F1 Sensor**.
3. Slutför sponsringen.
4. Följ länken i välkomstmeddelandet för att starta en GitHub-diskussion.
5. Ange vilket språk eller vilken regional variant du vill lägga till, komplettera eller förbättra. Ta med språkkoden om du känner till den.
6. Vänta på bekräftelse av aktuell Weblate-status och översättningens omfattning.

Underhållaren granskar först den engelska källan och eventuella befintliga översättningar. Den AI-genererade texten går sedan in i det vanliga översättningsflödet som en utgångspunkt och kan granskas och rättas i Weblate innan den når användarna.

:::info
Sponsringen omfattar ett inledande AI-assisterat utkast för överenskommen språkomfattning. Den garanterar inte perfekta formuleringar eller löpande automatisk översättning när ny engelsk text tillkommer.
:::

## Granska en AI-assisterad översättning {/* #review-an-ai-assisted-translation */}

AI är användbart för att få täckning men kan missa sammanhang. När du granskar arbetet:

1. Kontrollera att översättningen låter naturlig för någon med språket som modersmål.
2. Håll Formel 1- och Home Assistant-terminologin konsekvent.
3. Kontrollera att korta etiketter fortfarande är begripliga i kort och Home Assistant-reglage.
4. Bevara platshållare, tal och formatering från den engelska källan.
5. Rätta regionala formuleringar när språket har flera vanliga varianter.

Om en fras är tvetydig använder du diskussionsverktygen i Weblate eller [startar en GitHub-diskussion](https://github.com/Nicxe/f1_sensor/discussions/new?category=general) innan du gissar.

## När översättningar blir tillgängliga {/* #when-translations-become-available */}

Weblate skickar översättningsuppdateringar genom samma gransknings- och valideringsflöde som andra F1 Sensor-ändringar. Godkända översättningar tas med i en senare F1 Sensor-release; att spara en sträng i Weblate uppdaterar inte en installerad integration direkt.

Saknad text fortsätter använda den engelska källan, så att ett ofullständigt språk kan förbättras gradvis utan att blockera resten av integrationen.
