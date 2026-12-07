---
name: video-director
description: >-
  Direção e produção de curtas, animações, vinhetas e vídeos explicativos gerados integralmente em código
  (Canvas, Three.js, WebGL) utilizando os 99 estilos da biblioteca Lemo-Opuscar sem depender de difusão na nuvem.
allowed-tools:
  - run_command
  - read_file
  - write_file
  - edit_file
---

# Video Director (`video-director`)

Direção cinematográfica e renderização programática de animações, vídeos explicativos e curtas-metragens em código com áudio sintetizado e montagem FFmpeg.

## 1. Roteamento sob demanda (`references/`)

Consulte apenas o módulo de referência necessário para a fase atual do projeto:

| Tópico / Especialidade | Arquivo de referência | Quando consultar |
|---|---|---|
| Catálogo de 99 estilos | [`references/styles.md`](references/styles.md) | Escolha de direção de arte e estética visual |
| Fluxo de direção em 6 etapas | [`references/workflow.md`](references/workflow.md) | Briefing, tratamento, validação de visual e produção |
| Contrato técnico e ferramentas | [`references/contracts.md`](references/contracts.md) | Variáveis globais do `index.html` e scripts de renderização |
| Walkthrough de interfaces | [`references/ui-walkthrough-remotion.md`](references/ui-walkthrough-remotion.md) | Transformar `DESIGN.md` e telas de apps em vídeos de demo |
| Animações técnicas (Manim) | [`references/manim-explainers.md`](references/manim-explainers.md) | Diagramas matemáticos, gráficos e explicadores técnicos via `uvx` |

---

## 2. Utilitários executáveis (`scripts/`)

Comandos principais de produção e renderização no terminal:

```powershell
# Validação do ambiente de renderização (Node.js, FFmpeg, Python)
powershell -ExecutionPolicy Bypass -File "C:\Projetos\agent-toolkit\plugins\video-studio\skills\video-director\scripts\setup.ps1"

# Renderização de frames estáticos para teste de visual (segundos 2, 5 e 10)
node C:\Projetos\agent-toolkit\plugins\video-studio\skills\video-director\core\render\still.mjs <pasta_do_filme> 2 5 10

# Renderização de vídeo frame a frame (24 fps)
node C:\Projetos\agent-toolkit\plugins\video-studio\skills\video-director\core\render\video.mjs <pasta_do_filme> --fps 24 --workers 3 --out <pasta_do_filme>/out/video.mp4

# Verificação de tempo de leitura de textos na tela
node C:\Projetos\agent-toolkit\plugins\video-studio\skills\video-director\core\render\readcheck.mjs <pasta_do_filme>
```

---

## 3. Diretriz de produção
Todo vídeo opera sobre o contrato determinístico de página: `window.render(t)` deve desenhar o estado exato no segundo `t`, permitindo renderização sem perda de quadros. O áudio é masterizado a -14 LUFS.

## 4. Integração automática (Handoffs)
- **Roteiro e textos em tela**: validar narração, legendas e títulos com `human-writer`.
- **Direção de arte**: consultar `design-suite` para paletas, tipografia e ritmo visual.
- **Vídeos curtos 9:16 e redes**: quando o alvo for Reels, TikTok ou Shorts, seguir especificações `9:16` de `short-video-studio` e publicar via `social-distribution`.
- **Entrega final**: enviar vídeos `.mp4` pesados para o Google Drive via `gdrive` (`antigravity-workspace/04_UPLOADS_E_EXPORTS`) em vez de manter binários no repositório.
