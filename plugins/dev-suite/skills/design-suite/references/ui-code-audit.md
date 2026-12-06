# UI Code Audit (Web & Desktop Rust `egui`)

Auditoria estática de interface diretamente no código-fonte. Screenshots mostram apenas o estado capturado; o código mostra todas as telas, estados de erro e fluxos ocultos.

## Detector determinístico (`impeccable` CLI)

Antes da busca manual com `rg`, rode o detector determinístico em Rust (62 regras, sem LLM) em alvos Web/HTML/CSS/JSX/TSX:

```powershell
C:\Projetos\tools\bin\impeccable\impeccable.exe detect <arquivo_ou_pasta> --json
```

Para projetos Rust `egui` ou verificações específicas fora do escopo do `impeccable`, siga com o fluxo manual abaixo.

## Classificação de gates em 3 níveis

1. Floor (bloqueia entrega): contraste WCAG AA, foco visível de teclado, `prefers-reduced-motion`, layout móvel quebrado, fatos inventados e ações destrutivas sem confirmação.
2. Reflex (exige justificativa): padrões repetitivos de IA (eyebrow acima de todo título, cards aninhados, palavra isolada colorida em título, rodapé genérico). Só manter se houver razão explícita no briefing.
3. Finish (polimento opcional): detalhes de acabamento que não bloqueiam a entrega.

## Fluxo de execução

1. **Buscar padrões (`rg`)**: localize possíveis violações com os padrões abaixo.
2. **Confirmar no arquivo**: abra as linhas correspondentes antes de reportar; um match isolado não é achado.
3. **Reportar com precisão**: cite `arquivo:linha`, a regra violada (`design-suite` / WCAG AA / `gemini-frontend-guide`), **O quê**, **Por quê** e **Correção** no framework do projeto. Marque inferências sem execução como não verificadas.

## Padrões para Web (React / CSS / Tailwind)

| Padrão (`rg`) | Risco | Correção recomendada |
|---|---|---|
| `text-\[(10|11|12)px\]` ou `text-xs` em corpo/tabela | Texto `< 13px` reduz legibilidade acima da dobra | Usar `>= 13px` (`text-sm` / `0.875rem`) para conteúdo |
| Mais de 2 `font-family` ou 3ª fonte mono para números | Quebra de hierarquia tipográfica | Usar `font-variant-numeric: tabular-nums` na fonte principal |
| Card dentro de card (`border` + `rounded` aninhados) | Ruído visual e excesso de contêineres | Remover borda interna e usar espaçamento/ritmo vertical |
| `@keyframes` / `transition` sem `prefers-reduced-motion` | Desconforto de movimento (WCAG 2.2) | Respeitar `@media (prefers-reduced-motion: reduce)` |
| `<button` de submit sem `disabled={isLoading}` | Duplo envio e estado inconsistente | Aplicar ciclo 4 estados (`Idle -> Loading -> Success/Error -> Settled`) |
| `outline-none` sem `focus-visible:` | Quebra de navegação por teclado | Garantir anel de foco visível (`focus-visible:ring-2`) |

## Padrões para Desktop Rust (`egui` / `eframe`)

| Padrão (`rg`) | Risco | Correção recomendada |
|---|---|---|
| `set_width(` / `allocate_exact_size(` fixos em painéis | Corta texto em DPI alto ou janela redimensionada | Preferir layouts fluidos (`ui.available_width()`) e `ScrollArea` |
| `FontId::proportional\(([0-9]|1[01])\.` | Texto `< 12.0` ilegível em telas HiDPI | Manter corpo `>= 13.0` e rótulos secundários `>= 12.0` |
| `remove_file` / `DELETE` direto em `if ui.button(...).clicked()` | Ação destrutiva sem confirmação | Exigir modal/estado de confirmação explícita antes de mutar |
| Estado paralelo em `struct` de UI duplicando SQLite/backend | Dessincronização entre tela e banco | Derivar estado da fonte autoritativa (`db`/serviço) |
