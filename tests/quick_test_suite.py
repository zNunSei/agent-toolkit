#!/usr/bin/env python3
"""
quick_test_suite.py - Verificação rápida da integração CI/CD do novo ecossistema.

Execute com: python quick_test_suite.py
"""

import subprocess
import sys
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SCRIPTS = {
    "decision_router.py": Path(r"C:\Agentes\agent-toolkit\llm-router\scripts\decision_router.py"),
    "self_consistency_picker.py": Path(r"C:\Agentes\agent-toolkit\llm-router\scripts\self_consistency_picker.py"),
    "adversarial_review.py": Path(r"C:\Agentes\agent-toolkit\code-minimalist\scripts\adversarial_review.py"),
    "call_freellmapi.py": Path(r"C:\Agentes\agent-toolkit\llm-router\scripts\call_freellmapi.py"),
}


def test_file_exists(name: str, path: Path) -> bool:
    exists = path.exists()
    status = "✅" if exists else "❌"
    print(f"  {status} {name}: {path}")
    return exists


def test_cli_help(name: str, path: Path) -> bool:
    try:
        result = subprocess.run([sys.executable, str(path), "--help"], capture_output=True, text=True, check=False)
        success = result.returncode == 0
        status = "✅" if success else "❌"
        print(f"    {status} {name} --help: OK")
        return success
    except Exception as e:
        print(f"    ❌ {name} --help: {e}")
        return False


def test_decision_router_classification() -> bool:
    tests = [
        ("docs/fix typo", 1, "Baixo risco"),
        ("refactor utility function", 2, "Médio risco"),
        ("drop table users and migrate secrets", 3, "Alto risco"),
    ]
    all_passed = True
    for prompt, expected_level, desc in tests:
        result = subprocess.run(
            [sys.executable, str(SCRIPTS["decision_router.py"]), prompt, "--json"],
            capture_output=True,
            text=True,
            check=True,
        )
        import json
        data = json.loads(result.stdout)
        passed = data.get("level") == expected_level
        status = "✅" if passed else "❌"
        all_passed = all_passed and passed
        print(f"    {status} '{prompt[:30]}...' → Level {data.get('level')} (expected {expected_level}) - {desc}")
    return all_passed


def main() -> int:
    print("╔══════════════════════════════════════════════════════════════╗")
    print("║  Quick Test Suite - Self-Consistency Integration               ║")
    print("╚══════════════════════════════════════════════════════════════╝\n")

    # 1. Check file existence
    print("[1] Verificando arquivos...")
    files_ok = all(test_file_exists(n, p) for n, p in SCRIPTS.items())

    # 2. Check CLI help
    print("\n[2] Testando help de CLI...")
    help_ok = all(test_cli_help(n, p) for n, p in SCRIPTS.items())

    # 3. Test decision router classification
    print("\n[3] Testando classificação de risco...")
    class_ok = test_decision_router_classification()

    print("\n" + "=" * 60)
    if files_ok and help_ok and class_ok:
        print("  ✅ Todos os testes passaram!")
        print("=" * 60)
        return 0
    else:
        print("  ⚠️  Alguns testes falharam. Verifique os logs acima.")
        print("=" * 60)
        return 1


if __name__ == "__main__":
    sys.exit(main())