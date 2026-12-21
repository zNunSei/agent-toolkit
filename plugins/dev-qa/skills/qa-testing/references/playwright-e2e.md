# Testes E2E e automação web com Playwright

Padrões confiáveis para testes end-to-end sem flakiness (baseado em `microsoft/playwright-cli` e `anthropics/skills@webapp-testing`).

## 1. Seletores resilientes

Prefira nesta ordem:
1. `getByRole('button', { name: 'Salvar' })`
2. `getByLabel('E-mail')`
3. `getByText(...)` (apenas para conteúdo estável)
4. `getByTestId(...)` (quando não houver semântica acessível clara)

Evite seletores CSS frágeis ligados a classes utilitárias (`div > div.flex > button:nth-child(2)`).

## 2. Eliminação de flakiness

- **Nunca use sleeps fixos** (`waitForTimeout(3000)`). Use web-first assertions que fazem retry automático: `await expect(locator).toBeVisible()`.
- **Isole o estado entre testes:** cada teste deve criar/limpar seus próprios dados ou usar fixtures isoladas.
- **Autenticação reutilizável:** faça login uma vez em setup e salve `storageState` em vez de repetir login via UI em todo teste.
- **Bloqueie dependências externas instáveis** quando não forem o alvo do teste via `page.route(...)`.

## 3. Diagnóstico de falhas

- Capture trace e screenshot apenas em falha (`trace: 'on-first-retry'`, `screenshot: 'only-on-failure'`).
- Para inspecionar uma falha pontual sem reexecutar a suíte toda, filtre pelo título/arquivo:
  ```powershell
  npx.cmd playwright test tests/fluxo.spec.ts -g "cria pedido"
  ```
- Verifique sempre erros de `console` e respostas HTTP `>= 400` em fluxos críticos.
