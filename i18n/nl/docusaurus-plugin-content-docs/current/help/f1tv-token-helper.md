---
id: f1tv-token-helper
title: F1TV Token Helper
description: "Voltooi de koppeling die in Home Assistant is gestart met de browserextensie Token Helper."
---

F1TV Token Helper verbindt je eigen Formula 1-browsersessie met F1 Sensor via een kortdurende Home Assistant-koppelingslink.
Gebruik deze pagina wanneer Home Assistant een externe website opent terwijl je F1TV-toegang verbindt.

## Wat dit doet {/* #what-this-does */}

De helper leest de F1TV live timing-token uit je lokale browsersessie en stuurt die naar je eigen Home Assistant-instantie.
Hij vraagt niet om je Formule 1-wachtwoord, stuurt de token niet naar een projectsserver en vereist geen F1TV-toegang voor openbare live timing.

De Token Helper is de aanbevolen manier om optionele [F1TV Auth](/features/f1tv-auth) te verbinden. Handmatige invoer van een Bearer-token is een geavanceerde noodoplossing voor gebruikers die al weten hoe ze hun eigen browsersessie veilig kunnen inspecteren.

Een gratis Formule 1-account is voldoende voor Replay Mode wanneer de token door het archief wordt geaccepteerd. Extra live feeds kunnen andere toegangsvereisten hebben; archieftoegang bevestigt geen live rechten en biedt geen F1 TV-videoreplays.

Installeer de helper uit de [Chrome Web Store](https://chromewebstore.google.com/detail/f1tv-token-helper-beta/bbpgdcjohdjcechlffloekhpgdbjoafh) voordat je begint met koppelen vanuit Home Assistant.

:::info
F1TV live timing-tokens zijn kort geldig. F1 Sensor vernieuwt ze automatisch zolang de opgeslagen Formule 1-sessie bruikbaar blijft.
Home Assistant toont een herstelmelding wanneer je opnieuw moet inloggen.
:::

## Stap voor stap {/* #step-by-step */}

### Stap 1 - Laat dit tabblad open {/* #step-1---keep-this-tab-open */}

1. Laat deze pagina open nadat Home Assistant je hiernaartoe heeft gestuurd.
2. Open de extensie **F1TV Token Helper** vanuit de Chrome-werkbalk.
3. Controleer of de helper jouw Home Assistant-koppeling toont.

:::tip
De helper leest de koppelingslink uit dit actieve tabblad.
Als de koppeling niet automatisch wordt gevonden, open dan **Pairing link** in de helper en plak de volledige URL van deze pagina.
:::

### Stap 2 - Meld je aan indien nodig {/* #step-2---sign-in-if-needed */}

1. Als de helper aangeeft dat er geen token beschikbaar is, selecteer dan **Sign in**.
2. Formule 1 opent in een nieuw browsertabblad. Meld je daar aan.
3. Ga na het aanmelden terug naar het oorspronkelijke tabblad dat Home Assistant heeft geopend.
4. Open vanaf dat oorspronkelijke tabblad **F1TV Token Helper** en selecteer **Fetch**.

De helper houdt de Home Assistant-koppeling in het oorspronkelijke Home Assistant-tabblad aan terwijl je inlogt.
Gebruik dat tabblad wanneer je de token ophaalt, want **Send to Home Assistant** heeft de oorspronkelijke koppelingslink nodig.

### Stap 3 - Verstuur naar Home Assistant {/* #step-3---send-to-home-assistant */}

1. Wacht totdat de helper aangeeft dat hij klaar is om te verzenden.
2. Selecteer **Send to Home Assistant**.
3. Ga terug naar Home Assistant en voltooi de flow als Home Assistant nog steeds wacht op bevestiging.

Home Assistant slaat alleen de autorisatiewaarde voor live timing op die het nodig heeft.
Als de token later verloopt, blijft openbare live timing werken.

Na het koppelen tonen `sensor.f1_f1tv_token_status` en `sensor.f1_f1tv_token_expires_at` de status van de opgeslagen token.
Volg het Home Assistant-herstel wanneer toegang opnieuw moet worden aangemeld.
F1 Sensor vernieuwt de toegang automatisch zolang de opgeslagen token een bruikbare Formule 1-sessie bevat. Je kunt vernieuwing aanvragen met `button.f1_refresh_f1tv_access`; dit start een nieuwe koppeling wanneer een browseraanmelding nodig is. Gebruik `button.f1_clear_f1tv_access` om de opgeslagen token te verwijderen.

Zie [F1TV Auth](/features/f1tv-auth) voor het volledige beschikbaarheidsmodel voor live timing. Zie [F1TV-authenticatie instellen](/help/f1tv-auth-setup) voor de instapstappen.

## Problemen oplossen {/* #troubleshooting */}

Zie [Foutopsporing en logboeken](/help/debug-logging) voor Home Assistant-debuglogs.

<details>
<summary>De helper toont de Home Assistant-koppeling niet</summary>

Houd deze pagina als actief tabblad en open de helper opnieuw.
Als dat niet werkt, kopieer de volledige browser-URL van deze pagina, open **Pairing link** in de helper, plak de URL en selecteer **Connect**.

</details>

<details>
<summary>Send to Home Assistant werkt niet na inloggen</summary>

Formule 1 opent in een nieuw tabblad wanneer je **Sign in** selecteert.
Nadat je bent ingelogd, ga je terug naar het oorspronkelijke tabblad dat Home Assistant heeft geopend en open je daar **F1TV Token Helper**.
De helper heeft dat oorspronkelijke tabblad nodig zodat hij de Home Assistant-koppelingslink kan gebruiken wanneer je **Send to Home Assistant** selecteert.

</details>

<details>
<summary>De helper zegt dat de koppeling is verlopen</summary>

Ga terug naar Home Assistant en start **Connect F1TV access** opnieuw.
Koppelingslinks zijn opzettelijk kort geldig.

</details>

<details>
<summary>Het F1TV-token verloopt na een paar dagen</summary>

Dit is verwacht.
F1TV live timing-tokens zijn kort geldig en moeten normaal gesproken ongeveer elke vier dagen worden vernieuwd.
F1 Sensor probeert automatisch te vernieuwen voordat de geldigheid verloopt en probeert tijdelijke verbindingsfouten opnieuw. De onderliggende Formula 1-sessie heeft een waargenomen levensduur van ongeveer 30 dagen vanaf de oorspronkelijke aanmelding, en vernieuwen verlengt die deadline niet. Wanneer Home Assistant meldt dat opnieuw aanmelden vereist is, gebruik `button.f1_refresh_f1tv_access` of de herstelstroom om opnieuw te koppelen. Zie [geldigheidsduur van het token](/help/f1tv-auth-setup#step-3---understand-token-lifetime).

</details>

<details>
<summary>Home Assistant kan niet worden bereikt</summary>

Zorg ervoor dat de Home Assistant-URL in de koppelingslink bereikbaar is vanuit dezelfde browser.
Als je niet thuis bent, gebruik dan een Home Assistant-URL die je browser kan openen.

</details>

## Privacy {/* #privacy */}

De helper verwerkt het token lokaal en stuurt het alleen naar de Home Assistant-callback-URL die is gegenereerd door je koppelingssessie.
Openbare callback-URL's moeten HTTPS gebruiken. Gewoon HTTP wordt alleen geaccepteerd voor lokale Home Assistant-hosts zoals `localhost`, `.local`-namen en privé-netwerkadressen.
Lees het [F1TV Token Helper Privacybeleid](/help/f1tv-token-helper-privacy) voor de volledige privacydetails.
