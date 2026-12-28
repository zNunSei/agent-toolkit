---
name: frame-log-analyzer
description: Analisa logs de desempenho de jogos e engines (FPS base vs Frame Generation, p10/med/p90/p99/p99.9, draws, tempo de CPU vs GPU, VRAM med/max, spikes >100 ms e crashes). Use ao avaliar logs de sessão ou fazer comparações A/B de otimizações.
---

# Frame Log Analyzer

Metodologia genérica para diagnosticar gargalos e validar otimizações A/B em qualquer jogo, emulador ou engine nativa a partir de logs de sessão.

## 1. Separe as métricas antes de concluir

| Dimensão | Métricas obrigatórias | O que indica |
| :--- | :--- | :--- |
| **FPS Base vs FG** | `med`, `p10` (mínimas), `p90`, `max` | Sempre meça o **FPS base real**; nunca use apenas o FPS com Frame Generation para julgar ganhos de CPU. |
| **Frame Pacing** | `p99`, `p99.9`, contagem de frames `>100 ms` (`/min`) | Mede stutter real. Compare `/min`, não o total absoluto (sessões longas sempre acumulam mais eventos). |
| **CPU vs GPU Bound** | Tempo de gravação/tick da CPU, draws/frame, tempo de GPU, waits de GPU | Se `gpu_wait == 0` e GPU `<8 ms`, o gargalo é **CPU/RAM**. Subir detalhes de GPU não gera FPS, mas pode roubar TDP em notebooks. |
| **Memória (VRAM / RAM)** | `med`, `p90`, `max` vs orçamento real do SO | Em GPUs de 8 GB no Windows, o orçamento real costuma ser `~7,1 GB`. Picos acima disso causam despejo para RAM e spikes severos. |
| **Estabilidade** | Crashes, panics, falhas de streaming/I/O, exceções (`0xC0000005` etc.) | Sempre diferencie crash do motor, plugin/mod de terceiro e compilação de shader/pipeline em tempo real. |

## 2. Regras para comparações A/B honestas

1. **Mesmo cenário:** nunca compare trecho leve (ex.: água/céu aberto/interior vazio) com cidade densa. Se só houver log misto, use **`p10` e `p90`** para separar extremos.
2. **Duração mínima:** ignore sessões de `<3 min` ou ainda compilando shaders/pipelines ao vivo.
3. **Uma variável por vez:** teste alteração de densidade, upscaler, FG ou patch separadamente.
4. **Saída resumida:** entregue tabela **Anterior vs Atual vs Diferença**, apontando 1 causa raiz e no máximo 2–3 ações priorizadas.
