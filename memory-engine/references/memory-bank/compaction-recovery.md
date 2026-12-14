# Protocolo de recuperação pós-compactação (`compaction-recovery`)

Quando uma sessão longa ultrapassa ~150k tokens ou passa por `/compact`, os detalhes intermediários da conversa são resumidos. Este protocolo evita perda de estado operacional sem depender da memória volátil do chat.

## 1. Checkpoint contínuo em transição de fase

Ao concluir uma etapa relevante (mudança de fase em planejamento, decisão arquitetural, criação de artefato ou interrupção), registre o estado corrente no banco do projeto em `C:\Agentes\bank-memory\<projeto>\details\progress.md` com:

1. Fase concluída e próxima etapa objetiva.
2. Arquivos modificados e decisões tomadas (incluindo o motivo e alternativas descartadas).
3. Contexto solto da sessão (pendências, restrições informadas pelo usuário e comandos de verificação pendentes).

Para sessões do próprio ecossistema, atualize o respectivo banco (`agent-toolkit`) antes de rodar `/compact` ou encerrar o turno.

## 2. Recuperação Fast Track após `/compact`

Logo após qualquer evento de compactação ou retomada em conversa nova:

1. Leia `.abstract.md` (L0) e `.overview.md` (L1) do projeto em `C:\Agentes\bank-memory\<projeto>\`.
2. Leia `details/progress.md` (L2) para restaurar exatamente a fase em aberto e as restrições vigentes.
3. Evite reler o repositório inteiro ou repetir buscas já consolidadas em `progress.md`; valide apenas os arquivos alvo da próxima etapa.
4. Após a retomada, atualize os índices com `ecosystem index-memory` ao fechar a tarefa.
