---
id: context7
title: Använd dokumentationen med en AI-assistent
sidebar_label: AI-assistenter och Context7
description: Förankra automationsförslag i F1 Sensor-dokumentationen och kontrollera resultatet mot din egen installation.
---

F1 Sensor-dokumentationen finns på [Context7](https://context7.com/websites/nicxe_github_io_f1_sensor), en plattform som ger AI-kodassistenter direkt tillgång till aktuell biblioteksdokumentation.

Det betyder att AI-verktyg som **Claude Code**, **Cursor**, **GitHub Copilot** och andra kan hämta aktuell F1 Sensor-dokumentation vid behov och använda den som underlag för dokumenterade entitetsnamn, attributnycklar och exempel. Kontrollera alltid den föreslagna konfigurationen mot din installerade version och faktiska entiteter.

---

## Varför detta är viktigt {/* #why-this-matters */}

AI-assistenter tränade på allmänna data får ofta integrationsspecifika detaljer fel. De kan hitta på entitetsnamn, använda gamla attributnycklar eller skapa YAML som inte stämmer med den faktiska integrationen.

Ett anslutet dokumentationsverktyg kan hämta relevanta F1 Sensor-sidor. Hämtningen förbättrar underlaget men garanterar inte en korrekt automation eller att den indexerade dokumentationen motsvarar din installerade release.

---

## Så använder du det {/* #how-to-use-it */}

### Med Claude Code eller en annan MCP-kompatibel agent {/* #with-claude-code-or-any-mcp-compatible-agent */}

Om assistenten har Context7 konfigurerat ber du den slå upp F1 Sensor innan den tar fram en automation. Orden `use context7` i sig installerar eller ansluter inte verktyget.

**Exempel på prompt:**
```text
use context7

Create a Home Assistant automation that sends a notification when the race starts and
another one when a safety car is deployed.
```

### Med Cursor eller andra AI-redigerare {/* #with-cursor-or-other-ai-editors */}

Installera [Context7 MCP-servern](https://context7.com/docs/overview) i din redigerare och använd sedan `use context7` på samma sätt.

### Direkt biblioteks-ID {/* #direct-library-id */}

Om verktyget kräver ett biblioteks-ID använder du:

```text
/websites/nicxe_github_io_f1_sensor
```

---

## Vad AI:n får tillgång till {/* #what-the-ai-gets-access-to */}

Beroende på frågan och det aktuella indexet kan assistenten hämta relevanta avsnitt om:

- Alla sensorentiteter med tillstånd och attribut
- Livedataentiteter (banstatus, Race Control, timing)
- Konfigurationsalternativ
- Exempel på automationer och blueprints
- Tjänsteanrop och hjälpentiteter

---
:::tip
Context7 är mest användbart när du skriver automationer eller skript som hänvisar till specifika F1 Sensor-entiteter. För allmänna frågor om Home Assistant behövs inte Context7.
:::
