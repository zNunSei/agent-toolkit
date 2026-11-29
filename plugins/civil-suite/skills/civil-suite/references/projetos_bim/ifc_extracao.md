# Modelagem BIM — Extração de dados com IfcOpenShell

Guia prático para extração programática de propriedades, quantidades geométricas e hierarquia espacial de modelos BIM neutros (.ifc) usando a biblioteca Python `ifcopenshell`.

---

## 1. Dependência e instalação

```bash
pip install ifcopenshell
```

---

## 2. Inspeção e extração de quantitativos (Python)

Rotina para varredura de elementos estruturais, arquitetônicos e instalações, agrupando por tipo de entidade e extraindo áreas, volumes e comprimentos:

```python
import ifcopenshell
import ifcopenshell.util.element

def inspect_ifc_model(file_path: str):
    model = ifcopenshell.open(file_path)
    print(f"Versao do esquema IFC: {model.schema}")
    
    # Lista elementos comuns
    classes = [
        "IfcWall", "IfcBeam", "IfcColumn", "IfcSlab", 
        "IfcDoor", "IfcWindow", "IfcPipeSegment"
    ]
    
    summary = {}
    for cls in classes:
        elements = model.by_type(cls)
        summary[cls] = len(elements)
        print(f"- {cls}: {len(elements)} elementos encontrados")
        
    return summary

def extract_element_quantities(file_path: str, entity_type: str = "IfcWall"):
    model = ifcopenshell.open(file_path)
    elements = model.by_type(entity_type)
    
    records = []
    for el in elements:
        psets = ifcopenshell.util.element.get_psets(el)
        name = el.Name or "Sem nome"
        global_id = el.GlobalId
        
        # Procura conjuntos de quantitativos (Qto_*BaseQuantities)
        volume = None
        area = None
        for pset_name, props in psets.items():
            if "Quantity" in pset_name or "Qto" in pset_name:
                volume = props.get("NetVolume") or props.get("GrossVolume") or volume
                area = props.get("NetSideArea") or props.get("GrossSideArea") or area
                
        records.append({
            "GlobalId": global_id,
            "Nome": name,
            "Volume_m3": volume,
            "Area_m2": area
        })
        
    return records
```

---

## 3. Aplicação prática no canteiro e orçamento
- **Conferência de quantitativo de projeto:** cruzar a soma dos volumes de `IfcSlab` e `IfcBeam` extraídos do arquivo IFC estrutural contra a planilha orçamentária de concreto armado.
- **Validação de áreas de fôrma:** verificar se o levantamento de área lateral das paredes e vigas considera vãos e interfaces de laje.
