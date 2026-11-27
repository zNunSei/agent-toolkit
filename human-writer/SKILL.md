---
name: human-writer
description: Redação humana, autêntica e sem vícios de IA baseada no catálogo enciclopédico da Wikipédia de sinais de texto gerado por modelos de linguagem. Elimina slop de IA, vocabulário clichê ("crucial", "divisor de águas", "tapeçaria"), fuga de cópula ("serve como" no lugar de "é"), paralelismos negativos ("não apenas X, mas também Y"), tríades mecânicas, resumos moralistas de "desafios e futuro", excesso de negrito em bullets e disclaimers defensivos em todo texto, documento, relatório e apresentação.
---

# Human Writer

Garante redação técnica natural, substantiva e livre de vícios de linguagem de inteligência artificial em relatórios, minutas, memórias de cálculo e documentos.

## Diretrizes Fundamentais

- **Substância Direta**: Descreva fatos, dados e funções sem adjetivos vazios.
- **Copula Direta**: Use verbos de ligação diretos (*é*, *são*, *foi*) em vez de *serve como* ou *atua como*.
- **Zero Falso Contraste**: Afirme diretamente em vez de usar *não apenas X, mas também Y*.
- **Corte de Finais Clichês**: Termine no último dado técnico, sem previsões mornas de futuro.
- **Sentence Case**: Títulos em português usam inicial maiúscula apenas na primeira palavra.

## Referências Modulares

- **Catálogo de vícios e léxico banido**: [wikipedia-slop-catalog.md](references/wikipedia-slop-catalog.md)
- **Comunicação executiva de alto sinal (ADHD / BLUF)**: [executive-communication.md](references/executive-communication.md)
- **Integração transversal com ferramentas**: [integration-guide.md](references/integration-guide.md)

## Ferramenta de Verificação (Linter)

```bash
# Validar arquivo contra padrões de slop de IA
python C:\Projetos\agent-toolkit\human-writer\scripts\check_ai_slop.py <arquivo.txt|arquivo.md>

# Validar texto direto via terminal
python C:\Projetos\agent-toolkit\human-writer\scripts\check_ai_slop.py --text "O saneamento básico é..."
```

## Integração automática (Handoffs)
- **Geração com cota zero**: para rascunhos longos ou revisão em lote, acionar `llm-router` (já aplica filtro anti-slop por padrão).
- **Documentos e entregáveis**: após validar o texto, redirecionar para `office-suite` (DOCX/PDF/PPTX) ou `gdocs`/`gslides` e arquivar via `gdrive`.
- **Redes sociais e vídeos curtos**: validar ganchos e legendas de `short-video-studio` e `social-distribution`.
- **Engenharia e código**: atua automaticamente sobre saídas de `civil-suite`, `deep-research`, `code-minimalist` e `git-hygiene`.
