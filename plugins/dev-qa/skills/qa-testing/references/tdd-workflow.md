# Fluxo TDD (Red-Green-Refactor)

Guia enxuto para desenvolvimento guiado por testes (baseado em `mattpocock/skills@tdd` e `obra/superpowers@test-driven-development`).

## Ciclo

1. **Red (teste que falha)**
   - Escreva um teste curto para o próximo comportamento observável.
   - Execute e confirme que ele falha **pelo motivo esperado** (não por erro de import ou sintaxe).

2. **Green (menor código que passa)**
   - Implemente apenas o necessário para fazer o teste passar.
   - Evite abstrações especulativas, opções futuras ou código morto.

3. **Refactor (limpeza com rede de segurança)**
   - Com todos os testes verdes, remova duplicações óbvias e simplifique nomes mantendo o comportamento intacto.
   - Reexecute os testes após refatorar.

## Boas práticas

- **Um comportamento por teste:** nomes descritivos (`test_rejeita_token_expirado` em vez de `test_auth_1`).
- **Fronteiras públicas:** teste contratos públicos e efeitos reais; evite amarrar testes a helpers privados ou detalhes internos de implementação.
- **Bug fixes:** sempre reproduza o bug em um teste (Red) antes de aplicar a correção (Green).
- **Fakes vs mocks:** prefira funções puras, bancos em memória/temporários ou fakes simples a cadeias profundas de mocks.
