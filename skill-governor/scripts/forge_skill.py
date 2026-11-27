#!/usr/bin/env python3
"""
Scaffolds a new skill following Antigravity and Ponytail standards,
then runs a SkillSpector + FreeLLMAPI audit.
"""

import sys
import argparse
import subprocess
from pathlib import Path

SKILL_TEMPLATE = """---
name: {name}
description: >-
  {description}
allowed-tools:
  - run_command
  - read_file
  - write_file
  - edit_file
---

# {title} (`{name}`)

{description}

---

## 1. Roteador de módulos sob demanda

Para manter o consumo de tokens enxuto, carregue os arquivos de referência apenas quando a tarefa correspondente for acionada:

### A. Módulo principal
- **Guia de referência:** `references/guia_principal.md`
- **Script executável:**
  ```powershell
  python scripts/util.py --help
  ```

---

## 2. Padrões de execução
- **Ponytail minimalism**: a menor alteração funcional completa, sem código especulativo ou dependências supérfluas.
- **Padrão human-writer**: redação objetiva, verbo copulativo direto, eliminação de clichês e títulos em sentence case.

## 3. Integração automática (Handoffs)
- **Entrada (quem aciona esta skill)**: `<skills_ou_gatilhos_de_entrada>`
- **Saída (próxima skill automática)**:
  - Redação e revisão de texto: `human-writer`
  - Economia de cota em análises longas: `llm-router`
  - Entrega em documentos ou Drive: `office-suite` -> `gdrive`
  - Versionamento após alterações: `git-hygiene`
"""

def main():
    parser = argparse.ArgumentParser(description="Forge a new AI agent skill.")
    parser.add_argument("name", help="Kebab-case skill name (e.g. data-analyzer)")
    parser.add_argument("--description", default="Custom skill for automated tasks.", help="Short skill description")
    parser.add_argument("--base-dir", default=r"C:\Projetos\agent-toolkit", help="Directory where skill will be created")
    args = parser.parse_args()

    skill_dir = Path(args.base_dir) / args.name
    if skill_dir.exists():
        print(f"Error: Skill directory already exists at {skill_dir}", file=sys.stderr)
        sys.exit(1)

    skill_dir.mkdir(parents=True, exist_ok=True)
    refs_dir = skill_dir / "references"
    scripts_dir = skill_dir / "scripts"
    refs_dir.mkdir(exist_ok=True)
    scripts_dir.mkdir(exist_ok=True)

    # Cria exemplo de referência sob demanda
    sample_ref = refs_dir / "guia_principal.md"
    sample_ref.write_text(f"# Guia de referência — {args.name}\n\nProcedimentos operacionais detalhados carregados sob demanda.\n", encoding="utf-8")

    # Cria exemplo de script utilitário
    sample_script = scripts_dir / "util.py"
    sample_script.write_text("#!/usr/bin/env python3\nimport sys\nprint('Script utilitário pronto para execução.')\n", encoding="utf-8")

    title = args.name.replace("-", " ").title()
    skill_md = skill_dir / "SKILL.md"
    content = SKILL_TEMPLATE.format(name=args.name, title=title, description=args.description)
    skill_md.write_text(content, encoding="utf-8")

    print(f"Skill '{args.name}' scaffolded at: {skill_dir} seguindo o padrao Hub & Modular References.")

    # Run audit
    audit_script = Path(r"C:\Projetos\agent-toolkit\skill-governor\scripts\audit_with_freellmapi.py")
    if audit_script.exists():
        print("Running security audit via SkillSpector + FreeLLMAPI...")
        subprocess.run([sys.executable, str(audit_script), str(skill_dir)], check=False)

if __name__ == "__main__":
    main()
