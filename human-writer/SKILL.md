---
name: human-writer
description: Redação humana, autêntica e sem vícios de IA baseada no catálogo enciclopédico da Wikipédia de sinais de texto gerado por modelos de linguagem. Elimina slop de IA, vocabulário clichê ("crucial", "divisor de águas", "tapeçaria"), fuga de cópula ("serve como" no lugar de "é"), paralelismos negativos ("não apenas X, mas também Y"), tríades mecânicas, resumos moralistas de "desafios e futuro", excesso de negrito em bullets, disclaimers defensivos e vícios visuais em PDF/DOCX (títulos e cabeçalhos de tabela azuis chamativos).
---

# Human Writer

Garante redação técnica natural, substantiva e livre de vícios de linguagem de inteligência artificial em relatórios, minutas, memórias de cálculo e documentos.

## Diretrizes Fundamentais

- **Substância Direta**: Descreva fatos, dados e funções sem adjetivos vazios.
- **Copula Direta**: Use verbos de ligação diretos (*é*, *são*, *foi*) em vez de *serve como* ou *atua como*.
- **Zero Falso Contraste**: Afirme diretamente em vez de usar *não apenas X, mas também Y*.
- **Corte de Finais Clichês**: Termine no último dado técnico, sem previsões mornas de futuro.
- **Sentence Case**: Títulos em português usam inicial maiúscula apenas na primeira palavra.
- **Sobriedade Visual (PDF/DOCX)**: Documentos acadêmicos e técnicos usam paleta monocromática (texto `#000000`, fundo `#FFFFFF`), sem títulos azuis, sem cabeçalhos de tabela coloridos e sem caixas de destaque decorativas.

## Referências Modulares

- **Catálogo de vícios e léxico banido**: [wikipedia-slop-catalog.md](references/wikipedia-slop-catalog.md)
- **Sinais visuais de IA em PDF e DOCX**: [visual-anti-slop.md](references/visual-anti-slop.md)
- **Normas ABNT (trabalhos, relatórios e citações)**: [abnt-document-standards.md](../plugins/office-suite/skills/office-suite/references/abnt-document-standards.md)
- **Comunicação executiva de alto sinal (ADHD / BLUF)**: [executive-communication.md](references/executive-communication.md)
- **Integração transversal com ferramentas**: [integration-guide.md](references/integration-guide.md)

## Ferramenta de Verificação (Linter)

```bash
# Validar arquivo de texto, Markdown, DOCX ou PDF contra slop textual, visual e normas ABNT
python C:\Agentes\agent-toolkit\human-writer\scripts\check_ai_slop.py <arquivo.md|arquivo.docx|arquivo.pdf> [--abnt]

# Validar texto direto via terminal
python C:\Agentes\agent-toolkit\human-writer\scripts\check_ai_slop.py --text "O saneamento básico é..."
```

## Integração automática (Handoffs)
- **Geração com cota zero**: para rascunhos longos ou revisão em lote, acionar `llm-router` (já aplica filtro anti-slop por padrão).
- **Documentos e entregáveis**: após validar o texto, redirecionar para `office-suite` (DOCX/PDF/PPTX) ou `gdocs`/`gslides` e arquivar via `gdrive`.
- **Redes sociais e vídeos curtos**: validar ganchos e legendas de `short-video-studio` e `social-distribution`.
- **Engenharia e código**: atua automaticamente sobre saídas de `civil-suite`, `deep-research`, `code-minimalist` e `git-hygiene`.
