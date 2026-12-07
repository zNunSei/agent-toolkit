# Animações técnicas e diagramas com Manim (`uvx`)

Use o **Manim** (Community Edition) sob demanda quando o vídeo exigir diagramas matemáticos, gráficos de engenharia, equações animadas ou explicadores técnicos (por exemplo, fluxos do `civil-core`) em que Canvas/Remotion puro exige muito código manual.

## Execução sob demanda (CLI-First)

```powershell
# Preview rápido (480p15)
uvx --from manim manim -ql cena.py MinhaCena

# Renderização final em alta qualidade (1080p60)
uvx --from manim manim -qh cena.py MinhaCena
```

## Diretrizes do ecossistema

- O ambiente já conta com FFmpeg para montagem final.
- Valide textos, legendas e títulos exibidos em cena com `human-writer`.
- Não versione arquivos `.mp4` pesados no repositório; envie os renders finais para o Google Drive (`gdrive`).
