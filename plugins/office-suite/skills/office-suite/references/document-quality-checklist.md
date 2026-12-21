# Checklist de Qualidade para Documentos (`.xlsx`, `.pptx`, `.pdf`)

Complementa [`formats-and-tools.md`](formats-and-tools.md) e [`abnt-document-standards.md`](abnt-document-standards.md) com verificações práticas antes da entrega (baseado em `anthropics/skills`).

## 1. Planilhas (`.xlsx`)

- **Fórmulas vivas, nunca valores chumbados:** sempre use fórmulas dinâmicas (`SUM`, `XLOOKUP`, `INDEX/MATCH`, `SUMIFS`) para totais e cruzamentos.
- **Zero erros de cálculo:** valide que não há `#REF!`, `#DIV/0!`, `#VALUE!`, `#NAME?`, `#N/A` ou `#NUM!` após recalcular.
- **Convenção visual consistente:** diferencie visualmente células de entrada (input manual), fórmulas locais e links de outras abas; trave cabeçalhos e formate moeda/percentual/unidades explicitamente.
- **Premissas documentadas:** mantenha premissas editáveis em um bloco único no topo ou em aba dedicada de parâmetros.

## 2. Apresentações (`.pptx`)

- **Uma ideia central por slide:** títulos devem afirmar a conclusão (action title), não apenas rotular o assunto ("Custo caiu 18% após revisão" em vez de "Custos").
- **Hierarquia e respiro:** limite texto por slide, mantenha alinhamento em grade, margens consistentes e contraste mínimo de 4.5:1.
- **Variedade controlada:** alterne entre slides de comparação, gráfico/número em destaque, fluxo e tabela curta — evite repetir a mesma lista de bullets em sequência.
- **Inspeção visual final:** renderize as páginas em imagem e verifique corte de texto, sobreposição de elementos e fontes substituídas.

## 3. PDFs (`.pdf`)

- **Verifique texto selecionável e ordem de leitura** (evite exportar tabelas como imagem quando precisam de busca/cópia).
- **Quebras de página limpas:** nunca deixe título órfão no fim da página nem divida tabelas pequenas sem repetir o cabeçalho.
- **Checklist ABNT:** para relatórios técnicos e acadêmicos, aplique também `abnt-document-standards.md` e `check_ai_slop.py --abnt`.
