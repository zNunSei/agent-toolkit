# SEO técnico e AI SEO (visibilidade em LLMs)

Guia prático baseado em `coreyhaines31/marketingskills` (`@seo-audit`, `@ai-seo`, `@programmatic-seo`).

## 1. Auditoria SEO essencial

- **Rastreabilidade e indexação:** confira `robots.txt`, `sitemap.xml`, códigos HTTP (`200`, `301`, evitar cadeias de redirect e `404` internos) e tags `canonical` únicas.
- **On-page:**
  - `<title>` único (50–60 caracteres) com palavra-chave principal perto do início.
  - Meta description orientada a clique (140–155 caracteres).
  - Um único `<h1>` por página e hierarquia lógica `h2`/`h3`.
  - URLs curtas, sem parâmetros desnecessários.
- **Links internos:** cada página importante deve receber links contextuais de outras páginas relevantes com texto-âncora descritivo.
- **Performance (Core Web Vitals):** LCP rápido, CLS próximo de zero (reserve `width`/`height` em imagens) e imagens otimizadas em WebP/AVIF.

## 2. AI SEO (citabilidade em mecanismos de resposta)

- **Respostas diretas e autocontidas:** abra seções com a definição ou resposta objetiva em 1–2 frases antes do aprofundamento.
- **Dados estruturados:** use JSON-LD (`FAQPage`, `HowTo`, `Product`, `Organization`) quando corresponder ao conteúdo visível.
- **Autoridade e rastreabilidade:** cite fontes primárias, datas de atualização, autor/organização clara e números originais (tabelas simples HTML são fáceis de extrair e citar).

## 3. SEO programático sem spam

- Só gere páginas em escala se cada URL tiver **valor único real** (dados próprios, filtros úteis, comparação específica).
- Evite páginas *thin* trocando apenas nome de cidade ou sinônimo no mesmo texto.
