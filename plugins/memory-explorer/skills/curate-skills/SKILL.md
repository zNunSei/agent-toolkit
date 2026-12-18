---
name: curate-skills
description: Curadoria de skills sob demanda (custo zero via FreeLLMAPI): analisa trajetórias em bank-memory/trajectories/ e gera propostas no inbox/ para aprovação.
---

# Curadoria de skills (`/curate-skills`)

Loop fechado de aprendizado procedural sob demanda executado via `FreeLLMAPI` local.

## Como executar

1. Rode o curador sobre as trajetórias novas em `C:\Agentes\bank-memory\trajectories\`:
   ```powershell
   python C:\Agentes\agent-toolkit\memory-engine\scripts\curate_skills.py
   ```
   - Para reanalisar todas as trajetórias: adicione `--force`.
   - Para pré-visualizar sem gravar arquivos: adicione `--dry-run`.
   - Se o `FreeLLMAPI` (`:3001`) estiver offline: use `--no-llm`.

2. Leia o relatório gerado em `C:\Agentes\bank-memory\inbox\skill-curation-*.md` e apresente ao usuário:
   - Propostas de novas skills (`draft-skill-*.md` no `inbox/`).
   - Sugestões de ajuste em skills existentes.
   - Notas sobre skills ou trajetórias obsoletas.

3. Nunca mova ou edite skills em `C:\Agentes\agent-toolkit\` sem aprovação explícita do usuário. Quando aprovado, siga o onboarding padrão (`skill-security` + `setup.ps1` + `ecosystem index-memory`).
