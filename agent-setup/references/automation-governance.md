# Governança de automações e confiabilidade

Aplique este framework antes de implementar automações de negócio, webhooks, pipelines n8n ou tarefas recorrentes (`/schedule`), evitando automações frágeis ou de baixo retorno.

## 1. Avaliação obrigatória em quatro dimensões

1. Economia recorrente de tempo: a frequência do processo justifica o custo de construção e manutenção?
2. Criticidade dos dados: envolve finanças, clientes, contratos ou agenda, e qual o impacto de dado duplicado ou perdido?
3. Risco de dependência externa: quantas APIs e serviços estão na cadeia, e quão estáveis e observáveis eles são?
4. Escalabilidade (1x → 100x): retries, deduplicação, rate limits e tratamento de exceções continuam saudáveis sob carga?

## 2. Cinco vereditos possíveis

Escolha exatamente um veredito antes de codar:
1. `APPROVE`: alto valor, risco controlado e arquitetura sustentável.
2. `APPROVE AS PILOT`: valor plausível; implantar com escopo limitado e validação.
3. `PARTIAL AUTOMATION ONLY`: automatizar etapas seguras e manter aprovação humana nos pontos críticos.
4. `DEFER`: processo imaturo, retorno incerto ou dependências instáveis.
5. `REJECT`: economia fraca ou risco operacional ou de conformidade inaceitável.

## 3. Baseline de confiabilidade e versionamento

Toda automação mantida em produção deve seguir a cadeia Trigger → Validação de entrada → Normalização → Lógica → Ação externa → Validação de resultado → Audit log → Branch de erro → Fallback manual → Writeback de status, incluindo idempotência, retries finitos, timeout explícito, alerta em falha e recuperação manual. Nomeie fluxos com `[ENV]-[SYSTEM]-[PROCESS]-[ACTION]-v[MAJOR.MINOR]` (ex.: `PROD-CRM-LeadIntake-CreateRecord-v1.0`), evitando sufixos vagos como `final` ou `fix2`.
