"""Helper CLI to call the local FreeLLMAPI router (/v1/chat/completions).

Enhanced with Headroom (SmartCrusher/CCR) + OmniRoute-inspired RTK + Caveman
prompt compression and multi-strategy model combos to maximize free token savings.
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

# Headroom Fast & Safe Defaults
os.environ.setdefault("HEADROOM_TIKTOKEN_LOAD_TIMEOUT_SECONDS", "0.2")
os.environ.setdefault("HEADROOM_DETECT_BACKEND", "pure_python")
os.environ.setdefault("HEADROOM_TELEMETRY", "off")
os.environ.setdefault("HEADROOM_BEACON", "off")
os.environ.setdefault("HEADROOM_OFFLINE", "1")

# Attempt importing Headroom
try:
    from headroom import compress as headroom_compress
    HEADROOM_AVAILABLE = True
except Exception:
    HEADROOM_AVAILABLE = False

_TOOLS_FREELLMAPI = Path(r"C:\Agentes\tools\freellmapi")
FREELLMAPI_DIR = _TOOLS_FREELLMAPI if _TOOLS_FREELLMAPI.exists() else Path(r"C:\Agentes\agent-toolkit\FreeLLMAPI")
ENV_FILE = FREELLMAPI_DIR / ".env"
NODE_EXE = FREELLMAPI_DIR / ".tools" / "node" / "node.exe"
SERVER_ENTRY = FREELLMAPI_DIR / "server" / "dist" / "index.js"
PID_FILE = FREELLMAPI_DIR / ".freellmapi.pid"
DEFAULT_PORT = 3001
AGX_PORT = 18080
AGX_ENTRY = Path(r"C:\Agentes\tools\agx\bin\agx")
AGX_HOME = Path.home() / ".config" / "agx"
GEMINI_APP_PORT = 18989
GEMINI_APP_DIR = Path(r"C:\Agentes\tools\gemini-app2api")
GEMINI_APP_HOME = Path.home() / ".gemini-app2api"
HEADROOM_PROXY_PORT = 8787

# --- Headroom Context Compression Engine ---
ANTI_SLOP_SYSTEM_PROMPT = (
    "DIRETRIZ DE REDAÇÃO HUMANA (Wikipédia Anti-Slop): Escreva de forma natural, direta e factual. "
    "Proibido usar vocabulário de IA: 'crucial', 'divisor de águas', 'tapeçaria', 'farol de', 'testemunho de', "
    "'cenário dinâmico', 'ecossistema em constante evolução', 'lapidar', 'resiliência', 'multifacetado', 'delve', 'pivotal', 'tapestry'. "
    "Nunca evite verbos de ligação: use diretamente 'é', 'são', 'foi', 'tem' (nunca 'serve como' ou 'atua como'). "
    "Nunca use paralelismos negativos ('não apenas X, mas também Y'). Sem agrupamentos artificiais em tríades. "
    "Sem conclusões mornas de 'apesar dos desafios, o futuro...'. Sem introduções servis ('certamente!') ou disclaimers ('vale ressaltar que'). "
    "Em português, nunca use Title Case em títulos (use Sentence case). Vá direto aos fatos."
)

TERSE_OUTPUT_SYSTEM_PROMPT = "MODO CAVEMAN (ASD-STE100): Responda primeiro com fato/ação/motivo. Uma ideia por frase (máx. 20 palavras), voz ativa, sem saudações/recapitulações/enchimento. Preserve negações, números, unidades, caminhos e código verbatim."

def headroom_compress_text(text: str, model: str = "gpt-4o", role: str = "tool") -> tuple[str, float, int]:
    """Applies Headroom context compression (SmartCrusher, log trimmer, AST slicing)."""
    if not HEADROOM_AVAILABLE or len(text.strip()) < 80:
        return text, 0.0, 0

    try:
        msgs = [
            {"role": "user", "content": "Context:"},
            {"role": role, "tool_call_id": "c0", "content": text}
        ]
        result = headroom_compress(msgs, model=model)
        compressed_text = result.messages[1].get("content", text)
        tokens_saved = getattr(result, "tokens_saved", 0)
        orig_len = len(text)
        new_len = len(compressed_text)
        pct_saved = max(0.0, ((orig_len - new_len) / orig_len) * 100) if orig_len else 0.0
        return compressed_text, pct_saved, tokens_saved
    except Exception:
        return text, 0.0, 0

# --- OmniRoute-Inspired Compression Engines (RTK + Caveman) ---

ANSI_ESCAPE_RE = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")

FILLER_PHRASES = [
    r"\bpor favor,?\s*",
    r"\bvocê poderia\s*",
    r"\bseria possível\s*",
    r"\bcomo um modelo de ia\s*",
    r"\btenha em mente que\s*",
    r"\bplease note that\s*",
    r"\bin order to\s*",
    r"\bas an ai model,?\s*",
    r"\bi would like you to\s*",
    r"\bcould you please\s*",
    r"\bkindly\s*",
]
FILLER_RE = re.compile("|".join(FILLER_PHRASES), re.IGNORECASE)


def rtk_compress_text(text: str) -> str:
    """RTK Engine: Clean ANSI codes, collapse repetitive lines, head/tail long logs."""
    # 1. Strip ANSI escape codes
    cleaned = ANSI_ESCAPE_RE.sub("", text)

    # 2. Whitespace hygiene (strip trailing whitespace per line, collapse extra blank lines)
    lines = [line.rstrip() for line in cleaned.splitlines()]
    cleaned = "\n".join(lines)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)

    # 3. Log truncation: if long machine output (>130 lines), keep head 35 + tail 75
    split_lines = cleaned.splitlines()
    if len(split_lines) > 130:
        head = split_lines[:35]
        tail = split_lines[-75:]
        omitted = len(split_lines) - len(head) - len(tail)
        cleaned = "\n".join(head + [f"\n[... OmniRoute/RTK: truncated {omitted} lines of repetitive logs ...]\n"] + tail)

    return cleaned


def caveman_compress_prompt(text: str) -> str:
    """Caveman Engine: Condense conversational filler while keeping code blocks intact."""
    parts = re.split(r"(```[\s\S]*?```)", text)
    processed = []
    for i, part in enumerate(parts):
        if i % 2 == 1:  # Code block: leave 100% byte-perfect untouched
            processed.append(part)
        else:
            # Prose: strip filler phrases and excess spaces
            c = FILLER_RE.sub("", part)
            c = re.sub(r"[ \t]+", " ", c)
            processed.append(c)
    return "".join(processed).strip()


def apply_compression(text: str, mode: str, model: str = "gpt-4o", role: str = "tool") -> tuple[str, float, int]:
    """Applies Headroom, RTK, Caveman, or Stacked compression.
    
    Returns (compressed_text, pct_chars_saved, tokens_saved).
    """
    orig_len = len(text)
    if orig_len == 0 or mode in ("off", "none"):
        return text, 0.0, 0

    result = text
    tokens_saved = 0

    # 1. Stage 1: Headroom (SmartCrusher, AST, CCR, log parsing)
    if mode in ("headroom", "stacked", "aggressive"):
        result, _, tokens_saved = headroom_compress_text(result, model=model, role=role)

    # 2. Stage 2: RTK (ANSI and whitespace hygiene)
    if mode in ("rtk", "standard", "stacked"):
        result = rtk_compress_text(result)

    # 3. Stage 3: Caveman (Conversational filler cleanup)
    if mode in ("caveman", "aggressive", "stacked"):
        result = caveman_compress_prompt(result)

    new_len = len(result)
    pct_saved = max(0.0, ((orig_len - new_len) / orig_len) * 100) if orig_len else 0.0
    return result, pct_saved, tokens_saved


# --- Environment & Server Management ---

def load_env_value(key: str) -> str | None:
    if val := os.environ.get(key):
        return val.strip()
    if ENV_FILE.exists():
        for raw_line in ENV_FILE.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == key:
                return v.strip().strip('"').strip("'")
    return None


def is_port_open(host: str, port: int) -> bool:
    for target in [host, "localhost", "127.0.0.1", "::1"]:
        try:
            with socket.create_connection((target, port), timeout=0.8):
                return True
        except OSError:
            continue
    return False


def get_pids_on_port(port: int) -> set[int]:
    """Finds PIDs listening on the specified TCP port on Windows."""
    pids: set[int] = set()
    try:
        out = subprocess.check_output("netstat -ano -p tcp", shell=True).decode(errors="ignore")
    except OSError:
        return pids
    for line in out.splitlines():
        if f":{port}" in line and "LISTENING" in line:
            parts = line.strip().split()
            if len(parts) >= 5 and parts[-1].isdigit():
                pids.add(int(parts[-1]))
    return pids


def stop_server(port: int = DEFAULT_PORT) -> bool:
    """Stops the FreeLLMAPI server cleanly by PID file and listening port."""
    stopped = False
    for pid in (([PID_FILE.read_text(encoding="utf-8").strip()] if PID_FILE.exists() else []) + [str(p) for p in get_pids_on_port(port)]):
        if not pid:
            continue
        try:
            subprocess.run(["taskkill", "/F", "/T", "/PID", pid], capture_output=True)
            stopped = True
        except OSError as exc:
            print(f"Aviso ao encerrar PID {pid}: {exc}", file=sys.stderr)
    PID_FILE.unlink(missing_ok=True)
    time.sleep(0.5)
    return stopped


def ensure_server_running(port: int) -> None:
    if is_port_open("127.0.0.1", port):
        return
    if not NODE_EXE.exists() or not SERVER_ENTRY.exists():
        raise RuntimeError(f"FreeLLMAPI build not found at {SERVER_ENTRY}. Run npm run build first.")
    flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NO_WINDOW", 0)
    proc = subprocess.Popen(
        [str(NODE_EXE), str(SERVER_ENTRY)], cwd=str(FREELLMAPI_DIR),
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags,
    )
    try:
        PID_FILE.write_text(str(proc.pid), encoding="utf-8")
    except OSError as exc:
        print(f"Aviso ao salvar PID: {exc}", file=sys.stderr)
    for _ in range(20):
        time.sleep(0.5)
        if is_port_open("127.0.0.1", port):
            return
    raise RuntimeError(f"FreeLLMAPI server did not start on port {port} within 10s.")


def _ensure_detached_daemon(
    port: int,
    cmd: list[str],
    log_path: Path,
    pid_path: Path,
    cwd: Path | None = None,
) -> bool:
    """Start a local daemon detached on Windows and wait briefly for its TCP port."""
    if is_port_open("127.0.0.1", port):
        return True
    flags = (
        getattr(subprocess, "DETACHED_PROCESS", 0)
        | getattr(subprocess, "CREATE_NO_WINDOW", 0)
        | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    )
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("ab") as log_fh:
            proc = subprocess.Popen(
                cmd,
                cwd=str(cwd) if cwd else None,
                stdin=subprocess.DEVNULL,
                stdout=log_fh,
                stderr=log_fh,
                creationflags=flags,
            )
        pid_path.write_text(f"{proc.pid}\n", encoding="utf-8")
    except OSError:
        return False
    for _ in range(16):
        time.sleep(0.25)
        if is_port_open("127.0.0.1", port):
            return True
    return is_port_open("127.0.0.1", port)


def ensure_agx_gateway(port: int = AGX_PORT) -> bool:
    """Best-effort auto-start for the local agx gateway when logged in."""
    if is_port_open("127.0.0.1", port):
        return True
    if not AGX_ENTRY.exists() or not (AGX_HOME / "cookie.txt").exists():
        return False
    return _ensure_detached_daemon(
        port,
        [sys.executable, str(AGX_ENTRY), "gateway", "start", "--host", "127.0.0.1", "--port", str(port)],
        AGX_HOME / "gateway.log",
        AGX_HOME / "gateway.pid",
    )


def ensure_gemini_app2api(port: int = GEMINI_APP_PORT) -> bool:
    """Best-effort auto-start for the local gemini-app2api OAuth gateway."""
    if is_port_open("127.0.0.1", port):
        return True
    entry = GEMINI_APP_DIR / "bin" / "gemini-gateway"
    if not entry.exists() or not GEMINI_APP_HOME.exists():
        return False
    import shutil
    node_exe = shutil.which("node") or str(NODE_EXE)
    if not Path(node_exe).exists():
        return False
    return _ensure_detached_daemon(
        port,
        [node_exe, str(entry), "start"],
        GEMINI_APP_HOME / "gateway.log",
        GEMINI_APP_HOME / "gateway.pid",
        cwd=GEMINI_APP_DIR,
    )


# --- Model Combo Normalization ---

MODEL_ALIASES = {
    "fast": "auto:fast",
    "smart": "auto:smart",
    "coding": "auto:smart",
    "balanced": "auto",
}

_TS_V4_NET = ipaddress.ip_network("100.64.0.0/10")
_TS_V6_NET = ipaddress.ip_network("fd7a:115c:a1e0::/48")


def is_safe_http_host(host: str) -> bool:
    """Allow plain HTTP only on loopback or private Tailscale addresses."""
    h = host.strip().lower().strip("[]")
    if h in ("localhost", "127.0.0.1", "::1") or h.endswith((".localhost", ".ts.net")):
        return True
    try:
        ip = ipaddress.ip_address(h)
        return ip.is_loopback or (ip in _TS_V4_NET if ip.version == 4 else ip in _TS_V6_NET)
    except ValueError:
        return False


def normalize_base_url(raw_url: str) -> tuple[str, bool]:
    """Validate and normalize a FreeLLMAPI base URL to end with /v1."""
    parsed = urllib.parse.urlparse(raw_url.strip().rstrip("/"))
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError(f"URL inválida para FreeLLMAPI: {raw_url}")
    host = parsed.hostname.lower()
    if parsed.scheme == "http" and not is_safe_http_host(host):
        raise ValueError("HTTP sem TLS permitido apenas para loopback ou rede privada Tailscale (*.ts.net / 100.64.0.0/10)")
    is_local = host in ("127.0.0.1", "localhost", "::1")
    path = parsed.path.rstrip("/")
    if not path.endswith("/v1"):
        path = f"{path}/v1" if path else "/v1"
    return urllib.parse.urlunparse((parsed.scheme, parsed.netloc, path, "", "", "")), is_local


def call_chat(
    base_url: str,
    api_key: str,
    model: str,
    prompt: str,
    system_prompt: str | None,
    compress_header: str,
    timeout: int,
    temperature: float | None = None,
) -> tuple[dict, str | None, str | None]:
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    payload_dict = {"model": model, "messages": messages}
    if temperature is not None:
        payload_dict["temperature"] = temperature
    payload = json.dumps(payload_dict).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    if compress_header and compress_header != "off":
        headers["X-FreeLLM-Compress"] = compress_header

    req = urllib.request.Request(f"{base_url}/chat/completions", data=payload, method="POST", headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8")), resp.headers.get("x-routed-via"), resp.headers.get("x-freellm-compress")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Call local FreeLLMAPI router with Headroom + OmniRoute (RTK+Caveman) stacked compression"
    )
    parser.add_argument("--stop", "--shutdown", action="store_true", help="Stop FreeLLMAPI server and clean up processes")
    parser.add_argument("--status", action="store_true", help="Check if FreeLLMAPI server is currently running")
    parser.add_argument("--close-after", "--auto-close", action="store_true", help="Stop FreeLLMAPI server after request")
    parser.add_argument("--model", default="auto:smart", help="Model or combo strategy (auto, fast, smart, coding, or ID)")
    parser.add_argument("--prompt", default=None, help="User prompt (required unless --stop or --status is passed)")
    parser.add_argument("--system", default=None, help="Optional system prompt")
    parser.add_argument("--skill", action="append", default=[], help="Skill name (from agent-toolkit) or SKILL.md path to inject")
    parser.add_argument("--file", default=None, help="Optional file path to append as context")
    parser.add_argument("--compress", default="stacked", choices=["stacked", "headroom", "rtk", "caveman", "standard", "aggressive", "off"], help="Compression mode (default: stacked)")
    parser.add_argument("--timeout", type=int, default=120, help="Request timeout in seconds")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Output JSON metadata + text")
    parser.add_argument("--via-headroom-proxy", action="store_true", help="Route via Headroom HTTP reverse proxy on port 8787")
    parser.add_argument("--no-anti-slop", action="store_true", help="Disable automatic human-writer anti-slop guidelines")
    parser.add_argument("--terse", action="store_true", help="Enforce ultra-concise Caveman/ASD-STE100 output for internal triage/extraction calls")
    parser.add_argument("--base-url", default=None, help="Override FreeLLMAPI base URL (or set FREELLMAPI_BASE_URL)")
    parser.add_argument("--temperature", type=float, default=None, help="Override temperature for self-consistency sampling (0.0-1.0, default: 0.6 for SC, 0.0 for deterministic)")
    args = parser.parse_args()

    # Determine target port and optional remote tailnet URL
    port_str = load_env_value("PORT") or str(DEFAULT_PORT)
    port = int(port_str)
    raw_base_url = args.base_url or load_env_value("FREELLMAPI_BASE_URL")
    remote_base_url: str | None = None
    is_local_target = True
    if raw_base_url:
        try:
            remote_base_url, is_local_target = normalize_base_url(raw_base_url)
        except ValueError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2

    if args.stop:
        if not is_local_target:
            print(f"Cannot stop remote FreeLLMAPI server ({remote_base_url}).", file=sys.stderr)
            return 1
        was_running = is_port_open("127.0.0.1", port)
        stop_server(port)
        print(f"FreeLLMAPI server on port {port} {'stopped successfully' if was_running else 'was not running'}.")
        return 0

    if args.status:
        if not is_local_target and remote_base_url:
            parsed = urllib.parse.urlparse(remote_base_url)
            r_port = parsed.port or (443 if parsed.scheme == "https" else 80)
            running = False
            try:
                with socket.create_connection((parsed.hostname or "", r_port), timeout=2.0):
                    running = True
            except OSError:
                running = False
            print(f"FreeLLMAPI remote server is {'RUNNING' if running else 'UNREACHABLE'} at {remote_base_url}")
            return 0 if running else 1
        running = is_port_open("127.0.0.1", port)
        pids = get_pids_on_port(port)
        msg = f"RUNNING on http://127.0.0.1:{port} (PID: {list(pids) if pids else 'unknown'})" if running else f"STOPPED (port {port} is free)"
        print(f"FreeLLMAPI server is {msg}")
        return 0

    if not args.prompt:
        parser.error("--prompt is required unless --stop or --status is used")

    if is_local_target:
        ensure_server_running(port)
        ensure_agx_gateway()
        ensure_gemini_app2api()

    api_key = load_env_value("FREELLMAPI_API_KEY")
    if not api_key:
        print(
            "ERROR: FREELLMAPI_API_KEY is not set. Open http://localhost:3001, "
            "add your provider keys, copy the Unified API Key, and add "
            "FREELLMAPI_API_KEY=freellmapi-... to C:\\Agentes\\tools\\freellmapi\\.env",
            file=sys.stderr,
        )
        if args.close_after and is_local_target:
            stop_server(port)
        return 2

    target_model = MODEL_ALIASES.get(args.model.lower(), args.model)
    total_tokens_saved = 0

    try:
        # Assemble context
        full_prompt = args.prompt
        if args.file:
            file_path = Path(args.file)
            if file_path.exists():
                file_text = file_path.read_text(encoding="utf-8", errors="replace")
                # Apply Headroom + RTK to file content
                compressed_file_text, _, f_tokens = apply_compression(
                    file_text, args.compress, model=target_model, role="tool"
                )
                total_tokens_saved += f_tokens
                full_prompt = f"{full_prompt}\n\n--- File: {args.file} ---\n{compressed_file_text}"

        # Apply client-side Headroom + RTK + Caveman compression
        compressed_prompt, saved_pct, p_tokens = apply_compression(
            full_prompt, args.compress, model=target_model, role="user"
        )
        total_tokens_saved += p_tokens

        # Check routing target
        if remote_base_url:
            target_base_url = remote_base_url
        elif args.via_headroom_proxy and is_port_open("127.0.0.1", HEADROOM_PROXY_PORT):
            target_base_url = f"http://127.0.0.1:{HEADROOM_PROXY_PORT}/v1"
        else:
            target_base_url = f"http://127.0.0.1:{port}/v1"

        # Prepare anti-slop system prompt + optional skills
        system_parts = []
        if not args.no_anti_slop:
            system_parts.append(ANTI_SLOP_SYSTEM_PROMPT)
        if args.terse:
            system_parts.append(TERSE_OUTPUT_SYSTEM_PROMPT)
        if args.system:
            system_parts.append(args.system)
        toolkit_root = Path(__file__).resolve().parents[2]
        for skill_name in args.skill:
            skill_path = Path(skill_name)
            if not skill_path.is_file():
                skill_path = toolkit_root / skill_name / "SKILL.md"
            if not skill_path.exists():
                print(f"Erro: skill '{skill_name}' não encontrada em {skill_path}", file=sys.stderr)
                return 2
            system_parts.append(f"--- Skill: {skill_name} ---\n{skill_path.read_text(encoding='utf-8')}")
        final_system = "\n\n".join(system_parts) if system_parts else None

        try:
            body, routed_via, server_compress = call_chat(
                target_base_url, api_key, target_model, compressed_prompt, final_system,
                compress_header="standard" if args.compress != "off" else "off",
                timeout=args.timeout,
                temperature=args.temperature,
            )
        except urllib.error.HTTPError as exc:
            print(f"HTTP {exc.code}: {exc.read().decode('utf-8', errors='replace')}", file=sys.stderr)
            return 1
        except Exception as exc:
            print(f"Request failed: {exc}", file=sys.stderr)
            return 1

        content = body.get("choices", [{}])[0].get("message", {}).get("content", "")
        usage = body.get("usage", {})
        try:
            sys.path.insert(0, str(toolkit_root / "scripts"))
            from token_logger import log_usage
            log_usage(",".join(args.skill) or "llm-router", target_model,
                      usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0))
        except Exception as exc:
            print(f"Aviso telemetry: {exc}", file=sys.stderr)
        if args.as_json:
            out = {
                "routed_via": routed_via,
                "compression": {
                    "mode": args.compress, "headroom_active": HEADROOM_AVAILABLE,
                    "headroom_tokens_saved": total_tokens_saved,
                    "local_chars_saved_pct": round(saved_pct, 1), "server_header": server_compress,
                },
                "usage": usage, "content": content,
            }
            print(json.dumps(out, ensure_ascii=False, indent=2))
        else:
            meta = [
                f"routed: {routed_via}" if routed_via else "",
                f"headroom-saved: {total_tokens_saved} tokens" if HEADROOM_AVAILABLE and total_tokens_saved > 0 else "",
                f"compression: -{saved_pct:.1f}% chars" if saved_pct > 0 else "",
                f"server-compress: {server_compress}" if server_compress else "",
            ]
            meta_parts = [m for m in meta if m]
            if meta_parts:
                print(f"[{' | '.join(meta_parts)}]")
            print(content)
        return 0
    finally:
        if args.close_after and is_local_target:
            stop_server(port)


if __name__ == "__main__":
    raise SystemExit(main())
