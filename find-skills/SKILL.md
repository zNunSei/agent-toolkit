---
name: find-skills
description: Busca, avaliação e instalação auditada de skills comunitárias (skills.sh e GitHub). Use quando o usuário pedir para encontrar ou adicionar uma skill para X.
---

# Find Skills

Busca, avalia e instala pacotes de skills abertas do ecossistema comunitário (`skills.sh` e GitHub) com auditoria de segurança integrada.

## Diretrizes de Operação

- **Consulta Transparente**: Apresente organização de origem e objetivo prático. Não use contagem de instalações nem selos `Safe` do `skills.sh` como critério de confiança.
- **Bloqueio de Origem**: `surge.sh` é bloqueado por padrão e donos fora da lista confiável (ou repositórios `-kit`) exigem confirmação manual do repositório oficial no GitHub (`--allow-unverified`).
- **Segurança Obrigatória**: Nenhuma skill externa é instalada diretamente; toda inclusão passa pelo `skill-security`.
- **Arquitetura Hub**: Skills baixadas são reorganizadas no padrão enxuto (Hub & Modular References).

## Referências Modulares

- **Critérios de avaliação e reputação**: [evaluation-criteria.md](references/evaluation-criteria.md)

## Fast-Path CLI Tools

```bash
# Buscar skills no catálogo aberto
python C:\Agentes\agent-toolkit\find-skills\scripts\find_skills_cli.py find <termo> [--limit 10]

# Instalação assistida com auditoria semântica integrada
python C:\Agentes\agent-toolkit\find-skills\scripts\find_skills_cli.py install <owner/repo@skill> [--allow-unverified]
```

## Integração automática (Handoffs)
- **Auditoria obrigatória de confiabilidade**: toda skill candidata deve ser validada contra `references/evaluation-criteria.md` (reputação, origem, downloads) e auditada por `skill-security` (`audit_with_freellmapi.py`). Rejeitar imediatamente qualquer veredito `BLOCKED`.
- **Padronização pós-aprovação**: adaptar ao padrão Hub (`human-writer` + `code-minimalist`) e adicionar a seção `## Integração automática (Handoffs)` conectando-a às demais skills.
- **Registro**: salvar apenas em `C:\Agentes\agent-toolkit`, rodar `setup.ps1` e versionar via `git-hygiene`.
