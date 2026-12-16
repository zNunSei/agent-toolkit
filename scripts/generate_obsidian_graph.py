#!/usr/bin/env python3
"""
generate_obsidian_graph.py - Gera grafo Obsidian ([[wikilinks]]) conectando
skills, plugins e clusters reais do ecossistema em bank-memory/ecosystem-graph/.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

TOOLKIT_DIR = Path(r"C:\Agentes\agent-toolkit")
BANK_DIR = Path(r"C:\Agentes\bank-memory")
GLOBAL_PLUGINS_DIR = Path.home() / ".gemini" / "config" / "plugins"
OUT_DIR = BANK_DIR / "ecosystem-graph"

CLUSTERS: dict[str, set[str]] = {
    "Cluster-Orquestracao-e-Economia": {"llm-router", "rtk", "token-compressor", "quota-watch", "time-ia", "agy-fast", "agy-powertools", "agy-gemini-app"},
    "Cluster-Memoria-e-Curadoria": {"memory-engine", "memory-explorer", "curate-skills", "find-skills", "skill-security"},
    "Cluster-Qualidade-e-Git": {"code-minimalist", "human-writer", "git-hygiene", "agent-setup"},
    "Cluster-Suites-de-Dominio": {"civil-suite", "dev-suite", "media-studio", "office-suite", "deep-research", "web-extractor", "windows-optimizer"},
}


def _cluster_for(name: str) -> str:
    for cluster, members in CLUSTERS.items():
        if name in members:
            return cluster
    return "Cluster-Ferramentas-e-Integracoes"


def _discover_skills() -> dict[str, dict]:
    skills: dict[str, dict] = {}
    for skill_md in TOOLKIT_DIR.rglob("SKILL.md"):
        if ".git" in skill_md.parts or "node_modules" in skill_md.parts:
            continue
        name = skill_md.parent.name
        text = skill_md.read_text(encoding="utf-8", errors="replace")
        plugin = None
        if "plugins" in skill_md.parts:
            idx = skill_md.parts.index("plugins")
            if idx + 1 < len(skill_md.parts):
                plugin = skill_md.parts[idx + 1]
        skills[name] = {"name": name, "path": skill_md, "text": text, "plugin": plugin}
    return skills


def _discover_plugins() -> dict[str, dict]:
    plugins: dict[str, dict] = {}
    for root in (TOOLKIT_DIR / "plugins", GLOBAL_PLUGINS_DIR):
        if not root.exists():
            continue
        for pj in root.glob("*/plugin.json"):
            name = pj.parent.name
            try:
                data = json.loads(pj.read_text(encoding="utf-8", errors="replace"))
            except json.JSONDecodeError:
                data = {}
            plugins[name] = {
                "name": name,
                "displayName": data.get("displayName", name),
                "description": data.get("description", ""),
                "source": "workspace" if root == TOOLKIT_DIR / "plugins" else "global",
            }
    return plugins


def generate_graph(out_dir: Path = OUT_DIR) -> dict[str, int]:
    skills = _discover_skills()
    plugins = _discover_plugins()
    all_names = sorted(set(skills) | set(plugins))

    (out_dir / "skills").mkdir(parents=True, exist_ok=True)
    (out_dir / "plugins").mkdir(parents=True, exist_ok=True)

    edges = 0
    for sname, sdata in sorted(skills.items()):
        cluster = _cluster_for(sname)
        refs = sorted(
            n for n in all_names
            if n != sname and re.search(rf"(?<![\w-]){re.escape(n)}(?![\w-])", sdata["text"])
        )
        edges += len(refs)
        lines = [
            f"# {sname}",
            "",
            f"- Tipo: `skill`",
            f"- Cluster: [[{cluster}]]",
            f"- Mapa: [[00-Mapa-Ecossistema]]",
        ]
        if sdata["plugin"]:
            lines.append(f"- Plugin: [[{sdata['plugin']}]]")
            edges += 1
        rel_skill = sdata["path"].relative_to(TOOLKIT_DIR).as_posix()
        if (BANK_DIR / "_skills-toolkit" / rel_skill).exists():
            lines.append(f"- Definição real: [[_skills-toolkit/{rel_skill}|{sname} (SKILL.md)]]")
            edges += 1
        lines.extend(["", "## Conexões com skills e plugins"])
        lines.extend([f"- [[{r}]]" for r in refs] if refs else ["- (sem referências cruzadas explícitas)"])
        (out_dir / "skills" / f"{sname}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    for pname, pdata in sorted(plugins.items()):
        cluster = _cluster_for(pname)
        owned_skills = sorted(s["name"] for s in skills.values() if s["plugin"] == pname)
        edges += len(owned_skills) + 1
        lines = [
            f"# {pname}",
            "",
            f"- Tipo: `plugin` ({pdata['source']})",
            f"- Nome: {pdata['displayName']}",
            f"- Cluster: [[{cluster}]]",
            f"- Mapa: [[00-Mapa-Ecossistema]]",
            "",
            pdata["description"] or "",
            "",
            "## Skills incluídas",
        ]
        lines.extend([f"- [[{s}]]" for s in owned_skills] if owned_skills else ["- (plugin MCP/regras sem SKILL.md interno)"])
        if (BANK_DIR / "_plugins-instalados" / pname / "plugin.json").exists():
            for md in sorted((BANK_DIR / "_plugins-instalados" / pname).rglob("SKILL.md")):
                rel_p = md.relative_to(BANK_DIR).as_posix()
                lines.append(f"- Instalado: [[{rel_p}|{md.parent.name}]]")
                edges += 1
        (out_dir / "plugins" / f"{pname}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    all_clusters = sorted(set(CLUSTERS) | {"Cluster-Ferramentas-e-Integracoes"})
    for cname in all_clusters:
        members = sorted(n for n in all_names if _cluster_for(n) == cname)
        clines = [f"# {cname}", "", "- Mapa: [[00-Mapa-Ecossistema]]", "", "## Integrantes"]
        clines.extend(f"- [[{m}]]" for m in members)
        (out_dir / f"{cname}.md").write_text("\n".join(clines) + "\n", encoding="utf-8")

    proj_links: list[str] = []
    for folder in ("agent-toolkit", "civil-core", "pato-software", "UTFPR"):
        mem = BANK_DIR / folder / "MEMORY.md"
        if mem.exists():
            proj_links.append(f"- [[{folder}/MEMORY|{folder} (MEMORY)]]")
    traj_links: list[str] = []
    for sub in ("trajectories", "inbox"):
        sub_dir = BANK_DIR / sub
        if sub_dir.exists():
            for md in sorted(sub_dir.glob("*.md")):
                if md.name.startswith("."):
                    continue
                txt = md.read_text(encoding="utf-8", errors="replace")
                matched = [n for n in all_names if re.search(rf"(?<![\w-]){re.escape(n)}(?![\w-])", txt)]
                if matched:
                    refs_str = " ".join(f"[[{m}]]" for m in matched[:6])
                    traj_links.append(f"- [[{sub}/{md.stem}|{md.stem}]]: {refs_str}")
                    edges += len(matched[:6])

    moc = [
        "# 00-Mapa-Ecossistema",
        "",
        "Grafo de conexões entre skills, plugins e clusters do ecossistema `C:\\Agentes`.",
        "",
        "- Hub central: [[00-Segundo-Cerebro]] | [[mapa-skills]] | [[mapa-plugins]] | [[mapa-projetos]] | [[mapa-infra]]",
        "",
        "## Projetos e trajetórias",
        *proj_links,
        *traj_links,
        "",
        "## Clusters",
        *[f"- [[{c}]]" for c in all_clusters],
        "",
        "## Skills",
        *[f"- [[{s}]]" for s in sorted(skills)],
        "",
        "## Plugins",
        *[f"- [[{p}]]" for p in sorted(plugins)],
    ]
    (out_dir / "00-Mapa-Ecossistema.md").write_text("\n".join(moc) + "\n", encoding="utf-8")
    return {"skills": len(skills), "plugins": len(plugins), "edges": edges}


if __name__ == "__main__":
    stats = generate_graph()
    print(json.dumps(stats, ensure_ascii=False))
