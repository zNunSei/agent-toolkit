# Contratos `DESIGN.md`, `SITE.md` e loop iterativo de UI

Padrão local-first inspirado em `google-labs-code/stitch-skills` (`design-md`, `extract-design-md`, `site-md`, `stitch-loop`, `enhance-prompt`), operando sem dependência de servidor MCP remoto.

## 1. Quando criar `DESIGN.md` e `SITE.md`
Use `DESIGN.md` em qualquer projeto frontend com mais de 2 telas ou várias sessões de desenvolvimento. Ele centraliza paleta, tokens CSS, tipografia e regras de interação em um único arquivo legível em menos de 500 tokens.

Use `SITE.md` em apps multi-página ou dashboards para manter a lista viva de rotas, o status (`[ ] Pendente` ou `[x] Concluída`), o objetivo de cada tela e o próximo ajuste.

## 2. Fluxo operacional (CLI-first)
1. **Extrair baseline visual do código existente**:
   ```powershell
   python C:\Projetos\agent-toolkit\plugins\dev-suite\skills\design-suite\scripts\extract_design_md.py --project <caminho> --out <caminho>\DESIGN.md --site <caminho>\SITE.md
   ```
2. **Refinar pedidos vagos antes de codar (`enhance-prompt` via `llm-router`)**:
   ```powershell
   python C:\Projetos\agent-toolkit\plugins\dev-suite\skills\design-suite\scripts\extract_design_md.py --enhance-prompt "<pedido>" --design <caminho>\DESIGN.md
   ```
3. **Loop iterativo tela a tela**:
   - Ler `DESIGN.md` e `SITE.md`.
   - Implementar a próxima rota pendente respeitando os tokens e estados (`Idle`, `Loading`, `Error`, `Empty`, `Success`).
   - Atualizar o status em `SITE.md` e validar visualmente.
4. **Snapshot HTML portátil (opcional)**:
   ```powershell
   python C:\Projetos\agent-toolkit\plugins\dev-suite\skills\design-suite\scripts\extract_static_html.py http://localhost:3000 -o snapshot.html
   ```
   Enviar snapshots finais para o Google Drive (`gdrive`) quando forem entregáveis de revisão.

## 3. Handoffs relacionados
Para refino de especificação a cota zero, delegue para `llm-router` (`FreeLLMAPI`). Para vídeos de demonstração (walkthrough), envie `DESIGN.md` e as telas prontas para `video-director` (`references/ui-walkthrough-remotion.md`). Para prototipação externa opcional, habilite o Stitch MCP apenas em sessões dedicadas ao Google Stitch, sem mantê-lo ativo permanentemente.
