#!/usr/bin/env python3
"""
EcoSystem Audit Script
Verifica o estado completo do ecossistema de agentes, integridade do catalogo,
linter Markdown de skills e deteccao de duplicidade por shingles.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import lazy_skill_loader  # noqa: E402

_FENCE_OPEN_RE = re.compile(r"^([ \t]*)(`{3,}|~{3,})(.*)$")


def check_file(path, min_size_kb=0):
    """Verifica se arquivo existe e tem tamanho minimo."""
    if not os.path.exists(path):
        return False, "MISSING"
    size = os.path.getsize(path)
    return True, f"OK ({size/1024:.1f} KB)" if size > min_size_kb else "MISSING"


def check_dir(path):
    """Verifica se diretorio existe."""
    return os.path.isdir(path)


def _shingles(text: str, k: int = 8) -> set[str]:
    clean = re.sub(r"[^a-z0-9à-ÿ ]", " ", (text or "").lower())
    words = clean.split()
    if len(words) < k:
        return {" ".join(words)} if words else set()
    return {" ".join(words[i : i + k]) for i in range(len(words) - k + 1)}


def jaccard_similarity(a: set[str], b: set[str]) -> float:
    return (len(a & b) / len(a | b)) if (a and b) else 0.0


def lint_skill_markdown(skill_md: Path, require_handoffs: bool = False) -> tuple[list[str], list[str]]:
    """Valida frontmatter YAML, secao de handoffs e fechamento de blocos de codigo."""
    errs: list[str] = []
    warns: list[str] = []
    try:
        text = skill_md.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [f"{skill_md}: erro de leitura UTF-8 ({exc})"], warns

    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        errs.append(f"{skill_md.name}: frontmatter YAML ausente (abertura ---)")
        return errs, warns

    close_idx = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if close_idx is None:
        errs.append(f"{skill_md.name}: fechamento de frontmatter --- ausente")
        return errs, warns

    doc = lazy_skill_loader.parse_skill_document(skill_md.parent)
    if not doc["name"].strip():
        errs.append(f"{skill_md.name}: campo 'name' vazio no frontmatter")
    if not doc["description"].strip():
        errs.append(f"{skill_md.name}: campo 'description' vazio no frontmatter")

    if require_handoffs and "Integração automática (Handoffs)" not in text:
        errs.append(f"{skill_md.name}: secao 'Integração automática (Handoffs)' ausente")

    fence_char, fence_len, fence_line = "", 0, 0
    for idx, line in enumerate(lines[close_idx + 1 :], start=close_idx + 2):
        stripped = line.rstrip()
        if fence_char:
            close_pat = re.compile(rf"^[ \t]*{re.escape(fence_char)}{{{fence_len},}}[ \t]*$")
            if close_pat.match(stripped):
                fence_char, fence_len, fence_line = "", 0, 0
            else:
                m = _FENCE_OPEN_RE.match(stripped)
                if m and m.group(2)[0] == fence_char and len(m.group(2)) >= fence_len and m.group(3).strip():
                    warns.append(f"{skill_md.name}:{idx}: fence com info-string dentro de bloco aberto na linha {fence_line}")
        else:
            m = _FENCE_OPEN_RE.match(stripped)
            if m:
                fence_char, fence_len, fence_line = m.group(2)[0], len(m.group(2)), idx

    if fence_char:
        errs.append(f"{skill_md.name}:{fence_line}: bloco de codigo aberto nao fechado")
    return errs, warns


def find_skill_overlaps(
    corpus: dict[str, set[str]],
    warn_pct: float = 25.0,
    fail_pct: float = 45.0,
    candidate: tuple[str, set[str]] | None = None,
) -> list[dict[str, object]]:
    """Compara shingles entre skills do catalogo (ou uma candidata contra o catalogo)."""
    findings: list[dict[str, object]] = []
    if candidate is not None:
        cand_name, cand_sh = candidate
        best_name, best_pct = "", 0.0
        for name, sh in corpus.items():
            if name == cand_name:
                continue
            pct = jaccard_similarity(cand_sh, sh) * 100.0
            if pct > best_pct:
                best_name, best_pct = name, pct
        if best_pct >= warn_pct:
            findings.append({
                "skill": cand_name,
                "closest": best_name,
                "pct": round(best_pct, 1),
                "level": "FAIL" if best_pct >= fail_pct else "WARN",
            })
        return findings

    names = sorted(corpus.keys())
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            pct = jaccard_similarity(corpus[a], corpus[b]) * 100.0
            if pct >= warn_pct:
                findings.append({
                    "skill": a,
                    "closest": b,
                    "pct": round(pct, 1),
                    "level": "FAIL" if pct >= fail_pct else "WARN",
                })
    findings.sort(key=lambda x: -float(x["pct"]))
    return findings


def audit_catalog_quality(toolkit_dir: Path, check_dupes_target: Path | None = None) -> tuple[bool, list[str]]:
    """Executa consistencia de indices, lint Markdown e deteccao de duplicidade."""
    lines_out: list[str] = []
    ok = True
    idx = lazy_skill_loader.load_json(toolkit_dir / "skill-index.json")
    triggers = lazy_skill_loader.load_json(toolkit_dir / "skill-triggers.json")

    items = lazy_skill_loader.iter_catalog_skills(idx, toolkit_dir=toolkit_dir)
    known_skills = {it["skill"] for it in items}

    missing_on_disk = [it["skill"] for it in items if it["path"] is None]
    if missing_on_disk:
        ok = False
        lines_out.append(f"  [MISSING] Skills em skill-index.json sem SKILL.md: {', '.join(missing_on_disk)}")
    else:
        lines_out.append(f"  [OK] Todas as {len(items)} skills de skill-index.json existem em disco")

    orphan_triggers = sorted({
        sk for sk_list in triggers.values() for sk in sk_list if sk not in known_skills
    })
    if orphan_triggers:
        ok = False
        lines_out.append(f"  [ERROR] Triggers apontando para skills inexistentes: {', '.join(orphan_triggers)}")
    else:
        lines_out.append(f"  [OK] {len(triggers)} gatilhos em skill-triggers.json consistentes com o catalogo")

    lint_errors: list[str] = []
    lint_warns: list[str] = []
    corpus: dict[str, set[str]] = {}
    for it in items:
        if it["path"] is None:
            continue
        skill_md = it["path"] / "SKILL.md"
        errs, warns = lint_skill_markdown(skill_md, require_handoffs=(it["scope"] == "core"))
        lint_errors.extend(errs)
        lint_warns.extend(warns)
        doc = lazy_skill_loader.parse_skill_document(it["path"])
        corpus[it["skill"]] = _shingles(doc["body"])

    if lint_errors:
        ok = False
        for e in lint_errors[:10]:
            lines_out.append(f"  [ERROR] {e}")
    else:
        lines_out.append(f"  [OK] Linter Markdown/YAML aprovado em {len(corpus)} skills")
    for w in lint_warns[:5]:
        lines_out.append(f"  [WARN] {w}")

    candidate = None
    if check_dupes_target is not None:
        target_dir = check_dupes_target if check_dupes_target.is_dir() else check_dupes_target.parent
        cand_doc = lazy_skill_loader.parse_skill_document(target_dir)
        candidate = (target_dir.name, _shingles(cand_doc["body"]))

    overlaps = find_skill_overlaps(corpus, candidate=candidate)
    fails = [o for o in overlaps if o["level"] == "FAIL"]
    warns = [o for o in overlaps if o["level"] == "WARN"]
    if fails:
        ok = False
        for f_item in fails:
            lines_out.append(f"  [FAIL] Duplicidade alta ({f_item['pct']}%): {f_item['skill']} <-> {f_item['closest']}")
    elif warns:
        for w_item in warns[:5]:
            lines_out.append(f"  [WARN] Sobreposicao moderada ({w_item['pct']}%): {w_item['skill']} <-> {w_item['closest']}")
    else:
        lines_out.append("  [OK] Zero duplicidade por 8-shingles no catalogo")
    return ok, lines_out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true", help="Check rapido")
    parser.add_argument("--full", action="store_true", help="Check completo")
    parser.add_argument("--check-dupes", type=Path, default=None, help="Checa duplicidade de uma skill candidata contra o catalogo")
    args = parser.parse_args()

    toolkit_dir = Path("C:/Agentes/agent-toolkit")
    tools_dir = Path("C:/Agentes/tools")
    bank_memory_dir = Path("C:/Agentes/bank-memory")
    gems_dir = Path.home() / ".gemini" / "config"

    if args.check_dupes is not None:
        ok, report_lines = audit_catalog_quality(toolkit_dir, check_dupes_target=args.check_dupes)
        print("\n".join(report_lines))
        return 0 if ok else 1

    all_passed = True
    print("=" * 60)
    print("ECOSYSTEM AUDIT CHECK")
    print("=" * 60)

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
        print(f"  {'[OK]' if exists else '[MISSING]'} {name}")
        if not exists:
            all_passed = False

    # Verificar sincronia e tamanho do AGENTS.md entre repos
    try:
        root_ag = Path("C:/Agentes/AGENTS.md").read_bytes()
        tk_ag = (toolkit_dir / "AGENTS.md").read_bytes()
        proj_ag = Path("C:/Projetos/AGENTS.md").read_bytes()
        if root_ag == tk_ag == proj_ag:
            print(f"  [OK] AGENTS.md sincronizado (3 copias identicas, {len(root_ag)} B)")
        else:
            print("  [WARN] AGENTS.md dessincronizado entre root, agent-toolkit e Projetos (rode setup.ps1)")
            all_passed = False
        if len(root_ag) > 4608:
            print(f"  [WARN] AGENTS.md acima do alvo enxuto ({len(root_ag)} B > 4.5 KB)")
    except OSError as exc:
        print(f"  [WARN] Nao foi possivel comparar AGENTS.md: {exc}")

    print("\n[2] Skills:")
    try:
        with open(gems_dir / "skills.json", encoding="utf-8") as f:
            core_count = len(json.load(f).get("entries", []))
        with open(toolkit_dir / "skill-index.json", encoding="utf-8") as f:
            idx = json.load(f)
        count = len(idx.get("core", [])) + sum(len(v) for v in idx.get("plugins", {}).values())
        print(f"  {'[OK]' if (count >= 30 and core_count >= 10) else '[PARTIAL]'} Core em skills.json: {core_count}/10 | Catalogo em skill-index.json: {count}/30")
        if count < 30 or core_count < 10:
            all_passed = False
    except Exception as e:
        print(f"  [ERROR] Erro lendo skills.json/skill-index.json: {e}")
        all_passed = False

    print("\n[3] Plugins:")
    try:
        with open(gems_dir / "plugins.json", encoding="utf-8") as f:
            plugins = json.load(f)
        discovered = 0
        unsafe_defaults = []
        for entry in plugins.get("entries", []):
            p = Path(entry.get("path", ""))
            manifests = []
            if (p / "plugin.json").exists():
                manifests.append(p / "plugin.json")
            elif p.is_dir():
                manifests.extend(d / "plugin.json" for d in p.iterdir() if d.is_dir() and (d / "plugin.json").exists())
            discovered += len(manifests)
            for mf in manifests:
                pname = mf.parent.name
                if pname == "cua-desktop" or pname.startswith(("dev-", "media-")):
                    mdata = json.loads(mf.read_text(encoding="utf-8"))
                    if not mdata.get("disabled", False):
                        unsafe_defaults.append(pname)
        print(f"  {'[OK]' if discovered >= 7 else '[PARTIAL]'} Total: {discovered} plugins descobertos (base >= 7)")
        if unsafe_defaults:
            print(f"  [FAIL] Plugins pesados sem disabled=true: {', '.join(sorted(unsafe_defaults))}")
            all_passed = False
        else:
            print("  [OK] Defaults seguros em plugins pesados (dev-*, media-*, cua-desktop)")
    except Exception as e:
        print(f"  [ERROR] Erro lendo plugins.json: {e}")
        all_passed = False

    print("\n[4] SOPS Config:")
    try:
        sops = (toolkit_dir / ".sops.yaml").read_text(encoding="utf-8")
        if "age1p5cz0tcq352gjya8xvyts57ejqrxy02gyd8stku82y6km2f4wsrqnxh9km" in sops:
            print("  [OK] Public key configurada")
        else:
            print("  [MISSING] Public key nao encontrada")
            all_passed = False
    except Exception as e:
        print(f"  [ERROR] Erro lendo .sops.yaml: {e}")
        all_passed = False

    print("\n[5] FreeLLMAPI:")
    try:
        result = subprocess.run(
            ["python", str(toolkit_dir / "llm-router" / "scripts" / "call_freellmapi.py"), "--status"],
            capture_output=True, text=True, timeout=10,
        )
        print("  [OK] Servidor RUNNING na porta 3001" if "RUNNING" in result.stdout else "  [WARN] Servidor nao esta rodando")
    except Exception as e:
        print(f"  [WARN] Nao foi possivel verificar FreeLLMAPI: {e}")

    print("\n[6] Memory Engine:")
    if bank_memory_dir.exists():
        isj = getattr(os.path, "isjunction", lambda _: False)
        ignored = {".git", ".obsidian", "_template", "_skills-toolkit", "_plugins-instalados"}
        banks = [
            d for d in bank_memory_dir.iterdir()
            if d.is_dir() and d.name not in ignored and not d.is_symlink() and not isj(d)
        ]
        print(f"  [OK] {len(banks)} escopos reais de memoria encontrados (junctions isoladas)")
    else:
        print("  [MISSING] diretorio bank-memory nao encontrado")
        all_passed = False

    print("\n[7] Limpeza (athletics-hub):")
    isj = getattr(os.path, "isjunction", lambda _: False)
    athletes_found = False
    for cur_root, dirs, _ in os.walk(bank_memory_dir, followlinks=False):
        cur_p = Path(cur_root)
        dirs[:] = [d for d in dirs if d not in {".git", ".obsidian", "_skills-toolkit", "_plugins-instalados"} and not (cur_p / d).is_symlink() and not isj(cur_p / d)]
        if any("athletic" in d.lower() for d in dirs):
            athletes_found = True
            break
    print("  [OK] Zero athletics-hub" if not athletes_found else "  [MISSING] Encontrado athletics-hub")
    if athletes_found:
        all_passed = False

    print("\n[8] Ferramentas instaladas:")
    winget_dir = Path(os.path.expandvars(r"%LOCALAPPDATA%")) / "Microsoft" / "WinGet" / "Packages"
    fallbacks = {
        "sops": winget_dir / "SecretsOPerationS.SOPS_Microsoft.Winget.Source_8wekyb3d8bbwe" / "sops.exe",
        "age": winget_dir / "FiloSottile.age_Microsoft.Winget.Source_8wekyb3d8bbwe" / "age" / "age.exe",
        "mise": winget_dir / "jdx.mise_Microsoft.Winget.Source_8wekyb3d8bbwe" / "mise" / "bin" / "mise.exe",
    }
    for t in ("sops", "age", "mise"):
        if shutil.which(t) or (fallbacks[t].exists()):
            print(f"  [OK] {t}")
        else:
            print(f"  [MISSING] {t}")
            all_passed = False

    print("\n[9] Catalogo, Linter Markdown & Originalidade:")
    cat_ok, cat_lines = audit_catalog_quality(toolkit_dir)
    for line in cat_lines:
        print(line)
    if not cat_ok:
        all_passed = False

    print("\n" + "=" * 60)
    print("[SUCCESS] TODOS OS CHECKS PASSARAM" if all_passed else "[WARN] ALGUNS CHECKS FALHARAM")
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
