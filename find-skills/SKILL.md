---
name: find-skills
description: Localização, avaliação e integração de skills abertas do ecossistema skills.sh e GitHub. Use quando o usuário perguntar "como fazer X com agente", "existe uma skill para X", "encontre uma skill de X" ou desejar estender as capacidades do workspace com pacotes comunitários pré-auditados.
---

# Find Skills

Busca, avalia e instala pacotes de skills abertas do ecossistema comunitário (`skills.sh` e GitHub) com auditoria de segurança integrada.

## Diretrizes de Operação

- **Consulta Transparente**: Apresente volume de downloads, organização de origem e objetivo prático.
- **Segurança Obrigatória**: Nenhuma skill externa é instalada diretamente; toda inclusão passa pelo `skill-governor`.
- **Arquitetura Hub**: Skills baixadas são reorganizadas no padrão enxuto (Hub & Modular References).

## Referências Modulares

- **Critérios de avaliação e reputação**: [evaluation-criteria.md](references/evaluation-criteria.md)

## Fast-Path CLI Tools

```bash
# Buscar skills no catálogo aberto
python C:\Projetos\agent-toolkit\find-skills\scripts\find_skills_cli.py find <termo> [--limit 10]

# Instalação assistida com auditoria semântica integrada
python C:\Projetos\agent-toolkit\find-skills\scripts\find_skills_cli.py install <owner/repo@skill>
```

## Integração automática (Handoffs)
- **Auditoria obrigatória de confiabilidade**: toda skill candidata deve ser validada contra `references/evaluation-criteria.md` (reputação, origem, downloads) e auditada por `skill-governor` (`audit_with_freellmapi.py`). Rejeitar imediatamente qualquer veredito `BLOCKED`.
- **Padronização pós-aprovação**: adaptar ao padrão Hub (`human-writer` + `code-minimalist`) e adicionar a seção `## Integração automática (Handoffs)` conectando-a às demais skills.
- **Registro**: salvar apenas em `C:\Projetos\agent-toolkit`, rodar `setup.ps1` e versionar via `git-hygiene`.
