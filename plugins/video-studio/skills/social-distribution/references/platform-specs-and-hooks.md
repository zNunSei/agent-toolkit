# Limites por plataforma e adaptação de ganchos

Referência prática para adaptar uma mesma ideia-fonte para cada rede curta sem soar genérica.

## 1. Especificações técnicas

| Plataforma | Proporção | Duração ideal | Duração máxima API/curto | Título / Legenda |
|---|---|---|---|---|
| TikTok | `9:16` (`1080×1920`) | 15–45s | Até 10 min (curtos <= 60s) | Descrição curta + 3–5 hashtags de nicho |
| Instagram Reels | `9:16` (`1080×1920`) | 15–45s | Até 90s (via Graph API) | Primeira linha com gancho + CTA para comentário/salvamento |
| YouTube Shorts | `9:16` (`1080×1920`) | 15–58s | <= 60s (strict) | Título <= 70 caracteres + `#Shorts` opcional na descrição |

## 2. Regras de adaptação (`content-engine`)

- Comece o gancho nativo no conflito, resultado ou pergunta direta nos primeiros 2 segundos; nunca abra com "Neste vídeo você vai aprender...".
- Diferencie por rede:
  - TikTok: tom conversacional direto, foco em retenção e comentário.
  - Instagram Reels: legenda escaneável com valor prático para incentivar salvamento.
  - YouTube Shorts: título pesquisável (SEO curto) e promessa clara.
- Passe todas as legendas por `human-writer` para remover clichês de IA e excesso de emojis.
