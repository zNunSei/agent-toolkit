# Regras de adição, onboarding e auditoria (`agent-toolkit/references/onboarding-and-audit.md`)

> Documento L2 referenciado pelo `AGENTS.md`. Toda adição de skill, plugin ou ferramenta segue este fluxo. Exceções exigem registro em `bank-memory/agent-toolkit/ADR.md`.

## 1. Nova Skill (Core ou Plugin)

1. Verificar se já existe skill similar antes de criar.
2. Escolher local:
   - Core: `C:\Agentes\agent-toolkit\<skill-name>\`
   - Plugin: `C:\Agentes\agent-toolkit\plugins\<plugin-name>\skills\<skill-name>\`
3. Estrutura mínima:
   - `SKILL.md` (frontmatter `name`, `description`, quick-start e seção `## Integração automática (Handoffs)` anti-loop; usar marcador `✂️` após o quick-start se > 2 KB)
   - `references/` (obrigatório, não vazio)
   - `scripts/` (opcional)
4. Auditar com `skill-governor`:
   ```powershell
   python C:\Agentes\agent-toolkit\skill-governor\scripts\audit_with_freellmapi.py <caminho-da-skill>
   ```
   Rejeitar se `BLOCKED`. Garantir zero segredos, caminhos hardcoded antigos ou IDs Drive.
5. Atualizar `skill-triggers.json` (máximo 5 gatilhos em minúsculas sem acentos por skill) e `skill-index.json`.
6. Testar carregamento sob demanda:
   ```powershell
   python C:\Agentes\agent-toolkit\scripts\lazy_skill_loader.py "<gatilho>"
   ```
7. Executar `.\setup.ps1` em `C:\Agentes\agent-toolkit` para restaurar o registro completo de `skills.json` e `plugins.json`, depois commitar e dar push.

## 2. Novo plugin (container de skills)

1. Criar pasta em `C:\Agentes\agent-toolkit\plugins\<plugin-name>\`.
2. Incluir `plugin.json` na raiz (`name`, `displayName` e `description` concisos em português para exibição nos cards da UI, `version`, `skills`, `entry_points`, `compat`) e `README.md`.
3. Colocar **todas** as skills do plugin em `skills/<skill-name>/SKILL.md` (padrão exigido pelo Antigravity para carregar/descarregar o plugin via toggle na UI).
4. Auditar, rodar `.\setup.ps1` (que registra apenas as core skills em `skills.json` e mantém os plugins em `plugins.json`), habilitar/desabilitar na UI do Antigravity, commitar e dar push.

## 3. Nova Ferramenta / Runtime (`C:\Agentes\tools\`)

1. Criar em `C:\Agentes\tools\<nome>\` com `README.md` e `.env.example` (sem segredos).
2. Segredos reais usam SOPS + Age conforme `.sops.yaml` (nunca commitar `.env` ou `*.key` em claro).
3. Se exigir toolchain global, adicionar em `C:\Agentes\agent-toolkit\mise.toml`.

## 4. Comandos rápidos de auditoria

| Ação | Comando |
|---|---|
| Audit rápido | `python C:\Agentes\agent-toolkit\scripts\audit_ecosystem.py --quick` |
| Stats de tokens (SQLite) | `python C:\Agentes\tools\cli-generator\scripts\ecosystem.py stats --tokens --days 7` |
| FreeLLMAPI status | `python C:\Agentes\agent-toolkit\llm-router\scripts\call_freellmapi.py --status` |
| Memory banks | `powershell -ExecutionPolicy Bypass -File C:\Agentes\agent-toolkit\memory-engine\scripts\memory-bank.ps1 list` |
| Carregar skills por gatilho | `python C:\Agentes\agent-toolkit\scripts\lazy_skill_loader.py "<gatilho>"` |
| Sync completo | `cd C:\Agentes\agent-toolkit; .\setup.ps1` |
