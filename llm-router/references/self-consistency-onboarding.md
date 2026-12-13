# Self-Consistency & decision router - onboarding & integration guide

**Versão:** 2026.12.11  
**Status:** Production Ready (Zero-Quota FreeLLMAPI Local)

---

## Overview

Este módulo implementa **Chain of Thought refinado** e **Self-Consistency** (Wang et al., 2022) adaptados para o ecossistema `C:\Agentes`, permitindo decisões de alta confiança com **zero consumo de cota cloud** graças à FreeLLMAPI local.

---

## 1. Arquivos criados / modificados

| Arquivo | Função |
|---|---|
| `llm-router/scripts/self_consistency_picker.py` | **NO** - Amostragem paralela (N=1-10) + Votação por Maioria/Borda Count + Early Stopping |
| `llm-router/scripts/decision_router.py` | **NO** - Roteamento adaptativo 3 níveis baseado em risco (1/2/3) |
| `code-minimalist/scripts/adversarial_review.py` | **ATUALizado** - Evidence-Gating automático (linter + testes antes da revisão LLM) |
| `llm-router/scripts/call_freellmapi.py` | **ATUALizado** - Suporte a temperatura e núcleos de amostragem paralela |

---

## 2. Decision router - classificação automática de risco

O `decision_router.py` classifica tarefas em 3 níveis:

| Nível | Risco | Modelo | Estratégia | Uso Típico |
|---|---|---|---|---|
| **1 - LOW** | Baixo | `fast` | Sem CoT extra | Docs, typos, formatação, lint |
| **2 - MEDIUM** | Médio | `smart` | Struct-CoT | Lógica de negócio, refatorações |
| **3 - HIGH** | Alto | `smart` | Self-Consistency (N=3) | Auth, DB, schema, secrets, migrações |

### Detecção automática de risco

```python
# Padrões que disparam Nível 3
LEVEL_3_PATTERNS = re.compile(
    r"\b(auth|token|secret|password|migrate|schema|drop\s+table|rmtree|subprocess)\b",
    re.IGNORECASE
)
```

---

## 3. Self-Consistency picker - amostragem de consenso

Para decisões críticas, o `self_consistency_picker.py` gera `N` amostras independentes e resolve por votação.

### Como usar

```bash
# Amostragem básica (3 amostras)
python agent-toolkit/llm-router/scripts/self_consistency_picker.py \
    "Qual a melhor estratégia para migração de banco de dados?" -n 3

# Votação Borda (mais robusta para ranking)
python agent-toolkit/llm-router/scripts/self_consistency_picker.py \
    "Qual arquitetura adotar para microserviços?" -n 5 --voting-strategy borda

# Com gravação automática em bank-memory
python agent-toolkit/llm-router/scripts/self_consistency_picker.py \
    "Implementar OAuth2 com PKCE" -n 3 --record
```

### Opções

| Flag | Função |
|---|---|
| `-n, --num-samples` | Número de amostras (1-10, default: 3) |
| `--model` | `fast` ou `smart` |
| `--voting-strategy` | `majority` ou `borda` |
| `--no-early-stop` | Desativar parada antecipada por consenso |
| `--record` | Gravar veredito em `bank-memory/trajectories/` |
| `--json` | Saída JSON estruturada |

---

## 4. Adversarial review com evidence-gating

O `adversarial_review.py` agora apoia `--auto-evidence` para validar lint e testes antes da revisão LLM.

### Flow de evidence-gating

```
1. Executa quality_ratchet.py (lint/syntax)
2. Executa pytest (se aplicável)
3. Se PASSAR: LLM revisa foco em lógica/disenho
4. Se FALHAR: LLM revisa foco em corrigir a evidência
```

### Uso

```bash
# Revisão estática (sem evidence)
python agent-toolkit/code-minimalist/scripts/adversarial_review.py --staged

# Revisão com evidence-gating
python agent-toolkit/code-minimalist/scripts/adversarial_review.py \
    --staged --auto-evidence --target my_module.py
```

---

## 5. Integração CI/CD

### Exemplo github actions

```yaml
jobs:
  agentic-review:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - name: Router Decision
        id: route
        run: |
          python agent-toolkit/llm-router/scripts/decision_router.py \
            "$TASK_DESCRIPTION" --json > /tmp/route.json
          cat /tmp/route.json
          echo "level=$(jq -r .level /tmp/route.json)" >> $GITHUB_OUTPUT

      - name: High-Risk Review
        if: steps.route.outputs.level == '3'
        run: |
          python agent-toolkit/llm-router/scripts/self_consistency_picker.py \
            "$TASK_DESCRIPTION" -n 5 --record

      - name: Adversarial Gate
        run: |
          python agent-toolkit/code-minimalist/scripts/adversarial_review.py \
            --staged --auto-evidence
```

---

## 6. Arquitetura técnica

```
                    Decision Router (Risk Classification)
                              │
       ┌──────────────────────┼──────────────────────┐
       ▼                      ▼                      ▼
   Level 1 (LOW)         Level 2 (MEDIUM)       Level 3 (HIGH)
   fast model            smart + CoT           self-consistency (N=3)
                             │                      │
                             ▼                      ▼
                           direct              voting + council
                             │                      │
                             └───────────┬────────────┘
                                         ▼
                            Adversarial Review Gate
                             (with Evidence-Gating)
                                         │
                                         ▼
                              Trajectory Distillation
                               (distill_trajectory.py)
```

---

## 7. Métricas de confiança

O `self_consistency_picker.py` reporta:

```json
{
  "consensus_answer": "...",
  "confidence_ratio": 0.85,
  "total_samples": 3,
  "voting_strategy": "majority",
  "early_stopped": true,
  "disagreement_flag": false,
  "vote_counts": {"[PASS]": 2, "[FLAG]": 1, "[NEUTRAL]": 0}
}
```

- `confidence_ratio ≥ 0.6`: Decisão confiável
- `confidence_ratio < 0.6`: Sinal de dissenso → `adversarial_review.py --goldfish`

---

## 8. Próximos passos

1. **Teste em ambiente real**: Execute `./setup.ps1` para validar o pipeline completo.
2. **Customização de Lentes no Council**: Adicione novas lentes analíticas a `council_deliberate.py.TRIADS`.
3. **Cache de Trajetórias**: Use `memory-engine/index_memory_tiers.py` para indexar decisões passadas.

---

## Referências

- Wang, et al. "Self-Consistency Improves Chain of Thought Reasoning in LLMs". *ICLR 2023*.
- Wei, et al. "Chain-of-Thought Prompting Elicits Reasoning in Large Language Models". *NeurIPS 2022*.
- Nir Diamant. *AI Agents Made Simple* (Amazon #1 Best Seller). Capítulos 12, 18, 20.
- OpenAI. "o1 System Card" (2024) – Thinking Budgets.
- DeepSeek. "DeepSeek-Reasoner" Technical Report (2025).
