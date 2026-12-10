---
name: cua-desktop
description: Background desktop UI automation via trycua/cua (cua-driver) using OS accessibility trees. Disabled by default; use only when testing or automating native Windows desktop apps without CLI or API.
---

# Cua Desktop (Computer Use sob demanda)

Automação de interfaces desktop nativas e Electron em background via `cua-driver` (`trycua/cua`), usando a árvore de acessibilidade do sistema operacional.

## Limites de segurança (obrigatórios)

- **Desativado por padrão**: mantenha o plugin `cua-desktop` desabilitado quando não estiver testando GUI desktop.
- **Instalação segura**: nunca execute `irm ... | iex` direto. Baixe o script, inspecione, e instale sempre com `-NoConnect` e **sem** `-AutoStart` (evita Scheduled Task elevada em `RunLevel=Highest`).
- **Assinatura verificada**: o instalador oficial valida `SHA256SUMS` e assinatura Authenticode `Cua AI, Inc.`. Recuse binários sem assinatura válida.
- **Escopo restrito**: nunca interaja com gerenciadores de senha, navegadores com sessões autenticadas (Gmail, bancos), configurações do Windows ou arquivos `.env`.
- **Web e CAD ficam nos fluxos próprios**: use `browser`/`obscura` para web e `civil-suite` (`omnibridge`) para CAD/BIM/GIS.

## Instalação e uso sob demanda (Windows)

```powershell
# 1. Baixar e inspecionar antes de executar (nunca usar irm | iex direto)
Invoke-WebRequest -Uri "https://cua.ai/driver/install.ps1" -OutFile "$env:TEMP\cua-install.ps1"
# Inspecione $env:TEMP\cua-install.ps1 e execute sem AutoStart e sem conectar outros clientes:
& "$env:TEMP\cua-install.ps1" -NoConnect -NoTest

# 2. Verificar versão e rodar self-test local
cua-driver --version
cua-driver test
```

## Integração automática (Handoffs)

- **Auditoria prévia**: validar alterações ou scripts com `skill-governor` (`audit_with_freellmapi.py`).
- **Apps Rust desktop (`athletics-hub`, `civil-core`)**: usar em conjunto com `rust-engineer` para testes de interface e voltar para `code-minimalist` após correções.
- **Web / SPA**: redirecionar qualquer tarefa web para o subagente `browser` ou `web-extractor` (`obscura`).
