# Antigravity Subagents & Swarms Reference

Antigravity natively provides flexible agent orchestration through `invoke_subagent`, `define_subagent`, `swarm`, and `run_workflow`.

## Architecture Options

| Mechanism | Description | Best For |
| :--- | :--- | :--- |
| **`invoke_subagent`** | Spawns a dedicated subagent with separate context (`research`, `browser`, `self`, or custom) | Focused single tasks, background research, browser testing, isolated checks |
| **`define_subagent`** | Dynamically registers a custom subagent type with specialized tools & prompt | Creating reusable specialized personas within a session |
| **`swarm`** | Coordinates a team of workers on a shared message board with assigned tasks | Multi-file refactors, parallel code review, large-scale migrations |
| **`run_workflow`** | Python workflow script orchestrating agents via code (`parallel`, `pipeline`, `phase`) | Structured multi-stage pipelines with programmatic aggregation |

## Topology and contract guardrails

Keep sequential agent chains to at most 5 steps and parallel fan-out width to at most 7 workers before a synthesis step so context loss and merge quality stay controlled. Define for every delegated agent what it receives, what it produces, and what it is not responsible for. Never silently truncate required fields to fit a context window (fail explicitly or escalate instead), and default to hierarchical orchestration unless a peer mesh explicitly defines a moderator and termination condition.

---

## Subagentes recomendados por sinal do código

### 1. Auditor de segurança e conformidade (`security-auditor`)
- Sinal: módulos de autenticação, funções criptográficas, processamento de pagamentos (Stripe), endpoints com dados sensíveis.
- Papel: analisa diffs e arquivos para vulnerabilidades OWASP Top 10, segredos no código, vetores de injeção e falhas de controle de acesso.

### 2. Otimizador de desempenho e consultas (`db-perf-reviewer`)
- Sinal: uso intenso de ORM, joins SQL complexos, endpoints backend de alto tráfego.
- Papel: analisa problemas de consulta N+1, índices ausentes, chaves estrangeiras sem índice e inchaço de memória.

### 3. Verificador visual e de acessibilidade (`a11y-browser-tester`)
- Sinal: frameworks de interface no cliente, bibliotecas de design system.
- Papel: usa o subagente `browser` para navegar em servidores locais, verificar conformidade WCAG, checar navegação por teclado e capturar telas.

### 4. Corretor paralelo de suíte de testes (`swarm`)
- Sinal: monorepo grande ou suíte (>200 testes unitários) com múltiplos arquivos falhando.
- Papel: usa `swarm` para atribuir cada suíte ou arquivo com falha a um worker separado e corrigir falhas em paralelo.
