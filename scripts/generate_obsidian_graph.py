#!/usr/bin/env python3
"""
generate_obsidian_graph.py - Gera a topologia limpa do grafo do Segundo Cérebro
no Obsidian (C:/Agentes/bank-memory/ecosystem-graph/) com 0 links quebrados e
0 links ambíguos.

Topologia em 3 anéis:
  Anel 0: 00-Segundo-Cerebro (hub raiz)
  Anel 1: 6 Domínios semânticos (ecosystem-graph/dominios/Dom-*.md)
  Anel 2: Nós unificados de skills/plugins (ecosystem-graph/nos/) com tags
          dinâmicas (#core, #ativo, #sob-demanda) lidas de skills.json e config.json
  Anel 3: Projetos (MEMORY.md), Trajetórias e Inbox conectados aos domínios e nós reais
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

TOOLKIT_DIR = Path(r"C:\Agentes\agent-toolkit")
BANK_DIR = Path(r"C:\Agentes\bank-memory")
CONFIG_DIR = Path.home() / ".gemini" / "config"
GLOBAL_PLUGINS_DIR = CONFIG_DIR / "plugins"
OUT_DIR = BANK_DIR / "ecosystem-graph"

DOMAINS: dict[str, dict] = {
    "Dom-Core-Orquestracao": {
        "title": "Core, orquestração e economia",
        "desc": "Roteamento de modelos, compressão de tokens, observabilidade de cota e aceleração de ferramentas.",
        "members": {
            "llm-router", "rtk", "token-compressor", "quota-watch", "time-ia",
            "agy-fast", "agy-powertools", "agy-gemini-app", "context7",
        },
        "projects": ["agent-toolkit"],
    },
    "Dom-Memoria-Curadoria": {
        "title": "Memória, trajetórias e curadoria",
        "desc": "Segundo cérebro em Markdown (L0/L1/L2), busca vetorial/BM25, destilação e curadoria de skills.",
        "members": {
            "memory-engine", "memory-explorer", "curate-skills", "find-skills", "skill-security",
        },
        "projects": ["agent-toolkit"],
    },
    "Dom-Qualidade-Dev": {
        "title": "Qualidade, código e desenvolvimento",
        "desc": "Minimalismo Ponytail, redação anti-slop, higiene Git, arquitetura, frontend, Rust e segurança.",
        "members": {
            "code-minimalist", "human-writer", "git-hygiene", "agent-setup",
            "dev-arquitetura", "dev-frontend", "dev-seguranca-dados",
            "code-graph", "rust-engineer", "db-sre-engineering",
            "design-suite", "nano-banana-parallax",
            "security-audit", "reverse-engineer-anything", "software-data-protection",
        },
        "projects": ["pato-software"],
    },
    "Dom-Engenharia-Civil": {
        "title": "Engenharia civil, BIM e infraestrutura",
        "desc": "Loteamentos, rodovias DNIT, drenagem, saneamento, estruturas, OAE, SINAPI/TCU, CAD/BIM e DDC.",
        "members": {
            "civil-suite", "civil-infra", "civil-cad-bim", "civil-estruturas",
            "civil-orcamento", "civil-normas-pr", "civil-inspector",
        },
        "projects": ["civil-core", "UTFPR"],
    },
    "Dom-Midia-Pesquisa-Office": {
        "title": "Mídia, pesquisa e escritório",
        "desc": "Produção audiovisual, direção de vídeo, distribuição social, pesquisa profunda, extração web e documentos.",
        "members": {
            "media-artes-imagem", "media-video", "media-distribuicao",
            "media-artes", "short-video-studio", "video-director", "social-distribution",
            "office-suite", "deep-research", "web-extractor",
        },
        "projects": [],
    },
    "Dom-Infra-Integracoes": {
        "title": "Windows, workspace e integrações externas",
        "desc": "Otimização Windows, Google Workspace, Obsidian e conectores externos sob demanda.",
        "members": {
            "windows-optimizer", "limpar", "win-audit-diagnostics", "win-memory-storage-cleanup",
            "win-network-dns", "win-performance-gaming", "win-privacy-policy",
            "win-safe-debloat", "win-system-repair-rescue",
            "gdrive", "gdocs", "gsheets", "gmail", "gslides",
            "obsidian", "cad", "canva", "chrome-devtools-plugin", "supabase", "vercel-plugin",
        },
        "projects": [],
    },
}

DEFAULT_DOMAIN = "Dom-Infra-Integracoes"


def _domain_for(name: str) -> str:
    for dom_id, meta in DOMAINS.items():
        if name in meta["members"]:
            return dom_id
    return DEFAULT_DOMAIN


def _load_active_state() -> tuple[set[str], dict[str, bool]]:
    core_skills: set[str] = set()
    sj = CONFIG_DIR / "skills.json"
    if sj.exists():
        try:
            data = json.loads(sj.read_text(encoding="utf-8"))
            for e in data.get("entries", []):
                p = Path(e.get("path", ""))
                if p.name:
                    core_skills.add(p.name)
        except json.JSONDecodeError:
            pass

    plugin_enabled: dict[str, bool] = {}
    cj = CONFIG_DIR / "config.json"
    if cj.exists():
        try:
            data = json.loads(cj.read_text(encoding="utf-8"))
            for k, v in data.get("plugins", {}).items():
                if isinstance(v, dict):
                    plugin_enabled[k] = v.get("enabled", True)
        except json.JSONDecodeError:
            pass
    return core_skills, plugin_enabled


def _discover_skills() -> dict[str, dict]:
    skills: dict[str, dict] = {}
    # 1. agent-toolkit skills
    for skill_md in sorted(TOOLKIT_DIR.rglob("SKILL.md")):
        if ".git" in skill_md.parts or "node_modules" in skill_md.parts:
            continue
        rel_parts = skill_md.relative_to(TOOLKIT_DIR).parts
        # Skip vendor/nested duplicate SKILL.md files
        if "tools" in rel_parts or ("plugin" in rel_parts and "plugins" in rel_parts):
            continue
        if len(rel_parts) >= 2 and rel_parts[-2] in ("graphify", "directory", "skill-inspector"):
            continue
        name = skill_md.parent.name
        text = skill_md.read_text(encoding="utf-8", errors="replace")
        plugin = None
        if "plugins" in rel_parts:
            idx = rel_parts.index("plugins")
            if idx + 3 < len(rel_parts) and rel_parts[idx + 2] == "themes":
                plugin = rel_parts[idx + 3]
            elif idx + 1 < len(rel_parts):
                plugin = rel_parts[idx + 1]
        skills[name] = {
            "name": name,
            "path": skill_md,
            "rel_toolkit": skill_md.relative_to(TOOLKIT_DIR).as_posix(),
            "text": text,
            "plugin": plugin,
        }

    # 2. Workspace .agents/skills (e.g. curate-skills)
    ws_skills = TOOLKIT_DIR.parent / ".agents" / "skills"
    if ws_skills.exists():
        for skill_md in sorted(ws_skills.rglob("SKILL.md")):
            name = skill_md.parent.name
            if name not in skills:
                skills[name] = {
                    "name": name,
                    "path": skill_md,
                    "rel_toolkit": None,
                    "text": skill_md.read_text(encoding="utf-8", errors="replace"),
                    "plugin": None,
                }
    return skills


def _discover_plugins() -> dict[str, dict]:
    plugins: dict[str, dict] = {}
    scan_patterns = [
        (TOOLKIT_DIR / "plugins", "*/plugin.json", "workspace"),
        (TOOLKIT_DIR / "plugins", "*/themes/*/plugin.json", "workspace"),
        (GLOBAL_PLUGINS_DIR, "*/plugin.json", "global"),
    ]
    for root, pattern, source in scan_patterns:
        if not root.exists():
            continue
        for pj in sorted(root.glob(pattern)):
            name = pj.parent.name
            try:
                data = json.loads(pj.read_text(encoding="utf-8", errors="replace"))
            except json.JSONDecodeError:
                data = {}
            plugins[name] = {
                "name": name,
                "displayName": data.get("displayName", name),
                "description": data.get("description", ""),
                "source": source,
                "dir": pj.parent,
            }
    return plugins


def _extract_short_desc(text: str) -> str:
    m = re.search(r"^description:\s*(.+)$", text, re.M)
    if m:
        val = m.group(1).strip().strip("\"'")
        if val not in (">-", "|", ">", "|-"):
            return val[:200]
    return ""


def _status_tag(name: str, kind: str, plugin: str | None, core_skills: set[str], plugin_enabled: dict[str, bool], plugins: dict[str, dict]) -> str:
    if name in core_skills or name == "curate-skills":
        return "core"
    target = plugin or name
    if target in plugin_enabled:
        return "ativo" if plugin_enabled[target] else "sob-demanda"
    # User-dir plugins unlisted in config.json default to enabled (e.g. agy-fast, agy-gemini-app, context7)
    if target in plugins and plugins[target]["source"] == "global":
        return "ativo"
    if target in ("memory-explorer", "quota-watch", "time-ia"):
        return "ativo"
    return "sob-demanda"


def generate_graph(out_dir: Path = OUT_DIR) -> dict[str, int]:
    core_skills, plugin_enabled = _load_active_state()
    skills = _discover_skills()
    plugins = _discover_plugins()

    # Unified node registry: if a plugin and its sole skill share the same name, merge into ONE node (zero ambiguity!).
    # Multi-skill plugins without a same-name skill get a `Plugin-<name>` node.
    nodes: dict[str, dict] = {}
    name_to_node_id: dict[str, str] = {}

    for sname, sdata in sorted(skills.items()):
        same_plugin = plugins.get(sname)
        kind = "skill-plugin" if same_plugin else "skill"
        dom = _domain_for(sname)
        st = _status_tag(sname, kind, sdata["plugin"], core_skills, plugin_enabled, plugins)
        desc = _extract_short_desc(sdata["text"]) or (same_plugin["description"] if same_plugin else "")
        nodes[sname] = {
            "id": sname,
            "title": same_plugin["displayName"] if same_plugin else sname,
            "kind": kind,
            "domain": dom,
            "status": st,
            "desc": desc,
            "parent_plugin": sdata["plugin"] if (sdata["plugin"] and sdata["plugin"] != sname) else None,
            "text": sdata["text"],
            "rel_toolkit": sdata["rel_toolkit"],
            "owned_skills": [],
        }
        name_to_node_id[sname] = sname

    for pname, pdata in sorted(plugins.items()):
        if pname in nodes:
            continue  # merged with same-name skill
        owned = sorted(s["name"] for s in skills.values() if s["plugin"] == pname and s["name"] != pname)
        node_id = f"Plugin-{pname}" if owned else pname
        dom = _domain_for(pname)
        st = _status_tag(pname, "plugin", pname, core_skills, plugin_enabled, plugins)
        nodes[node_id] = {
            "id": node_id,
            "title": pdata["displayName"],
            "kind": "plugin",
            "domain": dom,
            "status": st,
            "desc": pdata["description"],
            "parent_plugin": None,
            "text": pdata["description"],
            "rel_toolkit": None,
            "owned_skills": owned,
        }
        name_to_node_id[pname] = node_id

    # Clean out_dir completely before regenerating (removes old skills/ and plugins/ colliding dirs)
    if out_dir.exists():
        for child in list(out_dir.iterdir()):
            if child.name in (".abstract.md", ".overview.md"):
                continue
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
    dom_dir = out_dir / "dominios"
    nos_dir = out_dir / "nos"
    dom_dir.mkdir(parents=True, exist_ok=True)
    nos_dir.mkdir(parents=True, exist_ok=True)

    edges = 0
    all_lookup_names = sorted(name_to_node_id.keys())

    # 1. Generate unified leaf nodes (Anel 2)
    for nid, nd in sorted(nodes.items()):
        refs: list[str] = []
        if nd["text"]:
            seen: set[str] = {nid}
            for cand in all_lookup_names:
                target_id = name_to_node_id[cand]
                if target_id in seen:
                    continue
                if re.search(rf"(?<![\w-]){re.escape(cand)}(?![\w-])", nd["text"]):
                    refs.append(target_id)
                    seen.add(target_id)
        refs = sorted(refs)

        lines = [
            "---",
            f"type: {nd['kind']}",
            f"status: {nd['status']}",
            f"domain: {nd['domain']}",
            f"tags: [{nd['status']}, {nd['kind']}]",
            "---",
            "",
            f"# {nd['id']}",
            "",
        ]
        if nd["title"] != nd["id"]:
            lines.append(f"- Nome: {nd['title']}")
        if nd["desc"]:
            lines.extend([nd["desc"], ""])
        lines.append(f"- Domínio: [[{nd['domain']}]]")
        edges += 1

        if nd["parent_plugin"] and nd["parent_plugin"] in name_to_node_id:
            parent_nid = name_to_node_id[nd["parent_plugin"]]
            if parent_nid != nid:
                lines.append(f"- Plugin: [[{parent_nid}]]")
                edges += 1

        if nd["rel_toolkit"]:
            lines.append(f"- Origem: `agent-toolkit/{nd['rel_toolkit']}`")

        if nd["owned_skills"]:
            lines.extend(["", "## Skills incluídas"])
            for s in nd["owned_skills"]:
                lines.append(f"- [[{s}]]")
                edges += 1

        if refs:
            lines.extend(["", "## Handoffs e conexões"])
            for r in refs:
                lines.append(f"- [[{r}]]")
                edges += 1

        (nos_dir / f"{nid}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # 2. Scan trajectories & inbox to attach them to Dom-Memoria-Curadoria and referenced nodes
    traj_entries: list[str] = []
    inbox_entries: list[str] = []
    for sub, bucket in (("trajectories", traj_entries), ("inbox", inbox_entries)):
        sub_dir = BANK_DIR / sub
        if not sub_dir.exists():
            continue
        for md in sorted(sub_dir.glob("*.md")):
            if md.name.startswith(".") or md.name.lower() == "readme.md":
                continue
            txt = md.read_text(encoding="utf-8", errors="replace")
            matched_ids: list[str] = []
            seen_m: set[str] = set()
            for cand in all_lookup_names:
                tid = name_to_node_id[cand]
                if tid in seen_m:
                    continue
                if re.search(rf"(?<![\w-]){re.escape(cand)}(?![\w-])", txt):
                    matched_ids.append(tid)
                    seen_m.add(tid)
            refs_str = " · ".join(f"[[{m}]]" for m in matched_ids[:5])
            suffix = f" — {refs_str}" if refs_str else ""
            bucket.append(f"- [[{sub}/{md.stem}|{md.stem}]]{suffix}")
            edges += 1 + len(matched_ids[:5])

    # 3. Generate the 6 Domain Hubs (Anel 1)
    for dom_id, meta in DOMAINS.items():
        dom_nodes = sorted(
            (nd for nd in nodes.values() if nd["domain"] == dom_id),
            key=lambda x: (0 if x["status"] == "core" else (1 if x["status"] == "ativo" else 2), x["id"]),
        )
        core_list = [n for n in dom_nodes if n["status"] == "core"]
        active_list = [n for n in dom_nodes if n["status"] == "ativo"]
        ondemand_list = [n for n in dom_nodes if n["status"] == "sob-demanda"]

        lines = [
            "---",
            "type: domain",
            "tags: [dominio]",
            "---",
            "",
            f"# {meta['title']}",
            "",
            meta["desc"],
            "",
            "- Raiz: [[00-Segundo-Cerebro]]",
            "",
        ]
        edges += 1

        if core_list:
            lines.append("## Core (sempre ativas)")
            for n in core_list:
                lines.append(f"- [[{n['id']}]]")
                edges += 1
            lines.append("")

        if active_list:
            lines.append("## Ativos na sessão")
            for n in active_list:
                lines.append(f"- [[{n['id']}]]")
                edges += 1
            lines.append("")

        if ondemand_list:
            lines.append("## Sob demanda")
            for n in ondemand_list:
                lines.append(f"- [[{n['id']}]]")
                edges += 1
            lines.append("")

        if meta["projects"]:
            lines.append("## Projetos conectados")
            for proj in meta["projects"]:
                if (BANK_DIR / proj / "MEMORY.md").exists():
                    lines.append(f"- [[{proj}/MEMORY|{proj} (MEMORY)]]")
                    edges += 1
            lines.append("")

        if dom_id == "Dom-Memoria-Curadoria":
            if traj_entries:
                lines.append("## Trajetórias destiladas")
                lines.extend(traj_entries)
                lines.append("")
            if inbox_entries:
                lines.append("## Inbox de curadoria")
                lines.extend(inbox_entries)
                lines.append("")

        if dom_id == "Dom-Infra-Integracoes" and (BANK_DIR / "mapa-infra.md").exists():
            lines.extend(["## Infraestrutura", "- [[mapa-infra|Mapa de infraestrutura e runtimes]]", ""])
            edges += 1

        (dom_dir / f"{dom_id}.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")

    # 4. Generate lightweight index 00-Mapa-Ecossistema.md linking ONLY to the 6 domains (no star hairball!)
    moc_lines = [
        "---",
        "type: hub",
        "tags: [hub]",
        "---",
        "",
        "# 00-Mapa-Ecossistema",
        "",
        "Índice em 3 anéis do ecossistema `C:\\Agentes` (sem colisão de nomes e sem ruído de código-fonte).",
        "",
        "- Centro: [[00-Segundo-Cerebro]]",
        "- Diagrama visual: [[01-Arquitetura-Agentes.canvas|Arquitetura de Agentes (Canvas)]]",
        "",
        "## Os 6 domínios do grafo",
    ]
    for dom_id, meta in DOMAINS.items():
        cnt = sum(1 for n in nodes.values() if n["domain"] == dom_id)
        moc_lines.append(f"- [[{dom_id}|{meta['title']}]] ({cnt} nós) — {meta['desc']}")
        edges += 1
    moc_lines.extend([
        "",
        "## Legenda de cores (Graph View)",
        "",
        "| Cor | Grupo | Filtro / Tag |",
        "|---|---|---|",
        "| Ouro (`#F2C17D`) | Hub central e os 6 domínios | `dominios/` e mapas |",
        "| Verde oliva (`#A9B665`) | Core skills sempre ativas | `#core` |",
        "| Ciano (`#56B6C2`) | Plugins e MCPs ativos na sessão | `#ativo` |",
        "| Azul (`#61AFEF`) | Suites e conectores sob demanda | `#sob-demanda` |",
        "| Laranja (`#E5A958`) | Bancos de memória de projetos | `MEMORY.md` |",
        "| Roxo (`#C678DD`) | Trajetórias destiladas | `trajectories/` |",
        "| Coral (`#E06C75`) | Itens pendentes de curadoria | `inbox/` |",
    ])
    (out_dir / "00-Mapa-Ecossistema.md").write_text("\n".join(moc_lines) + "\n", encoding="utf-8")

    return {
        "domains": len(DOMAINS),
        "nodes": len(nodes),
        "core": sum(1 for n in nodes.values() if n["status"] == "core"),
        "active": sum(1 for n in nodes.values() if n["status"] == "ativo"),
        "on_demand": sum(1 for n in nodes.values() if n["status"] == "sob-demanda"),
        "edges": edges,
    }


if __name__ == "__main__":
    stats = generate_graph()
    print(json.dumps(stats, ensure_ascii=False))
