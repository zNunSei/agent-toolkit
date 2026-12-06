# Sinais visuais de IA em PDF e DOCX

Documentos gerados por modelos de linguagem costumam exibir padrões visuais padronizados que denunciam produção automática e violam a sobriedade exigida em trabalhos acadêmicos e relatórios técnicos.

## 1. Padrões visuais de IA a eliminar

1. **Títulos e subtítulos em azul corporativo**: uso recorrente de tons como `#1B365D`, `#1F4E79`, `#2E74B5`, `#2563EB`, `#003366`, `#365F91` e `#4F81BD` em cabeçalhos `Heading 1`–`Heading 3` ou filetes horizontais grossos abaixo de títulos.
2. **Cabeçalhos de tabela chamativos**: preenchimento sólido azul ou escuro com texto branco, linhas zebradas em azul-claro e grades verticais pesadas em tabelas numéricas.
3. **Caixas de destaque decorativas (*callouts*)**: parágrafos com fundo colorido e borda lateral espessa azul, verde ou laranja, além de cartões de indicadores sombreados, *banners* de capa coloridos, *badges* e emojis em documentos formais.

## 2. Padrão visual sóbrio obrigatório

Trabalhos acadêmicos, relatórios técnicos, laudos e memoriais adotam paleta estritamente monocromática. Texto e títulos usam cor `#000000` sobre fundo `#FFFFFF`, com fonte única (Arial ou Times New Roman). A hierarquia tipográfica é construída por peso (negrito), caixa (CAIXA ALTA apenas onde a norma ABNT exige), recuo e espaçamento vertical — nunca por cor chamativa.

Tabelas numéricas seguem o padrão IBGE: fundo branco, texto preto, laterais abertas (sem bordas verticais externas), apenas três linhas horizontais pretas finas (topo do cabeçalho, base do cabeçalho e fechamento inferior), título acima (`Tabela N – ...`) e `Fonte:` abaixo. Quadros textuais seguem o padrão ABNT: moldura fina preta fechada nos quatro lados, texto preto, fundo branco (no máximo cinza neutro `#F2F2F2` no cabeçalho quando melhorar a leitura), título acima (`Quadro N – ...`) e `Fonte:` abaixo.

## 3. Exceções delimitadas

Cor funcional é permitida apenas em gráficos de dados, mapas, pranchas CAD/GIS e apresentações de slides (`DeckCraft`), sempre com função informativa e nunca como enfeite de títulos ou cabeçalhos de tabela em documentos acadêmicos.

## 4. Validação automática

Execute o verificador antes de entregar qualquer `.docx` ou `.pdf`:

```bash
python C:\Projetos\agent-toolkit\human-writer\scripts\check_ai_slop.py <arquivo.docx|arquivo.pdf> --abnt
```
