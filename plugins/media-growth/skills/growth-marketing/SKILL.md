---
name: growth-marketing
description: >-
  Copywriting direto orientado a conversão, auditoria técnica de SEO e AI SEO (citabilidade em LLMs) e princípios
  de psicologia de marketing/posicionamento de produto. Ative sob demanda para landing pages, campanhas,
  funis ou otimização de busca orgânica.
---

# Marketing, SEO e Copy (`growth-marketing`)

Plugin sob demanda para estruturar mensagens claras, páginas que convertem e conteúdo encontrável em buscadores e motores de IA.

## Referências sob demanda

Consulte apenas o módulo necessário para a tarefa atual:
1. Copywriting direto e anti-slop para landing pages, anúncios e e-mails: [`references/copywriting.md`](references/copywriting.md).
2. Auditoria de SEO técnico, conteúdo e AI SEO (visibilidade em LLMs): [`references/seo-and-ai-seo.md`](references/seo-and-ai-seo.md).
3. Psicologia de marketing, posicionamento e redução de fricção: [`references/marketing-psychology.md`](references/marketing-psychology.md).

## Regras essenciais

1. **Clareza antes de criatividade:** toda página ou anúncio deve responder em segundos o que é, para quem é e qual é o próximo passo.
2. **Prova concreta em vez de adjetivos:** troque promessas genéricas ("revolucionário", "completo") por números, casos reais ou mecanismos verificáveis.
3. **Um objetivo por peça:** uma landing page ou mensagem deve destacar uma única ação principal (CTA).
4. **Sem clichês de IA:** valide todo texto final contra as regras do `human-writer`.

## Integração automática (Handoffs)

- **Redação e tom natural:** revisar rascunhos com `human-writer` (`check_ai_slop.py`) antes de publicar.
- **Distribuição social:** transformar campanhas em posts, legendas e ganchos com `social-distribution` e `media-artes`.
- **Páginas web e CRO visual:** alinhar hierarquia, contraste e walkthrough de conversão com `design-suite` (`references/persona-walkthrough.md`).
- **Pesquisa de mercado e concorrentes:** coletar dados primários via `deep-research` e `web-extractor`.
