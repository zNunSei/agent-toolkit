# Checklist de segurança pré-commit e padrões proibidos

Arquivos e padrões que nunca devem ser enviados ao controle de versão.

## Arquivos estritamente proibidos

- Ambiente e segredos: `.env`, `.env.*`, `*secret*`, `*.pem`, `*.key`, `*.pfx`, `id_rsa`, `id_ed25519`.
- Contas de nuvem e serviço: `*service-account*.json`, `gcp-key.json`, `aws-credentials`.
- Sessão e tokens: `.session_email`, `auth_token.json`, `.npmrc` com tokens de autenticação.
- Artefatos de build e binários pesados: `*.exe`, `*.dll`, `*.so`, `node_modules/`, `target/`, `dist/`.

Never place live secrets or `service_role` keys behind client-exposed prefixes (`NEXT_PUBLIC_`, `VITE_`, `PUBLIC_`, `EXPO_PUBLIC_`); removing a leaked key from source is insufficient and requires provider-side rotation.

## Verificação pré-commit

The automated pre-commit hook runs `pre_commit_gate.py` to inspect staged files and reject commits violating these rules or containing AI slop.
