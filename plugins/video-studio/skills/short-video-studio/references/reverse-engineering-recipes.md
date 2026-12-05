# Engenharia reversa de receitas de vídeo

Protocolo para extrair a estrutura ("receita") de vídeos curtos de referência sem copiar conteúdo protegido.

## 1. Análise estrutural com Gemini API

Para vídeos locais ou links do YouTube, use `gemini-api-cli` para mapear:
- Gancho (0–3s): frase de abertura, quebra de padrão visual ou pergunta direta.
- Cadência de cortes: intervalo médio e variação entre cortes (ex.: troca de plano a cada 1,5–2,5s).
- Voz e áudio: ritmo de fala (palavras por minuto), entonação, trilha de fundo e efeitos sonoros de transição.
- Estrutura narrativa: `Gancho -> Tensão/Prova -> Virada -> CTA curto`.

## 2. Medição técnica de estilo (base `taste-distillation`)

Ao medir frames de referência em Python/FFmpeg:
- Cadência adaptativa: use mediana + MAD (*Median Absolute Deviation*) nos intervalos entre cortes em vez de média simples, evitando distorção por pausas longas.
- Chroma por zona de luminância: avalie saturação separada por sombras, meios-tons e realces em vez de média global.
- Contraste real: meça o desvio padrão da luminância `std(L*)`, não apenas diferença entre branco e preto.
- Mascaramento de UI: ignore as bordas ocupadas pela interface do TikTok/Reels (topo 12%, base 22%, lateral direita 15%) antes de medir cor e composição.

## 3. Formato da receita (`style-pack.json`)

Salve a receita extraída no diretório de trabalho ou projeto com campos objetivos:
```json
{
  "niche": "string",
  "hook_type": "pergunta|contraste|resultado_antes",
  "avg_cut_seconds": 1.8,
  "wpm": 165,
  "caption_style": "palavra_por_palavra_centro_baixo",
  "audio_lufs": -14
}
```
