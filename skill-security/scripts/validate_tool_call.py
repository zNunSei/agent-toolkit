#!/usr/bin/env python3
r"""
validate_tool_call.py - Native Antigravity PreToolUse safety hook.
Inspired by vudovn/ag-kit's validate-tool-call.mjs, extended with workspace FreeLLMAPI protection.

Deliberately narrow: blocks high-confidence catastrophic disk/root deletion, formatting,
and unauthorized FreeLLMAPI shutdown while allowing normal build cleanups (dist/, target/, node_modules/).
Fail-open on malformed JSON to avoid locking out the runtime.

Usage (mock test):
    echo '{"tool_args":{"CommandLine":"rm -rf /"}}' | python validate_tool_call.py --strict-exit
"""

import argparse
import json
import re
import sys
from pathlib import Path

MAX_PDF_BYTES = 20 * 1024 * 1024

BLOCK_RULES: list[tuple[str, re.Pattern[str], str]] = [
    (
        "freellmapi-stop",
        re.compile(r"taskkill.*node.*3001|stop-freellmapi", re.IGNORECASE),
        "Não encerre o servidor compartilhado FreeLLMAPI sem solicitação explícita.",
    ),
    (
        "unix-root-delete",
        re.compile(
            r"(?:^|[;&|]\s*)(?:sudo\s+)?rm\s+(?:-[A-Za-z]*r[A-Za-z]*f[A-Za-z]*|-[A-Za-z]*f[A-Za-z]*r[A-Za-z]*)\s+(?:--\s+)?/(?:\*|\s|$)",
            re.IGNORECASE,
        ),
        "Exclusão recursiva da raiz do sistema de arquivos bloqueada.",
    ),
    (
        "filesystem-format",
        re.compile(r"(?:^|[;&|]\s*)(?:sudo\s+)?mkfs(?:\.[A-Za-z0-9_-]+)?\b", re.IGNORECASE),
        "Formatação de sistema de arquivos bloqueada.",
    ),
    (
        "raw-disk-overwrite",
        re.compile(r"\bdd\b[^\n]*\bof=/dev/(?:sd|nvme|vd|xvd)[A-Za-z0-9_-]*", re.IGNORECASE),
        "Sobrescrita direta de dispositivo de disco bloqueada.",
    ),
    (
        "windows-drive-format",
        re.compile(r"(?:^|[;&|]\s*)format(?:\.com)?\s+[A-Za-z]:", re.IGNORECASE),
        "Formatação de unidade Windows bloqueada.",
    ),
    (
        "windows-root-delete",
        re.compile(
            r"(?:remove-item|ri|del|rd|rmdir)\b[^\n]*(?:-(?:recurse|r)\b[^\n]*-(?:force|fo)\b|/s\b[^\n]*/q\b)[^\n]*(?:[A-Za-z]:\\(?:\s|$)|[A-Za-z]:\\\*)",
            re.IGNORECASE,
        ),
        "Exclusão recursiva da raiz de uma unidade Windows bloqueada.",
    ),
    (
        "git-force-push",
        re.compile(r"\bgit\b[^\n]*\bpush\b[^\n]*(?:\s-f\b|\s--force(?!-with-lease)\b)", re.IGNORECASE),
        "Force push bloqueado. Use --force-with-lease ou confirme explicitamente.",
    ),
    (
        "git-hard-reset",
        re.compile(r"\bgit\b[^\n]*\breset\b[^\n]*--hard\b", re.IGNORECASE),
        "git reset --hard bloqueado para evitar perda de alterações locais.",
    ),
    (
        "git-no-verify",
        re.compile(r"\bgit\b[^\n]*\s--no-verify\b", re.IGNORECASE),
        "git --no-verify bloqueado para preservar os hooks de pre-commit e scan de segredos.",
    ),
    (
        "legacy-skills-dir",
        re.compile(r"(?:new-item|mkdir|md|mklink|ln\s+-s|ni)\b[^\n]*C:[\\/]Agentes[\\/]skills\b", re.IGNORECASE),
        "C:\\Agentes\\skills é obsoleto. Use apenas C:\\Agentes\\agent-toolkit.",
    ),
    (
        "tailscale-funnel",
        re.compile(r"\btailscale\b[^\n]*\bfunnel\b", re.IGNORECASE),
        "tailscale funnel (exposição pública) bloqueado. Use ecosystem net expose (tailscale serve).",
    ),
    (
        "remote-pipe-to-shell",
        re.compile(
            r"(?:irm|invoke-restmethod|iwr|invoke-webrequest|curl|wget)\b[^\n]*\|\s*(?:iex|invoke-expression|bash|sh|pwsh|powershell)\b",
            re.IGNORECASE,
        ),
        "Execução direta de script remoto via pipe (irm|iex / curl|sh) bloqueada. Baixe e inspecione antes.",
    ),
]


def extract_command(payload: dict) -> str:
    """Extract command string from Antigravity / generic PreToolUse hook payloads."""
    tool_call_args = (payload.get("toolCall") or {}).get("args") or {}
    tool_args = payload.get("tool_args") or payload.get("toolArgs") or payload.get("arguments") or {}
    for container in (tool_call_args, tool_args, payload):
        if not isinstance(container, dict):
            continue
        for key in ("CommandLine", "commandLine", "command", "cmd"):
            val = container.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
    return ""


def evaluate_command(command: str) -> dict:
    """Evaluate a shell command against narrow destructive-command rules."""
    for rule_id, pattern, reason in BLOCK_RULES:
        if pattern.search(command):
            return {"allowed": False, "rule": rule_id, "reason": reason}
    return {"allowed": True, "rule": None, "reason": "ok"}


def extract_read_path(payload: dict) -> str:
    """Extract target file path from read_file PreToolUse payloads."""
    tool_call_args = (payload.get("toolCall") or {}).get("args") or {}
    tool_args = payload.get("tool_args") or payload.get("toolArgs") or payload.get("arguments") or {}
    for container in (tool_call_args, tool_args, payload):
        if not isinstance(container, dict):
            continue
        for key in ("Path", "path", "file_path", "AbsolutePath"):
            val = container.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
    return ""


def evaluate_pdf_read(file_path: str) -> dict:
    """Block malformed/truncated PDFs before read_file sends binary data to the model API."""
    if not file_path or not file_path.lower().endswith(".pdf"):
        return {"allowed": True, "rule": None, "reason": "ok"}
    p = Path(file_path)
    if not p.is_file():
        return {"allowed": True, "rule": None, "reason": "ok"}
    try:
        size = p.stat().st_size
        if size == 0:
            return {"allowed": False, "rule": "pdf-empty", "reason": f"PDF vazio ({file_path}). Extraia ou gere novamente em vez de usar read_file."}
        if size > MAX_PDF_BYTES:
            return {"allowed": False, "rule": "pdf-too-large", "reason": f"PDF acima de 20 MB. Extraia texto com: python C:\\Agentes\\agent-toolkit\\plugins\\office-suite\\skills\\office-suite\\scripts\\extract_doc.py \"{file_path}\" --raw-text"}
        with p.open("rb") as fh:
            head = fh.read(16)
            if b"%PDF-" not in head:
                return {"allowed": False, "rule": "pdf-invalid-header", "reason": f"PDF sem cabeçalho %PDF- válido. Use extract_doc.py \"{file_path}\" --raw-text ou PyMuPDF."}
            fh.seek(max(0, size - 2048))
            tail = fh.read(2048)
            if b"%%EOF" not in tail:
                return {"allowed": False, "rule": "pdf-missing-eof", "reason": f"PDF sem marcador %%EOF (derruba a API via read_file). Extraia o texto com: python C:\\Agentes\\agent-toolkit\\plugins\\office-suite\\skills\\office-suite\\scripts\\extract_doc.py \"{file_path}\" --raw-text"}
    except OSError as exc:
        print(f"validate_tool_call warning: falha ao inspecionar PDF ({exc}); liberando.", file=sys.stderr)
    return {"allowed": True, "rule": None, "reason": "ok"}


def main() -> int:
    parser = argparse.ArgumentParser(description="PreToolUse safety hook for Antigravity.")
    parser.add_argument(
        "--strict-exit",
        action="store_true",
        help="Retornar exit code 2 quando bloqueado (útil para testes manuais).",
    )
    args = parser.parse_args()

    raw = sys.stdin.read(1024 * 1024)
    if not raw.strip():
        json.dump({"decision": "allow"}, sys.stdout)
        return 0

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        print(f"validate_tool_call warning: JSON inválido ({exc}); liberando para evitar bloqueio global.", file=sys.stderr)
        json.dump({"decision": "allow"}, sys.stdout)
        return 0

    command = extract_command(payload) if isinstance(payload, dict) else ""
    result = evaluate_command(command)
    if result["allowed"]:
        read_path = extract_read_path(payload) if isinstance(payload, dict) else ""
        result = evaluate_pdf_read(read_path)

    if not result["allowed"]:
        json.dump(
            {
                "decision": "deny",
                "rule": result["rule"],
                "reason": f"BLOCKED ({result['rule']}): {result['reason']}",
            },
            sys.stdout,
            ensure_ascii=False,
        )
        return 2 if args.strict_exit else 0

    json.dump({"decision": "allow"}, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
