# Padrões de testes em Python (`pytest`)

Guia direto para testar scripts, CLIs e serviços Python (baseado em `wshobson/agents@python-testing-patterns`).

## 1. Estrutura e nomenclatura

- Espelhe o layout do código em `tests/test_<modulo>.py`.
- Siga o padrão AAA (*Arrange, Act, Assert*) com uma única razão lógica para falhar por teste.
- Use `@pytest.mark.parametrize` para cobrir entradas de borda sem duplicar funções.

## 2. Fixtures e isolamento

- Use `tmp_path` para arquivos temporários (nunca grave no diretório real do projeto durante testes).
- Use `monkeypatch` para variáveis de ambiente, `cwd` ou stubs simples de I/O externo.
- Mantenha fixtures com escopo `function` por padrão; use `module`/`session` apenas para recursos imutáveis e caros.

## 3. Testando CLIs e erros

- Valide explicitamente caminhos de falha com `with pytest.raises(ValueError, match="..."):`.
- Para CLIs que chamam `subprocess`, teste o parsing e a lógica pura separadamente da invocação real do processo; use `capsys` ou `subprocess.run` com timeout curto em testes de fumaça.
- Evite testes que dependam de rede externa ou APIs pagas — isole chamadas HTTP com fakes/stubs explícitos.

## 4. Execução rápida no Windows

```powershell
# Rodar arquivo ou teste específico sem poluir o contexto
pytest -q tests/test_modulo.py -k "nome_do_teste"
```
