---
id: f1tv-token-helper-privacy
title: Integritetspolicy för F1TV Token Helper
description: Vad Token Helper läser, lagrar och skickar när F1TV-åtkomst parkopplas med Home Assistant.
---

F1TV Token Helper är ett webbläsartillägg som ansluter din egen Formel 1-webbläsarsession till F1 Sensor i Home Assistant.
Denna policy förklarar vad hjälptillägget läser, lagrar och skickar.

## Sammanfattning {/* #summary */}

Hjälptillägget körs lokalt i din webbläsare.
Det läser Formel 1-sessionsdata enbart för att hitta din F1TV-token för livetiming och skickar tokenvärdet enbart till din egen Home Assistant-callback för parkoppling efter att du väljer **Send to Home Assistant**.

:::info
F1TV Token Helper är ingen officiell Formel 1- eller F1TV-produkt.
Det ingår i det inofficiella F1 Sensor-projektet.
:::

## Data som hjälptillägget kan komma åt {/* #data-the-helper-can-access */}

Hjälptillägget kan komma åt:

- Formel 1-webbläsarsessionens cookies på tillåtna Formel 1-domäner
- Formel 1-siddata i den aktiva fliken när du ber hjälptillägget hämta en token
- Home Assistant-parkopplingslänken som F1 Sensor skapar
- Home Assistant-callback-adressen i den parkopplingslänken

Hjälptillägget frågar inte efter, samlar inte in och lagrar inte ditt Formel 1-användarnamn eller lösenord.

## Data som hjälptillägget skickar {/* #data-the-helper-sends */}

Hjälptillägget skickar F1TV-tokenvärdet för livetiming enbart till Home Assistant-callback-adressen i den aktiva parkopplingssessionen.
Det skickar inte tokenvärdet till någon projektserver, analys- eller telemetritjänst eller tredjepartsbackend som kontrolleras av F1 Sensor.
Publika callback-adresser måste använda HTTPS. Vanlig HTTP godtas bara för lokala Home Assistant-värdar, och callback-adressen måste använda exakt F1 Sensors parkopplingssökväg utan inbäddade autentiseringsuppgifter, frågeparametrar eller fragment.

Hjälptillägget skickar:

- Parkopplingssessionens identifierare
- Parkopplingens nonce
- F1TV-tokenvärdet för livetiming

Home Assistant använder informationen för att validera parkopplingen och uppdatera F1 Sensor-konfigurationen.

## Data som hjälptillägget lagrar {/* #data-the-helper-stores */}

Hjälptillägget lagrar inte F1TV-tokenvärdet permanent.
Det finns bara i popupens minne och rensas när popupen stängs, efter lyckad överföring eller när du väljer **Clear**.

Hjälptillägget kan lagra Home Assistant-parkopplingssessionen tillfälligt i Chromes sessionslagring.
Det håller Home Assistant-anslutningen tillgänglig medan du loggar in på Formel 1 och återvänder till hjälptillägget.
De lagrade parkopplingsuppgifterna innehåller inte F1TV-tokenvärdet.

## Behörigheter {/* #permissions */}

Tillägget använder webbläsarbehörigheter för ett enda syfte: att skicka din F1TV-token för livetiming till din egen Home Assistant-instans.

| Behörighet | Varför den behövs |
| --- | --- |
| `cookies` | Läser Formel 1-webbläsarsessionen så att hjälptillägget kan hitta F1TV-tokenvärdet för livetiming |
| `activeTab` | Låter hjälptillägget läsa den aktiva Formel 1- eller parkopplingsfliken när du öppnar tillägget |
| `scripting` | Låter hjälptillägget kontrollera den aktiva Formel 1-fliken efter sessionsdata |
| `clipboardWrite` | Stöder avancerad manuell export som reservväg |
| `storage` | Lagrar Home Assistant-parkopplingssessionen tillfälligt, inte tokenvärdet |
| Värdåtkomst för Formel 1 | Begränsar tokensökning till Formel 1-domäner |
| Valfri värdåtkomst för Home Assistant | Tillåter att tokenvärdet skickas till den Home Assistant-adress du godkänner under parkopplingen |

## Vad hjälptillägget inte gör {/* #what-the-helper-does-not-do */}

Hjälptillägget:

- samlar inte in telemetri
- använder inte analysverktyg
- laddar inte fjärrkod
- kontaktar ingen projektbackend
- lagrar inte din F1TV-token permanent
- lagrar inte ditt Formel 1-lösenord
- delar inte tokenvärden mellan användare
- automatiserar inte botskydd eller kontokontroller

## Ta bort åtkomst {/* #removing-access */}

Du kan när som helst ta bort tillägget från **chrome://extensions**.
Du kan också ta bort eller ersätta F1TV-åtkomst i Home Assistant genom att konfigurera om F1 Sensor-integrationen när reglagen för F1TV-åtkomst är aktiverade.

## Kontakt {/* #contact */}

Använd F1 Sensor-projektets länkar för frågor om integritet eller support:

- [GitHub-ärenden](https://github.com/Nicxe/f1_sensor/issues)
- [Home Assistant Community Forum](https://community.home-assistant.io/t/formula-1-racing-sensor/880842)
