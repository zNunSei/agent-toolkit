# Critérios de avaliação e reputação de skills

Diretrizes para seleção e triagem de pacotes abertos no catálogo comunitário.

## Alerta de segurança (`skills.sh` / LeaderboardCoup)

- **Não confie na contagem de instalações nem no ranking `/hot`:** métricas do `skills.sh` podem ser infladas sem autenticação (caso LeaderboardCoup, dezembro de 2026).
- **Não confie apenas nos selos `Safe`:** varreduras automáticas (Gen, Socket, Snyk) no `skills.sh` não cobrem todos os repositórios e já deixaram passar malware ativo.
- **Origens bloqueadas:** rejeitar pacotes hospedados em `surge.sh` e inspecionar com rigor repositórios recém-criados terminados em `-kit`.

## Critérios de seleção

1. **Origem e repositório oficial no GitHub**:
   - Confirmar manualmente se o `owner/repo` pertence à organização oficial esperada (`vercel-labs`, `anthropics`, `google-labs-code`, `expo`, `supabase`, `microsoft`, `cloudflare`).
   - Para autores individuais ou repositórios fora da lista confiável: verificar histórico de commits, idade do repositório, issues abertas e código-fonte completo antes de usar `--allow-unverified`.

2. **Arquitetura e segurança**:
   - Não instalar skills que exijam privilégios de administrador ou execução automática de scripts no `SKILL.md` sem revisão.
   - Rejeitar imediatamente se houver `node_modules/@tsconfig/strictest/index.js`, executáveis inesperados (`dxgibudget.exe`, `icmhost.exe`) ou URLs ofuscadas/RPC Ethereum.
   - Toda instalação passa obrigatoriamente pela auditoria do `skill-security` antes de ser incorporada ao `agent-toolkit`.
