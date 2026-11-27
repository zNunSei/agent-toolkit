# Critérios de Avaliação e Reputação de Skills

Diretrizes para seleção e triagem de pacotes abertos no catálogo comunitário.

## Critérios de Seleção

1. **Volume de Instalações**:
   - Mais de 1.000 instalações: pacote considerado maduro e estável.
   - Entre 100 e 1.000: verificar histórico de commits e documentação.
   - Menos de 100 instalações: adotar com ressalva e inspeção manual aprofundada.

2. **Reputação da Organização Mantenedora**:
   - Organizações oficiais priorizadas: `vercel-labs`, `anthropics`, `google-labs-code`, `expo`, `supabase`.
   - Autores individuais: verificar perfil público e repositório oficial no GitHub.

3. **Arquitetura e Segurança**:
   - Não instalar skills que requeiram execução com privilégios de administrador sem justificativa expressa.
   - Toda instalação passa obrigatoriamente pela auditoria do `skill-governor` antes de ser incorporada ao `agent-toolkit`.
