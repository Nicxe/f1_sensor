---
id: f1tv-token-helper
title: F1TV Token Helper
description: Slutför parkopplingen som startades i Home Assistant med webbläsartillägget Token Helper.
---

F1TV Token Helper ansluter din egen Formula 1-webbläsarsession till F1 Sensor via en kortlivad parkopplingslänk från Home Assistant.
Använd den här sidan när Home Assistant öppnar en extern webbplats medan du ansluter F1TV-åtkomst.

## Vad verktyget gör {/* #what-this-does */}

Hjälpverktyget läser F1TV:s livetimingtoken från din lokala webbläsarsession och skickar den till din egen Home Assistant-instans.
Det frågar inte efter ditt Formula 1-lösenord, skickar inte token till någon projektserver och gör inte F1TV-åtkomst till ett krav för offentlig livetiming.

Token Helper är det rekommenderade sättet att ansluta valfri [F1TV Auth](/features/f1tv-auth). Manuell inmatning av Bearer-token är ett avancerat reservalternativ för användare som redan vet hur de säkert granskar sin egen webbläsarsession.

Ett kostnadsfritt Formula 1-konto räcker för Replay Mode när dess token accepteras av arkivet. Extra liveflöden kan ha andra åtkomstkrav; arkivåtkomst bekräftar inte livebehörigheter och ger inte tillgång till videorepriser på F1 TV.

Installera hjälpverktyget från [Chrome Web Store](https://chromewebstore.google.com/detail/f1tv-token-helper-beta/bbpgdcjohdjcechlffloekhpgdbjoafh) innan du startar parkopplingen från Home Assistant.

:::info
F1TV:s livetimingtoken är kortlivad. F1 Sensor förnyar den automatiskt så länge den sparade Formula 1-sessionen går att använda.
Home Assistant visar ett reparationsärende när du behöver logga in igen.
:::

## Steg för steg {/* #step-by-step */}

### Steg 1 – Håll den här fliken öppen {/* #step-1---keep-this-tab-open */}

1. Låt den här sidan vara öppen efter att Home Assistant skickat dig hit.
2. Öppna tillägget **F1TV Token Helper** från Chromes verktygsfält.
3. Bekräfta att hjälpverktyget visar din Home Assistant-parkoppling.

:::tip
Hjälpverktyget läser parkopplingslänken från den här aktiva fliken.
Om det inte hittar parkopplingen automatiskt öppnar du **Pairing link** i hjälpverktyget och klistrar in hela webbadressen från den här sidan.
:::

### Steg 2 – Logga in vid behov {/* #step-2---sign-in-if-needed */}

1. Om hjälpverktyget säger att ingen token finns tillgänglig väljer du **Sign in**.
2. Formula 1 öppnas i en ny webbläsarflik. Logga in där.
3. Återgå efter inloggningen till den ursprungliga fliken som Home Assistant öppnade.
4. Öppna **F1TV Token Helper** från den ursprungliga fliken och välj **Fetch**.

Hjälpverktyget behåller Home Assistant-parkopplingen i den ursprungliga Home Assistant-fliken medan du loggar in.
Använd den fliken när du hämtar token, eftersom **Send to Home Assistant** behöver den ursprungliga parkopplingslänken.

### Steg 3 – Skicka till Home Assistant {/* #step-3---send-to-home-assistant */}

1. Vänta tills hjälpverktyget säger att det är redo att skicka.
2. Välj **Send to Home Assistant**.
3. Återgå till Home Assistant och slutför flödet om Home Assistant fortfarande väntar på bekräftelse.

Home Assistant lagrar bara det auktoriseringsvärde för livetiming som behövs.
Om token löper ut senare fortsätter offentlig livetiming att fungera.

Efter parkopplingen visar `sensor.f1_f1tv_token_status` och `sensor.f1_f1tv_token_expires_at` statusen för den sparade token.
Följ reparationsflödet i Home Assistant när åtkomsten behöver en ny inloggning.
F1 Sensor förnyar automatiskt åtkomsten så länge den sparade token innehåller en användbar Formula 1-session. Du kan begära förnyelse med `button.f1_refresh_f1tv_access`; den startar en ny parkoppling när en webbläsarinloggning behövs. Använd `button.f1_clear_f1tv_access` för att ta bort den sparade token.

För hela modellen för tillgänglig livetiming, se [F1TV Auth](/features/f1tv-auth). För konfigurationsstegen, se [Konfigurera F1TV Auth](/help/f1tv-auth-setup).

## Felsökning {/* #troubleshooting */}

För Home Assistant-felsökningsloggar, se [Felsökningsloggning och loggar](/help/debug-logging).

<details>
<summary>Hjälpverktyget visar inte Home Assistant-parkopplingen</summary>

Behåll den här sidan som aktiv flik och öppna hjälpverktyget igen.
Om det inte fungerar kopierar du hela webbadressen från den här sidan, öppnar **Pairing link** i hjälpverktyget, klistrar in adressen och väljer **Connect**.

</details>

<details>
<summary>Send to Home Assistant fungerar inte efter inloggning</summary>

Formula 1 öppnas i en ny flik när du väljer **Sign in**.
När du har loggat in går du tillbaka till den ursprungliga fliken som Home Assistant öppnade och öppnar **F1TV Token Helper** där.
Hjälpverktyget behöver den ursprungliga fliken för att kunna använda Home Assistant-parkopplingslänken när du väljer **Send to Home Assistant**.

</details>

<details>
<summary>Hjälpverktyget säger att parkopplingen har löpt ut</summary>

Återgå till Home Assistant och starta **Connect F1TV access** igen.
Parkopplingslänkar är avsiktligt kortlivade.

</details>

<details>
<summary>F1TV-token löper ut efter några dagar</summary>

Det är förväntat.
F1TV:s livetimingtoken är kortlivad och behöver normalt förnyas ungefär var fjärde dag.
F1 Sensor försöker förnya automatiskt före utgångstiden och försöker igen vid tillfälliga anslutningsfel. Den underliggande Formula 1-sessionen har en observerad livslängd på ungefär 30 dagar från den ursprungliga inloggningen, och förnyelse förlänger inte den tidsgränsen. När Home Assistant meddelar att inloggning krävs använder du `button.f1_refresh_f1tv_access` eller reparationsflödet för att parkoppla igen. Se [tokenlivslängd](/help/f1tv-auth-setup#step-3---understand-token-lifetime).

</details>

<details>
<summary>Home Assistant kan inte nås</summary>

Kontrollera att Home Assistant-adressen i parkopplingslänken kan nås från samma webbläsare.
Om du inte är hemma använder du en Home Assistant-adress som webbläsaren kan komma åt.

</details>

## Integritet {/* #privacy */}

Hjälpverktyget behandlar token lokalt och skickar den bara till den Home Assistant-återanropsadress som skapades av parkopplingssessionen.
Offentliga återanropsadresser måste använda HTTPS. Vanlig HTTP accepteras bara för lokala Home Assistant-värdar som `localhost`, `.local`-namn och privata nätverksadresser.
Läs [F1TV Token Helpers integritetspolicy](/help/f1tv-token-helper-privacy) för fullständiga integritetsuppgifter.
