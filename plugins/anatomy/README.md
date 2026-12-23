# Anatomy Plugin (`anatomy`)

Empacotamento sob demanda da skill comunitária [wheresryan22/anatomy](https://github.com/wheresryan22/anatomy) (licença MIT) para o ecossistema `agent-toolkit`.

## Por que este plugin começa desativado

- `disabled: true` no `plugin.json` garante **zero tokens** no contexto e **zero disparo acidental** em conversas comuns.
- Ative na página **Customizations / Plugins** do Antigravity apenas quando quiser criar figuras isométricas técnicas estilo Anatomy e desative após concluir.

## Recorte enxuto (~1,7 MB)

Este pacote preserva 100% do código-fonte (`SKILL.md`, `kit/`, `references/`, `scripts/` de runtime e fontes dos 8 exemplos) e omite ~25 MB de `.html`/`.pdf` pré-compilados e suítes `*.test.mjs`. Qualquer exemplo pode ser reconstruído sob demanda:

```powershell
node plugins/anatomy/skills/anatomy/examples/dial-indicator/build.mjs --light
```

## Requisitos

- Node.js 20.10+ (obrigatório para compilar figuras e rodar `--audit` geométrico).
- Chrome, Chromium ou Edge (ou variável `CHROME_PATH`, usado para checagens visuais `capture.mjs`, `drive.mjs`, `lines.mjs`, `turn-check.mjs` e geração de PDF `print.mjs`).
