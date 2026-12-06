# Vocabulário cirúrgico de refino (`impeccable`)

Referência rápida para orientar ajustes de interface sem termos genéricos.

## Regras centrais

1. O briefing vence: respeitar estética, paleta, tipografia e materiais definidos pelo usuário, mesmo quando contrariarem alertas genéricos.
2. Refino preserva; redesign substitui: ao refinar uma tela existente, manter identidade, cópia factual e comportamento fora do escopo; em redesign, assumir uma nova direção visual sem misturar com o visual descartado.

## Comandos cirúrgicos

| Comando | Quando usar |
|---|---|
| `critique` | Revisar UX, hierarquia visual e fluxo contra heurísticas, ranqueando o que corrigir primeiro |
| `audit` | Checar acessibilidade, desempenho, tema e responsividade com severidade de `P0` (bloqueante) a `P3` (polimento) |
| `polish` | Passagem final de acabamento antes da entrega |
| `bolder` | Dar força visual a interfaces seguras ou sem contraste |
| `quieter` | Reduzir ruído visual em telas carregadas ou agressivas |
| `distill` | Remover complexidade e deixar só o essencial |
| `harden` | Tratar estados de erro, casos extremos, i18n e proteção de ações destrutivas |
| `clarify` | Melhorar rótulos, mensagens de erro e microcopy |
| `adapt` | Ajustar layout para diferentes tamanhos de tela e dispositivos |
| `optimize` | Diagnosticar e corrigir gargalos de renderização e desempenho de UI |
| `document` | Extrair o sistema visual existente para `DESIGN.md` |

## Detector determinístico (`impeccable.exe`)

Executa varredura estática com 62 regras anti-slop sem usar LLM ou chave de API:

```powershell
C:\Projetos\tools\bin\impeccable\impeccable.exe detect <arquivo_ou_pasta> --json
C:\Projetos\tools\bin\impeccable\impeccable.exe detect --changed --json
```
