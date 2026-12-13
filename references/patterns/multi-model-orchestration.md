# Multi-Model orchestration patterns

## Overview

Este documento descreve padrões para orquestração de colaboração entre múltiplos LLMs, inspirado em agent-cast (khazix-skills).

## Pattern: divide-and-conquer

### Como funciona

1. **Task Definition**: Dividir problema em sub-tarefas claras
2. **Role Assignment**: Cada modelo tem função específica
3. **Parallel Execution**: Todos trabalham simultaneamente
4. **Result Aggregation**: Combinar resultados de forma estruturada

### FreeLLMAPI implementation

```python
# Via ecossistema
ecosystem council "Analisar vulnerabilidades no código de autenticação" --config .council.yaml

# Via script direto
python llm_router/scripts/council_orchestrate.py --task "Refatorar cache de sessão"
```

### Configuração por arquivo

Criar `.council.yaml` no projeto:

```yaml
council:
  analyst: "gpt-4o"        # Análise conceitual
  technical: "gemini-pro"  # Detalhamento técnico
  reviewer: "claude-3.5-sonnet"  # Revisão e otimização
  synthesizer: "llama-3.1-70b"   # Síntese final
strategy: "divide-and-conquer"
max_rounds: 3
temperature: 0.3
```

## Pattern: majority vote

### Quando usar

Para tarefas de decisão onde convergência é crítica:
- Seleção de arquitetura
- Escolha de framework
- Validação de hipóteses

### Implementação

```bash
# Cada membro vota na resposta
# Resultado = maioria dos votos
# Break tie pelo membro mais experte

ecosystem council "Qual o melhor caching strategy?" --strategy majority-vote
```

## Pattern: consensus

### Quando usar

Para problemas complexos que requerem múltiplas rodadas de refinamento:
- Especificações técnicas
- Plano de migração
- Avaliação de riscos

### Implementação

```bash
# Iterações até convergência
# Divergências resolvidas por esclarecimento
# Garante alinhamento

ecosystem council "Desenhar sistema de autenticação" --strategy consensus --rounds 5
```

## Model routing strategies

### Cost-Optimized

| Modelo | Custo (per 1K tokens) | Use para |
|---|---|---|
| gpt-4o | $0.015 | Análise geral, síntese |
| gemini-pro | $0.001 | Análise técnica, código |
| claude-3.5-sonnet | $0.003 | Revisão, qualidade |
| llama-3.1-70b | $0.000 (local) | Síntese, consolidação |

### Quality-Based

```yaml
analyst: "gpt-4o"       # Melhor compreensão
technical: "deepseek-coder"  # Melhor para código
reviewer: "claude-3.7-sonnet"  # Melhor revisão
synthesizer: "gpt-4o"   # Equilíbrio
```

## Integration with existing tools

| Tool | Integration |
|---|---|
| **context-proxy** (SQLite FTS5) | Comprime saídas antes de enviar aos modelos |
| **memory-engine** | Persiste decisões como observations |
| **llm-router** | Roteamento inteligente de cada membro |

## Examples

### Example 1: code review multi-stage

```markdown
1. Analyst (gpt-4o): Identificar padrões problemáticos
2. Technical (gemini-pro): Sugerir refatorações específicas
3. Reviewer (claude-3.5): Encontrar edge cases
4. Synthesizer (llama-3): Combinar em PR pronto
```

### Example 2: architecture decision

```markdown
1. Analyst: Levantar requirementes
2. Technical: Avaliar trade-offs
3. Reviewer: Riscos e dependências
4. Synthesizer: Recomendação final com plano de ação
```

## Best practices

1. **Define Roles Clearly**: Cada membro precisa de instruções específicas
2. **Limit Context**: Use `--compress stacked` para outputs grandes
3. **Validate Output**: Cross-check entre modelos semelhantes
4. **Document Decisions**: Persista resultados via `memory-engine`

## References

- [agent-cast (khazix-skills)](https://github.com/KKKKhazix/khazix-skills/tree/main/agent-cast)
- [FreeLLMAPI Router](https://github.com/zNunSei/tools/tree/main/freellmapi)
- [context-mode](https://github.com/mksglu/context-mode)
