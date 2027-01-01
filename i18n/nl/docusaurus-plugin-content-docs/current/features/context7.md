---
id: context7
title: "Gebruik de documentatie met een AI-assistent"
sidebar_label: "AI-assistenten en Context7"
description: "Baseer automatiseringssuggesties op de documentatie van F1 Sensor en verifieer het resultaat aan de hand van je eigen configuratie."
---

De documentatie van F1 Sensor is beschikbaar op [Context7](https://context7.com/websites/nicxe_github_io_f1_sensor), een platform dat actuele bibliotheekdocumentatie rechtstreeks aan AI-codeassistenten levert.

Dit betekent dat AI-tools zoals **Claude Code**, **Cursor**, **GitHub Copilot** en andere de huidige F1 Sensor-documentatie op aanvraag kunnen ophalen en als grondingscontext kunnen gebruiken om gedocumenteerde entiteitsnamen, attribuutkeys en voorbeelden te helpen gebruiken. Controleer de voorgestelde configuratie altijd aan de hand van je geïnstalleerde versie en de werkelijke entiteiten.

---

## Waarom dit belangrijk is {/* #why-this-matters */}

AI-assistenten die zijn getraind op algemene gegevens krijgen integratiespecifieke details vaak fout. Ze kunnen entiteitsnamen verzinnen, verouderde attribuutkeys gebruiken of YAML produceren dat niet overeenkomt met de daadwerkelijke integratie.

Een gekoppelde documentatietool kan relevante F1 Sensor-pagina's ophalen. Opvraging verbetert de beschikbare context, maar garandeert geen correcte automatisering of dat de geïndexeerde documentatie overeenkomt met je geïnstalleerde release.

---

## Hoe je het gebruikt {/* #how-to-use-it */}

### Met Claude Code of een andere MCP-compatibele agent {/* #with-claude-code-or-any-mcp-compatible-agent */}

Als je assistent Context7 heeft geconfigureerd, vraag dan om F1 Sensor op te zoeken voordat je een automatisering opstelt. De woorden `use context7` alleen installeren of verbinden de tool niet.

**Voorbeeldprompt:**
```text
use context7

Create a Home Assistant automation that sends a notification when the race starts and
another one when a safety car is deployed.
```

### Met Cursor of andere AI-editors {/* #with-cursor-or-other-ai-editors */}

Installeer de [Context7 MCP-server](https://context7.com/docs/overview) in je editor en gebruik `use context7` op dezelfde manier.

### Directe bibliotheek-ID {/* #direct-library-id */}

Als je tool een bibliotheek-ID vereist, gebruik dan:

```text
/websites/nicxe_github_io_f1_sensor
```

---

## Waar de AI toegang toe krijgt {/* #what-the-ai-gets-access-to */}

Afhankelijk van de zoekopdracht en de huidige index kan de assistent relevante secties ophalen over:

- Alle sensorentiteiten met hun statussen en attributen
- Entiteiten voor livegegevens (baansituatie, race control, timing)
- Configuratieopties
- Voorbeelden van automatiseringen en blueprints
- Service-aanroepen en helper-entiteiten

---
:::tip
Context7 is het nuttigst bij het schrijven van automatiseringen of scripts die verwijzen naar specifieke F1 Sensor-entiteiten. Voor algemene vragen over Home Assistant is Context7 niet nodig.
:::
