import json
import os
import sys
from pathlib import Path

def detect_stack(project_dir: str = "."):
    p = Path(project_dir).resolve()
    findings = {
        "stack": [],
        "frameworks": [],
        "linters": [],
        "testing": [],
        "databases": [],
        "ci_cd": []
    }
    
    # Manifest detection
    manifests = {
        "package.json": ("Node.js / TypeScript", "frontend/backend"),
        "pyproject.toml": ("Python", "backend"),
        "requirements.txt": ("Python", "backend"),
        "Cargo.toml": ("Rust", "systems"),
        "go.mod": ("Go", "backend"),
        "pom.xml": ("Java", "backend"),
        "composer.json": ("PHP", "backend")
    }
    
    for filename, (lang, cat) in manifests.items():
        if (p / filename).exists():
            findings["stack"].append(f"{lang} ({filename})")
            
    # Linter checks
    linters = [".eslintrc", ".eslintrc.json", "biome.json", "ruff.toml", ".flake8", ".golangci.yml", ".prettierrc"]
    for linter in linters:
        if (p / linter).exists() or list(p.glob(f"{linter}*")):
            findings["linters"].append(linter)
            
    # Testing
    testers = ["jest.config.js", "jest.config.ts", "vitest.config.ts", "pytest.ini", "playwright.config.ts"]
    for tester in testers:
        if (p / tester).exists():
            findings["testing"].append(tester)
            
    # DB / ORM
    if (p / "prisma").exists():
        findings["databases"].append("Prisma")
    if (p / "drizzle").exists():
        findings["databases"].append("Drizzle")
    if (p / "alembic.ini").exists():
        findings["databases"].append("Alembic")
        
    return findings

if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "."
    res = detect_stack(target)
    print(json.dumps(res, indent=2))
