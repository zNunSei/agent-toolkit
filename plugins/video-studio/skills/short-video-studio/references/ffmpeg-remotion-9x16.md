# Edição determinística FFmpeg e Remotion 9:16

Padrão técnico para produção de Reels, TikTok e YouTube Shorts.

## 1. Especificação base `9:16`

- Resolução `1080×1920` (vertical `9:16`) com `30` ou `60` fps constantes (`cfr`).
- Vídeo H.264 (`libx264`, `-pix_fmt yuv420p`) e áudio AAC (`48 kHz`) normalizado para `-14 LUFS` (`loudnorm=I=-14:TP=-1.5:LRA=11`).
- Zona segura de legendas entre `y=260px` e `y=1480px`, evitando sobreposição com botões e legendas nativas do aplicativo.

## 2. Cortes determinísticos com FFmpeg (`video-editing`)

```powershell
# Detectar trechos de silêncio (> 0.35s abaixo de -32 dB) para jump cuts
ffmpeg -i bruto.mp4 -af silencedetect=noise=-32dB:d=0.35 -f null -

# Converter/recortar vídeo horizontal ou fora de padrão para 1080x1920 (crop central)
ffmpeg -i entrada.mp4 -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920" -af "loudnorm=I=-14:TP=-1.5:LRA=11" -c:v libx264 -pix_fmt yuv420p -c:a aac saida_9x16.mp4
```

## 3. Animações e legendas em código (Remotion / `video-director`)

- Use `@remotion/captions` ou equivalente no `video-director` para sincronizar legendas por timestamp (2 a 4 palavras por bloco).
- Valide tempo de leitura na tela com `node C:\Projetos\agent-toolkit\plugins\video-studio\skills\video-director\core\render\readcheck.mjs <pasta>`.
- Evite transições longas (> 250ms); prefira cortes secos ou `transform`/`opacity` rápidos (`120–180ms`).
