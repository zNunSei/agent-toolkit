#!/usr/bin/env python3
"""
EcoSystem Audit Script
Verifica o estado completo do ecossistema de agentes
"""

import json
import os
import sys
from pathlib import Path

def check_file(path, min_size_kb=0):
    """Verifica se arquivo existe e tem tamanho minimo"""
    if not os.path.exists(path):
        return False, "MISSING"
    size = os.path.getsize(path)
    return True, f"OK ({size/1024:.1f} KB)" if size > min_size_kb else "MISSING"

def check_dir(path):
    """Verifica se diretorio existe"""
    return os.path.isdir(path)

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--quick', action='store_true', help='Check rapido')
    parser.add_argument('--full', action='store_true', help='Check completo')
    args = parser.parse_args()
    
    toolkit_dir = Path("C:/Agentes/agent-toolkit")
    tools_dir = Path("C:/Agentes/tools")
    bank_memory_dir = Path("C:/Agentes/bank-memory")
    gems_dir = Path.home() / ".gemini" / "config"
    
    all_passed = True
    
    print("=" * 60)
    print("ECOSYSTEM AUDIT CHECK")
    print("=" * 60)
    
    # 1. Arquivos criticos
    print("\n[1] Arquivos Criticos:")
    checks = [
        ("AGENTS.md (root)", Path("C:/Agentes/AGENTS.md")),
        ("AGENTS.md (agent-toolkit)", toolkit_dir / "AGENTS.md"),
        ("AGENTS.md (Projetos)", Path("C:/Projetos/AGENTS.md")),
        ("skills.json", gems_dir / "skills.json"),
        ("plugins.json", gems_dir / "plugins.json"),
        ("hooks.json", gems_dir / "hooks.json"),
        ("skill-index.json", toolkit_dir / "skill-index.json"),
        ("skill-triggers.json", toolkit_dir / "skill-triggers.json"),
        ("token_logger.py", toolkit_dir / "scripts" / "token_logger.py"),
        ("lazy_skill_loader.py", toolkit_dir / "scripts" / "lazy_skill_loader.py"),
        ("mise.toml", toolkit_dir / "mise.toml"),
        (".sops.yaml (agent-toolkit)", toolkit_dir / ".sops.yaml"),
        (".sops.yaml (tools)", tools_dir / ".sops.yaml"),
        (".sops.yaml (bank-memory)", bank_memory_dir / ".sops.yaml"),
    ]
    
    for name, path in checks:
        exists = os.path.exists(path)
        status = "[OK]" if exists else "[MISSING]"
        print(f"  {status} {name}")
        if not exists:
            all_passed = False
    
    # 2. Skills count (skills.json = 10 core; skill-index.json = 30 total)
    print("\n[2] Skills:")
    try:
        with open(gems_dir / "skills.json") as f:
            sj = json.load(f)
        core_count = len(sj.get('entries', []))
        with open(toolkit_dir / "skill-index.json") as f:
            idx = json.load(f)
        count = len(idx.get('core', [])) + sum(len(v) for v in idx.get('plugins', {}).values())
        status = "[OK]" if (count >= 30 and core_count >= 10) else "[PARTIAL]"
        print(f"  {status} Core em skills.json: {core_count}/10 | Catalogo em skill-index.json: {count}/30")
        if count < 30 or core_count < 10:
            all_passed = False
    except Exception as e:
        print(f"  [ERROR] Erro lendo skills.json/skill-index.json: {e}")
        all_passed = False
    
    # 3. Plugins count
    print("\n[3] Plugins:")
    try:
        with open(gems_dir / "plugins.json") as f:
            plugins = json.load(f)
        discovered = 0
        for entry in plugins.get('entries', []):
            p = Path(entry.get('path', ''))
            if (p / 'plugin.json').exists():
                discovered += 1
            elif p.is_dir():
                discovered += sum(1 for d in p.iterdir() if d.is_dir() and (d / 'plugin.json').exists())
        expected = 7
        status = "[OK]" if discovered >= expected else "[PARTIAL]"
        print(f"  {status} Total: {discovered} plugins descobertos (base >= {expected})")
    except Exception as e:
        print(f"  [ERROR] Erro lendo plugins.json: {e}")
        all_passed = False
    
    # 4. SOPS config
    print("\n[4] SOPS Config:")
    try:
        with open(toolkit_dir / ".sops.yaml") as f:
            sops = f.read()
        if "age1p5cz0tcq352gjya8xvyts57ejqrxy02gyd8stku82y6km2f4wsrqnxh9km" in sops:
            print("  [OK] Public key configurada")
        else:
            print("  [MISSING] Public key nao encontrada")
            all_passed = False
    except Exception as e:
        print(f"  [ERROR] Erro lendo .sops.yaml: {e}")
        all_passed = False
    
    # 5. FreeLLMAPI status
    print("\n[5] FreeLLMAPI:")
    import subprocess
    try:
        result = subprocess.run(
            ["python", str(toolkit_dir / "llm-router" / "scripts" / "call_freellmapi.py"), "--status"],
            capture_output=True, text=True, timeout=10
        )
        if "RUNNING" in result.stdout:
            print("  [OK] Servidor RUNNING na porta 3001")
        else:
            print("  [WARN] Servidor nao esta rodando")
    except Exception as e:
        print(f"  [WARN] Nao foi possivel verificar FreeLLMAPI: {e}")
    
    # 6. Memory banks
    print("\n[6] Memory Engine:")
    if bank_memory_dir.exists():
        banks = [d for d in bank_memory_dir.iterdir() if d.is_dir()]
        print(f"  [OK] {len(banks)} bancos de memoria encontrados")
    else:
        print("  [MISSING] diretorio bank-memory nao encontrado")
        all_passed = False
    
    # 7. Athletics-hub limpeza
    print("\n[7] Limpeza (athletics-hub):")
    athletes_found = False
    for root, dirs, files in os.walk(bank_memory_dir):
        for d in dirs:
            if 'athletic' in d.lower():
                athletes_found = True
                break
    print("  [OK] Zero athletics-hub" if not athletes_found else "  [MISSING] Encontrado athletics-hub")
    if athletes_found:
        all_passed = False
    
    # 8. SOPS/age/mise installed (com fallback para PATH do WinGet, pois sessao atual pode ter PATH antigo)
    print("\n[8] Ferramentas instaladas:")
    import shutil
    winget_dir = Path(os.path.expandvars(r"%LOCALAPPDATA%")) / "Microsoft" / "WinGet" / "Packages"
    fallbacks = {
        'sops': winget_dir / "SecretsOPerationS.SOPS_Microsoft.Winget.Source_8wekyb3d8bbwe" / "sops.exe",
        'age': winget_dir / "FiloSottile.age_Microsoft.Winget.Source_8wekyb3d8bbwe" / "age" / "age.exe",
        'mise': winget_dir / "jdx.mise_Microsoft.Winget.Source_8wekyb3d8bbwe" / "mise" / "bin" / "mise.exe",
    }
    for t in ['sops', 'age', 'mise']:
        found = shutil.which(t) or (str(fallbacks[t]) if fallbacks[t].exists() else None)
        if found:
            print(f"  [OK] {t}")
        else:
            print(f"  [MISSING] {t}")
            all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("[SUCCESS] TODOS OS CHECKS PASSARAM")
        return 0
    else:
        print("[WARN] ALGUNS CHECKS FALHARAM")
        return 1

if __name__ == "__main__":
    sys.exit(main())