# Documentação versionada com Context7 CLI (`ecosystem docs`)

O comando `ecosystem docs` consulta a API pública do Context7 (`context7.com`) diretamente em Python puro, sem carregar servidor MCP nem consumir tokens de schema em todo turno.

## Comandos principais

```powershell
# 1. Resolver o ID canônico da biblioteca (/org/projeto)
ecosystem docs library egui "viewport icon"
ecosystem docs library rusqlite "bundled backup wal"

# 2. Consultar documentação versionada pelo ID resolvido
ecosystem docs docs /emilk/egui "NativeOptions viewport icon" --version 0.29
ecosystem docs docs /rusqlite/rusqlite "Connection open backup"

# 3. Busca direta em linguagem natural (auto-seleciona bibliotecas)
ecosystem docs search "tokio mpsc channel backpressure" --language Rust

# 4. Buscar símbolo direto no código-fonte indexado
ecosystem docs code /emilk/egui ViewportBuilder --limit 15
```

## Boas práticas de consulta

1. **Resolva antes de consultar**: execute `ecosystem docs library <nome> "<query>"` antes de `docs`, a menos que o ID `/org/projeto` já seja conhecido.
2. **Fixe a versão do projeto**: quando `Cargo.toml` ou `package.json` declarar a versão (ex.: `eframe = "0.29"`), passe `--version 0.29`.
3. **Um tópico por consulta**: perguntas focadas em um único conceito retornam trechos mais precisos do que consultas amplas.
4. **Limite de tentativas**: faça no máximo 3 consultas por dúvida.
5. **Segurança e cota**: nunca envie chaves de API, segredos ou código proprietário na query. Se receber HTTP 429, informe o limite de cota ao usuário (opcionalmente configure `CONTEXT7_API_KEY`) em vez de recorrer silenciosamente à memória do modelo.
