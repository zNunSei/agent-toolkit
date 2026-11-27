# Antigravity Plugins & Marketplace Reference

Antigravity features an integrated **Agent Marketplace** and a modular plugin packaging format.

## Marketplace Discovery

Agents can search the catalog using `search_marketplace`:
```python
search_marketplace(queries=["firebase", "cloud", "backend"], kind="plugin")
```
When presenting marketplace plugins to the user, Antigravity renders clickable cards:
`<plugin-card catalog-id="antigravity-plugins-official/plugin/firebase"></plugin-card>`

---

## Notable Antigravity Marketplace Plugins

| Category | Plugin ID | Highlights |
| :--- | :--- | :--- |
| **Browser & Web Testing** | `antigravity-plugins-official/plugin/chrome-devtools-plugin` | Full Chrome automation & DevTools debugging |
| **Backend & Cloud** | `antigravity-plugins-official/plugin/firebase` | Firestore, Auth, Functions, Hosting tooling |
| **Cloud Hosting** | `antigravity-plugins-partners/plugin/cloudflare` | Workers, KV, D1, Queues, Vectorize, AI Gateway |
| **Cloud Hosting** | `antigravity-plugins-partners/plugin/netlify` | Edge functions, Blobs, Identity, Deployments |
| **Design & UI** | `antigravity-plugins-partners/plugin/figma` | Inspect Figma designs, generate code, sync tokens |
| **Design & Media** | `antigravity-plugins-partners/plugin/canva` | Canva designs and creative automation |
| **Google Ecosystem** | `antigravity-plugins-official/plugin/gemini-api` | Direct Gemini API, multi-modal generation |
| **Google Maps** | `antigravity-plugins-partners/plugin/google_maps_platform` | Geocoding, Places, Routes, Demo Key support |
| **Workflow Automation** | `antigravity-plugins-partners/plugin/n8n-skills` | n8n workflow management & execution |
| **Identity & Security** | `antigravity-plugins-partners/plugin/auth0` | Auth0 configuration, rules, organizations |
| **Android Development** | `android-cli-plugin` | Android emulator, device hub, compose preview |

---

## Custom Plugin Bundle Structure

When a project wants to package its rules, skills, hooks, and MCP servers into a single shareable bundle:

```text
.agents/plugins/<plugin_name>/
├── plugin.json         # Manifest marker (e.g. {"name": "my-plugin"})
├── mcp_config.json     # MCP server configuration (optional)
├── hooks.json          # Lifecycle hooks (optional)
├── rules/              # Rules applied when plugin is active (optional)
│   └── AGENTS.md
└── skills/             # Skills exposed by the plugin (optional)
    └── <skill_name>/
        └── SKILL.md
```
