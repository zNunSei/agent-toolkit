# Rust Anything CLI (`rust-engineer`)

A CLI portátil `rust-anything` (`v5.1.1`) fica em `C:\Projetos\tools\bin\rust-anything\rust-anything.exe` em modo CLI-only (sem servidor MCP e sem `rust-anything setup`). Ela não traduz código automaticamente: grava o comportamento do programa original, gera a ponte FFI e valida o port em Rust escrito pelo agente.

## Quando usar

Use a CLI para migrar funções quentes ou aplicações inteiras (TS/JS, Python, Go, Ruby, Java, Kotlin, PHP, C#, PowerShell, Swift e C em Linux/WSL) com prova comportamental contra o original, ou para criar novos CLIs em Rust orientados a especificação (`new`, `spec approve`, `spec check`).

## Comandos principais

```powershell
# Verificar runtimes e toolchain locais
rust-anything doctor

# Ranquear o que vale portar (sem gastar tokens de LLM)
rust-anything analyze .
rust-anything profile . -- <comando>

# Fluxo rápido para a função mais quente
rust-anything go -- <comando>

# Fluxo manual por unidade
rust-anything bridge <repo> <unit>
rust-anything record <crate>
rust-anything diff <crate>
rust-anything bench <crate>
rust-anything fuzz <crate>
rust-anything gate <crate>

# Alternância segura (TS/JS, Python e PowerShell para enable; demais via shadow)
rust-anything enable <crate>
rust-anything disable <crate>
rust-anything shadow <crate>

# Migração de aplicação inteira (CLI ou servidor)
rust-anything app record -- <comando>
rust-anything app front-door <repo>
rust-anything app wire <crate>
rust-anything app replay <repo>
rust-anything app lift <repo>

# Novo CLI em Rust orientado a especificação
rust-anything new <nome>
rust-anything spec approve
rust-anything spec check
```

## Regras de integridade do gate

- Nunca enfraqueça o veredicto sem aprovação explícita do usuário (`--accept-known-diffs`, `--accept-smaller-recording`, `--accept-dropped`, `--float-tolerance`, `--ignore-key-order`, `enable --force`, edição manual de `cases.jsonl`, remoção de testes ou hardcode de saídas).
- Peça confirmação ao usuário antes de executar `enable` (edita os arquivos de origem) e antes de `obligations waive` ou `obligations attest`.
- Nunca execute `rust-anything setup` nem registre `rust-anything mcp` no Antigravity.

## Segurança e limitações no Windows

- `record` e `diff` executam o código original; rode apenas em repositórios confiáveis ou cópias isoladas.
- `--sandbox` não existe no Windows (disponível apenas no macOS e Linux).
- Unidades em C (`record` e `diff`) exigem `fork()` e rodam apenas no Linux, macOS ou WSL.
- PowerShell exige `pwsh` 7.4+ (não funciona no Windows PowerShell 5.1) e não tem `profile` nem `shadow`.
- Extensões nativas no Windows exigem a toolchain `x86_64-pc-windows-msvc` e Visual Studio Build Tools C++.

## Instalação e manutenção

A instalação e a atualização são gerenciadas por `C:\Projetos\tools\setup-tools.ps1` com validação SHA256. Execute builds e testes Cargo via `rtk` quando aplicável.
