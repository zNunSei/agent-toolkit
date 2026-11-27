---
name: short-video-studio
description: >-
  Estúdio para criação de vídeos verticais 9:16 (Reels, TikTok e YouTube Shorts): monitora nichos e tendências,
  caça conteúdo, faz engenharia reversa de receitas de vídeos prontos (cortes, ganchos, vozes, estilo e ritmo)
  e orquestra edição/renderização com FFmpeg, Remotion e video-director.
allowed-tools:
  - run_command
  - read_file
  - write_file
  - edit_file
---

# Short Video Studio (`short-video-studio`)

Pipeline completo para monitorar nichos, extrair a receita de vídeos virais prontos e montar vídeos verticais `9:16` (`1080×1920`) prontos para publicação.

## 1. Roteamento sob demanda (`references/`)

Carregue apenas o módulo necessário para a etapa atual:
- **Engenharia reversa de receitas e estilo**: [`references/reverse-engineering-recipes.md`](references/reverse-engineering-recipes.md)
- **Edição FFmpeg e Remotion 9:16**: [`references/ffmpeg-remotion-9x16.md`](references/ffmpeg-remotion-9x16.md)

## 2. Utilitários executáveis (`scripts/`)

```powershell
# Inspecionar vídeo de referência ou renderizado (resolução, 9:16, duração, fps, áudio)
python C:\Projetos\agent-toolkit\short-video-studio\scripts\inspect_video.py <video.mp4> --json
```

## 3. Fluxo operacional

1. **Radar e caça**: coletar links, transcrições e temas em alta do nicho.
2. **Receita (engenharia reversa)**: medir cadência de cortes, gancho dos 3s iniciais, voz/TTS e paleta visual.
3. **Produção 9:16**: gerar roteiro curto, narração e montagem vertical (`1080×1920`, `-14 LUFS`, legendas na zona segura).

## 4. Integração automática (Handoffs)

- **Radar de nichos e tendências**: acionar `web-extractor` (Instagram, YouTube, X, Reddit) e `deep-research` para caçar pautas e referências.
- **Análise multimodal e voz**: usar `gemini-api-cli` / `gemini-omni-flash-api` para analisar vídeos prontos e gerar narração TTS/voz.
- **Roteiro e direção visual**: validar textos na tela com `human-writer` e direção estética com `design-suite`.
- **Renderização em código**: acionar `video-director` no formato `9:16` quando o vídeo for animado em Canvas/WebGL.
- **Publicação**: ao finalizar o `.mp4`, redirecionar automaticamente para `social-distribution`.
