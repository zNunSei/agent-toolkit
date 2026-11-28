#!/usr/bin/env python3
r"""
extract_design_md.py - Extract a portable DESIGN.md (and optional SITE.md) from frontend source code.
Inspired by google-labs-code/stitch-skills (extract-design-md, design-md, site-md, enhance-prompt)
without requiring the remote Stitch MCP server.

Usage:
    python extract_design_md.py --project C:\Projetos\meu-app --out DESIGN.md
    python extract_design_md.py --project . --out DESIGN.md --site SITE.md
    python extract_design_md.py --enhance-prompt "dashboard financeiro minimalista" --design DESIGN.md
"""

import argparse
import collections
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROUTER_SCRIPT = Path(r"C:\Projetos\agent-toolkit\llm-router\scripts\call_freellmapi.py")
SCAN_EXTS = {".css", ".scss", ".ts", ".tsx", ".js", ".jsx", ".html", ".rs", ".json"}
IGNORED_DIRS = {".git", "node_modules", "dist", "build", "target", ".next", ".venv", "__pycache__"}

HEX_RE = re.compile(r"#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")
CSS_VAR_RE = re.compile(r"(--[a-zA-Z0-9_-]+)\s*:\s*([^;\n]+);")
FONT_RE = re.compile(r"font-family\s*:\s*([^;\n]+);", re.IGNORECASE)
ROUTE_RE = re.compile(r"""(?:path|route)\s*[:=]\s*["'](/[a-zA-Z0-9_/:.-]*)["']""")


def scan_project(project_dir: Path) -> dict:
    colors: collections.Counter[str] = collections.Counter()
    css_vars: dict[str, str] = {}
    fonts: collections.Counter[str] = collections.Counter()
    routes: set[str] = set()
    files_scanned = 0

    for path in project_dir.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in SCAN_EXTS:
            continue
        if any(part in IGNORED_DIRS for part in path.relative_to(project_dir).parts):
            continue
        try:
            if path.stat().st_size > 256 * 1024:
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        files_scanned += 1

        for hx in HEX_RE.findall(text):
            colors[hx.lower()] += 1
        for k, v in CSS_VAR_RE.findall(text):
            if len(css_vars) < 60:
                css_vars[k.strip()] = v.strip()
        for f in FONT_RE.findall(text):
            fonts[f.strip()] += 1
        for r in ROUTE_RE.findall(text):
            routes.add(r)

    return {
        "files_scanned": files_scanned,
        "top_colors": colors.most_common(12),
        "css_vars": css_vars,
        "fonts": fonts.most_common(6),
        "routes": sorted(routes)[:40],
    }


def render_design_md(project_name: str, data: dict) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        f"# DESIGN.md — {project_name}",
        "",
        f"> Contrato visual extraído automaticamente de {data['files_scanned']} arquivos em {now}.",
        "",
        "## 1. Paleta de cores detectada",
        "",
    ]
    if data["top_colors"]:
        lines.append("| Cor (HEX) | Ocorrências | Papel sugerido |")
        lines.append("|---|---|---|")
        for hx, count in data["top_colors"]:
            lines.append(f"| `{hx}` | {count} | _Definir (primária / superfície / texto / acento)_ |")
    else:
        lines.append("_Nenhuma cor HEX explícita encontrada; preencher tokens semânticos manualmente._")

    lines.extend(["", "## 2. Tokens CSS (`:root`)", ""])
    if data["css_vars"]:
        lines.append("```css")
        lines.append(":root {")
        for k, v in list(data["css_vars"].items())[:30]:
            lines.append(f"  {k}: {v};")
        lines.append("}")
        lines.append("```")
    else:
        lines.append("_Nenhuma variável CSS encontrada._")

    lines.extend(["", "## 3. Tipografia", ""])
    if data["fonts"]:
        for font, count in data["fonts"]:
            lines.append(f"- `{font}` ({count}x)")
    else:
        lines.append("- Máximo de 2 famílias tipográficas (`tabular-nums` para números).")

    lines.extend(
        [
            "",
            "## 4. Regras de interação e qualidade",
            "",
            "- Contraste mínimo WCAG AA (4.5:1) e alvos de clique >= 44×44px.",
            "- Ciclo de 4 estados em ações assíncronas: `Idle` -> `Loading` -> `Success/Error` -> `Settled`.",
            "- Transições apenas em `transform` e `opacity` (`prefers-reduced-motion`).",
            "- Sem ruído decorativo: no máximo 1 CTA primário por seção e sem cards aninhados.",
            "",
        ]
    )
    return "\n".join(lines)


def render_site_md(project_name: str, routes: list[str]) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        f"# SITE.md — {project_name}",
        "",
        f"> Manifesto vivo de telas e rotas gerado em {now}.",
        "",
        "| Rota / Tela | Status | Objetivo principal | Próxima iteração |",
        "|---|---|---|---|",
    ]
    if routes:
        for r in routes:
            lines.append(f"| `{r}` | `[ ] Pendente` | _Descrever_ | _Definir_ |")
    else:
        lines.append("| `/` | `[ ] Pendente` | Tela inicial | Validar layout contra `DESIGN.md` |")
    lines.append("")
    return "\n".join(lines)


def enhance_ui_prompt(raw_prompt: str, design_path: Path | None, model: str) -> str:
    """Refine a rough UI prompt into a structured UI specification using FreeLLMAPI."""
    design_context = ""
    if design_path and design_path.exists():
        design_context = "\n\nContexto do DESIGN.md:\n" + design_path.read_text(encoding="utf-8", errors="replace")[:3000]

    prompt = (
        "Transforme o pedido de interface abaixo em uma especificação objetiva de UI em português "
        "(sem clichês de IA, verbos diretos, sentence case), contendo: "
        "1) Objetivo da tela, 2) Hierarquia de layout, 3) Tokens visuais/estados (Idle/Loading/Error/Empty), "
        "4) Critérios de aceitação visual.\n\n"
        f"Pedido original: {raw_prompt}{design_context}"
    )

    if ROUTER_SCRIPT.exists():
        proc = subprocess.run(
            [
                sys.executable,
                str(ROUTER_SCRIPT),
                "--model",
                model,
                "--compress",
                "stacked",
                "--prompt",
                prompt,
                "--json",
            ],
            capture_output=True,
            text=True,
            check=False,
            timeout=45,
        )
        if proc.returncode == 0:
            try:
                data = json.loads(proc.stdout)
                content = data.get("content", "").strip()
                if content:
                    return content
            except json.JSONDecodeError as exc:
                print(f"Aviso: resposta JSON inválida do llm-router ({exc}); usando fallback determinístico.", file=sys.stderr)

    # Deterministic fallback when FreeLLMAPI is offline
    return (
        f"# Especificação de UI\n\n"
        f"- **Objetivo**: {raw_prompt}\n"
        f"- **Layout**: estrutura limpa de 1 coluna ou grade simétrica com 1 CTA primário.\n"
        f"- **Estados obrigatórios**: `Idle`, `Loading`, `Error`, `Empty` e `Success`.\n"
        f"- **Contrato visual**: seguir `DESIGN.md` (contraste WCAG AA, máximo 2 fontes, sem cards aninhados).\n"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract DESIGN.md / SITE.md or enhance a UI prompt.")
    parser.add_argument("--project", type=Path, default=Path("."), help="Diretório do projeto a escanear")
    parser.add_argument("--out", type=Path, help="Arquivo de saída para DESIGN.md")
    parser.add_argument("--site", type=Path, help="Arquivo de saída opcional para SITE.md")
    parser.add_argument("--enhance-prompt", help="Refinar pedido de UI via llm-router")
    parser.add_argument("--design", type=Path, help="DESIGN.md existente para contextualizar --enhance-prompt")
    parser.add_argument("--model", default="fast", help="Modelo do llm-router (padrão: fast)")
    args = parser.parse_args()

    if args.enhance_prompt:
        print(enhance_ui_prompt(args.enhance_prompt, args.design, args.model))
        return 0

    project_dir = args.project.resolve()
    if not project_dir.is_dir():
        print(f"Erro: diretório não encontrado em {project_dir}", file=sys.stderr)
        return 1

    data = scan_project(project_dir)
    design_text = render_design_md(project_dir.name, data)

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(design_text, encoding="utf-8")
        print(f"[OK] DESIGN.md gerado em {args.out} ({data['files_scanned']} arquivos escaneados)")
    else:
        print(design_text)

    if args.site:
        args.site.parent.mkdir(parents=True, exist_ok=True)
        args.site.write_text(render_site_md(project_dir.name, data["routes"]), encoding="utf-8")
        print(f"[OK] SITE.md gerado em {args.site} ({len(data['routes'])} rotas detectadas)")

    return 0


if __name__ == "__main__":
    sys.exit(main())
