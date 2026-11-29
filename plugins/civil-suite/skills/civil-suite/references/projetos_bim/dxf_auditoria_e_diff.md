# Auditoria determinística de DXF, diff de revisões e georreferenciamento

Protocolo para inspecionar arquivos `.dxf` localmente sem alterar o arquivo original, comparar revisões de projeto, detectar áreas fechadas (lotes, quadras, ambientes) e validar coordenadas georreferenciadas antes de extrair quantitativos ou importar no QGIS/Civil 3D.

---

## 1. Regras de segurança em manipulação CAD

- **Fluxo *save-as* obrigatório:** nunca sobrescreva o arquivo DXF/DWG original entregue pelo projetista ou órgão público.
- **Camadas protegidas:** nunca edite automaticamente entidades nos layers `TITLE`, `TITLEBLOCK`, `SEAL`, `REVISION`, `CARIMBO` ou `SELO`.
- **Conversão DWG → DXF local:** para arquivos `.dwg`, converta antes usando `scripts/autocad_console.py -i entrada.dwg --dxfout saida.dxf` (ou ODA File Converter local). Nunca envie arquivos confidenciais de projeto para conversores na nuvem.
- **Validação *fail-closed* de CRS e `$INSUNITS`:** se o arquivo declarar um sistema projetado em metros (ex.: `EPSG:31982` — SIRGAS 2000 / UTM 22S, padrão do Paraná) mas `$INSUNITS` estiver em milímetros, centímetros ou polegadas, interrompa e corrija a escala antes de calcular áreas ou exportar coordenadas.

---

## 2. Comandos CLI (`scripts/dxf_inspector.py`)

```powershell
# 1. Relatório de saúde e higiene do DXF (versão, unidades, layers vazios, entidades no layer 0)
python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\dxf_inspector.py health projeto.dxf

# 2. Diff entre duas revisões (layers, contagem de entidades, blocos e alterações de texto)
python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\dxf_inspector.py diff rev00.dxf rev01.dxf

# 3. Detecção de zonas/lotes fechados (LWPOLYLINE) com cálculo de área e rótulos internos
python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\dxf_inspector.py zones loteamento.dxf --layer LOTES --min-area 100

# 4. Checagem fail-closed de CRS (.prj / DXF GEODATA) e coerência com $INSUNITS
python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\dxf_inspector.py crs topografia.dxf --crs EPSG:31982
```

---

## 3. Fluxo recomendado em 2 passos para pranchas grandes

1. **Triagem sem renderização:** execute `dxf_inspector.py health` e `zones` (ou `diff`) para localizar inconsistências, layers fora de padrão ou divergências numéricas.
2. **Inspeção visual direcionada:** apenas quando houver conflito geométrico ou dúvida visual, abra a região específica via `omnibridge_civil.py screenshot autocad -o viewport.png`.
