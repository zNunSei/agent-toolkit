#!/usr/bin/env python3
r"""
quality_ratchet.py - Non-regression quality ratchet for workspace repositories.
Inspired by google/artemis's quality_ratchet.py + .quality-baseline.json.

Tracks objective quality metrics and fails if any metric regresses above the
recorded baseline. Tightening the baseline is explicit (--update) and refuses
regressions unless --allow-regression is passed.

Tracked metrics:
  - python_syntax_errors : AST parse failures in tracked *.py files
  - empty_catches        : Silent exception swallowers (Python bare/pass except, Rust `let _ =`)
  - debt_markers         : TODO / FIXME / HACK / XXX / shortcut: / ponytail: markers
  - oversized_files      : Tracked source files exceeding 500 lines
  - rust_clippy_warnings : Cargo clippy warnings (when Cargo.toml exists and --skip-rust is not set)

Usage:
    python quality_ratchet.py --repo C:\Agentes\agent-toolkit
    python quality_ratchet.py --repo . --init
    python quality_ratchet.py --repo . --update
"""

import argparse
import ast
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASELINE_FILENAME = ".quality-baseline.json"
MAX_FILE_LINES = 500
AGENTS_MD_MAX_BYTES = 13_500
MAX_SCAN_BYTES = 512 * 1024
SOURCE_EXTS = {".py", ".rs", ".ts", ".tsx", ".js", ".jsx", ".ps1"}
SKILL_SCRIPT_REF_RE = re.compile(r"(?<![A-Za-z0-9_./\\-])(scripts/[A-Za-z0-9_.\-]+\.py)\b")
IGNORED_PARTS = {
    ".git",
    "target",
    "node_modules",
    ".venv",
    "venv",
    "dist",
    "build",
    "__pycache__",
    "vendor",
    "third_party",
    "archive",
}

DEBT_RE = re.compile(r"(?:#|//|/\*|--)[ \t]*(?:TODO|FIXME|HACK|XXX|shortcut:|ponytail:)\b", re.IGNORECASE)
PY_SILENT_EXCEPT_RE = re.compile(r"^[ \t]*except(?:[ \t]+[^:\n]+)?:\r?[ \t]*(?:#[^\n]*)?\r?\n[ \t]*pass\b", re.MULTILINE)
RUST_SILENT_LET_RE = re.compile(r"\blet[ \t]+_[ \t]*=")


def list_tracked_files(repo: Path, scopes: list[str] | None = None) -> list[Path]:
    """Return git-tracked source files (filtered on string paths before touching disk)."""
    cmd = ["git", "-C", str(repo), "ls-files"]
    if scopes:
        cmd.extend(["--", *scopes])
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if proc.returncode == 0 and proc.stdout.strip():
        files = []
        for raw in proc.stdout.splitlines():
            rel = raw.strip()
            if not rel:
                continue
            parts = rel.split("/")
            if any(part in IGNORED_PARTS for part in parts):
                continue
            name = parts[-1]
            if name == "quality_ratchet.py" or name.endswith(".min.js"):
                continue
            dot = name.rfind(".")
            if dot == -1 or name[dot:].lower() not in SOURCE_EXTS:
                continue
            files.append(repo / rel)
        return files

    roots = [repo / s for s in scopes] if scopes else [repo]
    found: list[Path] = []
    for base in roots:
        if base.is_file():
            found.append(base)
        elif base.is_dir():
            found.extend(
                p
                for p in base.rglob("*")
                if p.suffix.lower() in SOURCE_EXTS
                and p.name != "quality_ratchet.py"
                and not p.name.endswith(".min.js")
                and not any(part in IGNORED_PARTS for part in p.relative_to(repo).parts)
                and p.is_file()
            )
    return found


def count_rust_clippy_warnings(repo: Path) -> int | None:
    """Run cargo clippy if Cargo.toml exists and count compiler warnings."""
    if not (repo / "Cargo.toml").exists():
        return None
    proc = subprocess.run(
        ["cargo", "clippy", "--all-targets", "--message-format=json", "--quiet"],
        cwd=str(repo),
        capture_output=True,
        text=True,
        check=False,
    )
    warnings = 0
    for line in proc.stdout.splitlines():
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        if msg.get("reason") == "compiler-message":
            level = (msg.get("message") or {}).get("level")
            if level in ("warning", "error"):
                warnings += 1
    return warnings


def collect_metrics(
    repo: Path, skip_rust: bool = False, scopes: list[str] | None = None
) -> tuple[dict[str, int], dict[str, list[str]]]:
    """Collect reproducible quality metrics and sample offenders."""
    files = list_tracked_files(repo, scopes=scopes)
    metrics: dict[str, int] = {
        "python_syntax_errors": 0,
        "empty_catches": 0,
        "debt_markers": 0,
        "oversized_files": 0,
    }
    details: dict[str, list[str]] = {k: [] for k in metrics}

    for path in files:
        rel = path.relative_to(repo).as_posix()
        try:
            if not path.is_file() or path.stat().st_size > MAX_SCAN_BYTES:
                continue
            content = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        line_count = content.count("\n") + (1 if content else 0)
        if line_count > MAX_FILE_LINES:
            metrics["oversized_files"] += 1
            if len(details["oversized_files"]) < 10:
                details["oversized_files"].append(f"{rel} ({line_count} linhas)")

        upper = content.upper()
        if any(tok in upper for tok in ("TODO", "FIXME", "HACK", "XXX", "SHORTCUT:", "PONYTAIL:")):
            debt_hits = DEBT_RE.findall(content)
            if debt_hits:
                metrics["debt_markers"] += len(debt_hits)
                if len(details["debt_markers"]) < 10:
                    details["debt_markers"].append(f"{rel} ({len(debt_hits)})")

        ext = path.suffix.lower()
        if ext == ".py":
            try:
                ast.parse(content, filename=rel)
            except SyntaxError as exc:
                metrics["python_syntax_errors"] += 1
                details["python_syntax_errors"].append(f"{rel}:{exc.lineno}: {exc.msg}")

            if "except" in content and "pass" in content:
                silent_hits = PY_SILENT_EXCEPT_RE.findall(content)
                if silent_hits:
                    metrics["empty_catches"] += len(silent_hits)
                    if len(details["empty_catches"]) < 10:
                        details["empty_catches"].append(f"{rel} ({len(silent_hits)})")

        elif ext == ".rs" and "let _" in content:
            rust_silent = RUST_SILENT_LET_RE.findall(content)
            if rust_silent:
                metrics["empty_catches"] += len(rust_silent)
                if len(details["empty_catches"]) < 10:
                    details["empty_catches"].append(f"{rel} ({len(rust_silent)})")

    if not skip_rust:
        clippy_count = count_rust_clippy_warnings(repo)
        if clippy_count is not None:
            metrics["rust_clippy_warnings"] = clippy_count
            details["rust_clippy_warnings"] = []

    agents_md = repo / "AGENTS.md"
    oversized_agents = 0
    oversized_agents_details: list[str] = []
    if agents_md.is_file():
        try:
            size_b = len(agents_md.read_text(encoding="utf-8", errors="replace").encode("utf-8"))
            if size_b > AGENTS_MD_MAX_BYTES:
                oversized_agents = 1
                oversized_agents_details.append(f"AGENTS.md ({size_b} bytes > {AGENTS_MD_MAX_BYTES})")
        except OSError as exc:
            oversized_agents_details.append(f"AGENTS.md (read error: {exc})")
    metrics["always_on_oversized"] = oversized_agents
    details["always_on_oversized"] = oversized_agents_details

    broken_refs = 0
    broken_ref_details: list[str] = []
    for skill_md in sorted(repo.rglob("SKILL.md")):
        rel_parts = skill_md.relative_to(repo).parts
        if any(part in IGNORED_PARTS or part == "archive" for part in rel_parts):
            continue
        try:
            stext = skill_md.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for ref in SKILL_SCRIPT_REF_RE.findall(stext):
            if any(tok in ref for tok in ("<", ">", "*", "example", "foo")):
                continue
            if not (skill_md.parent / ref).is_file() and not (repo / ref).is_file():
                broken_refs += 1
                if len(broken_ref_details) < 10:
                    broken_ref_details.append(f"{skill_md.relative_to(repo).as_posix()} -> {ref}")
    metrics["skill_broken_refs"] = broken_refs
    details["skill_broken_refs"] = broken_ref_details

    return metrics, details


def save_baseline(baseline_path: Path, metrics: dict[str, int], scopes: list[str] | None = None) -> None:
    payload: dict = {
        "schema_version": 1,
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "metrics": metrics,
    }
    if scopes:
        payload["scopes"] = scopes
    baseline_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Non-regression quality ratchet (.quality-baseline.json).")
    parser.add_argument("--repo", type=Path, default=Path("."), help="Diretório raiz do repositório")
    parser.add_argument("--scope", action="append", help="Subpasta/caminho opcional (repetível; salvo na baseline)")
    parser.add_argument("--init", action="store_true", help="Criar .quality-baseline.json inicial")
    parser.add_argument("--update", action="store_true", help="Apertar baseline com métricas atuais")
    parser.add_argument("--allow-regression", action="store_true", help="Permitir regressão ao rodar --update")
    parser.add_argument("--skip-rust", action="store_true", help="Pular cargo clippy mesmo se Cargo.toml existir")
    parser.add_argument("--json", action="store_true", help="Saída estruturada em JSON")
    args = parser.parse_args()

    repo = args.repo.resolve()
    if not repo.is_dir():
        print(f"Erro: repositório não encontrado em {repo}", file=sys.stderr)
        return 1

    baseline_path = repo / BASELINE_FILENAME
    saved_doc = json.loads(baseline_path.read_text(encoding="utf-8")) if baseline_path.exists() else {}
    effective_scopes = args.scope if args.scope is not None else saved_doc.get("scopes")
    current, details = collect_metrics(repo, skip_rust=args.skip_rust, scopes=effective_scopes)

    if args.init:
        save_baseline(baseline_path, current, scopes=effective_scopes)
        if args.json:
            print(json.dumps({"status": "initialized", "baseline": str(baseline_path), "metrics": current}, indent=2))
        else:
            print(f"[OK] Baseline inicial gravada em {baseline_path}")
            for k, v in current.items():
                print(f"  - {k}: {v}")
        return 0

    if not baseline_path.exists():
        if args.json:
            print(json.dumps({"status": "missing_baseline", "metrics": current}, indent=2))
        else:
            print(f"[AVISO] {baseline_path} não existe. Métricas atuais:")
            for k, v in current.items():
                print(f"  - {k}: {v}")
            print("Execute com --init para registrar a baseline inicial.")
        return 2

    saved = saved_doc.get("metrics", {})
    regressions: list[tuple[str, int, int]] = []
    improvements: list[tuple[str, int, int]] = []

    for metric, cur_val in current.items():
        base_val = saved.get(metric, cur_val)
        if cur_val > base_val:
            regressions.append((metric, base_val, cur_val))
        elif cur_val < base_val:
            improvements.append((metric, base_val, cur_val))

    if args.update:
        if regressions and not args.allow_regression:
            print("[BLOQUEADO] Regressão detectada. Corrija ou use --allow-regression explicitamente:", file=sys.stderr)
            for m, b, c in regressions:
                print(f"  - {m}: {b} -> {c} (+{c - b})", file=sys.stderr)
            return 1
        save_baseline(baseline_path, current, scopes=effective_scopes)
        if args.json:
            print(json.dumps({"status": "updated", "metrics": current}, indent=2))
        else:
            print(f"[OK] Baseline atualizada em {baseline_path}.")
        return 0

    status = "failed" if regressions else "passed"
    if args.json:
        print(
            json.dumps(
                {
                    "status": status,
                    "repo": str(repo),
                    "baseline": saved,
                    "current": current,
                    "regressions": [{"metric": m, "baseline": b, "current": c} for m, b, c in regressions],
                    "improvements": [{"metric": m, "baseline": b, "current": c} for m, b, c in improvements],
                    "details": {m: details.get(m, []) for m, _, _ in regressions},
                },
                indent=2,
            )
        )
    else:
        print(f"Quality Ratchet — {repo.name}")
        for metric, cur_val in current.items():
            base_val = saved.get(metric, cur_val)
            delta = cur_val - base_val
            marker = "FAIL" if delta > 0 else ("MELHOROU" if delta < 0 else "OK")
            print(f"  [{marker}] {metric}: {cur_val} (baseline: {base_val})")
            if delta > 0 and details.get(metric):
                for sample in details[metric][:5]:
                    print(f"       -> {sample}")
        if improvements and not regressions:
            print("Dica: houve melhoria. Execute 'ecosystem ratchet --update' para apertar a catraca.")

    return 1 if regressions else 0


if __name__ == "__main__":
    sys.exit(main())
