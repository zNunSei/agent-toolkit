# Walkthrough programático de interfaces (Remotion / Canvas)

Receita inspirada em `stitch-build/skills/remotion` para transformar telas e contratos `DESIGN.md` da `design-suite` em vídeos curtos de demonstração sem gravação manual de tela.

## 1. Entradas recomendadas
- `DESIGN.md` do projeto (cores, tipografia e tokens de movimento).
- Capturas estáticas de tela (`.png` via viewport/browser ou snapshot de `extract_static_html.py`).
- Roteiro enxuto validado com `human-writer` (máximo 1 ideia por cena, tempo de leitura checado com `readcheck.mjs`).

## 2. Estrutura de cenas (15–45 segundos)
1. **Abertura (0–3s)**: título direto + contexto do problema com fundo usando os tokens de `DESIGN.md`.
2. **Tour guiado (3–30s)**: 2 a 4 cenas focadas em fluxos reais da interface com zoom suave (`scale` + `translate`, apenas propriedades de compositor), destaque de cursor/foco e legendas curtas.
3. **Fechamento (últimos 3–5s)**: resultado objetivo ou resumo técnico, sem slogans genéricos.

## 3. Regras técnicas
- Manter o contrato determinístico de renderização (`window.render(t)` no `video-director` ou `useCurrentFrame()` em projetos Remotion).
- Respeitar contraste WCAG AA nos textos sobrepostos e áudio normalizado em `-14 LUFS`.
- Para formato vertical `9:16` (Reels/Shorts/TikTok), aplicar as margens seguras de `short-video-studio`.
- Enviar o `.mp4` final para o Google Drive (`antigravity-workspace/04_UPLOADS_E_EXPORTS`) via `gdrive`, evitando binários pesados no git.
