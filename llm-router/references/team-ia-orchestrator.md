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

# Executar tarefa com revisão cruzada
python C:\Agentes\tools\cli-generator\scripts\ecosystem.py team run "Revisar script X" --structured

# Executar tarefa sigilosa apenas no Ollama local
python C:\Agentes\tools\cli-generator\scripts\ecosystem.py team run "Analisar contrato" --confidential

# Retomar tarefa interrompida do último checkpoint
python C:\Agentes\tools\cli-generator\scripts\ecosystem.py team resume <task_id>

# Painel web com streaming SSE (porta 3002)
python C:\Agentes\tools\cli-generator\scripts\ecosystem.py team dashboard --port 3002
```
