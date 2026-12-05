# Pesquisa científica e verificação de citações (`ecosystem scholar`)

O comando `ecosystem scholar` integra busca acadêmica (OpenAlex e arXiv) e verificação de citações (Crossref) em Python puro, sem servidores MCP nem dependências externas.

## Comandos principais

```powershell
# 1. Buscar artigos no OpenAlex (com filtro de ano e acesso aberto)
ecosystem scholar openalex "asphalt pavement rutting" --year-from 2020 --oa-only --limit 5

# 2. Resolver nome de instituição/autor para ID antes de filtrar
ecosystem scholar resolve institutions "UTFPR"

# 3. Buscar preprints no arXiv e baixar PDF
ecosystem scholar arxiv "traffic flow simulation" --limit 5
ecosystem scholar download 2305.10601v1 --out C:\Projetos\lab\paper.pdf

# 4. Verificar DOI ou título no Crossref e formatar em ABNT ou BibTeX
ecosystem scholar cite "10.1016/j.trd.2022.103395" --format abnt
ecosystem scholar cite "10.1016/j.trd.2022.103395" --format bibtex
```

## Protocolos assimilados (Science Skills)

1. **Paper Finder (OpenAlex + arXiv)**: resolva nomes de instituições, autores ou periódicos com `resolve` antes de usar `--filter`. Mantenha `--limit` entre 5 e 10, liste sempre os DOIs/URLs das fontes e confira a licença dos artigos recuperados.
2. **Citation Checker (Crossref)**: nunca cite um artigo de memória. Valide toda referência com `ecosystem scholar cite`; se o retorno for `UNVERIFIED`, sinalize explicitamente ou descarte a citação.
3. **Dataset Curator (extração rastreável)**: ao extrair tabelas ou métricas de PDFs baixados, use o `office-suite` (`pdfcraft`) para gerar JSON ou planilha vinculando cada dado extraído ao DOI/URL, página e trecho literal de origem.
