---
id: f1tv-token-helper-privacy
title: "Privacybeleid van F1TV Token Helper"
description: "Wat de Token Helper leest, opslaat en verzendt bij het koppelen van F1TV-toegang met Home Assistant."
---

F1TV Token Helper is een browserextensie om je eigen Formula 1-browsersessie te verbinden met F1 Sensor in Home Assistant.
Dit beleid legt uit wat de helper leest, opslaat en verzendt.

## Samenvatting {/* #summary */}

De helper draait lokaal in je browser.
Hij leest Formula 1-sessiedata alleen om je F1TV live-timingtokен te vinden, en hij verzendt die token alleen naar je eigen Home Assistant-koppelingscallback nadat je **Send to Home Assistant** hebt geselecteerd.

:::info
F1TV Token Helper is geen officieel product van Formula 1 of F1TV.
Het maakt deel uit van het onofficiële F1 Sensor-project.
:::

## Gegevens waartoe de helper toegang heeft {/* #data-the-helper-can-access */}

De helper heeft toegang tot:

- Browsercookies van Formula 1-sessies op toegestane Formula 1-domeinen
- Gegevens van Formula 1-pagina's in het actieve tabblad wanneer je de helper vraagt een token op te halen
- De Home Assistant-koppelingslink die door F1 Sensor is gegenereerd
- De Home Assistant-callback-URL die in die koppelingslink is opgenomen

De helper vraagt niet om je Formula 1-gebruikersnaam of -wachtwoord, verzamelt die niet en slaat ze niet op.

## Gegevens die de helper verzendt {/* #data-the-helper-sends */}

De helper verzendt de F1TV live-timingtokен alleen naar de Home Assistant-callback-URL in de actieve koppelingssessie.
Hij verzendt de token niet naar een projectsserver, analysetool, telemetrieservice of backend van derden die door F1 Sensor wordt beheerd.
Openbare callback-URL's moeten HTTPS gebruiken. Gewoon HTTP wordt alleen geaccepteerd voor lokale Home Assistant-hosts, en de callback moet het exacte F1 Sensor-koppelingspad gebruiken zonder ingebedde inloggegevens, queryparameters of fragmenten.

De helper verzendt:

- De identificatiecode van de koppelingssessie
- De koppelingsnonce
- De F1TV live-timingtokен

Home Assistant gebruikt deze gegevens om de koppeling te valideren en je F1 Sensor-configuratie bij te werken.

## Gegevens die de helper opslaat {/* #data-the-helper-stores */}

De helper slaat de F1TV-token niet permanent op.
De token wordt alleen in het geheugen van de pop-up bewaard en wordt gewist wanneer de pop-up wordt gesloten, na een succesvolle verzending, of wanneer je **Clear** selecteert.

De helper kan de koppelingssessie van Home Assistant tijdelijk opslaan in de sessieopslag van Chrome.
Hierdoor blijft de Home Assistant-verbinding beschikbaar terwijl je inlogt bij Formule 1 en terugkeert naar de helper.
De opgeslagen koppelingsgegevens bevatten de F1TV-token niet.

## Machtigingen {/* #permissions */}

De extensie gebruikt browsermachtigingen voor één doel: het verzenden van je F1TV live timing-token naar je eigen Home Assistant-instantie.

| Machtiging | Waarom dit nodig is |
| --- | --- |
| `cookies` | Leest de browser­sessie van Formule 1 zodat de helper de F1TV live timing-token kan vinden |
| `activeTab` | Laat de helper het actieve Formule 1- of koppelings­tabblad lezen nadat je de extensie hebt geopend |
| `scripting` | Laat de helper het actieve Formule 1-tabblad inspecteren op sessiegegevens |
| `clipboardWrite` | Ondersteunt de geavanceerde handmatige export-fallback |
| `storage` | Slaat tijdelijk de koppelingssessie van Home Assistant op, niet de token |
| Toegang tot Formule 1-host | Beperkt het opzoeken van tokens tot Formule 1-domeinen |
| Optionele toegang tot Home Assistant-host | Maakt het mogelijk de token te verzenden naar de Home Assistant-URL die je tijdens het koppelen goedkeurt |

## Wat de helper niet doet {/* #what-the-helper-does-not-do */}

De helper doet niet het volgende:

- telemetrie verzamelen
- analytics gebruiken
- externe code laden
- contact opnemen met een project-backend
- je F1TV-token permanent opslaan
- je Formule 1-wachtwoord opslaan
- tokens delen tussen gebruikers
- botbescherming of accountcontroles automatiseren

## Toegang verwijderen {/* #removing-access */}

Je kunt de extensie op elk moment verwijderen via **chrome://extensions**.
Je kunt F1TV-toegang in Home Assistant ook verwijderen of vervangen door de F1 Sensor-integratie opnieuw te configureren wanneer de F1TV-toegangscontroles zijn ingeschakeld.

## Contact {/* #contact */}

Voor vragen over privacy of ondersteuning, gebruik de projectlinks van F1 Sensor:

- [GitHub-issues](https://github.com/Nicxe/f1_sensor/issues)
- [Home Assistant Community Forum](https://community.home-assistant.io/t/formula-1-racing-sensor/880842)
