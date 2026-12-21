# Debugging Sistemático

Procedimento estruturado para isolar causa raiz antes de propor qualquer correção (baseado em `obra/superpowers@systematic-debugging`).

## As 4 fases

1. **Reproduzir e coletar evidência**
   - Leia a mensagem de erro completa e o stack trace sem pular linhas.
   - Reproduza de forma determinística com o menor comando/caso possível.
   - Verifique mudanças recentes (`git diff`, `git log -n 5 --stat`).

2. **Isolar o limite onde a invariante quebra**
   - Em fluxos com várias camadas (UI → API → DB → Worker), inspecione entrada e saída na fronteira de cada camada para descobrir *onde* o dado divergiu.
   - Reduza o caso: remova mocks, caches ou dados irrelevantes até sobrar apenas o gatilho mínimo.

3. **Formular e testar uma hipótese por vez**
   - Escreva em uma frase: "Falha porque X; se eu verificar Y, devo observar Z."
   - Faça uma única alteração mínima ou leitura direcionada para confirmar ou refutar.
   - Se uma hipótese falhar, descarte a alteração experimental antes de testar a próxima.

4. **Corrigir na causa raiz e travar regressão**
   - Aplique a menor correção definitiva no ponto onde a invariante deveria valer (evite remendos defensivos que escondem o erro).
   - Adicione ou rode um teste mínimo que falharia sem a correção e confirme que a suíte relevante passa.

## Regra dos 3 erros seguidos
Se três tentativas de correção consecutivas falharem, **pare**: o diagnóstico inicial ou a premissa arquitetural está errada. Reavalie do zero antes de editar novamente.
