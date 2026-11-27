# Pre-Commit Security Checklist & Forbidden Patterns

Files and patterns that must never be committed to source control.

## Strictly Prohibited Files

- **Environment & Secrets**: `.env`, `.env.*`, `*secret*`, `*.pem`, `*.key`, `*.pfx`, `id_rsa`, `id_ed25519`.
- **Cloud & Service Accounts**: `*service-account*.json`, `gcp-key.json`, `aws-credentials`.
- **Session & Tokens**: `.session_email`, `auth_token.json`, `.npmrc` with auth tokens.
- **Build Artifacts & Heavy Binaries**: `*.exe`, `*.dll`, `*.so`, `node_modules/`, `target/`, `dist/`.

## Pre-Commit Verification

The automated pre-commit hook runs `pre_commit_gate.py` to inspect staged files and reject commits violating these rules or containing AI slop.
