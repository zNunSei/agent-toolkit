# Recorte de fundo via CLI (`rembg`)

Use o `rembg` sob demanda via `uvx` para remover fundos de imagens sem instalar pacotes no Python global.

## Comandos principais

```powershell
# Recorte de imagem única (gera PNG com canal alfa)
uvx --from "rembg[cli]" rembg i entrada.png saida.png

# Recorte em lote de uma pasta inteira
uvx --from "rembg[cli]" rembg p ./pasta_entrada ./pasta_saida

# Escolher modelo específico (ex.: isnet-general-use ou u2net)
uvx --from "rembg[cli]" rembg i -m isnet-general-use entrada.png saida.png
```

## Observações operacionais

- Na primeira execução, o `rembg` baixa o modelo ONNX correspondente para o cache local (`~/.u2net`).
- Para redimensionamento, conversão de formato ou composição após o recorte, combine a saída com o `photocraft` via `office-suite`.
