---
name: qa-testing
description: >-
  Debugging sistemático baseado em evidências, fluxo TDD (Red-Green-Refactor), testes E2E web com Playwright
  e padrões de testes em Python (pytest). Ative sob demanda ao depurar falhas complexas ou estruturar testes.
---

# QA, Testes e Debugging (`qa-testing`)

Plugin sob demanda para encontrar causa raiz sem adivinhação e escrever verificações confiáveis no menor diff possível.

## Referências sob demanda

Consulte apenas o módulo necessário para a tarefa atual:
1. Debugging sistemático (observação → hipótese → teste mínimo → verificação): [`references/systematic-debugging.md`](references/systematic-debugging.md).
2. Fluxo TDD (Red → Green → Refactor): [`references/tdd-workflow.md`](references/tdd-workflow.md).
3. Testes E2E e inspeção de apps web com Playwright: [`references/playwright-e2e.md`](references/playwright-e2e.md).
4. Padrões de testes em Python (`pytest`, fixtures, mocks e parametrizados): [`references/python-testing-patterns.md`](references/python-testing-patterns.md).

## Regras essenciais

1. **Zero correção no escuro:** reproduza o problema e identifique a causa raiz antes de editar código de produção.
2. **Uma hipótese por vez:** evite empilhar várias alterações simultâneas ao depurar uma falha.
3. **Teste o comportamento, não a implementação interna:** prefira assertions sobre entradas/saídas observáveis e seletores acessíveis (`getByRole`, `getByLabel`).
4. **Saída enxuta:** use `rtk` ao rodar suítes verbosas de testes e nunca afrouxe assertions apenas para fazer o teste passar.

## Integração automática (Handoffs)

- **Menor diff possível:** aplicar `code-minimalist` nas correções e nos próprios testes.
- **Rust / desktop:** para testes de crates Rust e `egui`, encaminhar para `rust-engineer` (`rust-engineer/references/testing-and-benchmarking.md`).
- **Banco e migrações:** para testar queries e planos `EXPLAIN`, encaminhar para `db-sre-engineering`.
- **Fechamento e aprendizado:** versionar via `git-hygiene` e registrar bugs não triviais em `memory-engine`.
