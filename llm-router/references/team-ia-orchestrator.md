# Orquestrador Time IA (custo zero)

Guia operacional do orquestrador multi-modelo em `llm-router/scripts/team_orchestrator.py` (atalho `ecosystem team`).

## Para que serve

O Time IA executa tarefas em segundo plano combinando modelos locais e gratuitos com revisão cruzada automática. Tarefas públicas vão para o FreeLLMAPI (`localhost:3001`) e tarefas confidenciais (`--confidential`) rodam no Ollama local (`localhost:11434`), recebendo trechos do `bank-memory` e do DDC via `semantic_recall.py`. Ao final de cada passo, o resultado passa por um segundo modelo revisor Goldfish e por checagens determinísticas (`check_ai_slop.py`, JSON schema e `--verify-cmd`) em loop até aprovar ou escalar.

## Política estrita de custo zero

- `paid_apis_allowed` é `false` em `llm-router/team_config.json`.
- Conectores pagos (`claude`, `gpt`) ficam bloqueados em código e configuração (`ZeroPaidApiError`).
- Chaves pagas (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, `GOOGLE_API_KEY`) são removidas do ambiente antes de qualquer chamada externa.
- Apenas caminhos sem cobrança financeira são usados: **FreeLLMAPI**, **Ollama** local e **Antigravity** (cota do plano).

## Uso diário

```powershell
# Listar conectores
python C:\Agentes\tools\cli-generator\scripts\ecosystem.py team connectors

# Executar tarefa com revisão cruzada e modo NEXUS (micro|sprint|full)
python C:\Agentes\tools\cli-generator\scripts\ecosystem.py team run "Revisar script X" --structured --mode sprint

# Executar tarefa sigilosa apenas no Ollama local
python C:\Agentes\tools\cli-generator\scripts\ecosystem.py team run "Analisar contrato" --confidential

# Retomar tarefa interrompida do último checkpoint
python C:\Agentes\tools\cli-generator\scripts\ecosystem.py team resume <task_id>

# Painel web com streaming SSE (porta 3002)
python C:\Agentes\tools\cli-generator\scripts\ecosystem.py team dashboard --port 3002
```

## Modos, handoffs e limites de topologia

Os modos disponíveis via `--mode` são `micro` (até 2 rodadas para tarefa pontual), `sprint` (até 3 rodadas em ciclo Dev↔QA com evidência) e `full` (até 4 rodadas para integração rigorosa). Cada passagem do executor para o revisor grava um contrato `kind='handoff'` na tabela `messages` com critérios e evidência exigida; ao esgotar tentativas ou estagnar, o orquestrador grava `kind='escalation'` com o histórico de falhas e opções de resolução. Para evitar perda de contexto, mantenha cadeias sequenciais em até 5 etapas e fan-out paralelo em até 7 workers, e falhe ou escale explicitamente em vez de truncar campos obrigatórios quando o orçamento de contexto (`max_context_chars`) estourar.
