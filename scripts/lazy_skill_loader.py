#!/usr/bin/env python3
"""
Antigravity Lazy Skill Loader Hook
Loads skill definitions on-demand based on user message triggers.
Reads skill-index.json and skill-triggers.json to determine which skills to inject.
"""

import json
import os
import sys
import re
from pathlib import Path

# Paths
AGENTES_ROOT = Path(r"C:\Agentes")
TOOLKIT_DIR = AGENTES_ROOT / "agent-toolkit"
SKILL_INDEX_PATH = TOOLKIT_DIR / "skill-index.json"
TRIGGER_MAP_PATH = TOOLKIT_DIR / "skill-triggers.json"
SKILLS_JSON_PATH = Path.home() / ".gemini" / "config" / "skills.json"

# Core skills always loaded
CORE_SKILLS = {
    "agent-setup", "code-minimalist", "git-hygiene", "human-writer",
    "llm-router", "memory-engine", "rtk", "skill-governor",
    "token-compressor", "find-skills"
}

def load_json(path):
    if path.exists():
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def extract_skill_metadata(skill_path):
    """Extract name and description from SKILL.md"""
    skill_md = Path(skill_path) / "SKILL.md"
    if not skill_md.exists():
        return None, ""
    
    try:
        with open(skill_md, 'r', encoding='utf-8') as f:
            content = f.read(2000)  # Read first 2KB for frontmatter
    except Exception:
        return None, ""
    
    name_match = re.search(r'^name:\s*(.+)$', content, re.MULTILINE)
    desc_match = re.search(r'^description:\s*(.+)$', content, re.MULTILINE)
    
    name = name_match.group(1).strip() if name_match else Path(skill_path).name
    desc = desc_match.group(1).strip() if desc_match else ""
    
    return name, desc

def get_skills_for_message(message, trigger_map, skill_index):
    """Determine which skills to load based on message content"""
    message_lower = message.lower()
    triggered_skills = set()
    
    # Check triggers
    for trigger, skills in trigger_map.items():
        if trigger in message_lower:
            triggered_skills.update(skills)
    
    # Also check for explicit skill names
    for plugin_name, skills in skill_index.get('plugins', {}).items():
        plugin_trigger = plugin_name.replace('-', ' ')
        if plugin_trigger in message_lower:
            triggered_skills.update(skills)
    
    return triggered_skills

def build_skill_entries(triggered_skills, skill_index):
    """Build skills.json entries for triggered skills"""
    entries = []
    
    # Always include core skills
    for skill in skill_index.get('core', []):
        skill_path = TOOLKIT_DIR / skill
        if skill_path.exists():
            name, desc = extract_skill_metadata(skill_path)
            entries.append({
                "path": str(skill_path).replace('\\', '/'),
                "name": name,
                "description": desc[:500] if desc else ""  # Truncate long descriptions
            })
    
    # Add triggered plugin skills
    for plugin_name, skills in skill_index.get('plugins', {}).items():
        for skill in skills:
            if skill in triggered_skills:
                skill_path = TOOLKIT_DIR / "plugins" / plugin_name
                if plugin_name in ['dev-suite', 'video-studio', 'windows-optimizer']:
                    skill_path = skill_path / "skills" / skill
                elif skill_path.exists() and (skill_path / "SKILL.md").exists():
                    pass  # skill at plugin root
                else:
                    skill_path = TOOLKIT_DIR / "plugins" / plugin_name / "skills" / skill
                
                if skill_path.exists():
                    name, desc = extract_skill_metadata(skill_path)
                    entries.append({
                        "path": str(skill_path).replace('\\', '/'),
                        "name": name,
                        "description": desc[:500] if desc else ""
                    })
    
    return entries

def main():
    # Read input message from stdin or arg
    if len(sys.argv) > 1:
        message = " ".join(sys.argv[1:])
    else:
        message = sys.stdin.read()
    
    if not message.strip():
        return
    
    # Load configs
    trigger_map = load_json(TRIGGER_MAP_PATH)
    skill_index = load_json(SKILL_INDEX_PATH)
    
    # Determine skills to load
    triggered = get_skills_for_message(message, trigger_map, skill_index)
    
    # Build entries
    entries = build_skill_entries(triggered, skill_index)
    
    # Write updated skills.json
    config = {"entries": entries}
    with open(SKILLS_JSON_PATH, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    
    # Output for debugging
    print(f"[LazyLoader] Loaded {len(entries)} skills (core: {len(skill_index.get('core', []))}, triggered: {len(triggered)})", file=sys.stderr)
    if triggered:
        print(f"[LazyLoader] Triggered: {', '.join(sorted(triggered))}", file=sys.stderr)

if __name__ == "__main__":
    main()