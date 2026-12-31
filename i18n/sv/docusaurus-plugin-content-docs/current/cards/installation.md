---
id: installation
title: Installera och uppdatera F1 Sensor-kortet
sidebar_label: Installation och uppdateringar
description: Ladda det medföljande F1 Sensor-kortet och felsök dess webbläsarresurs.
---

Dashboardkortet **F1 Sensor** ingår i integrationen. Du behöver inget separat dashboardarkiv i Marketplace eller HACS.

## Installera kortet {/* #install-the-card */}

1. [Installera eller uppdatera F1 Sensor](/getting-started/installation).
2. Starta om Home Assistant så att integrationen kan registrera sin dashboardresurs.
3. Öppna en dashboard och välj **Redigera dashboard > Lägg till kort**.
4. Sök efter **F1 Sensor** och välj kortet.
5. Välj ett förval, granska förhandsvisningen och spara.

Integrationen registrerar `/local/f1-sensor-live-data-card/register.js?v=...` som en JavaScript-modul. Med en enda F1 Sensor-installation väljer kortet den automatiskt.

## Uppdatera kortet {/* #update-the-card */}

Uppdatera F1 Sensor-integrationen, starta om Home Assistant och ladda om dashboarden. Om redigeraren eller kortet fortfarande ser ut som en äldre version, gör en tvingad omladdning i webbläsaren och kontrollera dubbla resurser innan du ändrar kortets konfiguration.

:::tip[Behåll en hanterad resurs]
Det aktuella kortet och dess stödfiler levereras tillsammans. Behåll resursen som integrationen hanterar och ta bort gamla kopior från en tidigare fristående kortinstallation. Om du även använder det frysta äldre paketet ska du behålla dess separata resurs enligt [arkivets instruktioner](https://github.com/Nicxe/f1-sensor-live-data-card).
:::

## Ta bort en fristående resurs {/* #remove-a-standalone-resource */}

Kontrollera att det medföljande **F1 Sensor**-kortet öppnas innan du tar bort en gammal fristående resurs.

1. Uppdatera F1 Sensor, starta om Home Assistant och lägg till ett nytt **F1 Sensor**-kort.
2. Kontrollera att kortet visas och att den visuella redigeraren öppnas.
3. Ta bort det gamla dashboardarkivet **F1 Sensor Live Data Card** i Marketplace (eller HACS på äldre Home Assistant-versioner), om det fortfarande är installerat.
4. Öppna **Inställningar > Dashboards**, öppna menyn med tre punkter och välj **Resurser**.
5. Ta bort gamla poster som `/local/f1-sensor-live-data-card.js` eller `/hacsfiles/f1-sensor-live-data-card/...`.
6. Behåll JavaScript-modulen `/local/f1-sensor-live-data-card/register.js?v=...` som integrationen hanterar.
7. Starta om Home Assistant eller ladda om dashboardresurserna och gör sedan en tvingad omladdning i webbläsaren.

:::warning[Gamla fristående resurser upptäckta]
Den här reparationen innebär att Home Assistant hittade en föråldrad resursadress. Det betyder inte att F1 Sensor-integrationen eller dess entiteter ska tas bort.
:::

## Kontrollera laddningen av kortet {/* #card-loading-checks */}

| Det du ser | Nästa kontroll |
| --- | --- |
| **F1 Sensor** saknas i kortväljaren | Kontrollera att integrationen är laddad, starta om Home Assistant och ladda om webbläsaren. |
| **Custom element doesn't exist** | Kontrollera att den hanterade resursen finns och använder typen **JavaScript Module**. Ta bort dubbla fristående adresser. |
| Redigeraren ser fortfarande äldre ut efter en uppdatering | Gör en tvingad omladdning i webbläsaren och kontrollera sedan om resursen är cachad eller finns i flera exemplar. |
| Kortet ber dig välja installation | Öppna den visuella redigeraren och välj avsedd F1 Sensor-installation. |
| En modul förklarar att data saknas | Kontrollera vald installation, liveinställning, session och nödvändig kontoåtkomst. Data för modulkortet hämtas automatiskt och kräver inte motsvarande sensor. |
| Alla F1-moduler slutar fungera efter en uppdatering | Anteckna integrationsversionen och webbläsarfelet och aktivera sedan [felsökningsloggning](/help/debug-logging). |

Ta inte bort en fungerande integration för att lösa ett problem med en webbläsarresurs. Integrationen, dess entiteter och dashboardens JavaScript är separata delar av installationen.

## Lägg till resursen manuellt vid behov {/* #manual-resource-fallback */}

<details>
<summary>Använd bara när automatisk resursregistrering inte är tillgänglig</summary>

Aktivera **Install the F1 Sensor dashboard card** och ladda om integrationen. Den kopierar hela kortet till `config/www/f1-sensor-live-data-card/` och skapar `localization/available-locales.json` där, även när Home Assistant hanterar resursadresser i YAML. Kontrollera att den genererade filen finns innan du lägger till resursen.

Om YAML-resursen pekar direkt på `f1-sensor-live-data-card.js`, ersätt adressen med `register.js`-adressen nedan. Det [frysta fristående paketet](https://github.com/Nicxe/f1-sensor-live-data-card) använder en egen separat katalog.

Lägg till följande resurs under **Inställningar > Dashboards > Resurser**:

| Fält | Värde |
| --- | --- |
| URL | `/local/f1-sensor-live-data-card/register.js` |
| Resurstyp | **JavaScript Module** |

För en resurslista som hanteras i YAML:

```yaml
lovelace:
  resources:
    - url: /local/f1-sensor-live-data-card/register.js
      type: module
```

Ladda om dashboardresurserna och uppdatera webbläsaren efter att du har kopierat en uppdatering.

</details>

## Nästa steg {/* #next-steps */}

- [Lägg till och konfigurera kortet](/cards/cards-overview)
- [Bygg ett anpassat kort](/cards/modular)
- [Byt från ett utfasat kort](/cards/modular-migration)
