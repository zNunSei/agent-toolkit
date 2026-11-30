# CAD paramétrico 3D (`build123d`), FEA linear (CalculiX) e pranchas ISO

Guia CLI-first para modelar peças especiais de engenharia civil em Python paramétrico, rodar pré-verificação de tensões por elementos finitos e emitir pranchas 2D cotadas em PDF sem instalar plugins mecânicos completos.

---

## 1. Quando usar na engenharia civil

Use este fluxo para **componentes discretos e paramétricos** que são repetitivos ou difíceis de parametrizar manualmente no AutoCAD/Revit:

- **Ligações metálicas (NBR 8800):** placas de base, chapas de nó, cantoneiras, chumbadores, enrijecedores e suportes de tubulação.
- **Pré-moldados e infraestrutura:** aduelas de drenagem, bocas de lobo, caixas de passagem, tampões, meios-fios especiais e dispositivos de contenção.
- **Detalhamento técnico:** guarda-corpos, escadas metálicas, suportes de equipamentos e fôrmas especiais com geometria paramétrica.

> **Quando não usar:** para plantas baixas de loteamento, greides viários, superfícies topográficas ou modelos BIM completos — nesses casos, use `omnibridge_civil.py` (AutoCAD/Civil 3D/Revit/QGIS), `dxf_inspector.py` ou `ifc_extractor.py`.

---

## 2. Instalação isolada (sem auto-update nem plugins extras)

Instale apenas a CLI `cad` (baseada em `earthtojake/text-to-cad`, licença MIT) em ambiente isolado com `uv`, sem executar o instalador global (`install.ps1`):

```powershell
# Instalação limpa e isolada apenas da CLI
uv tool install cad

# Verificar instalação e dependências (OpenCASCADE / build123d)
cad --help
```

---

## 3. Fluxo técnico em 3 etapas

### Etapa 1 — Modelo 3D paramétrico (`build123d` → STEP / DXF / GLB)
1. Escreva um script Python (`peca.py`) com todas as dimensões como constantes no topo (espessura, furação, raio de dobra, chanfro).
2. Exporte em **STEP** (para importar no Revit/Civil 3D/Inventor), **DXF 2D** (para corte de chapa ou detalhe em AutoCAD) e **GLB** (para visualização rápida).

### Etapa 2 — Pré-verificação de tensões (FEA estático linear com CalculiX)
- **O que avalia:** tensão máxima equivalente (von Mises), fator de segurança ao escoamento e deslocamento sob cargas estáticas (força, pressão, peso próprio) em materiais isotrópicos (aço estrutural, alumínio, peças lineares).
- **Limitações obrigatórias:**
  - É uma **pré-verificação**, nunca um laudo ou certificação estrutural.
  - Não cobre flambagem, fadiga, vibração, impacto, contato deslizante nem comportamento não linear/fissurado de concreto armado (NBR 6118).
  - Sempre registrar no relatório: modelo de material (E, ν, fy), condições de contorno (engaste/apoio), malha adotada e fator de segurança mínimo.

### Etapa 3 — Prancha técnica 2D cotada em PDF (padrão ISO)
- Use `cad.eng_drawing` em um script paralelo (`peca_drawing.py`) para projetar vistas ortogonais (frontal, superior, lateral, isométrica), linhas ocultas, marcas de centro, chamadas de furo e carimbo ISO em PDF.
- Ao alterar qualquer parâmetro em `peca.py`, reexecute o script para atualizar vistas e cotas sem redesenho manual.
